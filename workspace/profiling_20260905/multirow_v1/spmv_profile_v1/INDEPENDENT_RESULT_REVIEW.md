# Independent result review: R3 raw SpMV pilot

Result review: passed. Assessment: share with caveats.

The pilot provides a qualified measurement of the R3 implementation's PE-local SpMV region. It does not demonstrate a solver speedup. Profiling adds 2.655743708% to the matched OFF whole-solve time, within the predeclared 5% gate. Across 35 physical PEs, the measured region averages 28.778088395% of each PE's own instrumented solve duration; individual shares range from 15.365974800% to 46.130444980%.

## Verified results

This review inspected the final main analysis and independent raw-number recheck on 2026-09-05. It recomputed the headline ratios and all 35 local additive identities from their reported per-PE values, checked agreement of their summaries, four whole timings, and all twelve raw/profile/result hash bindings. It did not rerun the raw checker, compilation, SDK, simulator, or science. The main analyzer supplies package/retrieval, ELF, and chemistry validation; the separate rechecker supplies independent U48 decoding and raw interval validation.

| Measurement | Repetition 1 | Repetition 2 |
| --- | ---: | ---: |
| Preserved R3 parent solve | 988,488 cycles | 988,488 cycles |
| New R3 OFF | 988,499 cycles | 988,499 cycles |
| New R3 ON | 1,014,751 cycles | 1,014,751 cycles |

OFF differs from the parent by 11 cycles, or 0.001112811%, within the predeclared 1% gate. ON exceeds OFF by 26,252 cycles, or 2.655743708%, using OFF as the denominator. Both repeats have identical raw NPZ hashes, profile NPZ hashes, and normalized timing within each arm. Four captures use the fixed OFF, ON, ON, OFF order. All 22 scientific fields match the same-geometry parent bitwise; the full solve retains 46 updates and scaled KKT backward error 1.837897611639954e-6.

Each ON PE has 55 positive, ordered, whole-contained intervals: one initial SpMV, 46 direction SpMVs, seven refresh SpMVs, and one final SpMV. The independently decoded intervals respect their corresponding vector-gather boundaries. OFF traces are zero with the disabled metadata. Both builds passed the main analyzer's ELF checks; maximum reported low-memory high-water marks are 38,336 bytes OFF and 37,664 bytes ON. These are ELF layout measurements, not a dynamic stack bound.

The SpMV sums total 10,220,815 PE-cycles across the 35 PEs; summed local whole durations total 35,515,958 PE-cycles. Their ratio is 28.778091809%, distinct from the mean of the 35 local percentages above. Mean SpMV time is 292,023.286 cycles per PE. Every PE satisfies SpMV time plus all-other time equals its local whole duration. These summed PE-cycles are aggregate work-accounting units, not elapsed solve cycles. The latest-finishing PE is rank 0 with a 16.796930048% local SpMV share; rank 23 has the largest share. Neither fact identifies a causal critical path.

## Interpretation limits

- Scope is CHO105 frame zero, identity ownership, three rows per PE on a 7-by-5 rectangle, full-vector gather, and simulator execution.
- The timed synchronous local SpMV loop covers local arithmetic, indexing, and boundary overhead. Vector communication is outside that region. The remainder includes other computation, communication, instrumentation, and waiting; it cannot be labeled communication-only.
- The 1% and 5% thresholds are pragmatic interpretation gates. Passing them does not prove that instrumentation is unbiased. No timestamp cost is subtracted, and ON shares cannot be applied directly to OFF or parent timing.
- Two identical repeats establish repeatability here, not a performance distribution. This R3-only pilot supplies no matched R1 phase measurement and cannot explain the earlier R1/R3 slowdown causally.
- The new contribution is a more usable diagnostic measurement. There is no new solver gain, sparse-halo result, larger-system result, physical-hardware result, or demonstrated publication novelty.

## Evidence bindings

- `analysis-v1/analysis.json`: `3d940f9778c41caada86f697153967150c77a9b4d3d79bd79b98ce3029bcec6e`
- `analysis-v1/independent-recheck-v1.json`: `3528a40d8e15f44004c1ee50eaa6c21312946cecc6f8959dd8982407785e9e99`
- Main analysis reports 210 retrieved files and archive SHA-256 `ec4a6c387fd76be7378bd11d0eaa912471e31c984026598d736b1d8283a41389`.
- OFF raw/profile hashes: `49b7cf7df2792c44530c8cc962779fcf39ab74ef16db9773a48779b31415b1ff` / `aa572169f2496b6fd1f91b35d899a100b7105dfd16e279e948797f95780afc6f`.
- ON raw/profile hashes: `d00733903f9c1d2334e5ececa10345b4286bb5dabf5dc74930fe4c5d9c0f08ba` / `136655174b8748102e420766ad3609ddae549946534c2122a2fa96d50389059d`.

No result blocker was found. The validation pass preserved the distinction between local time shares, aggregate PE work, whole elapsed cycles, and scientific correctness. Only this new review file was written.
