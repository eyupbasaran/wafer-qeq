# Next experiments after the diagnostic profile

## Current report-first priority: 2026-09-09

The user requested additional profiling now and made the unsent adviser report
the immediate deliverable. This checkpoint supersedes the older next-action
ordering below for the current operation. The 48-hour research effort is deferred;
no external sending or automatic VM shutdown is requested.

The complete [raw macro timeline](multirow_v1/raw_timeline_v1/README.md) passes
its numerical, repeat and instrumentation gates. The preserved
[local-SpMV v2](multirow_v1/spmv_profile_v2/README.md) is diagnostic-limited:
its cross-geometry slowdown shift is 2.465433 percentage points, above the fixed
two-point limit. This failed gate remains preserved.

The [caller-side SpMV v3](multirow_v1/spmv_profile_v3/README.md) moves the same
recorder around four original calls, preserving the complete SpMV function,
mathematics, dataset and communication. Offline qualification passed 116 tests;
one fresh deployment started worker 11101 in
`/home/ubuntu/qeq-spmv-profile-20260909-v3`. Four builds and all eight simulator
captures completed. All 536 evidence files are local. Primary and independent
checks pass, including numerical parity, four exact repeat pairs and all fixed
calibration gates. Do not redeploy, overwrite or automatically retry.

V3 ON/OFF signed changes are -0.862801% R1 and -1.356805% R3; the cross-geometry
shift is 0.591663 percentage points. SpMV call-envelope shares of summed local
PE time are 9.684925% R1 and 27.540614% R3. These are instrumented-image
observations. The faster ON runs are not a new solver optimization result.

The new report source is `../report_20260909_latex_v7/report.tex`; v6 and all
earlier versions remain unchanged. The actual v3 outcome is incorporated, the
drafting placeholder is gone, and final numerical and eight-page visual QA pass.
The report has three main pages and five appendix pages. The completed experiment
no longer needs the VM; the user was reminded, with no automatic shutdown.
External SDK runtime qualification, larger genuine QEq inputs and selective
exchange remain research questions, not claims from this profiling operation.

## Active priority update: 2026-09-06 critical reassessment

This section governs the next work and supersedes the historical next-step recommendations below, including the recent recommendation to run R1 unroll2 first. The full rationale and gates are in [CRITICAL_REASSESSMENT_2026-09-06.md](CRITICAL_REASSESSMENT_2026-09-06.md). Older checkpoints remain unchanged as chronology.

The 34.6555% buffer-clear and 6.3771% R3 unroll gains are valid scoped engineering results against separate baselines. They do not yet establish competitiveness against a strong external implementation. R3's lower active compute-PE count also matters: lower latency and lower resource occupancy are different objectives. Neither measured throughput nor energy follows from PE-count-times-cycle arithmetic.

1. **Next deliverable, local first:** qualify a pinned official generic SDK SpMV adapter and explicit equal-work measurement contract. Preserve actual H and two vectors; distinguish native kernel time from PCG-ready redistribution-plus-SpMV, with matched checks and boundaries. Start with one geometry and prerecorded early/middle/late vectors. Do not compare a full audited solve or gather-only interval with the vendor's isolated SpMV. The seven-point SDK CG example is not the generic QEq baseline.
2. **In parallel:** resolve one genuine larger chemistry candidate's provenance, permission/applicability, exporter and memory feasibility. CHO105 is 38.449% nonzero and cannot carry the scale claim. A later minimal research set should cover two larger real sizes and an independent second structure/trajectory; no such payloads are presumed available or authorized for acquisition.
3. **After those gates:** select one workload/halo-aware partition and compare a simple sparse halo at matched ownership. Evaluate overlap only after a correct halo baseline and enough useful local work exist. Current R3 identity local nnz share is only 6.82%; that is not a cycle fraction or an Amdahl bound.
4. **Only for a supported candidate:** measure complete time to accepted QEq accuracy over changing frames, including update/setup/amortization and no future-graph knowledge. Stronger preconditioners and reduced-communication solvers need their own numerical and literature comparisons.

R1 unroll2 is demoted to optional, one-shot baseline maintenance if required by the fair comparison. No further unroll-factor sweep, broad geometry sweep, profiler campaign or custom route expansion is the default next step. If the competent external baseline matches/beats our complete operation and no QEq-specific benefit emerges, adopt it or pivot the research question rather than optimizing indefinitely on CHO105.

This update authorizes no remote execution, source cleanup, preserved-evidence modification, data acquisition, sealed-campaign activation or physical hardware operation. The user asked for reassessment and an updated plan; none was launched here.

## Current Stage-C v2 checkpoint, 2026-09-08

The user's continuation produced a separately reviewed fixed-output-queue candidate with a reset-completion/one-shot phase guard. All 34 new local tests passed. The exact prior runtime/input/numerical files are reused; 37 reversible source edits change communication-resource and phase-control handling, with unchanged FP32 arithmetic. The 76-file package was deployed once to `/home/ubuntu/qeq-sdk-native-correctness-20260908-v2`. Its compiler exited 250 at the same generic assertion despite zero deprecation warnings; no simulator call followed, and worker 2166 stopped. All 83 evidence files are preserved locally.

A separate bounded compiler-only diagnostic succeeded: exact v2 source without `--out-routes`, with fresh source/output paths, returned exit 0. Its conditional public canary was not compiled. This supports a source/diagnostic-flag interaction; it does not identify the internal compiler pass or establish that the flag fails generally. All 59 diagnostic evidence files are local and hash-verified. No runtime or performance result exists. See [v2 status](sdk_spmv_baseline_v1/stage_c_v2/README.md).

All twenty stored ELF images now pass allocated-section non-overlap/48 KiB checks; maximum section end is 16,496 bytes, without a dynamic stack proof. Load headers contain 105 disjoint destination tokens matching the expected rectangle under an inferred decoding. Next gate: adapt the build qualifier to the actual grouped-ELF representation and establish placement coverage, then run a separately scoped eight-call correctness qualification using the successful no-routes configuration. The inherited assumption of 105 coordinate-named files is invalid; do not replace it with a raw file-count check. Preserve both failed versions and the successful diagnostic. The VM operation has finished and the user can Stop the VM.

## Historical Stage-C v1 checkpoint, 2026-09-08

The simulator adapter and durable raw capture are implemented and locally tested. The first actual SDK-derived WSE3 correctness candidate was deployed once to the user-supplied `13.48.56.68`. Its sole compiler invocation exited 250 at an internal MLIR StringAttr assertion after output-DSD `fabric_color` deprecation warnings. No simulator or scalar SpMV call followed; all 81 retrieved evidence files are preserved and hash-verified. Details: [Stage-C outcome](sdk_spmv_baseline_v1/stage_c_v1/README.md).

The immediate next work is a bounded output-queue/color API port review. The existing PE reuses output queues across N/S and W/E phases; removing deprecated DSD fields alone is insufficient. Compare fixed per-direction queues with explicit microthread allocation against safe queue-flush/color-change transitions before creating a new separately identified candidate. The assertion's exact internal cause remains unproven. Do not repeat the failed package or claim a numerical/performance result. The same frozen correctness gates still apply after any successful compile.

Critical assessment: this is an observed compiler compatibility failure in a disclosed SDK-derived baseline, not evidence that our solver beats the SDK or that the SDK algorithm is wrong. Keep the equal-work external comparison and genuine larger chemistry as research priorities. Further local-loop tuning does not resolve those uncertainties.

The VM worker has stopped and the evidence is local; the source review can proceed without a running VM. No automatic shutdown was performed. A one-time 22:00 Europe/Istanbul reminder on September 8 checks whether work still needs the VM and reminds the user to Stop it if appropriate.

## Historical Stage-B checkpoint, 2026-09-06

Local source/correctness preparation is complete in [stage_b_v1/README.md](sdk_spmv_baseline_v1/stage_b_v1/README.md). Sixty Stage-B tests and the unchanged 44-test Stage-A suite pass. The five empty blocks do enter the original SDK reverse-index code. The conditional unsigned-wrap model produces 17 remote-path witnesses, without establishing observed compiled behavior. A separately named SDK-derived one-past-count candidate changes two regions of one file, preserves arithmetic and all other source bytes, and passes the specific modeled bounds/order obligation across 210 actual block/branch cases. Do not call it the untouched official baseline.

An exact-rational, input-derived `gamma_24 * sum(abs(H_ij*p_j))` numerical gate and an eight-call backend-independent correctness protocol are implemented. The gate remains conditional on source traversal and target FP32 assumptions. Historical-output test doubles and synthetic timestamp tests are host tests, not SDK results. No compiler, simulator, VM connection or timing comparison occurred in this stage.

The 35-file local `stage_b_v1/preparation-v1` snapshot is complete and verified; `preparation.json` SHA-256 is `b85c42855ae6aafa0d0de2a58df31dd8e624581f43b7d0d6b6a21a1ee06b2c1c`. Preserve it as preparation evidence, not as a compiled image or execution receipt.

**Next implementation:** add the simulator-only adapter, one-session lifecycle/timeout and durable per-call evidence to that reviewed protocol; qualify compiler/architecture/source/image resources and arithmetic assumptions. The first bounded native operation should be correctness-only. Then consider a matched native-kernel timing pilot. PCG-ready redistribution and genuine larger chemistry remain separate unmet research requirements; no extra unroll or geometry sweep is the default follow-up.

**VM preference:** the user cancelled the immediate shutdown request. Do not shut down now. Tell the user when a VM is needed for an experiment and when that work has finished so it can be stopped. Earlier shutdown-status notes below remain historical.

## Stage-A implementation checkpoint, 2026-09-06

The local-first official SDK input adapter is complete in [sdk_spmv_baseline_v1/README.md](sdk_spmv_baseline_v1/README.md). All 44 tests and independent source review pass. `qualification-v1/qualification.json` SHA-256 is `ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0`. This is source/input/representation evidence, with no SDK execution or performance result. It retains all 4,253 stored entries, 14 explicit zeros and both RHS columns from iterations 1, 23 and 46.

The next bounded local task is to resolve the pinned SDK reverse-unsigned-index concern and specify numerical/repeated-call correctness checks before building a native two-call harness. The actual SDK distribution contains five empty blocks. For PCG-ready use, 102 of 105 input elements change PE owner (204 logical values for two RHS), while output ownership already matches R1; redistribution cannot be omitted from the complete comparison. Native kernel time and PCG-ready time remain separate, unimplemented measurements. The detailed boundaries and gates are in [CONTRACT.md](sdk_spmv_baseline_v1/CONTRACT.md).

The parallel [larger-data readiness audit](sdk_spmv_baseline_v1/DATASET_READINESS.md) confirms only two distinct local chemistry payloads, CHO105 and smaller CHO17. A separately scoped genuine larger pilot still needs the recorded asset/applicability/conditions/exporter/reference decisions; no acquisition or cohort activation occurred. This stage made no VM connection. The prior shutdown request remains unverified pending AWS sign-in; do not assume the instance is stopped.

## Historical checkpoints and earlier proposals

This is an implementation plan, not a record of executed experiments or a publication claim. It follows the professor's questions about partitioning and end-to-end costs.

Current checkpoint (2026-09-05): the six-run profile, six-run local buffer-clear ablation, and four-run optimized legacy control/exact comparison are complete. The measured control improves from 1,196,301 to 781,717 cycles (34.6555% reduction), with unchanged science and repeatability. In the same optimized image, legacy exact measures 822,868 cycles twice versus control's 781,717 twice: 5.2642% more cycles. All matched scientific and repeat checks passed. See `zero_fill_v1/README.md` and `matched_paths_v1/README.md` for evidence and limits; this does not cover every later co-packed variant. The next implementation is the multiple-row control in `MULTIROW_DESIGN_REVIEW.md`. Its host-only packing foundation in `multirow_v1` has 11 passing tests. No multiple-row device transfer, solve, or performance comparison has been executed.

Follow-up checkpoint: `multirow_v1/device_v1` now compiles and passes simulator transfer/gather/SpMV/dot probes for both one and three rows per PE. All 28 offline checks and local raw-evidence revalidation pass. The actual SpMV is bitwise equal across geometries; dot values differ according to the predicted scalar grouping. No full multirow solver timing exists. The natural R3 host trajectory fails the unchanged scaled KKT criterion despite passing the linear residual criterion. Resolve the time-to-accuracy settings before a full device comparison; do not relax chemistry gates or treat this probe as a speedup. Preserve the failed original-tolerance trajectory. A bounded host-only pilot compares rtol=5e-6 and 1e-6 on both geometries with all other settings and chemistry limits unchanged.

The pilot now passes all four cases. Prioritize a separate full-control qualification at common rtol=5e-6: host R1/R3 both take 46 updates, with scaled KKT errors 1.9303e-6 / 1.8379e-6, below the unchanged 5e-6 limit. First extend the reference and driver in a new version to bind that setting explicitly, qualify one-update and full PCG state/traces, and then collect repeated whole-solve timings. The current frozen `reference.py`/`run_solve.py` still bind rtol=1e-5; do not use them as if the pilot setting were already implemented. No broader system/frame generalization follows from this four-case pilot.

Latest completed checkpoint: `multirow_v1/solve_v1` implemented that separate adapter and qualified both one-update captures plus four full solves. R1 measures 832,521 cycles twice; R3 measures 988,488 twice, 18.7343% slower. Both use common rtol=5e-6, take 46 updates and pass unchanged chemistry gates. The local analyzer and separate raw timing/charge rechecker pass. P-gather envelopes shrink 5,921 to 3,372 cycles while whole-solve time rises. R1 remains the faster matched control. Next, quantify the coupled local-work/collective/waiting changes and qualify the official isolated SpMV comparison described below. The slower R3 control can support a future same-ownership halo test, but does not itself justify expanding a granularity sweep. Earlier checkpoints above are retained chronologically.

## 1. Finish and qualify the current profile

Compare original, generated-OFF, and generated-ON whole-solve cycles. Require unchanged independently validated scientific outputs, matching stopping behavior, valid timestamps, and repeatability. Report instrumentation overhead before phase shares.

If ON/OFF overhead is appreciable (5% is a pragmatic review threshold, not a theorem), use separate low-marker images for individual operation families. Do not combine separate instrumented timelines into an exact additive decomposition.

The current timed solver includes numerical work, reliability checks, and experiment traces. In particular, 43 of its 181 scalar collectives are flag-only. Separate those measured costs before claiming that a reduction count is inherent to PCG.

## 2. Select the next change from measured costs

| Observation | Next bounded comparison | Required guardrail |
|---|---|---|
| Full-vector gather or preparation is significant | Same ownership and arithmetic; full-vector control versus a simple exact sparse halo | Include packing, startup, routing and unpacking in the solve time; preserve both RHS |
| Flag propagation or validation tracing is significant | Explicit production-mode check policy versus diagnostic mode | Preserve external numerical oracles and fault detection requirements; disclose changed checking policy |
| Local indexed SpMV arithmetic is significant | Same matrix and communication; improve local storage/access or fuse local work | Verify accumulation-order effects and full-solver iteration count |
| Scalar numerical reductions are significant | Review reduction fusion / pipelining with QEq-compatible convergence checks | Compare time to the same true-residual and charge accuracy, including extra refreshes |
| Uneven PE work or waiting is significant | Multiple rows/PE, balanced row ownership and physical placement | Measure maximum PE workload, memory, halo demand and full solve; report changed concurrency |

Amdahl-style ceilings can prioritize experiments after valid fractions exist. A phase's measured share is not a guaranteed removable fraction; different schedules can change waiting and overlap.

## 3. Implement multiple rows per PE before claiming overlap benefits

The first host-only audit compares identity ordering and symmetric RCM at 105, 35, 21, 15 and 7 PEs. It found no universally best ordering. At 35 PEs, RCM increases aggregate remote-x demand while reducing the worst destination's demand. At 105 PEs, changing ordering preserves the graph-level halo count but can still change physical routes.

Start implementation with 35 PEs / three rows per PE and 21 PEs / five rows per PE as manageable test cases, subject to the profile. These are candidates, not predicted winners. Establish a correct multirow full-vector control first, then a halo implementation with the same ownership, then overlap local-block arithmetic with halo delivery.

Track both the nonzero graph of the measured frame and the union graph used for a reusable schedule. Removing zero frame-0 slots while comparing against a union schedule must be disclosed. A cutoff neighbor graph is not a chemical bond graph.

Use symmetric permutation: H' = Pi H Pi^T, b' = Pi b, x' = Pi x, and x = Pi^T x'. Row-only permutation would change the system representation incorrectly. Floating-point accumulation order may change even with a mathematically equivalent permutation.

## 4. Make the external baseline comparable

The existing control uses our QEq SpMV arithmetic and SDK AllReduce. It is not the official generic SDK SpMV kernel. Review the generic hypersparse SDK benchmark separately; document its matrix distribution, vector distribution, precision, sparsity assumptions, memory limits, and timing boundary before comparison.

Where the official kernel cannot directly support the same QEq solve, report a kernel comparison and a solver comparison as different measurements. Do not compare our full solve against their isolated SpMV timing.

## 5. Test scale and chemistry after the implementation is sound

Use genuine larger systems and more than one trajectory. Keep density, cutoff, periodic boundary convention, Hessian assembly, numerical precision and requested charge accuracy explicit. Preserve the chemistry provenance of each system. Arbitrarily tiling the small matrix is a synthetic stress test, not an independent chemical validation.

Measure time to a validated charge solution across frames, including matrix/neighbor updates and amortized schedule or preconditioner setup where relevant. Warm starts and repeated solves can motivate a chemistry-specific contribution; any novelty claim requires comparison with existing QEq solver literature.

## Decisions to revisit critically

- If checks dominate the tiny example, optimize the measurement/production distinction before proposing a new communication algorithm.
- If simple balanced ownership and halo exchange explain most gains, state that accurately; a new AllReduce claim would require separate evidence.
- If the benefit disappears on larger genuine systems, retain CHO105 as a diagnostic example and revise the central research claim.
- Report simulator cycles as simulator evidence. No hardware speedup, power or energy result follows from this campaign.

## Dataset readiness audit during the matched multirow campaign

A read-only inventory on 2026-09-05 found two distinct local chemistry payloads: the current exact-export CHO105 trajectory (105 atoms, 16 consecutive frames) and a smaller pentane CHO17 trajectory (17 atoms, 16 frames). Pentane uses analytical operator reconstruction and a subset of the same official CHO configuration. It is a smaller correctness candidate, not a scale-up case or an independent chemistry family. Both manifests retain `local-only-pending-review` redistribution status.

The CHO105 replay/prehardening/M4 copies have the same payload hash and are not additional datasets. The raw WQEQ exports under `waferqeq-lammps-export/exports` are the source of the existing exact CHO105 payload. Other candidate systems in `wafer-qeq/data/chemistry-acquisition-qualification-v1.json` have not been acquired and retain unresolved qualification/release prerequisites.

Existing data can support a separate additional-frame study after frame-aware source/driver qualification. A larger-system claim needs a genuinely larger prepared and qualified payload. Do not represent copies, repeated matrices or the smaller pentane case as scale evidence. No dataset acquisition or new chemistry computation was performed in this inventory.

## Official SDK SpMV compatibility follow-up

Read-only review of official tag `rel-sdk-2.10.0` identifies a useful isolated SpMV baseline. It uses 2-D matrix blocks, column-then-row input distribution and row-then-column output distribution. Applying those formulas to CHO105 requires no vector padding on either tested rectangle. Output ownership matches our current mapping; input ownership differs. [Official distribution code](https://github.com/Cerebras/sdk-examples/blob/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/run.py#L159)

The driver normally replaces matrix values with random numbers unless `--is_weight_one` is supplied, and generates its own input vector. A fair adaptation must preserve our actual FP32 H and vectors, including the diagonal, and declare zero-valued union-slot treatment. [Official input handling](https://github.com/Cerebras/sdk-examples/blob/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/run.py#L452)

Compare equal two-RHS work and complete SpMV intervals, including required redistribution for PCG integration. Its SpMV interval includes communication and arithmetic; our gather-only intervals do not. It does not measure our full QEq solve. Architecture, queue/DSR integration and numerical qualification remain pending; no SDK-baseline compiler or runtime was invoked. [Official benchmark scope](https://github.com/Cerebras/sdk-examples/blob/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/README.rst)

## Latest checkpoint: low-memory multirow profile completed

`multirow_v1/profile_v1` completed four builds and eight full solves. All unchanged numerical gates and exact repeats pass. R1/OFF remains faster: 832,520 versus 988,498 cycles. Full cumulative instrumentation adds 19.29%/19.13% and fails the predeclared 5% attribution limit, so its detailed phase shares are diagnostic-only. This is a measurement-method finding, not an optimization or publication result.

The existing OFF traces already support useful broad accounting: mean local P-gather time decreases 43.03%, while all remaining local timed work/waiting increases 48.62%. This is a per-PE additive split, not a decomposition of the cross-PE whole envelope into category maxima. It identifies the non-P-gather portion as the unresolved source of the net increase; it does not isolate SpMV from scalar collectives, checks or other work.

Prioritize a small SpMV-only raw-timestamp pilot if exact local SpMV cost is still needed. Its 55 start/end records require 660 bytes/PE; host-side duration calculations avoid the current 800 checked cumulative closes. Keep all science and communication unchanged, validate the existing 22-field same-geometry parity and full accuracy gates, and require matched OFF/ON overhead/repeats before attribution. Start with a bounded R3 pilot rather than another broad phase campaign. No pilot, mapping sweep, halo or official SDK runtime was automatically launched after the failed interpretation gate.

Do not describe R3 as more relatively imbalanced: its static slot-load CV is 0.3642 versus R1's 0.3807, although average work per PE triples and maximum slots per PE rise 67 to 196. Keep the official SDK baseline and genuinely larger chemistry qualification on the research path; neither is replaced by this single-frame profile.

## R3 raw SpMV pilot: active checkpoint

The next user continuation launched the bounded raw-timestamp pilot in `multirow_v1/spmv_profile_v1`: two R3 images, four OFF/ON/ON/OFF captures. All 62 offline checks and independent source review passed, and both images compiled. Whole-solve correctness, raw evidence and the predeclared overhead limits still govern acceptance; earlier statements that no pilot was launched describe the prior checkpoint.

Read-only inspection identifies one small local arithmetic candidate if this profile shows enough useful SpMV cost: unroll the indexed ELL loop by two slots with a one-slot tail, preserving ascending slot order and the same two accumulation variables. The existing loop already shares matrix values and column indices across the two RHSs. Additional RHS fusion is therefore not a new optimization here. Unrolling may reduce loop-control work, but compiler lowering, extra instructions and register/code pressure could negate the benefit. Inspect compiled code before implementing a separate same-settings trial. Do not claim a speedup from source reasoning.

Critical review: further profiler engineering has diminishing value. This pilot should inform an actual bounded implementation comparison or redirect effort to the fair official SpMV baseline. A more detailed timing breakdown alone does not improve the solver or establish a research contribution. No additional compiler/runtime campaign is included in this pilot.

## Latest completed checkpoint: raw SpMV pilot passed

All four captures and both local analyses passed. R3 OFF is 988,499 cycles and ON is 1,014,751, each reproduced twice. The new raw profiler adds 2.655744%, within the predeclared 5% gate; OFF is only 11 cycles above the original R3. Local SpMV arithmetic occupies a mean 28.778088% of PE-local ON time, ranging 15.365975–46.130445% across PEs. This excludes vector communication and does not assign a SpMV share to R1 or establish the cause of R3's slowdown. The original R1/R3 speed comparison and chemistry conclusions remain unchanged.

Next bounded implementation candidate: keep the same R3 mapping, matrix, vector gather, settings, checks and accumulation order; test a two-slot inner-loop unroll with a one-slot tail against the current uninstrumented control. Validate correctness, memory and repeated whole-solve cycles before calling it an improvement. The original ELF has no identifiable standalone `fused_spmv` symbol or saved assembly listing, so source inspection cannot determine whether the compiler already performs an equivalent optimization. A null result should redirect effort rather than trigger an unbounded unroll sweep.

The completed pilot's main analysis is `multirow_v1/spmv_profile_v1/analysis-v1/analysis.json`; the independent raw-number recheck is alongside it. There is no new solver speedup, broader chemistry validation or paper-level novelty result from profiling alone. No new remote operation follows automatically from this checkpoint.

## Latest completed checkpoint: R3 unroll2 improves whole-solve latency

The bounded `multirow_v1/unroll2_v1` comparison completed two builds and four captures. R3 control measures 988,488 cycles twice and unroll2 measures 925,451 twice: a 6.377113% latency reduction with all 22 non-timing fields unchanged, 46 updates and every original chemistry gate passing. Fresh control exactly matches historical R3. The corrected local analyzer and independent raw-number checker pass; the README discloses a cross-host FP64 report-equality correction that changed no scientific threshold or device output.

R3 uses 35 PEs and still takes 11.162481% more cycles than the historical matched 105-PE R1 control (832,521). Keep R1 as the lower-latency baseline. Prioritize one same-settings R1 control/unroll2 comparison to test whether this standard optimization improves that baseline too. Build it in a separate namespace, qualify the R1 numerical anchor and memory, preserve all existing checks and traces, and require fresh repeated whole-solve evidence. A favorable R3 result does not predict R1's compiler behavior or authorize an unroll-factor sweep.

After that narrow transfer test, return to the fair official SDK SpMV comparison and genuinely larger prepared chemistry. Repeated tuning of CHO105 alone cannot establish generality or research novelty. The 6.38% gain is a useful engineering result, not sufficient evidence for a publishable contribution. No subsequent remote campaign has been launched, and the completed evidence and presentation versions remain preserved.
