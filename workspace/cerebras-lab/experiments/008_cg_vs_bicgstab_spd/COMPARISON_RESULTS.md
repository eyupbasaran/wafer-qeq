# CG versus BiCGStab on the same SPD cases

## Result in one paragraph

CG is the better solver for these two controlled SPD experiments. It required
9 iterations while BiCGStab required 6, but an iteration is not a unit of equal
work. The completed CG solves used 10 SpMVs and 19 full-rectangle reductions;
BiCGStab used 13 SpMVs and 31 reductions. CG consequently used 23.342% less
measured device time on the 5 x 5 PE case and 23.369% less on the 4 x 6 PE
case. Both solvers converged under the same tolerance and passed independent
residual/backward-error checks.

## Controlled systems

| Case | PE grid | Local z | Matrix order | Nonzeros | Float64 SPD condition number |
|---|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 x 5 | 5 | 125 | 725 | 7.939841819 |
| `rectangle_4x6_z8` | 4 x 6 | 8 | 192 | 1,136 | 8.678957025 |

Both matrices are exactly symmetric, have positive Cholesky factorizations,
and have positive minimum eigenvalues. The comparison holds fixed:

- f32 arithmetic and SDK 2.10.0;
- WSE-3 simulation and one channel;
- matrix generator, right-hand side, and zero initial guess;
- `tol = 1e-3 * ||b||2` and a 20-iteration cap;
- PE rectangle, local vector length, stencil, allreduce, and timing pattern.

The stock SDK CG host program was not directly comparable: it used a normalized
nonzero initial guess and a constant center coefficient. The generated
`run_spd_comparison.py` is hash guarded and changes only those host inputs to
match the BiCGStab baseline. Official CG CSL kernels are unchanged.

## Convergence, work, and runtime

| Case | Solver | Iterations | Total SpMVs | Full-grid reductions | Vector-update passes | Device cycles | Device time (us) |
|---|---|---:|---:|---:|---:|---:|---:|
| 5 x 5 PEs, z=5 | CG | 9 | 10 | 19 | 27 | 53,065 | 62.4294 |
| 5 x 5 PEs, z=5 | BiCGStab | 6 | 13 | 31 | 36 | 69,223 | 81.4388 |
| 4 x 6 PEs, z=8 | CG | 9 | 10 | 19 | 27 | 59,176 | 69.6188 |
| 4 x 6 PEs, z=8 | BiCGStab | 6 | 13 | 31 | 36 | 77,222 | 90.8494 |

The work formulas, including initial residual construction, are:

| Solver | SpMVs after `k` iterations | Full-grid reductions | Vector-update passes |
|---|---:|---:|---:|
| CG | `1 + k` | `1 + 2k` | `3k` |
| BiCGStab | `1 + 2k` | `1 + 5k` | `6k` |

At the observed stopping points, CG performed:

- 3 fewer SpMVs: 10 versus 13, a 23.0769% reduction;
- 12 fewer reductions: 19 versus 31, a 38.7097% reduction;
- 9 fewer vector-update passes: 27 versus 36, a 25% reduction.

Exact device comparisons:

| Case | CG/BiCGStab cycle ratio | CG cycle reduction | Fewer cycles | Equivalent speedup |
|---|---:|---:|---:|---:|
| 5 x 5 x 5 | 0.766580472 | 23.341953% | 16,158 | 1.304494x |
| 4 x 6 x 8 | 0.766310119 | 23.368988% | 18,046 | 1.304955x |

Device microseconds are calculated from the same cycle counts and reference
clock; they are another representation of the cycle result, not an independent
measurement.

## Residual and error validation

Both solvers stopped when their recursive residual met

`||r||2^2 <= (1e-3 * ||b||2)^2`.

| Case | Solver | Recursive relative L2 | Fresh/recomputed residual Linf | Relative backward error | Host/WSE Linf discrepancy |
|---|---|---:|---:|---:|---:|
| 5 x 5 PEs, z=5 | CG | 8.92064875e-4 | 0.335215569 | 3.56404798e-4 | 7.62939453e-6 |
| 5 x 5 PEs, z=5 | BiCGStab | 6.53038478e-4 | 0.133586884 | 1.42004530e-4 | 7.62939453e-6 |
| 4 x 6 PEs, z=8 | CG | 9.34363222e-4 | 0.389361382 | 2.87029045e-4 | 1.52587891e-5 |
| 4 x 6 PEs, z=8 | BiCGStab | 6.88693942e-4 | 0.317873001 | 2.34418505e-4 | 1.52587891e-5 |

BiCGStab crossed the threshold farther and therefore ended with smaller
terminal residual/error values. That is threshold overshoot, not evidence that
BiCGStab is intrinsically more accurate. Its archived L2 value is recursive
`sqrt(xi)`, not a fresh L2 recomputation. Compare recursive relative L2 across
solvers; use the fresh/recomputed Linf and backward error as common post-solve
checks.

## What “global reduction” means here

The dot-product scalar must represent every participating PE in the 2-D
rectangle. The SDK allreduce performs a reduction along one PE dimension and
then the other, followed by distribution of the result. Thus the solver sees
one full-rectangle result, not a separate answer for each PE row or column.
The work counts above count these full-rectangle collective calls.

## Why CG wins here, and when it does not

CG exploits symmetry and positive definiteness. That mathematical structure
lets it use a short recurrence: one matrix-vector product and two dot-product
reductions per step in this implementation. BiCGStab is designed for the more
general nonsymmetric problem and pays for that flexibility with two SpMVs and
more scalar recurrences/reductions per step.

Use CG when the operator is demonstrably SPD. Use BiCGStab when the matrix is
nonsymmetric or CG's assumptions cannot be guaranteed. A lower iteration count
does not overrule the operation ledger.

## Wall-time record and limitations

The archived wall fields are reproduced below but are not used to rank the
solvers because the two experiment harnesses partitioned compile/run timing
differently.

| Case | CG recorded total wall (s) | BiCGStab recorded combined wall (s) |
|---|---:|---:|
| 5 x 5 PEs, z=5 | 18.849228 | 22.010625 |
| 4 x 6 PEs, z=8 | 19.396221 | 22.934508 |

Further limitations:

- one simulator observation exists per solver and case;
- this is not physical-wafer performance or a variability study;
- the measured device region is host driven and includes per-iteration device
  launches and residual-scalar transfers, not isolated kernel throughput;
- exact A/b/x0 fingerprints were stored and verified for CG; the older
  BiCGStab record did not store them. Baseline identity is supported by an
  independent reconstruction plus matching dimensions, nonzeros, spectrum,
  initial residual, tolerance, and deterministic SDK generator.

## Reproduce and audit

From this experiment directory:

```bash
python compare_solvers.py
python make_report_artifact.py
```

Primary artifacts:

- [`comparison/solver_results.csv`](comparison/solver_results.csv): tidy
  solver-level values;
- [`comparison/paired_results.csv`](comparison/paired_results.csv): paired
  ratios and savings;
- [`comparison/comparison.json`](comparison/comparison.json): complete derived
  comparison and caveat record;
- [`comparison/report/CG_vs_BiCGStab_SPD_report.html`](comparison/report/CG_vs_BiCGStab_SPD_report.html):
  self-contained technical report;
- [`cg-comparison-evidence-20260720T120537Z-120556Z.tar.gz`](cg-comparison-evidence-20260720T120537Z-120556Z.tar.gz):
  compact CG evidence archive, SHA-256
  `f0334426f355dfece28067f766ed7c46acd7d9ef7523efecf693453361aec3a1`.

Frozen run IDs:

- CG: `20260720T120537Z`, `20260720T120556Z`;
- BiCGStab: `20260720T093009Z`, `20260720T093031Z`.

Problem fingerprints:

- 5 x 5 x 5: `09a433e704f007cb836dc4daf9a9bb8a28956a6f7cbbed58f22c8d0279b84b33`;
- 4 x 6 x 8: `1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57`.
