# Recorded milestone-000 results

Run date: July 18, 2026  
Python: 3.11.7  
NumPy: 2.4.4  
pytest: 9.0.3

## Test suite

```text
25 passed in 0.27s
```

The suite covers the analytic diatomic solution, independent KKT versus direct
dual agreement, nonzero total charge, atom permutation, electronegativity and
positive-scaling invariance, rigid-motion invariance, finite-difference energy
gradients, cutoff endpoints, optimality under charge-conserving perturbations,
fused PCG, independent RHS convergence masks, fresh-residual verification,
trajectory warm starts, conditioning stress, unconverged-solver failure
behavior, and invalid problem rejection.

## Generated trajectory benchmark

Command:

```bash
python run_reference.py --atoms 32 --frames 8
```

| Metric | Result |
|---|---:|
| Cold synchronized PCG iterations | 72 |
| Previous-frame warm synchronized iterations | 37 |
| Warm/cold iteration ratio | 0.514 |
| Worst maximum charge error versus dense KKT | 7.325e-12 |
| Worst scaled KKT backward error | 4.396e-13 |
| Worst energy error per atom | 6.384e-16 |
| Worst dipole-error norm | 7.401e-11 |
| Hessian condition-number range | 1.591e+00 to 1.591e+00 |

The cold solve used 9 iterations for both right-hand sides on every frame. The
initial warm solve also used 9; subsequent frames used 4 iterations for each
right-hand side.

These results validate the FP64 reference implementation and demonstrate the
expected trajectory coherence on a generated QEq-shaped benchmark. They are
not chemistry validation and make no prediction about f32 or WSE performance.

## Conditioning stress

Deterministic nonchemical SPD cases with target condition numbers `1e2`,
`1e4`, and `1e6` are included. With Jacobi-preconditioned fused PCG, the first
two converge under the current test budget. The `1e6` case remains explicitly
unconverged after 1,000 iterations. This is retained as a failure fixture and a
warning that preconditioning and f32 residual management are central research
questions, not implementation details.
