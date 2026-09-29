# Experiment 005 results

## Outcome

The first chemistry-derived WaferQEq study passed both validation layers. A
16-frame, 17-atom C5H12 ReaxFF trajectory from LAMMPS agreed with an
independent FP64 KKT solve to approximately `4.4e-14` elementary charge. The
same saved operators then completed all 48 cold, previous-frame, and linear-
extrapolation solves on the SDK 2.10 WSE-3 Fabric Simulator.

On steady frames 1-15, a previous-frame start reduced synchronized fused-PCG
iterations by 49.7% and timestamped on-PE cycles by 44.9%, for a 1.81x
simulated-cycle speedup over cold starts. Two-frame linear extrapolation
reduced iterations by 68.2% and cycles by 61.1%, for a 2.57x speedup.

These are Fabric Simulator cycle counts for the QEq kernel. They are not WSE-3
hardware timing, throughput, energy, or end-to-end molecular-dynamics results.

## Chemistry fixture

- Dataset: `lammps-reaxff-cho-pentane-17-v1`
- Payload SHA-256:
  `13b8885ad78ebbfe7044285bd66bf162807bde44fbb8b446c77f1d55e75cd0e8`
- LAMMPS commit: `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`
- Source: atoms 1-17 of `examples/reaxff/CHO/data.CHO`
- Composition: C5H12, with the official CHO ReaxFF parameterization
- Force-field SHA-256:
  `c7f3893219a7808028c94ec8c3567c4f1c238f8a9d564ff788ff4a6f85949713`
- QEq parameter SHA-256:
  `bfbf20a458d8a976589d4004e1fbb526279b4b634d2605ca6cc1de9ed7dc2f95`
- Periodic cell: 25 angstrom orthorhombic box
- MD: 100 equilibration steps at 500 K, then 16 consecutive frames at 0.25
  fs per step, seed `20260719`
- QEq: neutral system, 10 angstrom cutoff, tolerance `1e-12`, maximum 1000
  iterations

The generator reconstructs the exact dense serial `fix qeq/reaxff` operator
from the dumped coordinates, periodic cell, atom types, and explicit official
`chi/eta/gamma` table. This first fixture uses external analytical
reconstruction rather than a matrix exporter compiled into LAMMPS.

Two complete generation runs on the same pinned host build produced
byte-identical `arrays.npz` files. The accepted source-versus-oracle maxima
were:

| Validation metric | Maximum over 16 frames |
|---|---:|
| LAMMPS charge error versus FP64 KKT | 4.36e-14 e |
| Absolute total-charge residual | 5.55e-16 e |
| Scaled KKT backward error | 1.22e-15 |
| Hessian condition number | 61.97 |

The first value can vary by a few `1e-16` to `1e-15` across BLAS/LAPACK
implementations; a separate local recomputation gave `4.38e-14` e.

## Simulator protocol

- Date: 2026-07-19
- SDK: 2.10.0, build `sdk-202604101435-4586d3f0d8`
- Target: WSE-3 Fabric Simulator
- Kernel: one-PE dense f32 fused two-RHS Jacobi-PCG
- Compiled size: `N=17`
- Reliable residual-replacement interval: 8
- Solver tolerances: `rtol=1e-5`, `atol=1e-7`
- Maximum solver iterations: 128
- Arms: zero start, preceding device solution, and
  `2*x[t-1] - x[t-2]`
- Frame-zero policy: every arm starts from zero; primary steady endpoints
  exclude frame 0

Each arm uses only its own preceding f32 device results. No KKT or LAMMPS
solution enters a predictor. Timestamped cycles include the on-PE predictor
and solver, including fresh-residual safeguards and charge reconstruction.
Matrix/RHS uploads, result downloads, host validation, and sequence reset are
outside the measured interval.

The exact run used host-script SHA-256
`d9e5667a6341f9efc6edc03a6d2fc1126c6882d68427a16e52c391508820c917`,
CSL layout SHA-256
`19594e39119eb2ac4f6981c0efa929d742926a2aa23a13a157df403f3a9e5dc6`,
and PE-program SHA-256
`a2371a7e39515875305a8eeb3e97d7fbb336af951e1ce5c01e4e6ec98100b4ba`.

## Primary results

| Initial guess | Steady iterations | Iteration reduction | Steady on-PE cycles | Cycle reduction | Speedup vs cold |
|---|---:|---:|---:|---:|---:|
| Cold | 340 | 0.0% | 7,499,771 | 0.0% | 1.00x |
| Previous | 171 | 49.7% | 4,134,454 | 44.9% | 1.81x |
| Linear extrapolation | 108 | 68.2% | 2,916,099 | 61.1% | 2.57x |

Steady per-frame synchronized iteration counts were 22-25 for cold starts,
9-13 for previous-frame starts, and 7-9 for extrapolation. Their medians were
22, 12, and 7. Extrapolation used fewer iterations than the previous-frame arm
on 14 of 15 steady frames. On frame 1 it falls back to the previous solution;
the iteration count tied while its history rotation cost more cycles.

Relative to previous-frame reuse, extrapolation saved a further 63 iterations
and 1,218,355 cycles, a 1.42x speedup. Its additional 12,728 predictor cycles
were small compared with 1,231,083 saved solver cycles.

Complete-sequence totals, including the common cold solve on frame 0, were:

| Initial guess | All-frame iterations | All-frame on-PE cycles |
|---|---:|---:|
| Cold | 363 | 8,005,356 |
| Previous | 194 | 4,638,987 |
| Linear extrapolation | 131 | 3,420,636 |

## Correctness

All 48 solves returned finite outputs, two converged RHS statuses, and valid
charge reconstruction. No arm received a correctness exemption.

| Initial guess | Max charge error vs f32-rounded KKT | Max charge residual | Max scaled KKT error | Max device error vs LAMMPS |
|---|---:|---:|---:|---:|
| Cold | 3.83e-5 e | 1.64e-7 e | 2.78e-7 | 3.83e-5 e |
| Previous | 5.89e-5 e | 1.75e-7 e | 3.37e-7 | 5.89e-5 e |
| Linear extrapolation | 5.50e-5 e | 1.27e-7 e | 3.47e-7 | 5.50e-5 e |

The preregistered gates were `1e-3` e for maximum charge error, `1e-4` e for
the charge constraint, and `1e-4` for scaled KKT error. The largest final
fresh-residual-to-threshold ratio was 0.9895, so every RHS also passed the
independent host residual gate.

## Replication

The same compiled artifact was executed twice in separate Fabric Simulator
runs. `records.jsonl`, `summary.json`, and `summary.csv` were byte-for-byte
identical:

| Artifact | SHA-256 |
|---|---|
| `records.jsonl` | `7d080520035f34e41e825da19c30d786ae7bd2e3e50c102f8e2fd7f4c5e5e5b0` |
| `summary.json` | `f07051994bedf1adf39212bc100ce96b15fc9e13286bcaffceb1584a73a004ac` |
| `summary.csv` | `f76d81a463b1e0f60066814e6693691ee6568576485dff12401480f99220be08` |

This establishes deterministic replication in the simulator. It does not
establish run-to-run variation, timing, or performance on WSE-3 hardware.

## Interpretation and novelty boundary

This real trajectory reverses the ordering observed on the earlier generated
fixture: linear extrapolation is substantially better than merely retaining
the previous state. The useful conclusion is not that one fixed predictor is
universally best. Predictor value depends on trajectory dynamics, tolerance,
and the cost of checking or repairing an initial guess. A publishable system
should choose predictors from measured residual-to-threshold behavior.

Warm-starting QEq by itself is not novel. Stock LAMMPS `fix qeq/reaxff`
already maintains temporal histories and applies polynomial predictors to its
two auxiliary systems. The potentially novel WSE contribution is the combined
system design: fused two-RHS execution, wafer-resident trajectory state,
residual-reliable acceptance, and eventually a distributed matrix-free
operator with an adaptive predictor policy.

This result remains a feasibility milestone because it covers one small
molecule, one temperature and timestep, one tolerance, 16 frames spanning only
3.75 fs, and a one-PE dense kernel. It does not compare against LAMMPS wall
time, export LAMMPS's actual auxiliary initial states, demonstrate a chemical
reaction, scale across the wafer, or measure physical WSE-3 hardware.

## Next publishable experiment

The immediate follow-up should instrument LAMMPS to export its exact sparse
matrix, separate initial and converged auxiliary vectors, and per-RHS
iterations. Replay the official 105-atom CHO trajectory and replicated 210,
420, and 840-atom cells on a multi-PE matrix-free WSE implementation. Sweep MD
timestep or displacement, tolerance, and predictor order, and compare cold,
previous, linear, LAMMPS's native higher-order predictors, and a residual-
gated adaptive policy. Repeat the final design on physical WSE-3 hardware.

Raw local and remote artifacts remain under ignored `data/generated/` and
`experiments/005_reaxff_trajectory/results/` paths pending licensing review.
