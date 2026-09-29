# Matched local-SpMV profiling completion

Scope: continue profiling under the user's 9 September instruction, before the
separate 48-hour research effort. This operation is conditional on completed
raw_timeline_v1 evidence passing scientific, repetition and instrumentation
gates plus its local independent check. It does not run concurrently with it.

## Question

How much PE-local time is spent in the synchronous dual-RHS SpMV row loop in
R1 and R3, and how much remains in other work and waiting? The earlier accepted
R3-only pilot cannot supply the R1 fraction or a freshly matched difference.
The loop excludes vector gathering. The remainder is not communication alone.

## Fixed experiment

- Exact original control sources, frozen CHO105 frame zero and identity ownership.
- R1: one row/PE, 15x7 (105 physical PEs). R3: three rows/PE, 7x5 (35 PEs).
- Two RHSs, FP32/Jacobi, full-vector ADD-AllReduce, rtol=5e-6, atol=1e-7,
  maximum 128 updates, refresh every 8 updates, total charge zero.
- 46 successful updates, stats [46,45,46,0,0,0,6,7], unchanged chemistry gates.
- The 22 non-timing fields match the authenticated same-geometry parent bitwise.
- Generated PE/layout CSL bytes equal the accepted v1 raw-SpMV pilot exactly.
  Only host-side geometry support and documentation are generalized.
- Four builds: r1-off, r3-off, r3-on, r1-on.
- Eight captures: 0-r1-off, 1-r3-off, 2-r3-on, 3-r1-on, 4-r1-on, 5-r3-on,
  6-r3-off, 7-r1-off. Both initial OFF captures pass before ON begins.
- Exact allocated-section fit/nonoverlap below 48 KiB is checked before runtime.
  First-load additions are restricted to the three same-geometry SDK support ELFs.
- One fresh namespace: /home/ubuntu/qeq-spmv-profile-20260909-v2 on the already
  authorized ubuntu@13.48.56.68, crbrs.pem, ConnectionAttempts=1, strict known host.
- No automatic retry, cleanup, overwrite, broader science sweep, SDK baseline
  experiment, unrolled candidate, physical execution or extra dataset acquisition.
  A command failure stops this fixed campaign and preserves its evidence.

## Measurement contract

55 entry/exit pairs: initial SpMV, 46 direction-vector SpMVs, 7 residual refreshes
at updates 8/16/24/32/40/45/46, and final SpMV. Per physical PE export
spmv_trace_words:uint16[55,6] and spmv_profile_meta:uint32[4] (676 bytes total),
plus small internal state. No device timestamp subtraction or summation.

ON metadata is [1,1,55,0]. OFF metadata is [1,0,0,0] and its trace is zero.
The profiler is inactive during sync/probe/one-update. Overflow preserves the
science and prior records but invalidates the timing evidence.

Decode raw U48 clocks with the actual geometry's corrected reference. Validate
positive, ordered intervals inside each PE's unchanged whole interval and
chronology relative to all 46 existing P-gather records. Keep physical PE time
distinct from logical rows, and require exact normalized repeats in every arm.

## Fixed interpretation gates

1. Absolute OFF/original whole-envelope shift <=1% for each geometry.
2. Absolute ON/OFF shift <=5% for each geometry.
3. ON-versus-OFF change of the R3/R1 slowdown <=2 percentage points.
4. Scientific parity and exact normalized repeated timings/profiles.

Threshold boundaries use integer/rational comparisons and are inclusive.
Failures stay diagnostic-limited; thresholds are not relaxed after measurement.
No assumed timer cost is subtracted. A passing global overhead gate does not
prove that each local interval is unaffected by instrumentation.

Report absolute local-loop cycles and fractions with their own PE-local whole
denominators. Do not combine separate profiler images into a single 100% stack,
sum maxima from different PEs, or infer pure network time/causal critical path.

## Practical completion

A passing matched loop profile plus the macro timeline closes the basic
whole-solver/stage/local-SpMV readout. Every scalar/vector operation need not be
individually timed. Further subdivision is a separately justified option only
if it changes the next implementation decision. This work yields measurement
evidence, not a new solver speedup or a publication claim.
