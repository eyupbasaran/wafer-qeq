# Experiment 001 status

## Completed

- One-PE dense f32 fused two-RHS Jacobi-PCG CSL source.
- Independent per-RHS convergence and status tracking.
- Absolute-plus-relative stopping tolerance.
- Periodic reliable residual replacement and mandatory final fresh residuals.
- Non-finite input/arithmetic rejection before QEq reconstruction.
- On-device charge reconstruction, numerical audit, and cycle timestamps.
- Host comparison against both the original FP64 problem and the exact
  f32-rounded problem sent to the device.
- Eight deterministic cases spanning exact, independent-mask, size, and
  conditioning tests.
- Static experiment validation and repository Python tests.
- Successful CSL compilation with SDK 2.10.0 for every case size.
- Complete eight-case WSE-3 Fabric Simulator sweep.
- Timestamped raw logs and generated CSV/Markdown summaries.

Local validation on 2026-07-19:

```text
validated experiment 001 sources and 8 cases
31 passed
```

Remote validation on 2026-07-19:

```text
SDK 2.10.0, build sdk-202604101435-4586d3f0d8
Architecture: WSE-3 Fabric Simulator
Seven required-convergence cases: passed
kappa ~= 10^4 expected max-iteration case: correctly classified
```

See `RESULTS.md` for the durable result table and interpretation. Raw logs are
stored locally under `results/20260719T153003Z/` and remotely under
`/home/ubuntu/wafer-qeq/experiments/001_single_pe_dual_rhs/results/20260719T153003Z/`.

## Remaining boundaries

- Results are Fabric Simulator cycles, not WSE-3 hardware measurements.
- Inputs are deterministic synthetic QEq-shaped systems, not chemistry-derived
  ReaxFF or MLIP snapshots.
- The matrix is dense and local to one PE; distributed sparse topology and
  fused fabric reductions remain experiment 002.
