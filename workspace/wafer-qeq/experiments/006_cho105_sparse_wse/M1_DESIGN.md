# M1 design: distributed fused two-RHS PCG

M1 extends the M0 exact sparse-product mapping into a distributed QEq solve.
The first gate is deliberately one PCG update, followed by the full frame-zero
solve. This separates collective/state-machine correctness from long-loop
convergence behavior.

## Exact input convention

For source frame 0:

```text
b_s = source_b_s = -chi
b_t = -source_b_t = +1
x_s = source_s_start = 0
x_t = wafer_t_start = -source_t_start_raw = 0
Q = 0
```

M0 used `source_s_final` and `wafer_t_final` only as known vectors for its SpMV
check. Those final vectors must never become M1's initial guess.

## Per-PE state

Each of the 105 PEs owns one atom, one fixed-union ELL row, and the local
two-RHS PCG state `x`, `r`, `z`, `p`, and `Ap`. One reusable 210-float buffer
replicates either distributed `x` or `p` through the official SDK allreduce.
Packed scalar collectives keep the RHS recurrences independent while sharing
the sparse row traversal.

Estimated application state is 1.6--1.8 KiB per PE, excluding the allreduce
module. This is a sizing estimate, not a compiler memory report.

## Collective state machine

Every PE derives active masks only from globally reduced scalars. No PE may
return early or skip a collective.

1. Reduce a finite-input/bounds failure flag.
2. Replicate both initial `x` vectors in one 210-float allreduce.
3. Traverse the local row once for both `Hx` values; construct `r`, Jacobi `z`,
   and `p`.
4. Reduce packed RHS norms, residual norms, and `rho` values.
5. Replicate both active `p` vectors in one 210-float allreduce.
6. Traverse the local row once for both `Ap` values.
7. Reduce both `p^T H p` values and arithmetic-failure flags.
8. Update local `x`, `r`, and `z`; reduce both residual norms and new `rho`
   values.
9. In diagnostic mode, form `p_next`, export all intermediates, and stop with a
   diagnostic-only status.
10. In full mode, continue or perform a reliable refresh. A convergence
    candidate, every eighth update, and the iteration limit trigger refresh of
    every still-active RHS.
11. Replicate `x`, recompute fresh `b-Hx`, reduce fresh residuals/rhos and the
    recursive-to-fresh residual gaps, then either converge or restart `p=z`.
12. After both fresh solves converge, reduce `sum(s)`, `sum(t)`, and
    `sum(abs(t))`; validate the constraint denominator; compute
    `lambda=(sum(s)-Q)/sum(t)` and local `q=s-lambda*t`.
13. Reduce the charge sum and reject nonfinite or charge-inconsistent output.

The mandatory final fresh residual can promote a solution that first meets the
tolerance on the last permitted update. It must not overwrite curvature,
nonfinite, or other breakdown statuses.

## Status and correctness contract

RHS statuses retain Experiment 001 meanings:

```text
0 converged from a fresh residual
1 maximum iterations
2 nonpositive curvature
3 nonpositive rho
4 bad diagonal or input
5 false recursive convergence
6 nonfinite state
7 diagnostic stop after one update
```

Charge status distinguishes valid reconstruction, unreliable denominator,
failed linear solve, nonfinite reconstruction, failed charge check, and
not-attempted diagnostic mode. The host may construct a `QEqSolution` only for
a full-completion status, two fresh-converged RHS statuses, valid charge status,
and wholly finite outputs.

Host validation remains independent and must check fresh residuals, neutrality,
scaled KKT backward error, energy, dipole, source-charge error, and agreement
with the dense FP64 KKT solution of the exact f32-rounded problem.

## Ordered one-update oracle

The scalar oracle emulates the vendored allreduce's f32 order: west to east
across all 15 PEs in each row, then north to south across the seven row
partials. Every addition rounds to f32. Local ELL products also use explicit
ordered f32 accumulation.

| Scalar | s RHS | t RHS |
|---|---:|---:|
| initial `rho` | 255.94638061523438 | 6.9310622215271 |
| `p^T H p` | 1397.2861328125 | 42.4516716003418 |
| `alpha` | 0.18317392468452454 | 0.16326947510242462 |
| updated `||r||^2` | 786.7572021484375 | 10.601678848266602 |
| updated `rho` | 47.23807144165039 | 0.6367943286895752 |
| `beta` | 0.18456237018108368 | 0.09187543392181396 |

Vector anchors are:

| Maximum absolute value | s RHS | t RHS |
|---|---:|---:|
| `x_1` | 0.08650936186313629 | 0.011662106029689312 |
| `r_1` | 6.056941032409668 | 0.7436189651489258 |
| `p_1` | 0.4237029552459717 | 0.04642202705144882 |

Bitwise host/device agreement is required only when CSL uses the same
multiplication and non-FMA ordering. The primary numerical gate uses declared
tolerances; two separate deterministic simulator replications must reproduce each other's
numerical outputs and statuses exactly.

## First gates

One-update diagnostic:

- exact manifest and source-evidence hashes;
- source-zero frame-0 initial vectors;
- all 105 PEs complete the same collective sequence;
- replicated vectors, local `Ap`, six global recurrence scalars, and local
  `x/r/p_next` match the ordered f32 oracle;
- no nonfinite or breakdown state;
- positive synchronized cycle envelope in two separate deterministic simulator
  replications.

Full frame-zero solve:

```text
rtol = 1e-5
atol = 1e-7
refresh interval = 8
maximum iterations = 128
```

An FP64 solve of the f32-rounded problem suggests roughly 41 and 44 RHS
updates. Exact iteration counts are observations, not acceptance criteria.

## Communication baseline

An ideal nearest-neighbor tree would use 208 data-link traversals per f32 lane
for one reduction plus broadcast over 105 PEs. The frozen unmodified SDK
module does not use that tree: its row reduction, column reduction, and
broadcast route a payload lane through `735 + 315 + 104 = 1,154` links. This
count excludes control wavelets and teardown traffic. In the frozen
implementation, a continuing ordinary update communicates 224
allreduce lanes: 210 for the packed `p` vectors, four for curvature/failure
state, four for recursive-residual/failure state, four for the next `rho` and
failure state, and two direction flags. This is 258,496 routed f32 payload
word-hops. A continuing reliable-refresh update adds 214 lanes for replicated
`x` and fresh-residual state, for 438 lanes or 505,452 routed f32 payload
word-hops total. The last converging update omits the six continuation lanes.
These are source-derived communication counts, not measured bandwidth,
latency, or energy.

M1 deliberately keeps this communication-heavy vector-replication baseline.
The publishable systems comparison comes later: identical solver semantics over
allreduce replication versus topology-aware sparse exchange.
