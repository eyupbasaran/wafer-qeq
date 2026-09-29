# Independent result review: cumulative R1/R3 profiling

Independent result review: passed, with diagnostic-limited attribution.

The eight captures preserve the validated scientific results and reproduce exactly within each arm. The new profiler adds approximately 19% to elapsed cycles, exceeding the predeclared 5% limit in both geometries. Detailed ON phase shares therefore cannot provide a precise explanation of the original R3 slowdown. This campaign produces no new solver speedup.

## Evidence and review scope

This review inspected the final main analysis, separate independent recheck, OFF-gather accounting, and actual raw/profile arrays for all eight captures. The reviewer independently verified all 534 retrieved files against the retrieval manifest and all 535 archive members, including the manifest, against the retrieved bytes. The archive is exhaustive and has no duplicate members. No network, SDK, compiler, simulator or scientific solver was invoked by this review. The only new artifact is this Markdown file; preserved sources and evidence were not modified.

| Artifact | SHA-256 |
|---|---|
| `evidence-v1.tar.gz` | `0aeb4ff9b5c8b650e96385f1d6962a388964916a0f0e974684e70cb8b9554eba` |
| `evidence-v1/retrieval_manifest.json` | `52d34f375ddca44877cd13a30e39fffe954bd968336febac213cf7b3b6870da7` |
| `package-v1/package_manifest.json` | `4bd32615b53e5358672892e64b9a0c6eb69f7e42fa79dd98353d4de194627682` |
| `analysis-v1/analysis.json` | `a4ff209dd53cb7da79d1b1fbd5d53cf52ea5399be71ea3c175fe811ab80acf9c` |
| `analysis-v1/independent-recheck-v1.json` | `c81d6dc819a6225230af80eb47938282e6f81f98224ce4ee509888d314bd921c` |
| `analysis-v1/off-gather-accounting-v1.json` | `88bd9a97ccd13396da73c1f3087626277ea7e4a9c262c589bf2302c471af06c5` |

The main analyzer reruns the frozen host reference and chemistry checks. The separate rechecker explicitly uses bitwise comparison to the validated parent instead of rerunning a chemistry oracle. This reviewer additionally compared all 22 non-timing core fields in every new raw capture to its same-geometry parent. All matched bitwise, including signed-zero representation. The scientific acceptance evidence is thus retained without claiming that this review performed another independent chemical-system solve.

## Whole-solve comparison

All values below are corrected cross-PE whole-solve envelopes in simulator cycles. Each arm has two identical repetitions.

| Geometry | Preserved parent | New OFF | New ON | ON versus OFF |
|---|---:|---:|---:|---:|
| R1: 105 PEs, 15 by 7 | 832,521 | 832,520 | 993,088 | +160,568 cycles; +19.286984% |
| R3: 35 PEs, 7 by 5 | 988,488 | 988,498 | 1,177,621 | +189,123 cycles; +19.132360% |

OFF differs from the parent by -1 cycle for R1 and +10 cycles for R3. Both changes pass the 1% source-generation interpretation gate. These negligible differences are not a new performance improvement.

R3 OFF takes 155,978 more cycles than R1 OFF, or **18.735646% more**, using R1 OFF as the denominator. The earlier matched parent slowdown was 18.734302%. This reproduces the negative result. The older 781,717-cycle run has different source/settings and is not a matched denominator here.

ON changes the R3-versus-R1 slowdown to 18.581737%, an absolute shift of 0.153909 percentage points. That passes the separate 2-percentage-point ratio-distortion gate. Both individual ON/OFF overhead gates still fail; the ratio result does not override those failures. The final `diagnostic-limited` assessment is correct.

## Direct raw-array checks

- Python-integer decoding of the original 48-bit timestamps reproduced all eight whole envelopes. Physical PE counts remained 105 and 35; timing was not expanded into 105 atom records for R3.
- Each of the four repeated arms has identical non-timing science, five cumulative profile arrays, and normalized whole/gather timestamps. Absolute clock origins were excluded consistently, while PE-to-PE skew was retained.
- Every ON PE has 801 markers, 800 intervals, no error flag, finalized lifecycle, the expected fingerprints 54,586/38,616, exact category counts and exact scalar-phase counts. Counts include 46 P gathers, nine X gathers, 55 fused SpMVs and 193 scalar collectives.
- Every ON category sum equals that PE's original local whole interval. Scalar subdivisions sum to category 7. P-gather cumulative totals equal the sum of that PE's existing 46 trace intervals. OFF exports satisfy the disabled-state contract.
- All eight scientific paths retain stats `[46,45,46,0,0,0,6,7]`. The recorded main validation reports zero Ap-trace error and unchanged scaled KKT backward error: `1.9302601146228707e-6` for R1 and `1.837897611639954e-6` for R3. Same-geometry outputs are bitwise preserved; cross-geometry bitwise equality is not claimed.

Selected raw bindings, each shared by both repetitions of its arm:

| Arm | Raw NPZ SHA-256 |
|---|---|
| R1 OFF | `2e51935f7d156b6f77ef75840d97b04c39b8af2a36f7bffb9c9ff0c0abcc9f97` |
| R3 OFF | `50d3e7a3706a7a5dccf96c7bc958bc75b6bd7dc5a7ec7817330a933f6f269644` |
| R1 ON | `d2accabdbbddce6f379f2737132a45350ee1bca46a3a408a842e270c4d468145` |
| R3 ON | `d484b8298a3c61d98636ae8f2c4b469517ec0773b3cad9789dd5fa76d0fd1c65` |

## Stronger accounting from OFF traces

The OFF-only analysis uses existing P-gather timestamps and introduces no additional device measurement. For each PE, it subtracts the sum of that PE's disjoint P-gather intervals from that same PE's local whole duration. The remaining interval includes all other timed work and waiting.

| Mean cycles per physical PE | R1 OFF | R3 OFF | R3 minus R1 |
|---|---:|---:|---:|
| P-gather intervals | 271,446 | 154,652 | -116,794 |
| All other timed work and waiting | 561,053.990476 | 833,836.628571 | +272,782.638095 |
| Local whole duration | 832,499.990476 | 988,488.628571 | +155,988.638095 |

These means and their additive relationship were independently recomputed from all four OFF raw captures. The P-gather total is equal across all PEs within each geometry. R3's mean P-gather time falls 43.026606%, while its mean remaining time rises 48.619677%. The increase outside the measured P-gather intervals exceeds the P-gather saving. This is an elapsed-time accounting statement, not an identification of a particular operation causing the increase.

The mean-local increase of 155,988.638095 cycles is different from the whole-envelope increase of 155,978 cycles. Whole-start and completion skews explain why those metrics differ. The current accounting artifact retains their distributions explicitly.

Each OFF P-gather event has a cross-PE envelope of 5,921 cycles for R1 and 3,372 for R3. Corresponding launch and completion skews are 20 and ten cycles. Summed event envelopes are 272,366 and 155,112 cycles; they must not replace the PE-local totals 271,446 and 154,652 in the additive table. The earlier 43.0502% envelope reduction and the 43.0266% local-total reduction use different, correctly distinguished metrics.

## Interpretation limits and next decision

The remainder contains local SpMV, other arithmetic, scalar and X collectives, preparation, checks, traces and control. P-gather and scalar-collective intervals include scheduling and rank waiting. Neither region measures pure network service, and the remainder is not an SpMV-only measurement.

ON data may be reported descriptively with its approximately 19% overhead displayed. It shows mean instrumented SpMV shares of 9.613650% for R1 and 25.888962% for R3, and scalar-collective interval shares of 38.938029% and 35.628093%. These are fractions of summed instrumented PE-local time. They must not be applied to OFF totals, interpreted as removable whole-solve fractions, or used as precise causal attribution. A latest-finishing PE timeline is also descriptive; category maxima cannot be added into a critical-path argument.

The defensible finding is that reducing P-gather elapsed time did not improve this full solver, and substantial additional elapsed time lies outside those measured intervals. The detailed split remains uncertain because the profiler perturbs execution materially. A future lower-overhead diagnostic or a separately validated implementation experiment would be needed to resolve that split. This review does not authorize either operation.

Scope remains CHO105 frame zero, identity ordering, full-vector gather, FP32/Jacobi, the common requested tolerance and unchanged chemistry limits. Two repetitions test determinism rather than a performance distribution. PE count, rows per PE, reduction grouping and mesh topology change together. There is no larger-system scaling, sparse-halo, physical-hardware, energy or publication-novelty result here.
