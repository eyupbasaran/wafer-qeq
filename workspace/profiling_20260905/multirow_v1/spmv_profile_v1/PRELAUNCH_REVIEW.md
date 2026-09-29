# Independent prelaunch review: R3 raw SpMV pilot

Source review: passed

This is a source-level gate. The new images have not been compiled or run at this checkpoint. The reviewer used local source inspection, synthetic tests and in-memory comparisons only; no VM, compiler, SDK runtime or scientific solver was invoked. Existing sources and evidence were not edited.

## Scope and experiment

The reviewed campaign compiles exactly two R3 images and schedules four fresh simulator captures: `0-r3-off, 1-r3-on, 2-r3-on, 3-r3-off`. The first OFF capture must validate before ON starts. There is no R1 run, mapping change, retry, cleanup or physical endpoint. Both arms retain the original frozen control arithmetic, communication, input checks, traces and common full-solver settings. Each new capture must preserve all 22 non-timing fields of the authenticated R3 parent and pass the unchanged reference/chemistry gates.

The matched parent comprises two preserved R3 captures of 988,488 cycles. The cumulative-profiler R3 OFF value of 988,498 cycles is not substituted as this pilot's original-image baseline. Interpretation gates remain absolute OFF/original shift <=1% and absolute ON/OFF shift <=5%, with exact normalized repeats. These gates are separate from scientific correctness. Failure gives diagnostic-limited attribution and does not authorize another run or threshold change.

## Generator and CSL review

`build_spmv_profile.py`, its tests and the generated PE/layout were reviewed against the pinned control source. Reversing the exact edit ledger reconstructs the normalized frozen source. Existing collective calls, SpMV call sites, row-loop arithmetic and exported runtime entrypoints retain their order and content.

The generator adds two timestamp sites around the complete synchronous `fused_spmv` row loop. Six record stores and the completed-record increment occur after the end timestamp; their cost remains in whole-solve time outside the recorded SpMV interval. Entry/exit guards and timer-boundary effects can still perturb the interval and execution, so observed OFF/ON overhead remains essential.

Profiling reset precedes the original whole start. Only a full solve with `ENABLE_PROFILE=1` activates the record path, and activity is cleared after the original whole end. Probe, sync and one-update diagnostics do not activate it. At 55 completed records, another call sets the overflow flag without modifying prior records or changing scientific decisions. The guarded index spans words 0 through 329 and fits the fixed array. There is no device-side elapsed-time arithmetic, cumulative phase state or additional collective.

The two exports occupy 676 bytes per PE: `spmv_trace_words` as 55 by six uint16 words and `spmv_profile_meta` as four uint32 words. Small timestamp scratch and generated code add further memory. Actual code/data fit remains a compilation gate, not a source-review claim.

The saved generated PE/layout bytes match independently regenerated in-memory outputs exactly. The saved schema matches the generator and the source manifest binds its current hash. Generator labels `initial_x`, `direction_p`, `refresh_x`, `final_x` map exactly to the validator's `initial`, `p`, `refresh`, `final` labels; their 55-call order is identical.

## Host timing and ABI review

`spmv_analysis.py` has no SDK, filesystem, network or solver side effects. It accepts only 35 physical PEs on the R3 7-by-5 rectangle, the exact two profile fields, successful full stats `[46,45,46,0,0,0,6,7]`, and the fixed OFF/ON metadata. OFF's zero buffer is represented as an unavailable SpMV measurement, not a zero-cost observation.

Host decoding uses Python-integer U48 arithmetic and the original corrected reference. All 55 ON intervals must be positive, ordered, nonoverlapping and contained in their PE's original whole interval. The known call order is initial SpMV; 46 P-direction SpMVs with refresh after updates 8,16,24,32,40,45,46; then final SpMV. Initial work must finish before the first P gather. Each P SpMV must start after its own P-gather completion and finish before the next P gather. Refresh slots must remain after the corresponding P SpMV and before the next P gather. Final work follows the final P and refresh slots. Original P-gather chronology is independently checked as well. Source identity and census ground call identity; timestamps alone do not authenticate function labels.

The validator reports per-PE SpMV sums, per-call mean/min/max, PE distributions, local-whole fractions, and a descriptive latest-finishing PE. It retains normalized raw intervals and PE-to-PE skew for exact repeat checks. The latest finishing PE's local duration plus start skew reconciles with the whole envelope. Summed-PE fractions, means of local percentages, and the cross-PE whole envelope remain separate metrics. No unobserved scalar timing is inferred. Whole minus SpMV is all other timed work and waiting, not communication-only time or an identified causal bottleneck.

`run_spmv_profile.py` preserves the unchanged 26-field core ABI and saves two profile arrays separately. The raw timestamp transfer uses uint32 staging with `MEMCPY_16BIT`, rejects oversized halfwords, and reconstructs `(35,55,6)` uint16 event-major records without repeating metadata across rows. Source, parent-anchor, build, host-reference and parameter gates precede SDK import; H2D echo validation precedes timer/solve launches. The only runtime entrypoint is the same full `solve_control` with unchanged typed arguments. Partial retrieval failures preserve available evidence, attempt one runtime stop, and do not emit a validated result.

## Controller, custody and local tests

The controller, manager, final analyzer and offline qualifier were read in full. They use a fresh namespace and exclusive outputs; authenticate preserved parent files and SDK identity; inspect every expected PE ELF; retain exact before/after compiled inventories; and permit only the three hash-matched same-geometry SDK support ELFs on first load. Any command or correctness failure stops the fixed campaign. The final analyzer rechecks exhaustive retrieval/archive bytes, the exact two builds and six command argument vectors, four raw captures, two preserved parent repeats, science parity, raw timestamp/profile validation and exact normalized repeats.

All 62 local test methods passed independently: 10 generator, 19 timing-analysis and 33 fake-SDK driver tests. Coverage includes source reversibility, bounded-record overflow, disabled/diagnostic exclusion, exact call census, 32/48-bit clock wrap, retained PE skew, malformed metadata and shapes, reversed/overlapping/out-of-whole intervals, P-gather boundary violations, refresh ordering, local denominators, OFF zero state, repeat mismatch and exact overhead-threshold boundaries. Driver tests cover the two-array wire ABI, corrupted H2D echo preventing every timer/solve launch, invalid halfwords, partial evidence preservation, R1 rejection and build/source/memory/inventory tampering. Mocked wire tests do not establish actual device timing or numerical behavior.

All Python sources parse, and all three embedded transport programs compile as Python without execution. The exclusive offline qualifier must now capture the final source hashes, including this review, before packaging. No further reviewer edits are planned after this pass.

## Remaining gates

- Actual CSL compilation and per-PE code/data fit for both new images. The low-address ELF inventory does not establish a stack bound or physical-hardware qualification.
- Validated four-capture science, transfer, image, timestamp and repeat evidence. No result from this new pilot exists at this checkpoint.
- Measured overhead within the predeclared limits before treating the ON SpMV breakdown as a useful bounded diagnostic. No assumed timer cost is subtracted.
- Scope remains R3, CHO105 frame zero and simulator execution. This pilot does not establish an R1/R3 SpMV comparison, a solver speedup, larger-system behavior or publication novelty.
