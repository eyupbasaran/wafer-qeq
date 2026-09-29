# R3 two-slot unroll comparison: prelaunch review

Source review: passed

The reviewed source supports the bounded two-build, four-capture comparison. No source-level blocker was found. Actual compilation, ELF fit, runtime correctness, and timing outcomes remain pending; this review establishes no measured speedup.

## Source and arithmetic contract

The generator authenticates the frozen PE/layout sources before exact anchored edits. Its reversible ledger limits changes to the UNROLL2 parameter, its 0/1 assertions and forwarding, the new PE filename, and the single indexed ELL loop. UNROLL2=0 retains the original loop bytes. UNROLL2=1 visits two adjacent slots in ascending order, updating the existing product_s and product_t accumulators in the original per-slot order, then handles an odd tail. The diagonal seed, local-row loop, output assignments, collective calls, module state, exports, entrypoints, and timestamp sites are unchanged.

For lengths 0 through 66, the pair condition prevents a second-slot read beyond the row; the tail visits exactly one remaining slot. R3 ELL indices remain below 198 and global vector indices below 210. Host tests cover every length, both address layouts retained in the source, signed zero, cancellation, small magnitudes, and reversible source reconstruction. They do not prove compiler lowering preserves FP32 behavior. Exact device scientific parity remains a required gate.

I independently checked that both saved `generated-v1` source files equal in-memory transformations of the pinned source bytes and that their lengths, hashes, and generator binding agree with `SOURCE_SHA256.json`. No additional generated directory was created by this check.

## Driver, controller, and evidence contract

The reviewed driver exposes R3 control/unroll2 only and retains the original 26-field core ABI. There are no new profiling arrays, transfers, or metadata. Its host/source/build/anchor gates precede SDK import; verified H2D echo precedes all timer and solve launches. It launches only the fixed full solve with 128 maximum updates, rtol 5e-6, atol 1e-7, and charge zero. All 22 non-timing fields must match the frozen R3 parent bitwise, alongside unchanged full numerical and chemistry validation. Timestamp words retain MEMCPY16 handling with uint32 staging.

The controller compiles both fresh images, validates the first control, and runs control, unroll2, unroll2, control. It checks complete image inventories before and after each capture. Only the three exact same-geometry SDK support ELFs may appear on first load. Failures stop the campaign without retry. Raw/partial evidence and stop failures are preserved. ELF section fit and non-overlap are checked before scientific execution; the ELF high-water mark is not a dynamic stack bound.

The manager uses a fresh namespace and exclusive local package, intent, capture, and retrieval paths. Original evidence is hash-verified and copied into the package, with no cleanup or overwrite. Source qualification pins the final source set and three generated artifacts. The local analyzer's exact two compile and four capture command vectors agree with the controller, including UNROLL2=0/1, R3 geometry, variant names, and completion schema.

## Analysis and interpretation

The packaged analyzer rechecks archive bytes against every retrieved file, package/source identity, both compiled trees, original inputs and parent captures, all four numerical results, and normalized raw timings. The pure comparison function requires the complete fixed run set, R3 geometry, authentic parent cycles `[988488, 988488]`, and exact within-arm normalized timing repeats. Science repeatability is checked separately on all 22 fields. Absolute raw clock origins may differ; all normalized timing fields must agree. Equal or slower candidates remain valid results.

Primary denominators are fixed: signed candidate-minus-control cycles, latency reduction `(control - unroll2) / control`, and speedup `control / unroll2`. No minimum gain is chosen. Absolute fresh-control drift above 1% limits historical-baseline interpretation while preserving the descriptive fresh paired comparison. This pragmatic gate cannot establish absence of timing bias. No profiled phase fraction is applied to whole-solve timing, and this R3-only experiment cannot establish an R1/R3 causal explanation or a new overall winner.

## Local qualification performed

All 61 local test methods passed together: 11 generator tests, 17 analyzer tests, and 33 fake-SDK driver tests. The analyzer tests cover denominator signs, gain/equality/slowdown, one-cycle changes, exact integer drift boundaries, wrong parents/run sets/geometry, normalized-repeat failures, archive-byte integrity, duplicate entries, unsafe names, and unexpected files. The fake-SDK tests exercise transfers and failure handling; their printed synthetic timings are not scientific results.

Only new files assigned to this review were written. No VM access, compiler, SDK runtime, simulator, or additional scientific campaign was used by this reviewer. Remaining launch gates are actual compilation, authenticated image fit, all four runtime validations, complete retrieval, and final local result revalidation. Preserve the limited matrix/frame/mapping and simulator scope in any outcome report.
