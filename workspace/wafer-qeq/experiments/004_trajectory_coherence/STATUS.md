# Experiment 004 status

## Completed

- Three-arm cold/previous/extrapolated protocol with independent state.
- On-PE predictor implementation and timestamping.
- Per-frame comparison against an independent KKT oracle for f32-rounded input.
- Fresh-residual, charge, constraint, KKT, status, and finiteness gates.
- Aggregate all-frame and steady-state JSON/CSV output.
- SDK 2.10 WSE-3 Fabric Simulator compilation and 48-solve run.
- A second 48-solve execution with byte-identical records and summary.
- Previous-frame benefit gate passed: 2.59x steady-state cycle speedup.
- Local lint, static validation, and 32 Python tests passed.

See `RESULTS.md` for the reviewed result and claim boundary.

## Remaining boundaries

- Generated rather than chemistry-derived trajectory.
- One system size, motion amplitude, tolerance, and residual policy.
- Fabric Simulator rather than WSE-3 hardware.
- Dense one-PE matrix rather than a distributed matrix-free operator.
- No adaptive predictor or displacement-triggered fallback yet.
