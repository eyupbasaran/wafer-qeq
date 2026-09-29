# Genuinely nonsymmetric BiCGStab result

## Answer first

The dedicated f32 case built and ran successfully on July 20, 2026. Its matrix
is provably nonsymmetric (`A != A^T`), the WSE-3 simulator converged in 6
BiCGStab iterations, and a fresh host recomputation gave a relative L2 residual
of `7.32575429e-4`, below the configured `1e-3` target.

This closes the matrix-class gap left by the two official-driver baseline runs:
those two matrices are SPD, while this third run exercises BiCGStab with a
genuinely nonsymmetric operator.

## Controlled matrix construction

The official SDK driver was copied to `run_nonsymmetric.py` by
`make_nonsymmetric_driver.py`. Only the west/east coefficients and additional
validation prints were changed. The coefficient order and values were:

```text
west, east, south, north, bottom, top, center
-0.75, -1.25, -1, -1, -1, -1, 6+j
```

For every reciprocal x-direction neighbor pair, one matrix entry is `-0.75`
and the transposed entry is `-1.25`; therefore `A != A^T`. Their average is
`-1`, so the symmetric part `(A+A^T)/2` is exactly the original SDK SPD
operator. This is a controlled skew perturbation rather than an unrelated
matrix. The same coefficient tensor constructs the host CSR reference and is
copied to the WSE stencil kernel.

The generated-driver manifest records:

| Item | SHA-256 |
|---|---|
| Remote official `run.py` source | `9f98441e5e6201b599359212321d5e8399e4926a944e8fe151e763080a0d59a3` |
| Generated `run_nonsymmetric.py` | `1c436e7af6532277660637a66df55d8b7f28c0f8e87fd4a8bad3f1be60fa5e46` |

## Matrix-property checks

| Check | Recorded value | Interpretation |
|---|---:|---|
| Matrix shape | 192 x 192 | `4 x 6` PEs, 8 unknowns per PE |
| Nonzeros | 1,136 | Expected 3D 7-point-stencil sparsity |
| Nonzeros in `A-A^T` | 320 | The asymmetry is widespread, not roundoff at one entry |
| `max(abs(A-A^T))` | 0.5 | Reciprocal entries differ by 0.5 |
| `||A-A^T||_inf` | 1.0 | Definitively nonzero |
| `||A-A^T||_F` | 8.94427191 | Global asymmetry magnitude |
| `||A-A^T||_F / ||A||_F` | 0.0720843592 | About 7.21% relative Frobenius defect |
| Minimum strict diagonal-dominance margin | 0.75 | Every row remains strictly dominant |
| Maximum symmetric-part difference from SDK baseline | 0.0 | The symmetric part is unchanged |
| Smallest/largest singular value | 1.76791477 / 15.24565983 | Matrix is nonsingular in this generated case |
| 2-norm condition number | 8.62352657 | Moderately conditioned |

The nonsymmetry, dominance, and symmetric-part assertions execute before the
solver starts; a false property causes the run to fail.

## Run configuration and result

Run ID: `20260720T102321Z`  
SDK: Cerebras SDK 2.10.0, build `sdk-202604101435-4586d3f0d8`  
Architecture: WSE-3 fabric simulator, f32  
Remote endpoint: `13.60.206.210`; hostname: `ip-172-31-47-234`

| Metric | Value |
|---|---:|
| Case | `nonsymmetric_4x6_z8` |
| PE grid / count | 4 x 6 / 24 |
| Local z length | 8 |
| Matrix order / nonzeros | 192 / 1,136 |
| Maximum iterations | 20 |
| `||b||_2` | 1541.99865723 |
| Relative tolerance | `1e-3` |
| Absolute `tol` | 1.54199865723 |
| `tol^2` | 2.37775985889 |
| Completed iterations | 6 |
| Final recursive `xi = r^T r` | 1.27606952190 |
| Recursive `sqrt(xi)` | 1.12963247205 |
| Recursive relative L2 residual | 7.32576820e-4 |
| Freshly recomputed `||b-Ax||_2` | 1.12963032722 |
| Freshly recomputed relative L2 residual | 7.32575429e-4 |
| Freshly recomputed `||b-Ax||_inf` | 0.37947845459 |
| Relative normwise backward error | 2.60531000e-4 |
| Error versus float64 direct solution, L-infinity | 0.15247220773 |
| Host-reference/WSE solution difference, L-infinity | 1.52587890625e-5 |
| Timed device cycles | 77,221 |
| Cycle-derived device runtime | 90.8482353 us |
| End-to-end wall time | 22.692685 s |
| SDK marker / process exit | `SUCCESS!` / 0 |

The float64 value is a forward solution error for this small test system. The
much smaller host/WSE discrepancy only measures agreement between two f32
BiCGStab implementations; it is not a substitute for exact-solution error.

## Convergence and stopping audit

The device's recursive history was:

| Iteration | `xi` |
|---:|---:|
| 0 | 2,377,760.0 |
| 1 | 151,521.203125 |
| 2 | 19,819.5957031 |
| 3 | 2,416.93164063 |
| 4 | 262.746704102 |
| 5 | 19.9281215668 |
| 6 | 1.27606952190 |

Iteration 5 is above `tol^2 = 2.37775985889`; iteration 6 is below it. The
solver therefore stopped on the first converged device iteration rather than
stopping early or performing an unnecessary extra iteration. The independently
recomputed relative residual is also below `1e-3`, so convergence is not merely
an artifact of recursive-residual drift.

## Controlled comparison with the SPD 4 x 6 baseline

The same grid, local z length, matrix size, tolerance, solver, and simulator were
used. Only the west/east coefficient values and validation instrumentation
changed.

| Metric | SPD SDK baseline | Nonsymmetric case |
|---|---:|---:|
| Condition number | 8.67895699 | 8.62352657 |
| Iterations | 6 | 6 |
| Final recursive `xi` | 1.12776995 | 1.27606952 |
| Recursive relative L2 residual | 6.88693942e-4 | 7.32576820e-4 |
| Recomputed residual L-infinity | 0.317873001 | 0.379478455 |
| Relative backward error | 2.34418505e-4 | 2.60531000e-4 |
| Device cycles | 77,222 | 77,221 |
| Device runtime | 90.8494118 us | 90.8482353 us |
| Wall time | 22.934508 s | 22.692685 s |

Both cases required six iterations, so their timed device paths contain the
same number and shape of solver phases. The one-cycle difference is not a
performance conclusion; a timing comparison would require repeated runs and a
predeclared statistical method.

## Validation report

### Overall assessment: Ready to share

The raw evidence is internally consistent and the requested matrix-class,
convergence, accuracy, and timing claims are supported. `validate_results.py`
checks metadata and command provenance, exit and SDK success markers,
contiguous iteration history, the first valid stopping iteration, recursive
norm arithmetic, fresh residual arithmetic, finite errors, the 850 MHz timing
conversion, and exact agreement between the raw log and summary row.

One reproducibility caveat remains: the compact archive does not contain the
751-MB fabric trace, and the final WSE vector was not serialized as a separate
file. The runtime driver itself freshly recomputed `b-Ax` from that vector
before exit; the recorded residual can be audited through the source and log,
but cannot be recalculated later from the compact archive alone. The full trace
tree remains on the remote host.

## Evidence and reproduction

Local evidence:

- `fresh-nonsymmetric-results-13.60.206.210-20260720/`
- `fresh-nonsymmetric-results-13.60.206.210-20260720/nonsymmetric-results/summary.md`
- `fresh-nonsymmetric-results-13.60.206.210-20260720/nonsymmetric-results/nonsymmetric_4x6_z8/20260720T102321Z/run.log`
- `nonsymmetric-evidence-13.60.206.210-20260720T102321Z.tar.gz`

Compact archive SHA-256:

```text
984005e58faef6129f47755e644af2fb645cec579a1998e4bfbd02267f14497e
```

The archive excludes only `simfab_traces/stream0`. To prepare and run the
dedicated case again on the configured remote machine:

```bash
cd ~/cerebras-lab/experiments/007_official_bicgstab_f32
./setup_remote.sh
./run_nonsymmetric.sh
```

`setup_remote.sh` stages the official source, generates the dedicated driver,
and performs static validation without running the solver.
