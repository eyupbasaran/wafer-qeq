# Experiment 001: single-PE f32 dual-RHS feasibility

The kernel also exports `reset_sequence` and `prepare_initial` for experiment
004. These launches are dormant in the ordinary single-frame path, so the
experiment-001 solver and validation ABI remain unchanged.

## Research question

Can a single WSE-3 PE solve and reconstruct small constrained QEq systems in
f32 with a measurable and controllable numerical error floor?

## Implementation

- Target SDK 2.10.0 and `--arch=wse3`.
- Use generated SPD matrices of order 2 through 32.
- Store both right-hand sides in adjacent PE-local arrays.
- Use Jacobi-preconditioned fused two-RHS PCG.
- Use the convergence threshold `atol + rtol * ||b||_2`, including zero-RHS
  cases.
- Reconstruct `q` and `lambda` on device.
- Verify recursive convergence with a fresh `b - Hx` calculation and restart
  the affected recurrence when needed.
- Return auxiliary solutions, charges, residuals, status codes, and cycle
  counters to the host.
- Compare with the independent FP64 KKT oracle.

## Required outputs

- Charge and energy error.
- Constraint and stationarity residuals.
- Iterations per RHS.
- Fresh versus recursive residual difference.
- Simulated cycles and local-memory usage.

## Files

```text
layout.csl          one-PE WSE-3 layout and host-visible symbols
pe.csl              dense fused-PCG kernel and on-device QEq reconstruction
run.py              deterministic input generation and FP64 validation
commands.sh         compile and run one case
cases.tsv           initial experiment matrix
validate_setup.py   static case/source validation
run_all.sh          execute all cases and preserve timestamped logs
summarize_results.py collect machine-readable records into CSV/Markdown
STATUS.md           completed checks and the remaining simulator gate
```

## Quick run on the SDK machine

```bash
chmod +x commands.sh
./commands.sh
```

Override the default 16-atom fixed-hardness case:

```bash
N=2 CASE=diatomic MAX_ITERS=32 RTOL=1e-6 ATOL=1e-7 ./commands.sh
```

The kernel records timestamps inside `solve`, so reported cycles cover device
initialization, PCG, fresh-residual verification, and QEq reconstruction. They
remain Fabric Simulator cycle counts, not measured WSE-3 runtime.

## Device status codes

Per-RHS status:

| Code | Meaning |
|---:|---|
| 0 | converged after a fresh residual check |
| 1 | maximum iteration count reached |
| 2 | non-positive `p^T H p` breakdown |
| 3 | non-positive preconditioned residual inner product |
| 4 | non-positive diagonal entry |
| 5 | final fresh residual invalidated an earlier convergence result |
| 6 | invalid input or non-finite arithmetic state |

QEq reconstruction status is zero on success, one when the constraint
denominator is numerically too small, two when a dual linear solve failed, and
three when reconstruction or the final audit became non-finite.

`ALLOW_MAX_ITERATIONS=1` accepts only the exact expected stress-test class:
one or both RHS statuses are `max_iterations`, no RHS has a numerical
breakdown, and reconstruction reports `linear_solve_failed`. It cannot turn a
NaN, curvature breakdown, or unknown status into a passing experiment.

## First gate

The initial matrix is intentionally dense and local. This experiment answers
only whether the f32 recurrence, constraint reconstruction, residual policy,
and PE memory are viable. It does not claim that a dense single-PE matrix is
the final chemistry mapping.
