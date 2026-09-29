# R3 two-slot SpMV unrolling comparison

Question: does two-slot unrolling of the existing indexed ELL loop reduce validated whole-solve cycles without changing scientific outputs?

The completed raw SpMV pilot measured mean PE-local arithmetic share 28.778088% with 2.655744% instrumentation overhead. This motivates a small implementation comparison. It does not predict a speedup. The new experiment adds no profiling arrays or timestamp sites.

## Fixed scope

Two fresh images on R3: 105 rows, 35 PEs on 7 by 5, three consecutive rows per PE. Both originate from the same pinned original control source and use the compile parameter UNROLL2=0/1. The original inner loop remains intact in the control branch. The candidate processes consecutive slot pairs in ascending order with the same two accumulators, then one leftover slot if needed. No even/odd partial sums, floating-point reassociation, matrix reordering, new data format, RHS fusion, collective change or accuracy-policy change is allowed.

Keep CHO105 frame zero, the same union-slot representation, full-vector gather, two RHSs, FP32/Jacobi, total charge zero, rtol=5e-6, atol=1e-7, maximum 128 updates and replacement interval eight. Retain all original checks, audit traces, timestamp boundaries and the 26-field core ABI. All 22 non-timing fields must match the authenticated original R3 parent bitwise, in addition to the unchanged host-reference and chemistry validation.

Compile exactly two images and inspect all 35 PE ELFs per image for allocated-section fit and overlap. Run four fresh simulator captures in this order: `0-r3-control, 1-r3-unroll2, 2-r3-unroll2, 3-r3-control`. The first control must validate before any candidate run. Within each arm, reuse the same authenticated compiled image; permit only the three known same-geometry SDK support files on initial load. Stop on any command or correctness failure. No retry, cleanup, factor sweep, profiler extension, other geometry, additional science campaign or physical endpoint is included.

Fresh remote namespace: `/home/ubuntu/qeq-multirow-unroll2-20260906-v1`, on the already authorized VM. Old evidence and presentation versions remain untouched.

## Acceptance and interpretation

Every capture must pass scientific checks, image/input/source identity, raw U48 timing and original P-gather trace checks. Both repetitions per variant must preserve identical normalized timing and science. The sole implementation change is the local loop; compiler-generated code/layout may also change as a consequence.

Primary metric is whole-solve cycles with unchanged accuracy, including the original checks and audit overhead. Report signed candidate-minus-control cycles; latency reduction = (control - candidate) / control; speedup = control / candidate. A negative latency reduction is a slowdown. Do not substitute a profiled ON time as the baseline or apply local phase shares to uninstrumented whole timing.

Compare fresh control with both original R3 parents (988,488 cycles each). Absolute drift above 1% limits attribution to the historical baseline and must be explained; the fresh paired result remains descriptive. Exact repeated results test deterministic behavior here, not a population distribution. No threshold is chosen after seeing candidate timings, and no null result triggers an automatic unroll-factor sweep.

The previous R1 control is faster than R3; an R3-local gain would not establish a new overall winner without a matched comparison. Scope remains this matrix/frame/mapping and Fabric Simulator. This experiment alone cannot establish publication novelty, physical-hardware performance or broader chemical generalization.
