# Numerical contract

## Problem

WaferQEq initially solves

```text
minimize  chi^T q + 1/2 q^T H q
subject to 1^T q = Q,
```

with a symmetric positive-definite `H`.

The independent FP64 oracle solves the KKT system:

```text
[ H  1 ] [q]      [-chi]
[1^T 0 ] [lambda] = [ Q  ].
```

The WSE-oriented dual formulation solves:

```text
H [s t] = [-chi 1]
lambda = (1^T s - Q) / (1^T t)
q = s - lambda t.
```

For SPD `H`, `1^T H^-1 1` is positive.

## Required correctness metrics

Every experiment must record:

- `abs(sum(q) - Q)`;
- `norm_inf(H q + chi + lambda 1)`;
- scaled KKT backward error;
- maximum and RMS charge error against the KKT oracle;
- absolute and per-atom QEq energy error;
- dipole error when positions and a common origin are defined;
- iterations and final residual for both right-hand sides;
- condition-number estimate for small host-reference problems.

Trajectory experiments additionally record cold, previous-frame, extrapolated,
and inertial-predictor iteration totals.

## Precision policy

- FP64 host results define the numerical oracle, not chemical ground truth.
- WSE runtime calculations are expected to use f32.
- No arbitrary chemical-accuracy threshold is imposed before chemistry-derived
  matrices are available.
- Initial results must show an error-versus-simulated-cycle frontier.
- Recursive residuals must periodically be checked against freshly recomputed
  residuals.
- Unconverged solutions must be marked as failures, never silently accepted.

## Terminology

The initial algorithm is fused or batched two-RHS PCG. It is not true block-PCG
unless 2-by-2 block recurrences, block orthogonalization, and rank-loss handling
are implemented.

