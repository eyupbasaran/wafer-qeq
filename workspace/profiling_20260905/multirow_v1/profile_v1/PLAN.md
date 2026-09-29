# Matched low-memory phase profile

Question: why does the validated R3 full-gather control take more cycles than R1 despite shorter p-gather intervals?

This diagnostic retains the exact control source, frozen CHO105 frame-zero inputs, identity ownership, two RHSs, FP32 row arithmetic, Jacobi, all checks/traces and common rtol=5e-6. The numerical acceptance limits stay unchanged. Instrumentation adds local counters and timestamps only. Earlier files and evidence remain untouched.

## Fixed experiment

Compile four fresh images: R1/OFF, R3/OFF, R3/ON, R1/ON. The only additional parameter is ENABLE_PROFILE=0/1. Inspect every compiled PE's low-address allocated sections for fit and overlap before runtime. This inventory is not a stack bound.

Run eight fresh simulator captures in this fixed order:

`0-r1-off, 1-r3-off, 2-r3-on, 3-r1-on, 4-r1-on, 5-r3-on, 6-r3-off, 7-r1-off`.

Every arm has two repeats and the same mean sequence position. Both OFF captures must qualify before ON begins. Each capture must match all 22 non-timing fields of its existing qualified geometry, independently satisfy the frozen full-solve reference and chemistry gates, and have valid original timing. Each arm reuses its exact compiled tree; only the known first-load SDK support files are allowed, with all compiled files preserved. No automatic retry, cleanup or physical-hardware endpoint is included. Stop on the first command or correctness failure.

Bind both existing full-solve repeats per geometry from solve_v1. They share the same authenticated SDK, input and settings, with cycles R1=832521 and R3=988488. No fresh original capture is needed for this bounded diagnostic. Explicitly distinguish source-generation effects (OFF/original) from instrumentation effects (ON/OFF).

## Measurement

Retain the old profiler's 15 timed categories (0-14) plus terminal category 15. Store per-PE cumulative category cycles/counts and scalar-phase cycles/counts, small lifecycle/error/fingerprint metadata and exact original start/end timestamp words. The whole interval and nested p-gather boundaries stay unchanged. Initialization of profiler storage precedes the original start timestamp.

Each interval uses an explicit low-32-bit timestamp difference and validates the corresponding high-word transition. Errors are recorded without changing solver decisions. The host checks the original 48-bit whole interval is below 2^31 cycles, exact additive totals, anchored bounds, valid lifecycle/fingerprints/counts, zero error bits and correct disabled state. Expected successful path: 46 p gathers, 9 x gathers, 55 SpMVs and 193 scalar collectives. Category sequence validation is a deterministic marker fingerprint/count check, not a retained full event trace.

Report per-PE additive totals and category distributions. Also report the latest corrected finishing PE's category breakdown plus its start skew. Do not add category maxima or cross-PE envelopes. Collective intervals include scheduling and waiting; they are not pure network latency. Profiler bookkeeping remains charged to measured intervals and is not subtracted using an assumed constant.

## Predeclared interpretation gates

- Absolute OFF/original whole-cycle shift at most 1% for each geometry.
- Absolute ON/OFF shift at most 5% for each geometry.
- Absolute difference between ON and OFF R3-versus-R1 slowdown at most 2 percentage points.
- Repeated non-timing science, profile outputs and relative timings must reproduce within each arm.

These pragmatic thresholds govern attribution confidence, not scientific correctness. Exceeding a threshold produces a limited diagnostic report and a coarser-measurement recommendation, without an automatic new campaign or numerical-threshold relaxation. Even a passing profile does not isolate a pure network/partitioning cause or establish a publishable optimization.
