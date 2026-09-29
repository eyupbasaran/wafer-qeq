# M2 host sizing: CHO105 trajectory starts

## Outcome

The exactly exported 16-frame, 105-atom CHO trajectory, with its operator
rounded to the device's f32 representation, shows strong temporal coherence,
but the original M1 frame-zero tolerance is not chemistry-gate safe over the
whole trajectory.  At the M1 publication setting (`rtol=1e-5`), previous-frame
and linear-extrapolated starts reduce modeled solver work by 2.01x and 3.09x,
respectively, but at least one frozen M1 chemistry gate fails in every arm.

A gate-safe confirmation at `rtol=2e-6` passes every fresh-residual, source,
rounded-KKT, neutrality, stationarity, scaled-backward, energy, and dipole gate
for all 64 arm/frame solves.  Linear extrapolation remains the best start that
does not depend on an upstream LAMMPS predictor: 331 synchronized updates over
16 frames versus 840 for cold starts, a modeled 2.36x reduction in timestamped
Fabric Simulator work.

The machine-readable records are:

- `M2_HOST_RESULT.json`: M1 publication tolerance, including gate failures;
- `M2_GATE_SAFE_RESULT.json`: gate-safe `rtol=2e-6` confirmation;
- `M2_TIMING_CALIBRATION.json`: durable copy of the two M1 timestamp/rate
  anchors and their frozen artifact hashes.

Both records are host results.  Their iteration counts are ordered-f32 host
observations.  Their Fabric Simulator cycle and wall-time fields are models,
not M2 measurements.

## Exported workload and starts

The study uses the checksummed, exactly exported (then f32-rounded)
`lammps-reaxff-cho105-exact-v1` payload and source evidence:

- chemistry payload SHA-256:
  `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`;
- source-evidence SHA-256:
  `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`;
- source timesteps 0 through 15;
- the same 2,074-edge fixed union and maximum degree 66 as M0/M1;
- one exported frame-specific sparse operator rounded to f32 and two RHSs per
  solve.

Each arm evolves only from its own state:

| Arm | Auxiliary start |
|---|---|
| `cold` | bitwise zero on every frame |
| `previous` | preceding ordered-f32 auxiliary solution; zero on frame 0 |
| `linear_extrapolated` | `2*x[t-1]-x[t-2]` with explicit f32 multiply/subtract; previous fallback on frame 1 |
| `lammps_source` | exported `source_s_start` and sign-normalized `wafer_t_start` |

The LAMMPS arm uses source predictor starts, not source final solutions.  It is
an upstream baseline rather than an oracle start.

`m2_host_sizing.py` substitutes only the two legal initial vectors into a copy
of the prepared frame, then calls the frozen `solve_ordered_f32` recurrence and
`validate_candidate` gates.  `m1_reference.py`, `run_m1.py`, all CSL sources,
and every M0/M1 result remain unchanged.  The additive wrapper also implements
the M1 device's legal zero-update charge path for starts whose two initial
fresh residuals already pass; the frozen frame-zero host smoke intentionally
rejects that condition because frame zero must exercise an update.

## Host counts at the M1 publication tolerance

Settings are `rtol=1e-5`, `atol=1e-7`, maximum 128 updates, and a reliable
refresh interval of eight.

| Arm | RHS updates s/t | Synchronized updates | Shared refreshes | Modeled timestamped cycles | Modeled wall range | Speedup vs cold | Failed frames |
|---|---:|---:|---:|---:|---:|---:|---:|
| cold | 664 / 703 | 703 | 112 | 19,306,103 | 100.4--133.9 min | 1.00x | 14 |
| previous | 320 / 318 | 327 | 62 | 9,585,233 | 50.0--66.7 min | 2.01x | 12 |
| linear extrapolated | 191 / 184 | 198 | 45 | 6,253,528 | 32.7--43.7 min | 3.09x | 14 |
| LAMMPS source | 180 / 143 | 189 | 32 | 5,766,481 | 30.2--40.3 min | 3.35x | 8 |

Seven late LAMMPS starts pass both requested residual thresholds without an
update.  This is valid M1 device behavior and is counted as zero synchronized
updates and zero refreshes.

Every solve passes its two mathematical fresh-residual thresholds.  The
trajectory-wide failure is in the stricter chemistry/observable envelope:

- cold reaches a maximum dipole error of `7.6203e-4` and scaled backward error
  of `5.7633e-6`, above M1 limits `5e-4` and `5e-6`;
- previous reaches `1.3401e-4` maximum charge error versus rounded KKT and
  `1.1017e-3` dipole error;
- linear extrapolation reaches `1.4507e-4` maximum charge error versus rounded
  KKT, `1.5807e-3` dipole error, and `7.4270e-6` scaled backward error;
- the LAMMPS source arm stays inside charge and backward-error limits but
  reaches `7.6595e-4` dipole error.

Thus the loose profile is useful for sizing but is not an acceptable device
acceptance profile.

## Gate-safe confirmation

Tightening only `rtol` to `2e-6` makes every frozen M1 gate pass on every frame.
This checkpoint was selected after the loose result exposed the trajectory
boundary; it is a confirmation profile, not a claim that `2e-6` is a globally
optimal tolerance.

| Arm | RHS updates s/t | Synchronized updates | Shared refreshes | Modeled timestamped cycles | Modeled wall range | Speedup vs cold | All gates |
|---|---:|---:|---:|---:|---:|---:|---:|
| cold | 806 / 840 | 840 | 127 | 22,777,491 | 118.4--157.9 min | 1.00x | pass |
| previous | 443 / 438 | 449 | 76 | 12,690,619 | 66.1--88.2 min | 1.79x | pass |
| linear extrapolated | 330 / 313 | 331 | 61 | 9,655,075 | 50.4--67.2 min | 2.36x | pass |
| LAMMPS source | 233 / 241 | 288 | 51 | 8,449,541 | 44.1--58.8 min | 2.70x | pass |

The gate-safe linear-extrapolated maxima are:

| Gate | Maximum over 16 frames | Limit |
|---|---:|---:|
| charge error versus rounded KKT | `2.6884e-5` | `1e-4` |
| charge error versus source | `2.6966e-5` | `1e-4` |
| neutrality error | `1.3076e-6` | `2e-5` |
| stationarity infinity norm | `6.8191e-5` | `5e-4` |
| scaled KKT backward error | `1.2281e-6` | `5e-6` |
| energy error versus rounded KKT | `8.2939e-6` | `2e-4` |
| dipole error versus rounded KKT | `2.6025e-4` | `5e-4` |

## Fabric Simulator timing model

The model is deliberately labeled `two-point planning model from M1 measured
call-graph payload lanes; not an M2 Fabric Simulator measurement` in every
arm.  It fits the frozen M1 one-update and full-frame measured regions:

- one update, no refresh: 46,464 timestamped cycles;
- 43 synchronized updates and seven shared refreshes: 1,185,126 timestamped
  cycles.

The audited frozen call graph supplies payload-lane counts directly.  The
diagnostic anchor has 444 lanes.  A full solve with `U>0` synchronized updates
and `R` shared refreshes has

```text
L = 220 bootstrap + 218*U update + 6*(U-1) continuation
    + 214*R refresh + 219 final
  = 433 + 224*U + 214*R
```

A zero-update full solve has 439 lanes.  The measured frame-zero full anchor is
therefore 11,563 lanes.  Fitting cycles directly to the two anchors gives:

```text
C_frame = 995.3492 + 102.4068711 * L
```

The exact fitted coefficients are emitted in each machine-readable timing
model.  The equation reproduces both measured M1 anchors by construction.  It
assumes the diagnostic and full paths have the same fixed phase envelope and
that cycles scale linearly with payload lanes; neither assumption is an M2
measurement.  Each lane has 1,154 routed data-link traversals in the vendored
collective.  The records expose `lanes*1,154` for traffic sizing only; no
bandwidth, latency, or wall-time rate is inferred from that traversal count.

The two M1 executions behind each frozen anchor were deterministic simulator
replications: identical numerical/timestamped results, not independent
statistical samples.

Wall ranges add one 60,978-cycle simulator startup envelope for a single
resident 16-frame invocation, then divide by the two observed M1 simulator
rates, 3,216.10 and 2,410.89 cycles/s.  They exclude compilation, host/device
matrix transfers, a new predictor kernel, and 16 independent simulator
startups.  They were pre-run planning fields rather than measurements.

The completed replicated linear device replay measured 9,548,166 timestamped
cycles, 1.107% below the predeclared 9,655,074.74-cycle model.  Its simulator
wall rate was higher than either frozen M1 planning anchor, so the wall-minute
range was conservative; the timestamp-cycle prediction, not wall time, is the
quantity retained for model assessment.

## Completed primary run and next controls

The gate-safe `linear_extrapolated` arm has run across all 16 frames at
`rtol=2e-6`, `atol=1e-7`, refresh interval eight, and maximum 128 updates.  It
passed twice with byte-identical scientific records and 9,548,166 timestamped
cycles.  The preceding three-frame ABI/state-machine smoke also passed twice
at 2,662,875 cycles.

Next run `lammps_source` as the external predictor control, followed by cold or
previous-state ablations and an explicitly timed on-PE predictor.  The frozen
planning estimates remain useful for scheduling these costly controls, but
their measured cycles and observed simulator rates must replace the estimates
in any comparison.
