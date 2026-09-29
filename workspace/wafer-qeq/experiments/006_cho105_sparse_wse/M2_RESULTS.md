# M2 results: replicated 16-frame streamed trajectory

## Outcome

The ordered-f32 host study completed all 64 combinations of four predictor
arms and 16 exact LAMMPS-exported CHO105 frames.  The frame-zero M1 tolerance
(`rtol=1e-5`) was not uniformly chemistry-gate safe.  Tightening only `rtol`
to `2e-6` made every host solve pass every frozen numerical and chemistry gate.
At that profile, the host-only linear sizing run required 331 synchronized
updates versus 840 for cold starts.

The full device gate then replayed frames 0--15 through one loaded WSE-3-
targeted M1 program on the SDK 2.10 Fabric Simulator.  Two separately launched
replications produced byte-identical scientific result JSON, run output,
per-frame timestamp cycles, statuses, metrics, and auxiliary/charge hashes.

| Frame | Start | Device RHS updates | Refreshes | Timestamped cycles |
|---:|---|---:|---:|---:|
| 0 | zero | 50 / 50 | 7 / 7 | 1,353,634 |
| 1 | preceding device solution fallback | 30 / 29 | 5 / 4 | 840,051 |
| 2 | ordered-f32 linear extrapolation | 16 / 11 | 3 / 2 | 469,190 |
| 3 | linear extrapolation | 14 / 14 | 2 / 2 | 406,432 |
| 4 | linear extrapolation | 15 / 15 | 2 / 2 | 430,404 |
| 5 | linear extrapolation | 16 / 17 | 2 / 3 | 494,825 |
| 6 | linear extrapolation | 17 / 17 | 3 / 3 | 495,190 |
| 7 | linear extrapolation | 18 / 17 | 4 / 3 | 535,545 |
| 8 | linear extrapolation | 18 / 17 | 4 / 3 | 535,545 |
| 9 | linear extrapolation | 19 / 18 | 4 / 3 | 559,517 |
| 10 | linear extrapolation | 19 / 18 | 4 / 3 | 559,517 |
| 11 | linear extrapolation | 20 / 18 | 4 / 3 | 583,094 |
| 12 | linear extrapolation | 20 / 18 | 4 / 3 | 583,094 |
| 13 | linear extrapolation | 20 / 18 | 4 / 3 | 583,094 |
| 14 | linear extrapolation | 19 / 18 | 4 / 3 | 559,517 |
| 15 | linear extrapolation | 19 / 18 | 4 / 3 | 559,517 |
| **Total** | | **330 / 313** | **60 / 50** | **9,548,166** |

The total synchronized-update count is 331: each frame advances until both
right-hand sides have stopped, so it need not equal either individual RHS sum.
Every uploaded initial vector was verified bitwise on the PEs before solving.
The predictor history came only from prior device outputs.

## Independent chemistry gates

The maximum over all 16 frames was:

| Gate | Observed maximum | Frozen limit |
|---|---:|---:|
| charge error versus f32-rounded KKT | `2.7315e-5 e` | `1e-4 e` |
| charge error versus LAMMPS source | `2.7384e-5 e` | `1e-4 e` |
| charge RMSE versus f32-rounded KKT | `5.1359e-6 e` | `2e-5 e` |
| neutrality error | `1.5721e-6 e` | `2e-5 e` |
| stationarity infinity norm | `6.4974e-5 eV/e` | `5e-4 eV/e` |
| scaled KKT backward error | `1.1702e-6` | `5e-6` |
| energy error | `9.9722e-6 eV` | `2e-4 eV` |
| dipole error | `2.8519e-4 e Angstrom` | `5e-4 e Angstrom` |

Every independently reconstructed fresh residual passed its requested
threshold.  The closest cases are preserved explicitly: frame 2's s residual
was `1.5861133e-8 <= 1.6041005e-8`, and frame 4's t residual was
`4.0234482e-10 <= 4.2410886e-10`.

## Host/device count interpretation

The pre-run host-only sizing trajectory happens to have the same aggregate
counts as the device replay: 331 synchronized updates, 330/313 RHS updates,
and 60/50 refreshes.  This aggregate equality does not mean the paths are
identical.

With each device start replayed directly in the ordered host recurrence, the
host totals are 332 synchronized updates and 330/314 RHS updates.  Frame 0 is
the only same-start discrepancy: device t stops at update 50 and host t at 51;
frames 1--15 match their same-start ordered-host counts exactly.  That first
difference changes the predictor history.  Consequently, the pre-run
host-only sizing history differs again from the device-output history at
frames 5, 8, 12, and 13 even though their aggregate counts coincide.

## Reproducibility and planning model

The canonical compact record is `M2_FULL_RESULT.json` (SHA-256
`e1ce2933023a475ebf0932ee514f6a886f5b738da81d7e615f6e68579c09f0a9`).
Both complete raw `result.json` files have SHA-256
`26b87cb32810fca53e29e87cbf940cc05e06731c4892f86f8d64b36b10c6f089`;
both run logs have SHA-256
`ef179157557d8cfdbf9aded5e04e5f1cae68cdf00aed37d0e7579998c676b284`;
and both simulator configurations have SHA-256
`ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3`.
Raw simulator totals were 10,324,611 and 10,326,839 cycles.  That 2,228-cycle
difference is idle-shutdown and wall-rate bookkeeping outside the explicit
per-frame timestamp regions; it is not a scientific or solve-cycle difference.

The predeclared two-anchor planning model predicted 9,655,074.74 timestamped
cycles.  The measured 9,548,166-cycle sum is 1.107% lower.  This supports the
model for run planning on this fixed configuration, not as a general latency
or bandwidth law.

The earlier replicated frames-0--2 smoke remains archived in
`M2_SMOKE_RESULT.json`; the full result supersedes it as the M2 correctness
record.

## Claim boundary

This gate establishes deterministic consecutive-frame correctness and
temporal work reduction within one full linear-extrapolated sequence.  It is
not a measured speedup versus cold on the device because a device control arm
has not run.  Operators are streamed by the host, and the linear predictor is
computed and uploaded outside the timed region; this is not a fully resident
or on-PE predictor result.  No physical WSE-3, wall-latency, energy, or
production-ReaxFF claim follows from these Fabric Simulator cycles.

The remaining M2 performance gates are a replicated device cold or previous-
state control and explicit on-PE predictor timing.  M3 evaluates the vector-
exchange mechanism separately before it is integrated into PCG.
