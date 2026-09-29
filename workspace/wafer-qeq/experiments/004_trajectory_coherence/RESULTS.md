# Experiment 004 results

## Outcome

On the SDK 2.10 WSE-3 Fabric Simulator, retaining the preceding frame's two
auxiliary solutions reduced steady-state on-PE work by **2.59x** relative to a
cold start. It reduced synchronized PCG iterations from 60 to 2 across frames
1-15; 13 of those 15 frames required no PCG update at all. Linear
extrapolation also helped, but was inferior to simply retaining the preceding
solution.

These are simulator results on a generated QEq-shaped trajectory. They are not
WSE-3 hardware results and do not yet establish performance on chemistry-
derived trajectories.

## Environment and protocol

- Date: 2026-07-19
- SDK: 2.10.0, build `sdk-202604101435-4586d3f0d8`
- Target: WSE-3 Fabric Simulator
- Kernel: single-PE dense f32 fused two-RHS Jacobi-PCG
- System: 32-atom alternating chain, 16 frames, displacement amplitude `0.03`
- Charge: `0.0`
- Tolerances: `rtol=1e-5`, `atol=1e-7`
- Maximum iterations: 128
- Reliable residual replacement interval: 8
- Arms: cold, preceding frame, and linear extrapolation

The same compiled artifact was executed twice in separate simulator runs.
Run 2 was byte-for-byte identical to run 1 for all 48 JSONL frame records and
the aggregate summary. This establishes deterministic simulator replication;
it is not a substitute for independent WSE-3 hardware measurements.

Frame 0 is cold and identical in every arm. “Steady” below means frames 1-15.
Total device cycles are the sum of timestamped on-PE predictor and solver
cycles. Matrix/RHS uploads and validation downloads are excluded. Each arm
uses only its own preceding f32 device outputs; no oracle solution enters a
predictor.

## Primary results

| Initial guess | Steady iterations | Iteration reduction | Steady device cycles | Speedup vs cold | Zero-iteration frames (all 16) |
|---|---:|---:|---:|---:|---:|
| Cold | 60 | 0.0% | 5,669,235 | 1.00x | 0 |
| Previous | 2 | 96.7% | 2,185,964 | 2.59x | 13 |
| Extrapolated | 12 | 80.0% | 3,067,672 | 1.85x | 3 |

Complete-sequence totals, including the shared cold frame 0, were 6,047,184
cycles for cold, 2,561,961 for previous, and 3,443,673 for extrapolated.

The measured predictor costs clarify the cycle result. Cold initialization
cost 1,976 cycles per frame to zero the two vectors. A retained previous-frame
start cost 24 cycles because the solution stays resident in `x`. Mature linear
extrapolation cost 1,568 cycles per frame to compute and rotate its f32 state.
The zero-iteration solver path still costs 134,269 cycles because exact initial
residual construction, mandatory final fresh residuals, charge reconstruction,
and the on-device numerical audit remain active.

## Correctness

All 48 frame-arm solves returned finite values, two converged RHS statuses, a
valid charge reconstruction, and final fresh residuals within the gated
tolerance. Worst case across each arm:

| Initial guess | Max charge error vs f32-rounded KKT | Max charge constraint residual | Max scaled KKT backward error |
|---|---:|---:|---:|
| Cold | 8.05e-6 | 3.07e-6 | 5.02e-7 |
| Previous | 1.03e-5 | 1.34e-6 | 6.78e-7 |
| Extrapolated | 1.15e-5 | 3.70e-6 | 7.01e-7 |

The predeclared gates were `1e-3`, `1e-4`, and `1e-4`, respectively. The
independent oracle solves the exact KKT system corresponding to the f32-rounded
matrix, electronegativity, and total charge actually uploaded to the PE.

## Interpretation

The main result is not merely that warm starts reduce iterations. It is that
trajectory state can remain resident on a PE and reduce total measured solver
work even after predictor overhead and reliable residual safeguards are
included. At this tolerance, the trajectory changes are often smaller than
the admissible residual, so the preceding solution is already valid.

Linear extrapolation is worse here because it often moves one RHS back outside
the stopping region. That negative comparison is useful: higher predictor
order is not automatically more efficient when residual tolerances and f32
state are part of the system. Predictor selection should therefore be based on
the residual-to-threshold ratio, not trajectory smoothness alone.

## Claim boundary and next experiment

This is a controlled feasibility result, not yet a publishable chemistry
benchmark. The next study should use provenance-recorded consecutive frames
from LAMMPS/ReaxFF or a published fourth-generation potential, then sweep
system size, displacement/time step, tolerance, and predictor order. The most
interesting immediate extension is an adaptive gate: retain the previous
solution by default, attempt extrapolation only when its cheap residual probe
predicts a net cycle benefit, and fall back safely otherwise.

Raw records are stored under the ignored local and remote paths
`experiments/004_trajectory_coherence/results/20260719-run1/` and
`experiments/004_trajectory_coherence/results/20260719-run2/`.
