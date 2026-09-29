# Recorded BiCGStab results

Latest run date: July 20, 2026  
SDK: Cerebras SDK 2.10.0, build `sdk-202604101435-4586d3f0d8`  
Architecture: WSE-3 fabric simulator, f32  
Driver: official host-driven `benchmarks/bicgstab/run.py`  
Remote endpoint used: `13.60.206.210`; hostname: `ip-172-31-47-234`

| Metric | `square_5x5_z5` | `rectangle_4x6_z8` |
|---|---:|---:|
| PE rectangle | 5 x 5 | 4 x 6 |
| PE count | 25 | 24 |
| Local z length | 5 | 8 |
| Matrix shape | 125 x 125 | 192 x 192 |
| Nonzeros | 725 | 1,136 |
| Printed 2-norm condition number | 7.93984 | 8.67896 |
| Convergence | yes | yes |
| Iterations | 6 | 6 |
| Final recursive `xi = r^T r` | 0.280983359 | 1.127769947 |
| Final recursive `sqrt(xi)` | 0.530078634 | 1.061965135 |
| Recursive relative L2 residual | 6.53e-4 | 6.89e-4 |
| Recomputed `||b-Ax||_inf` | 0.133586884 | 0.317873001 |
| Relative backward error | 1.4200453e-4 | 2.3441850e-4 |
| Host/WSE solution discrepancy, infinity norm | 7.6293945e-6 | 1.5258789e-5 |
| Timed device cycles | 69,223 | 77,222 |
| Timed device runtime | 81.4388 us | 90.8494 us |
| End-to-end wall time | 22.010625 s | 22.934508 s |
| SDK validation marker | `SUCCESS!` | `SUCCESS!` |

The solver tolerance is `tol = 1e-3 * ||b||_2`, and convergence is tested as
`xi <= tol^2`. Device runtime is derived from synchronized WSE timestamp
counters around the solver region. Wall time includes compilation, simulator
startup, host/device transfers, numerical validation, and result collection.

`xi` is computed from the recursively updated f32 residual. The SDK print labels
`sqrt(xi)` as `|b-A*xf|_2`, but does not freshly recompute an L2 residual at that
point; exact arithmetic would make them identical. The reported L-infinity
residual and backward error are based on a separate host recomputation of
`b-A*x`. The host/WSE value compares two approximate implementations and is not
error to a known exact solution.

The deterministic coefficient generator produces SPD matrices in these two
baseline runs. CG would therefore also be valid for them. A separate controlled
case with west/east coefficients `-0.75/-1.25` has now exercised a genuinely
nonsymmetric 192-by-192 matrix: it converged in 6 iterations with a freshly
recomputed relative L2 residual of `7.32575429e-4` and 90.8482 us of timed
device execution. See [NONSYMMETRIC_RESULTS.md](NONSYMMETRIC_RESULTS.md).

The non-square 4-by-6 run also validates that the collective accepts independent
`width` and `height`: its row reduction, column reduction, and broadcast phases
together implement one allreduce over the complete 2D PE rectangle.

The current-host successful-run records are stored locally under:

- `fresh-results-13.60.206.210-20260720/results/square_5x5_z5/20260720T093009Z/`
- `fresh-results-13.60.206.210-20260720/results/rectangle_4x6_z8/20260720T093031Z/`

The compact evidence archive is
`evidence-13.60.206.210-20260720T093009Z-093031Z.tar.gz`, SHA-256
`b0cdbbc4533affa6bd796b3a700d9b5853c0252aca0958f5be0166fa2a336872`.
It excludes only the two large `simfab_traces/stream0` files; the complete
1.5-GB trace tree remains on the remote host.

## Independent validation

`validate_results.py` checked both copied records and the records in place on
the remote host. It requires matching configuration/metadata, compiler and SDK
success markers, exit code zero, contiguous device iterations, `xi <= tol^2`,
agreement between `sqrt(xi)` and the printed recursive residual, finite
residual/error/timing values, 850 cycles per microsecond, and exact agreement
between every summarized metric and its raw log. Both validations exited zero.

See [VALIDATION_20260720.md](VALIDATION_20260720.md) for hashes and detailed
gates.

## Reproduction against the July 15 archive

The earlier records remain under `results/`. The July 20 rerun reproduced both
iteration counts, final device `xi` values, cycle counts, device runtimes,
residuals, backward errors, and host/WSE discrepancies. Only end-to-end wall
time changed, as expected for a host/simulator orchestration measurement:

| Case | July 15 wall time | July 20 wall time |
|---|---:|---:|
| `square_5x5_z5` | 23.738404 s | 22.010625 s |
| `rectangle_4x6_z8` | 24.337524 s | 22.934508 s |
