# Independent cumulative-profiler prelaunch review

Source review: passed

This is a source-review gate, not a compilation, runtime or result qualification. No new profile image has been compiled or run at this review checkpoint. No compile, simulator execution, SSH connection or remote write was performed by this reviewer.

## Methodology reviewed

The fixed design contains four fresh images and eight full-solve captures in the order `r1-off, r3-off, r3-on, r1-on, r1-on, r3-on, r3-off, r1-off`. Every arm has two repeats at the same mean sequence position. Both first OFF captures must pass before ON begins. All scientific settings, frozen data, checks and traces remain in scope, with 46 updates and unchanged chemistry gates. The two preserved full captures of each geometry provide the authenticated original-image comparison; this diagnostic does not require another original-image runtime.

The proposed interpretation gates are appropriately separate from correctness: absolute OFF/original shift <=1%, absolute ON/OFF shift <=5%, and ON-versus-OFF cross-geometry slowdown shift <=2 percentage points. They are pragmatic, predeclared review thresholds. Failure limits attribution and does not authorize another campaign. The known 832,521/988,488-cycle baseline is retained; the older 781,717-cycle run is not a matched denominator.

The profile retains all 15 old timed categories and the terminal marker. The supported successful path has 801 markers and 800 exclusive intervals: category counts `[294,1,46,46,9,9,55,193,1,46,45,45,7,1,2,0]`, scalar phase counts `[0,0,1,0,1,0,46,46,0,7,45,45,0,1,1,0]`, and independent sequence fingerprints 54,586/38,616. These small fingerprints detect accidental control-path drift; package/evidence hashes provide cryptographic custody.

## Host timing and aggregation contract

`profile_analysis.py` has no SDK, solver, network or filesystem side effects. It validates physical PE dimensions (105 or 35), exact profiler bounds, the original 48-bit whole interval, metadata lifecycle/error/count/fingerprints, exact category sums, scalar subdivision sums, and cumulative P-gather equality against the existing trace. OFF exports are zero except schema metadata. Its independent timestamp reconstruction uses Python integers, preserves PE-to-PE skew and handles a 48-bit wrap.

The report uses PE-local additive totals, category min/median/mean/max and a latest-corrected-finishing PE timeline. That PE's local duration plus start skew reconciles with the whole envelope. Category maxima and cross-PE envelopes are never summed into a decomposition. R3 PE time is not triplicated by row count. Collective intervals include scheduling, waiting and completion; this profile cannot establish pure network cost or a causal critical path. Cumulative storage does not preserve individual phase-event durations. All instrumented time includes profiler bookkeeping; no assumed timestamp constant is subtracted.

Thirteen profiling-analysis synthetic test methods passed, including malformed-profile subcases, both physical layouts, OFF zero state, 48-bit wrap, retained PE skew, additive totals, existing P-gather binding, repeat rejection and interpretation-gate failures. The reviewer also independently ran all 12 generator tests and 31 fake-SDK driver tests: 56 test methods passed in total. These are offline software tests, not measurements of a new device image.

## Controller and preservation review

`run_campaign.py`, `manage.py` and `PLAN.md` were read in full. The controller compiles four arms before runtime; inventories each compiled tree; checks every expected PE ELF for allocated low-memory fit and overlap; and preserves the explicit caveat that this is not a stack bound. Each runtime is fresh, the fixed image is checked before and after, and the first-load support-file allowance must be enforced by the driver. The ordered campaign stops on the first command or validation failure. The packaging path is exclusive, existing parent manifests and completed evidence are SHA-256 pinned, and preserved sources are copied into a new namespace. No cleanup or physical-hardware endpoint is requested.

## Source-specific checks completed

The controller author fixed the invalid backslash literal in the embedded launch program. The reviewer independently compiled all three embedded Python programs successfully without executing them. `qualify_offline.py` now repeats these checks and tests unsafe path rejection before source freeze.

`build_profile.py` and its tests were read in full. The exact anchored edit ledger is reversible to normalized frozen source; all original collective calls retain their order and arguments. The profile adds local state and calls only. Explicit low-32 subtraction avoids unsigned-underflow assumptions, and the high word must advance by exactly the low-word carry modulo 65,536. Every delta and the cumulative total are bounded below 2^31 before category/scalar additions. An invalid marker records an error without changing a scientific decision. The marker state captures the phase at launch and closes it at callback. Start/end and P-gather boundaries reuse the original timestamp buffers; profiling reset precedes the original measured start. The final close bookkeeping occurs after the original end timestamp and is not part of that envelope. The independent host sequence, counts and fingerprints exactly match the generated schema. The large old event array is absent; the six exported arrays total 300 bytes per PE, with additional small internal state and code whose actual fit still requires compilation.

`run_profile.py` was read in full. It authenticates imported historical helpers and the same-geometry raw/result anchor; checks full-solve reference, image/source parameters and ELF inventory before SDK import; validates H2D echo before solve launch; exports the unchanged 26-field core capture plus six separate profiler fields; and validates 22 non-timing fields bitwise against the parent. Timing and profiling remain physical-PE quantities. Profiling bounds use the established uint32/MEMCPY16 transfer staging and are recovered as uint16 words. The only allowed first-load additions are the three exact same-geometry SDK support ELFs; existing compiled files must remain unchanged. Repeated image trees must match their recorded postload inventories exactly.

`analyze.py`, the final controller and the final offline qualifier were read in full. The analyzer verifies safe exhaustive retrieval paths, archive member bytes, the exact package and preserved parent data, all four image inventories, all 12 declared compiler/capture command argument vectors, and the ordered eight-capture completion ledger. It independently reruns the frozen host validation and both parent repeats, reconstructs core/profiler timing from saved arrays, checks result-file bindings, and requires within-arm science, cumulative arrays and normalized timing to repeat exactly. Its comparison uses the agreed fixed parent cycles and separate OFF/original and ON/OFF gates. It does not merge R1 and R3 scientific arithmetic or transfer the old 781,717-cycle denominator into this study.

The final driver tests include corrupted H2D echo preventing every timer/solve launch, one stop attempt on failures, partial evidence preservation, all four geometry/mode transfers, unsupported mode rejection, first-load and repeated-build qualification, exact support-file identities, and source/parameter/memory/inventory tamper rejection. Real profiler and chemistry behavior are deliberately separate from mocked wire tests.

The final generated PE/layout bytes were independently regenerated in memory and matched the saved generated files exactly. The generated schema matches the current generator, its manifest binds the current generator hash, and all local Python sources parse successfully. The exact source hashes, including this review, must now be captured by the exclusive offline qualification record before packaging. No further reviewer source edits are planned after this pass.

## Remaining execution gates and limits

- Run the exclusive offline qualifier and freeze the final source set; packaging rejects any later source-hash change.
- Compile and inspect each of the four new images before any simulator capture. Source inspection does not establish CSL compilation success, actual memory fit, stack safety or physical execution.
- Require all transfer, image, frozen-reference, unchanged-chemistry, bitwise science, counter/timing and repeat gates on the actual evidence. No new profile result exists at this source-review checkpoint.
- Interpret a high-overhead or nonuniform profile as diagnostic-limited. Even passing overhead thresholds do not prove unperturbed phase fractions or a causal explanation of the R3 regression.
