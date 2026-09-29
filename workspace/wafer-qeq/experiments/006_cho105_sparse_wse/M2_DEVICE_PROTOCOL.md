# M2 streamed-trajectory device protocol

## Scope

M2 reuses the frozen M1 compiled program for consecutive CHO105 frames.  One
`SdkRuntime` remains loaded for the whole arm.  Fixed-union row indices are
uploaded once; frame-specific diagonals, ELL values, and right-hand sides are
streamed before each solve.

The predictor arms are:

| Arm | Start handling |
|---|---|
| cold | host uploads exact `+0.0` vectors every frame |
| previous | frame 0 is uploaded zero; later solves retain the preceding `x_local` on each PE |
| linear extrapolated | host computes ordered-f32 `2*x[t-1]-x[t-2]` from prior device outputs and uploads it |
| LAMMPS source | host uploads the exported source starts with normalized `Ht=+1` sign convention |

This is a resident-program, streamed-operator protocol.  Only the `previous`
arm performs its mature predictor by leaving `x_local` resident without an
H2D copy.  Linear extrapolation is currently host-computed and its cost is
outside the timestamped region.  A later CSL predictor kernel is required for
an end-to-end on-wafer temporal claim.

## Timing and instrumentation

Each frame calls `sync` and records a fresh global timestamp reference before
`solve`.  The reported envelope covers only the solve's on-PE start/end
timestamps.  It excludes:

- H2D operator, RHS, and initial-state copies;
- the D2H bitwise start audit and result copies;
- host predictor arithmetic;
- synchronization and timestamp-reference launches;
- compilation and simulator startup/shutdown.

`suppress_simfab_trace=True` is the trajectory default.  The instruction trace
does not affect the compiled program or timestamped cycle count, but the SDK
2.10 simulator otherwise writes tens of gigabytes for this workload.  The CLI
can opt back in with `--keep-simfab-trace` for a deliberately scoped trace run.

## Per-frame fail-closed gate

Before interpreting a result, the host requires:

1. completion code 2 and matching PE rank/row metadata on all 105 PEs;
2. replicated RHS and charge status codes `0,0,0`;
3. finite replicated metrics and local auxiliary/charge values;
4. independently rebuilt fresh `b-Hx` below the requested mixed tolerance;
5. `q=s-lambda*t` agreement and neutrality at most `2e-5 e`;
6. every frozen rounded-KKT, source-charge, stationarity, scaled-backward,
   energy, and dipole gate;
7. agreement with a same-start ordered-f32 host solve;
8. a positive global timestamp envelope.

The host reads and validates status/metrics before copying and interpreting the
solution.  It bitwise checks the actual device initial vectors before every
solve, including signed zeros and the retained previous-state path.

## Staged execution

The first gate is frames 0--2 of the gate-safe linear arm at `rtol=2e-6`,
`atol=1e-7`, replacement interval eight, and at most 128 updates.  It covers
zero, previous-frame fallback, and true two-frame extrapolation.  Two separate
deterministic replications are required.

After that gate, run all 16 frames.  The full run is still not the final
publishable ablation: it must be followed by cold/previous/source controls, an
on-PE predictor-cost experiment, and an exact allreduce-versus-allgather
communication comparison.
