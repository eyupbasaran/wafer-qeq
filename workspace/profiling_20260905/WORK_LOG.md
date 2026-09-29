# QEq profiling work log — 5 September 2026

## Scope and next steps

The user authorized the new VM endpoint `ubuntu@13.62.104.221` with `crbrs.pem` and asked to begin the first part of the revised research plan. This work is diagnostic phase profiling of the existing M3 CHO105 solver. It does not resume M4 Run003 or any sealed compiler campaign.

1. Verify the existing SDK and input, reproduce the M3 SDK-AllReduce control, measure solver phases, and quantify profiling overhead.
2. Analyze multiple atoms per PE, partition quality, local work, and halo size.
3. Compare a simple sparse halo implementation and the applicable SDK generic SpMV baseline.
4. Select optimization from the measured bottleneck; then test real larger systems and different trajectories.

## Completed setup

- Read-only connection succeeded. Host identifies as `ip-172-31-47-234`, Ubuntu user UID1000.
- SDK 2.10 SIF SHA-256 matches historical M3: `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`.
- No compiler/simulator processes were visible at inventory time.
- About 9 GiB disk space and 14 GiB available RAM were reported. No cleanup was performed.
- The existing CHO105 files are present. Dataset is copied into the fresh diagnostic namespace with the source package.
- Fresh namespace: `/home/ubuntu/qeq-profile-20260905-v1`.
- Package SHA-256: `6388252c8feabd5a58cede52bc0725bf3e55782363766a98ddcd076a23adf367`; all 136 packaged file hashes verified remotely.
- SDK Python/import probe and independent host oracle succeeded.
- Original, profiling-disabled, and profiling-enabled sources compiled successfully.

## Measurement design

Six fresh simulator processes: original, off, on, on, off, original. Every run uses the same frame, matrix bytes, source-order arithmetic, Jacobi preconditioner, stopping rules, and SDK AllReduce control. There is no physical hardware endpoint in the driver.

The profiler adds timestamp event records, without new barriers or collectives. First and final profile records reuse the existing whole-solve timestamps. It separates vector-buffer preparation, p and x gather, sparse arithmetic, scalar collectives, vector/preconditioner work, and solver bookkeeping.

Existing independent scientific validation is retained, including all traced SpMVs, final residual, KKT/charge/energy/dipole checks. New capture fields retain raw profile words. Analysis must additionally verify event sequence, time containment, zero overflow, exact science parity across builds, and repeatability.

## Critical review checkpoints

- The old 21.3% gather number excludes buffer preparation and is neither total communication nor total SpMV.
- Scalar collectives include algorithmic reductions and validity/flag propagation. Their time includes completion and PE waiting, not pure network latency.
- Add phase durations on individual PEs. Category maxima and global envelopes cannot be added as though they were disjoint.
- Report both generated-off versus original effects and profiling-on versus off overhead. Large overhead requires coarser instrumentation before drawing a precise conclusion.
- A profile identifies an optimization target; it is not a speedup result or publication claim.

## Current status

The six-capture profiling sequence is complete. All captures passed the original scientific validator. Both original and both OFF captures reproduce 1,196,301 cycles; both ON captures give 1,235,313 cycles. The full local analyzer passed exact scientific parity, common-origin timing replication, and all event checks. No optimization conclusion is recorded for this profiling campaign.

The local profile analyzer passed 12 synthetic cases, covering 48-bit wrap, common-origin alignment, changed PE skew, exact phase sequences, additive intervals, pre-existing gather-marker equality, invalid profiles, and disabled mode. Actual six-capture aggregation also passed.

## Source-level attribution review

The measured image is the correctness-audited M3 control. It is not a minimal production PCG kernel. Source references below are in `wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl`.

- Of 181 scalar collectives, 128 are pHp/residual/rho numerical reductions in the present algorithm, 42 carry only direction-error flags, and one carries only input-validation flags. The remaining ten are initialization, seven reliable-residual refreshes, final residual/QEq sums, and charge validation.
- Thus 43 calls are explicitly flag-only. Their eventual measured duration is an implementation cost, not an irreducible PCG communication requirement. See lines 1186–1190 and 1535–1539.
- Category 6 contains diagonal and indexed sparse arithmetic (308–320). The old Ap trace writes are outside that category (844–847).
- Category 2 combines zeroing 210 gather lanes, owner insertion, and p/active trace writes (617–644). Category 4 zeroes 210 lanes and inserts two x values (323–330).
- Category 0 mixes callback/control work, pHp preparation, timestamp recording, path counters, and Ap trace writes. It cannot be labeled wholly as audit overhead.
- The 52 vector gathers clear 10,920 lanes per PE in source code. The 181 scalar collectives clear 2,896 scalar-buffer slots per PE, including unused slots. These are source-level store counts, not cycle estimates.
- Trace-array initialization precedes the original whole-solve timestamp. Host scientific oracles are outside the device interval.

If safety/trace overhead proves important, a production-mode comparison needs an explicit revised check policy and unchanged independently verified numerical outcomes. No hypothetical removal is counted as a measured speedup.

## First-three preview and transport interruption

The original, OFF and ON captures passed the original scientific validator. Retrieved raw arrays are bitwise equal for every compared scientific field. OFF has exactly the original 1,196,301-cycle envelope. ON has 1,235,313 cycles, a 3.2611% increase. The local preliminary analyzer verified all 753 event records on every PE, exact p-gather timestamp correspondence, and additive duration accounting.

First instrumented profile (repeat pending): sparse arithmetic 6.57%; p/x gather preparation 27.14%; vector-gather intervals 25.02%; scalar-collective intervals 27.23%. The remaining 14.03% covers checked vector/residual work, setup, control, and charge validation. These shares describe the instrumented correctness-audited solver, not an uninstrumented production solver or pure network traffic.

The first SSH session was recorded as logged out at 14:34:28 UTC while capture 2 continued. The third capture completed and saved validated evidence; its parent controller disappeared without writing the capture-2 command record or starting capture 3. The local SSH client remained stale. The precise connection-close cause is not established. This is not a scientific failure or a measured solver timeout.

The completed first three captures were retrieved read-only to `evidence-v1-first3` (40 verified files; archive SHA-256 `efe2128b20f7e12f8d92e6e8a7f2208b41211047ef9411a654e7b83fe0417912`). No completed run was retried.

Only the three previously planned, unstarted repeats are now driven by the fresh `repeat-control-v1` directory, with file-backed output and a detached process. The controller verifies all packaged files, all first-three raw hashes, and all original compiled-tree hashes before launching. It invokes the unchanged capture driver for 3-on, 4-off, and 5-original, each at most once and with the existing 900-second subprocess limit. Its source SHA-256 is `64210d458f938201083a586e8d831fef92a9c67f00d5b871987363bb3d5c01ef`.

Independent raw recomputation confirmed the first-three fractions and bitwise scientific parity. Across PEs, local SpMV cycles and scalar-collective interval cycles are almost perfectly negatively correlated. Shorter-row PEs spend more time in collective intervals. Those intervals therefore include waiting for slower ranks; the 27.23% scalar share cannot be treated as pure network cost.

Likewise, 6.57% is a summed-PE local-arithmetic fraction, not a hard Amdahl ceiling on wall-clock improvement from SpMV changes. Faster slow-rank arithmetic can reduce other ranks' waiting. Gather preparation is almost uniform across PEs, making it a particularly clear first implementation target. Any speedup remains to be measured.

### Resume / completion commands

The detached remote controller PID was 3942 at launch. Read `repeat-control-v1/launcher.log` and `completed.json` to determine completion; do not relaunch it or rerun existing captures. The stale local SSH session 88273 was closed after confirming its remote campaign had ended; its local client exit is not the remote scientific exit status.

After the three repeats finish, retrieve all evidence with `python -B profiling_20260905/retrieve.py --version v1`. This creates exclusive `evidence-v1` and leaves the first-three snapshot intact. Then run `python -B profiling_20260905/analyze_profile.py --root profiling_20260905/evidence-v1 --output profiling_20260905/analysis-v1`. Only after it passes should `plot_profile.py --analysis profiling_20260905/analysis-v1 --output profiling_20260905/figures-v1` be run and the exported PNG inspected.

## Offline partition audit

`partition-audit-v1` contains a graph-only audit with exact source-edge reconstruction and independent edge-list verification. Identity and symmetric RCM ordering were compared at 105/35/21/15/7 PEs. At 35 PEs RCM increases aggregate remote-x demand 1,643 to 1,665, while reducing its maximum 84 to 72. At 21 PEs the aggregate falls 1,128 to 1,082. No cycle prediction or best-runtime claim follows. Multiple rows per PE creates local off-diagonal work while reducing available concurrency.

## Completed profile handoff

All evidence was retrieved to `evidence-v1`, preserving the earlier partial snapshot. The complete retrieval contains 66 hash-verified files; archive SHA-256 `65b8f11634f9c76a44864039a9d38fb553bae92cab8de744a0c8db0de1256d27`. `analysis-v1/analysis.json` contains the validated results. `figures-v1/phase_profile.png` and SVG were rendered and visually inspected: labels, zero-based bars, instrumented PE-time denominator, focused heatmap scale, and caveats are visible without clipping.

The separate `analysis-v1/recheck_local_science.py` reran all six original scientific acceptance checks using the hash-verified local frozen package; `local_science_recheck.json` records success. Four host FP64-reference-derived diagnostics differ from the remote environment at rounding scale (maximum 6.16e-15), while all acceptance gates and raw-array/iteration/timing manifests agree. This is independent repetition of the existing validator, not an independently implemented second validator. The earlier analysis file was preserved.

On the user's follow-up to continue, a separate `zero_fill_v1` experiment was implemented. It compares only local scalar-loop clearing versus synchronous vector fills, retaining all science, guards, trace writes and communication calls. See that directory's README for exact package provenance, current state, and no-clobber retrieval/analysis commands. It is a baseline implementation optimization; no new algorithm or publication claim follows from the source change.

## Completed buffer-clear optimization

The six-capture ablation completed on 2026-09-05, with two fresh-process repeats per arm. Original control: 1,196,301 cycles twice; vector210: 870,085 twice; vector210 plus collective16: 781,717 twice. The selected candidate reduces the measured full-solver envelope by 414,584 cycles, or 34.655492%, giving 1.5303505x speedup over this baseline.

`zero_fill_v1/analysis-v1/analysis.json` passed all six original host scientific gates, exact parity of all 15 non-timing fields, package/input/source/build identity, and common-origin timing repeatability. These are Fabric Simulator results for CHO105 frame zero with the added phase profiler disabled; the existing timed audit/trace work remains.

The first controller stopped before capture 3 because it incorrectly compared a post-runtime whole-build directory with its pre-runtime hash. Read-only reconciliation showed exactly three identical SDK-generated support ELFs in each arm; excluding those three from hashing reconstructed every original compiled-tree hash. No original file had changed. The failure record and initial 420-file partial snapshot are preserved. A fresh reviewed controller ran only the three unstarted repeats; no completed capture was rerun.

The final snapshot `zero_fill_v1/evidence-complete-v1` contains 447 hash-verified files, archive SHA-256 `f10b44d1f69e73ca35ac8a5d2fac5f84f0d072434c3dda4a8e7991a11aa5fdda`. The final PNG/SVG is in `zero_fill_v1/figures-v1` and was visually inspected. No original source or presentation version was modified.

Critical consequence: both old communication paths share the optimized helper functions, but only `solve_control` was measured here. A fair optimized control/exact comparison is the next bounded test; the old ranking cannot be carried forward. This engineering gain strengthens the baseline. It does not supply publication novelty or remove the full-vector replication problem.

`MULTIROW_DESIGN_REVIEW.md` specifies a subsequent 35-PE, three-row control and same-ownership halo. It explicitly accounts for changed FP32 scalar grouping and the small local-work fraction; neither bitwise historical iteration parity nor an overlap speedup is assumed. No such multirow runtime has been executed.

## Completed optimized legacy path comparison

On the next user request to continue, `matched_paths_v1` compared the two legacy M3 Gate C entrypoints in a byte-identical copy of the qualified `allbuffers` image. Four fresh runtime processes ran control/exact/exact/control in `/home/ubuntu/qeq-matched-paths-20260905-v1`. No compilation, retry, cleanup or physical hardware execution occurred. Prior evidence and sources remained unchanged.

Both controls reproduced 781,717 cycles. Both exact captures measured 822,868 cycles. Exact therefore takes 41,151 more cycles, +5.264181% with the control denominator. All four original scientific gates, both strict mode-pair gates, 14-field shared science parity, expected mode audits, stopping/refresh stats and common-origin repeat timing checks passed in the local analyzer. The 43 nested p-gather envelopes were 5,933 cycles each for control and 6,879 each for exact. These intervals are partial scheduling/communication diagnostics, not pure network measurements.

The fresh package contains 282 files and the qualified 126-file build. Package manifest SHA-256: `6d58216f8d7a7dab458471b58d2a13328d840591781c4d8f1f9c6460da763b1f`; archive SHA-256: `726b856dcc6ebc1538881615e00105787d7718c35499db608c89b1f0ac9c6944`. The final 168-file evidence snapshot is `matched_paths_v1/evidence-v1`, archive SHA-256 `2cf86a9774f3d62d484be1d81b155a1e9eec6a165fe4474c91b0de40c81f46f5`. All retrieved file hashes passed. The controller completed without a failure record; the full analysis is in `matched_paths_v1/analysis-v1`.

This is a negative result for switching to the tested legacy exact path after the shared local optimization. It is not a test of every later split/batched/co-packed path and does not refute sparse halo designs. The optimized control remains the reference for subsequent architecture work.

In parallel, new host-only code in `multirow_v1` implemented identity ownership for one and three rows per PE, ELL/state and trace reshaping, physical PE timestamp packing, and source-grounded COL_MAJOR wire ordering. All 11 offline tests pass, including exact reconstruction of all six frozen input fields and equality with the qualified campaign's actual input hashes. The module performs no I/O or solver arithmetic. No multirow H2D/D2H, CSL kernel, convergence result, halo or runtime timing is claimed.

## Completed multirow device probe and numerical gate finding

On the next continuation, fresh control-only source in `multirow_v1/device_v1` implemented one or three rows per PE. It removes the legacy exact route and retains the 210-word full gather, frozen row arithmetic, PCG rules and chemistry limits. All 28 offline checks passed (11 packing, 12 reference, 5 mock-driver), followed by a separate complete source review.

The new namespace `/home/ubuntu/qeq-multirow-device-20260905-v1` compiled R1/15-by-7 and R3/7-by-5 and executed one transfer/gather/SpMV/dot probe per geometry. All four commands completed without retry. The driver could invoke only `probe_spmv`; no full PCG solve or physical hardware execution occurred. The 147-file package archive SHA-256 is `9682317c5489aa3e32c4acd72423891cc3c12b4b629e375c6a1bcb2f7b0f60a3`.

Both probes preserved all seven uploaded arrays bitwise, including predictor negative zeros before launch. Row identities and all global-vector lanes passed. Ap exactly matches the ordered FP32 host calculation and is bitwise equal across geometries. The scalar dot changes as predicted by FP32 grouping: first RHS 28,773,564 versus 28,773,566; second 7,193,391 versus 7,193,391.5. This is a diagnostic-vector result, not a chemical solve or speedup.

The 224-file retrieval is preserved in `multirow_v1/device_v1/evidence-v1`, archive SHA-256 `50ab86d79ed1405373a68f6ce91cdf329e883d426018ac4f6afa452c4d12964e`. The local analyzer revalidated raw probes, exact inputs, compiled-file preservation and low-address ELF sections. Maximum section end is 26,336 bytes for R1 and 37,600 for R3; this is not a stack bound.

The topology-aware host solver predicts 43 updates for R1 and 44 for R3 at the existing rtol=1e-5. Both pass the auxiliary residual criterion, but R3 fails the unchanged scaled KKT gate (5.523302872e-6 > 5e-6). R1 still passes every chemistry gate. The authoritative failure and raw host trajectories are preserved in `host-numerics-v1.json/.npz`. FP64 charge/lambda reconstruction does not repair the failure; auxiliary residuals dominate it. The original-tolerance full device comparison remains paused, and no new speedup is claimed. A separate, small host-only pilot tests the same stricter rtol values on both geometries without relaxing chemistry acceptance.

The four-case host pilot completed: common rtol=5e-6 gives 46 updates in both layouts and scaled KKT errors 1.9302601146e-6 / 1.8378976116e-6. Common rtol=1e-6 gives 54/55 updates and scaled KKT errors 2.6139071781e-7 / 4.1339475119e-7. All four pass every unchanged chemistry gate; root reapplied those gates to the preserved arrays without rerunning the solver. The next candidate is common rtol=5e-6, subject to a separate parameter-aware device qualification and repeated time-to-accuracy comparison. The frozen reference and deployed probe package were not modified to this setting. Equal iteration counts are not bitwise trajectory parity. Independent device-probe evidence review also passed and is recorded in `INDEPENDENT_RESULT_REVIEW.md`.

## Staged matched multirow full-solver campaign

On the next continuation, `multirow_v1/solve_v1` added a separate tighter-tolerance reference adapter, staged driver and raw-evidence analyzer. The original kernel, reference, datasets and compiled images remain unchanged. Nine new reference tests and 17 fake-SDK tests passed, the independent prelaunch review passed, and both packaged local preflights passed. The full-stage contract uses common rtol=5e-6 with every chemistry acceptance limit unchanged.

The 360-file package was deployed into `/home/ubuntu/qeq-multirow-solve-20260905-v1` (worker PID 10329), with archive SHA-256 `c3b584bcd475bdca12f54c30c2671aaff09df78b8c76bc26ce044cf2f368eede` and manifest SHA-256 `56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad`. The fixed order is diagnostic R1,R3 then full R1,R3,R3,R1. Both one-update captures passed before any full solve began. The first full R1 remote result passes all gates, reports 46 updates and 832,521 whole-solve cycles. This initial record precedes repeat completion and local raw retrieval; it is not yet a final R1/R3 comparison.

A post-freeze search including ignored paths found historical Gate-B one-update raw NPZs that an earlier search missed. The new helper's `raw_historical_one_update_npz_available:false` description is incorrect; its existing historical hash checks remain valid. An independent read-only check found all four historical raw captures match their ledger hashes and all 11 shared R1 one-update fields. Frozen files are preserved, with the correction documented separately in the new campaign README and final independent review.

### Completed matched multirow result

All six planned captures completed cleanly, without retry or compilation. The final snapshot `multirow_v1/solve_v1/evidence-v1` contains 281 hash-verified files; archive SHA-256 `8be27f275fe85033146cf81dd4adc823fa11b407311ce0621683a863466929be`. The packaged local analyzer passed all six numerical/timing gates, exact within-arm parity of 22 non-timing fields, complete image preservation and relative-time repeatability. Analysis SHA-256 is `9ef71c08c510a19a6d7460bd40fff04e7768a0f3b450ed0cc69316214c7245ba`.

R1 measured 832,521 cycles twice; R3 measured 988,488 twice. R3 therefore takes 155,967 more cycles, 18.734302% above the matched R1 denominator. Both geometries have stats `[46,45,46,0,0,0,6,7]` and pass every unchanged chemistry gate. Scaled KKT errors are 1.9302601146e-6 and 1.8378976116e-6. Cross-geometry charges differ by at most 1.9818544388e-6 elementary charge; equality across geometries was not presumed.

Every one of the 46 p-gather envelopes is 5,921 cycles for R1 and 3,372 for R3 (43.0502% shorter). The full solve is still slower with R3. These are partial launch-to-callback intervals, not a pure network measurement or a complete causal profile. The same iteration/refresh counts exclude a difference in those counts as the explanation; increased local work, changed grouping and topology remain coupled.

The separate `recheck_independent.py` uses no SDK or PCG solver. It reconciled all 282 archive members byte-for-byte, the six command/source/input/image bindings, numerical anchors, final charge stationarity with `math.fsum`, Python-integer U48 timing and repeats. Its exclusive output `analysis-v1/independent-recheck-v1.json` has SHA-256 `ee3b8a833df2a46e7275cb74b350cd7ef9f8c5b0d8939f51c14748c1580df619`. It also compared all four historical Gate-B raws directly against the new actual R1 diagnostic.

Decision: preserve the negative result and retain R1 as the faster control for this setting. R3 provides a correct multirow baseline; it is not a speedup or publication result. Next review should separate local work from collective/waiting costs and qualify a fair official SpMV baseline before expanding mapping variants. The previous 34.6555% buffer-fill gain remains valid in its own earlier campaign; it is not changed by this result. No subsequent remote capture is scheduled, and the VM has not been shut down.

## Matched multirow profile launched

On the next continuation, `multirow_v1/profile_v1` added a reversible, low-memory cumulative profiler, a separate driver and a raw-evidence analyzer. All 56 offline tests and independent source review passed. Packaged parent science and source identities were rechecked locally before deployment, without SDK import. Original files and presentation versions were preserved.

The fixed campaign has four builds and eight simulator captures, with R1/R3 profiler OFF/ON and two balanced-order repeats each. All 22 non-timing fields must remain bitwise identical to the same-geometry parent. The chemistry criteria and common tolerance remain unchanged. Predeclared interpretation gates separately bound OFF/original shift (1%), ON/OFF shift (5%) and change in cross-geometry slowdown (2 percentage points). A failed interpretation gate limits the diagnosis and does not authorize another campaign.

The new namespace is `/home/ubuntu/qeq-multirow-profile-20260905-v1`, launched on the already authorized VM with worker PID 12472. The 666-file package manifest SHA-256 is `4bd32615b53e5358672892e64b9a0c6eb69f7e42fa79dd98353d4de194627682`; archive SHA-256 is `3161e1d0686c5a4b50198c30b46418e39edba8c91a44a85d506e2ac4f0419924` (13,098,307 bytes). Four compiler commands succeeded. Maximum allocated low-address section ends are R1/OFF 26,800, R3/OFF 38,080, R3/ON 40,480 and R1/ON 31,920 bytes, with all PE inventories checked for fit and overlap. These are not stack bounds.

At this checkpoint, the first full capture is running. Its input echo and host/image/anchor preflight records exist; no new performance result has yet been accepted. No retry, cleanup or physical endpoint is included. The earlier statement that no further capture was scheduled describes the preceding checkpoint only.

### Completed multirow cumulative profile

All four compilations and eight captures completed with exit code zero and no retry. The 534-file evidence snapshot is preserved under `multirow_v1/profile_v1/evidence-v1`; archive SHA-256 `0aeb4ff9b5c8b650e96385f1d6962a388964916a0f0e974684e70cb8b9554eba`. The packaged local analyzer and a separate SDK/solver-free rechecker passed all scientific-array parity, raw clocks/counters, source/build/transfer bindings and repeatability checks. The main analyzer also reran the unchanged chemistry/PCG oracles and ELF memory checks. All raw and profile NPZ files repeat byte-for-byte within their arms.

Both repeats give R1/OFF 832,520, R3/OFF 988,498, R1/ON 993,088 and R3/ON 1,177,621 cycles. OFF/original changes are -1/+10 cycles. ON/OFF overhead is 19.28698%/19.13236%, exceeding the predeclared 5% interpretation limit for both geometries. The cross-geometry slowdown shifts only 0.15391 percentage points and passes its separate gate. Overall assessment is **diagnostic-limited**, not a failed scientific solve and not a new speedup. No constant overhead was subtracted, and ON phase shares were not assigned to OFF totals.

`analysis-v1/analysis.json` SHA-256 is `a4ff209dd53cb7da79d1b1fbd5d53cf52ea5399be71ea3c175fe811ab80acf9c`; the independent raw recheck is `c81d6dc819a6225230af80eb47938282e6f81f98224ce4ee509888d314bd921c`. The latter imports only standard library and NumPy, passes 37 in-memory checks and explicitly does not rerun the chemistry oracle or reparse ELF memory.

A separate zero-new-instrumentation accounting uses the existing OFF P-gather traces. Mean local P-gather totals fall from 271,446 to 154,652 cycles (-43.0266%); the same-PE remainder rises from 561,053.99 to 833,836.63 (+48.6197%). These two regions add to each PE's local whole duration. Their means are distinct from the whole-solve envelope. The remainder includes all other arithmetic, collectives, preparation, checks, traces and waiting; it is not a SpMV-only or pure-communication measurement. This provides a robust broad explanation for why shorter P-gather intervals do not improve the full solve.

Static identity-layout slot counts also show that R3's mean local work triples, while its relative slot-load CV decreases slightly (0.3807 to 0.3642). It would be inaccurate to call its relative load imbalance worse. These counts do not establish a measured causal cost.

Next recommendation: a small SpMV-only raw-timestamp pilot (55 start/end pairs, 660 exported bytes/PE), moving duration arithmetic to the host and retaining correctness/overhead gates. No such follow-up was launched automatically. The current campaign is finished; the VM remains on. Original sources, evidence and presentation versions remain preserved.

## R3 raw SpMV pilot launched

On the next user continuation, `multirow_v1/spmv_profile_v1` implemented the separate R3-only raw-timestamp pilot. The original row arithmetic, collective ordering, 26-field core ABI, settings and chemistry gates remain unchanged. The 55 timestamp pairs use 660 bytes per PE, plus 16 bytes of metadata: 676 exported bytes in total. Duration arithmetic is host-only. Two fresh images and four captures are fixed in OFF/ON/ON/OFF order, with no retry, cleanup, broader sweep or physical endpoint.

All 62 offline tests and independent source review passed. The packaged local host oracle and 988,488-cycle historical R3 anchor were revalidated. One initial ad-hoc local check omitted an explicit data-root argument and failed before loading inputs; the reviewed driver and final analyzer already used the correct explicit path and required no edits. This did not affect the package or remote execution.

The new namespace `/home/ubuntu/qeq-spmv-profile-20260905-v1` launched worker PID 15933. Its 666-file package archive has 13,093,905 bytes and SHA-256 `c90d9644d1fe57afc6165aa61a5cb3c1fd304e12f57bde7bab8dbea74ac04261`; manifest SHA-256 `e91df5db3ae4d6a77dbc30ec88907d884b40a5b0a978a140ac20041b43c5562f`. At launch, compilation and runtime validation are pending. The interpretation limits remain absolute OFF/original <=1% and ON/OFF <=5%, separate from scientific correctness. No new speedup or SpMV share is claimed at this checkpoint.

### Completed R3 raw SpMV pilot

Both builds and all four scheduled captures completed successfully without retry. The 210-file evidence retrieval is preserved in `multirow_v1/spmv_profile_v1/evidence-v1`, archive SHA-256 `ec4a6c387fd76be7378bd11d0eaa912471e31c984026598d736b1d8283a41389`. The packaged local analyzer and separate SDK/solver-free raw-number rechecker both passed. The main analyzer additionally reapplied full chemistry/trajectory checks, exact source/input/command bindings and per-PE ELF memory qualification. Every new capture preserves all 22 non-timing parent fields bitwise and the same 46-update path. Raw/profile NPZ bytes repeat exactly within each arm.

OFF measures 988,499 cycles twice; ON measures 1,014,751 twice. OFF/original is +11 cycles (+0.001113%), and ON/OFF is +26,252 cycles (+2.655744%). Both predeclared interpretation gates pass, in contrast to the prior broader cumulative profiler's 19.132360% R3 overhead. This is a measurement-method improvement, not a new solver speedup. No timer-cost constant was subtracted.

The 55 local SpMV intervals average 292,023.29 cycles per PE, with mean PE-local share 28.778088% and range 15.365975–46.130445%. Vector communication lies outside the local row loop. The remainder contains other arithmetic, collectives, checks, recording and waiting. The rank with the longest local SpMV (23) differs from the last-finishing rank (0); neither that observation nor the mean share proves a causal critical path. R1 local SpMV attribution was not measured. Maximum allocated low-address ELF section ends are 38,336 bytes OFF and 37,664 ON, with fit/nonoverlap verified for all 35 PEs each; these are not stack bounds.

Main analysis SHA-256: `3d940f9778c41caada86f697153967150c77a9b4d3d79bd79b98ce3029bcec6e`. Independent recheck SHA-256: `3528a40d8e15f44004c1ee50eaa6c21312946cecc6f8959dd8982407785e9e99`. The independent checker passes 19 in-memory tests and independently recomputes raw integer clocks, parity, local fractions and overhead; it explicitly does not duplicate chemistry/ELF validation.

Decision: stop elaborating this profiler and use the bounded measurement to motivate a small controlled local-loop change, such as two-slot unrolling that preserves accumulation order. Whether the compiler already performs equivalent optimization remains unverified. The fair official SpMV baseline and larger genuine chemistry remain unresolved research requirements. No further remote experiment is scheduled here, no new publication claim is made, and the VM remains on. Prior sources, evidence and user presentation versions are preserved.

## R3 two-slot loop comparison launched, 2026-09-06

The next user continuation implemented a separate `multirow_v1/unroll2_v1` trial from the exact original control source. UNROLL2=0 retains the original inner ELL loop; UNROLL2=1 visits adjacent slots in ascending order with the same two FP32 accumulators and a one-slot odd tail. Original state, 26-field core ABI, timestamp sites, checks, full-vector gathers and solver/chemistry settings remain unchanged. There are no new profiling arrays. The scope is two fresh R3 images and four control/unroll2/unroll2/control simulator captures with no retry, cleanup or physical endpoint.

All 61 offline tests and the independent source review passed. The packaged host oracle and 988,488-cycle historical R3 parent passed local revalidation without SDK import. A read-only VM check confirmed completion of the preceding campaign, absence of its worker and the fresh namespace, and 9,142,824,960 free bytes.

The new namespace `/home/ubuntu/qeq-multirow-unroll2-20260906-v1` started worker PID 17386. The 664-file package archive has 13,085,969 bytes and SHA-256 `dbca1b45e067407ec2954bebb3880204a17284234c6bb6af37239e4d45d04fc0`; manifest SHA-256 `707ec8f26987f06bcc1e0af44bcc63e45a86f413b6bbb52e27f82c451d5de965`. Compilation, scientific runtime validation, timing repeats and final local analysis remain pending at this checkpoint. Primary metrics are full-solve latency reduction against fresh control and control/candidate speedup. Original-control drift is separately checked against the predeclared 1% limit. No favorable outcome is presumed.

### Completed R3 two-slot comparison

Both compilations and all four planned captures completed without retry or remote failure. The 204-file retrieved evidence snapshot is `multirow_v1/unroll2_v1/evidence-v1`, archive SHA-256 `f5cc6a359e8a652a4a8768cb895042d54813032f59d5a59d24548fa622f12241`. Fresh control is 988,488 cycles twice; unroll2 is 925,451 twice. This saves 63,037 whole-solve cycles, a 6.377113% latency reduction or 1.068115x speedup against fresh R3 control. The control raw files exactly reproduce the historical parent; candidate raw files repeat byte-for-byte.

All 22 non-timing scientific fields remain bitwise equal to the R3 parent, all unchanged chemistry gates pass, and all captures take 46 updates. Both 35-PE images pass ELF fit and nonoverlap checks, with maximum low-address section ends 37,600 / 36,544 bytes; these are not stack bounds. Original timing traces and checks remain enabled, with no new phase profiler.

The frozen packaged analyzer first stopped locally at exact cross-host science-report dictionary equality, before creating `analysis-v1`. Four derived FP64 rounded-KKT summaries differ by at most 8.88e-16 in absolute value, identically for historical and new reports. A separate reviewed `analyze_v2.py` retains every original scientific/timing gate while replacing that comparison with two exact complete-report checks against the respective historical host anchors. No floating tolerance or scientific threshold changed; no source, package or evidence was overwritten and no device operation was repeated. Seven correction self-tests pass. Premature dependent local recheck invocations found no completed analysis output and created no output; the final recheck ran after analysis completion.

The accepted `analysis-v2/analysis.json` SHA-256 is `60e2149a4f8b7b35825a471f1fc94b0edd4bbced334690e8b11cb321f1d3a854`; its correction provenance is recorded alongside it. A separate SDK/solver-free raw checker passes 17 self-tests and independently confirms 48-bit clocks, all 46 gather intervals per PE, 22-field parity, normalized repeats and exact speed ratios. Its result SHA-256 is `a478217661f263ce6f86293d3741a3667fb0829568eeb8543bb422756d2eb31c`; chemistry and ELF validation remain the main analyzer's responsibility.

Critical assessment: this is an actual simulator implementation gain, based on a standard local-loop optimization. It is insufficient on its own for a publication claim. The 35-PE candidate remains 11.162481% longer than historical matched R1's 832,521 cycles at 105 PEs. A narrow R1 transfer test is the next candidate; no additional campaign, unroll-factor sweep, geometry sweep, cleanup or physical run is scheduled. The official SDK baseline and genuinely larger chemistry are still unresolved. Existing sources, evidence and user presentation versions remain preserved; the VM remains on.

## Critical research-priority update, 2026-09-06

The user requested a fair expert reassessment of the gains, the professor's criticism, and the next steps. A new `CRITICAL_REASSESSMENT_2026-09-06.md` separates trustworthy simulator engineering results from external competitiveness, generalization and novelty. Its active priorities were added to the top of `NEXT_EXPERIMENTS.md`; every prior checkpoint remains preserved.

The main change is to demote another R1 unroll run from the default next experiment. A qualified equal-work official SDK SpMV comparison and genuine larger-data readiness address more consequential uncertainties. CHO105 frame zero is 4,239/11,025 nonzero (38.44898%). The 35-PE result is also interpreted as a latency/resource tradeoff: active-compute-PE-times-cycles is a descriptive proxy, not measured throughput, allocated-fabric efficiency or energy. The host finding that auxiliary residual acceptance can coexist with failed QEq KKT acceptance is retained as a useful time-to-accuracy lesson, without a novelty claim.

Three independent read-only reviews, a targeted primary-source recheck, and local ratio recomputation informed the revised stage gates. No solver run, VM connection, new compiler/simulator execution, data acquisition, cleanup or presentation modification occurred in this reassessment. Existing sealed abstract scheduler/CMPS research remains separate and was not activated or judged by these solver measurements.

## Official generic SDK SpMV host-input qualification, 2026-09-06

On the user's research continuation, `sdk_spmv_baseline_v1` implements the new local-first priority. The official `rel-sdk-2.10.0` reference is a release branch, not a tag; it resolves to commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`. Eleven public source/license files were retrieved into a new `vendor-v1` directory and authenticated by exact inventory, byte lengths, SHA-256 and Git blob identities. Its manifest SHA-256 is `e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3`. The ten selected benchmark blobs also match the existing checkout's different HEAD commit. Existing repositories and vendor source bytes were not modified.

The fixture authenticates the completed matched R1 capture, input echo, result and full parent analysis. It selects the first, middle and last recorded p-SpMV events (zero-based 0, 22, 45), retains both RHS columns including the last inactive positive-zero first column, and reproduces their original diagonal-first FP32 products bitwise. Independent FP64 row sums use exact FP32 input terms. No fresh PCG solve or parent full chemistry/ELF analysis was run; that provenance remains inherited from the authenticated completed campaign.

The adapter preserves all 4,253 stored coordinates: 105 diagonals plus 4,148 active union slots, including 14 numerical zeros. Frame-zero mathematical nnz remains 4,239. It invokes six AST-extracted authenticated host helper functions without importing the SDK or stock driver. Independent checks reconstruct coordinates and FP32 values from the SDK buffers and transport words; matrix, two-RHS vector, ownership and COL_MAJOR low-word integer layouts pass exact round trips. Synthetic malformed/zero/sign/ownership/source-mutation tests are implementation checks, not additional scientific cases.

All 44 local tests and a separate integration review pass. Review prompted a source-custody improvement: source bytes are captured before qualification, verified unchanged afterward and copied into exclusive source snapshots. The accepted fresh output is `sdk_spmv_baseline_v1/qualification-v1`; `qualification.json` SHA-256 is `ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0`. It binds the two NPZ artifacts, ten source/test/contract snapshots, upstream/parent identities and host versions. Existing output namespaces are rejected; no prior source, scientific evidence or user presentation was replaced.

Three consequential limits are now explicit. First, SDK 2D block ownership requires 102 of 105 input elements to change PE owner relative to R1, or 204 logical FP32 values for two RHS. These are mapping counts, not measured routed words or cycles. Output ownership already matches R1. Second, the actual partition has five empty blocks and the preserved SDK reverse `u16` loop/initialization raises an unresolved bounds concern; no compiler or runtime failure has been observed. Third, the 1,086-byte/PE official listed-array estimate is not compiled memory, stack or full PCG integration fit. The contract keeps numerical acceptance, repeated-call/zero-column correctness, compiled resources and matched timing as open pre-performance gates.

The parallel larger-chemistry readiness audit verifies four manifests but only two distinct payloads, CHO105 and smaller CHO17. A proposed one-system development pilot still needs scoped asset, chemistry/applicability, conditions, exporter, reference and resource decisions. The old acquisition registry and blocked cohort remain unchanged; no new chemistry assets were acquired or generated.

Critical assessment: this step removes a real ambiguity in the external comparison and produces reusable tested inputs. It is not a new speedup, chemistry result or publication contribution. Next, resolve the official source bounds concern and freeze correctness criteria, then implement the native component harness and separately the PCG-ready redistribution path. No SSH, VM operation, compiler, SDK runtime, simulator or physical hardware execution occurred. The prior VM shutdown request remains unverified pending AWS sign-in; the instance is not reported as stopped.

## SDK bounds candidate and correctness preparation, 2026-09-06

The user cancelled the immediate VM shutdown request and asked to continue. Work remained local in the new `sdk_spmv_baseline_v1/stage_b_v1`; no shutdown, SSH, compiler, SDK runtime, simulator or new PCG solve occurred. Notify the user when VM work is needed and when it finishes. The older shutdown-blocked notes remain historical, not an active stop request.

The source audit traced the five empty R1 blocks through the SDK receive/compute path: no matrix-occupancy guard bypasses the reverse cursor. Under the explicit unsigned-wrap host model, 17 blocks have a remote-path out-of-bounds witness; 25 have a witness when local computation is also assigned north. A checked-underflow model reports arithmetic failures, while an undocumented signed-guard hypothesis rescues those paths. These are conditional models, not failed runtime observations. The reviewed current public upstream source still has the same bytes. Exact compiler behavior remains unobserved.

A separately identified SDK-derived candidate replaces the negative-sentinel cursor with a nonnegative remaining count. Exactly two reversible regions in one PE source change; its arithmetic body and the other ten files remain byte-identical. Candidate PE SHA-256 is `906f802694dc6e7000a2d72b83406a964401edc426da59f83a8603ad4ccdbf3a`. It passes 210 actual block/local-branch checks and 1,792 exhaustive seven-column subset cases. This establishes the specific modeled bounds/order property, not asynchronous fabric or compiled correctness. The preserved official vendor and Stage-A qualification were reauthenticated unchanged.

The new numerical oracle computes exact rational dot products from FP32 inputs, with the a-priori `gamma_24 * sum(abs(H_ij*p_j))` bound derived from the inspected arithmetic depth. All three fixed input pairs pass the underflow-grid and conservative overflow certificates. Active signed zeros compare numerically; the inactive RHS requires positive-zero bits. Source exactly-once traversal, transfers, scheduling and target normal FP32 rounding remain external obligations. No SDK outputs were available or used to select or enlarge the bound. Historical ELL output checks are explicitly labeled host regressions, not vendor results.

The host protocol defines eight blocking scalar calls in a single externally managed session: early RHS0/1, middle RHS0/1, late RHS0/1, and early RHS0/1 again. Matrix upload and finite output-sentinel initialization occur once, with no per-call clearing or retry. Raw captures precede validation; malformed/nonfinite/echo failure stops immediately, and finite numerical acceptance is checked after each two-RHS pair. Independent review found two defensive-copy gaps involving backend download destinations and capture callbacks; both were reproduced in isolated mocks, corrected and regression-tested. No preserved input was modified. Durable capture storage and the real simulator lifecycle/adapter remain next-step implementation work.

A separate host-only U48 decoder now reconstructs Python-integer clocks, applies the pinned reference convention, handles a bounded wrap and distinguishes local durations from the rectangle envelope. Review caught an all-zero timestamp case that could manufacture an envelope from propagation offsets; zero/mixed-zero intervals now fail. Tests use synthetic clocks only, and the correctness protocol reads no timing exports. A future timing measurement still needs provenance, a bounded acquisition window, matched boundaries and an overhead check.

All 60 Stage-B tests pass, as do the unchanged 44 Stage-A tests. Independent bounds, numerical and harness reviews pass, with the source/device limitations retained. Local documentation links resolve. Critical assessment: this produces a concrete source correction candidate and reusable correctness machinery; it is neither a new solver speedup nor a publication contribution. The next bounded implementation is the simulator-only adapter and exclusive per-call persistence, followed by compiler/resource/arithmetic qualification and a native correctness run before any performance comparison. PCG-ready redistribution and genuinely larger chemistry remain unresolved.

After independent integration review, the fresh local `stage_b_v1/preparation-v1` snapshot was written and all 35 files reverified. `preparation.json` SHA-256 is `b85c42855ae6aafa0d0de2a58df31dd8e624581f43b7d0d6b6a21a1ee06b2c1c`. It preserves eleven candidate source/license files, five source-model/oracle/plan JSON artifacts and eighteen Stage-B source/test/review snapshots, plus the final manifest. No existing preparation or evidence namespace was overwritten. Its status explicitly records zero scalar runtime calls, no performance result and an open runtime gate.

## SDK-derived Stage-C compiler qualification, 2026-09-08

The user restarted the VM at public IP `13.48.56.68` and requested the next implementation work plus an end-of-day shutdown reminder. A read-only probe authenticated the expected host and pinned SDK launchers/container, found approximately 9.25 GB free disk and no matching experiment process, and confirmed the new namespace was absent. A one-time thread reminder was scheduled for 22:00 Europe/Istanbul, with no VM mutation or execution authorized by the reminder itself.

The new `sdk_spmv_baseline_v1/stage_c_v1` implements the real simulator-only adapter, one-session lifecycle, blocking allowlisted transfers, poisoned download buffers, exclusive per-transfer/group raw captures, indexed numerical-pair reports, and bounded one-compile/one-session controller. Independent review caught and corrected incomplete group-capture preservation, post-inventory failure accounting and timeout descendant cleanup before package freeze. All 48 source/adapter/runtime tests passed locally. Sixteen additional mocked transport tests subsequently passed outside the frozen package.

Source review identified WSE3 memcpy input queue 1 conflicting with the official example's SpMV input queue. An explicit new port removes unused synchronization and moves that input to freed queue 5, with 16 reversible kernel/layout edits. The full SpMV PE remains exact Stage B, including arithmetic and its prior two-region bounds correction. This is a disclosed SDK-derived candidate, not an unmodified vendor baseline. Output-DSD/queue lowering remained an explicit compile gate.

The 74-file package revalidated frozen inputs/oracles and was deployed once at 17:56:33 UTC to `/home/ubuntu/qeq-sdk-native-correctness-20260908-v1`. Archive SHA-256 is `94afc29f1b6a435eaf1559c88863843271a8b04136f219473a72b708f27823f0`; manifest SHA-256 is `bca02be2a8ddb532ba1449eafe2999160858e901b7ad46c176820bcbf5e3b66a`. The sole compiler invocation exited 250 after 128 output-DSD `fabric_color` deprecation warnings and an internal MLIR `Attribute::cast<StringAttr>` assertion. No compiler/resource acceptance, cs_python invocation, simulator session, scalar SpMV output, scientific timing or physical run followed. No retry was made.

The worker was absent at the post-run check. All 81 retrieved evidence files were hash-verified into exclusive `stage_c_v1/evidence-v1`; archive SHA-256 is `e53e33a16319314f328f8395c3be19324787fab1ba7d708a6f204dfe23a2b3fd`. Existing sources, data, evidence and user presentation versions remain preserved. The exact assertion cause is unproven; the leading source-level issue is the incomplete WSE3 output-queue/color port. Next is a bounded local API/microthread/phase-reset review before any separately versioned correction and new compile.

Critical assessment: this is a concrete compatibility failure and reusable tested harness, with no new speedup or publication contribution. It does not establish SDK algorithm failure or comparative advantage. The VM is still on, but this experiment is finished and the next source review needs no running VM; the user should be told it can be stopped while local work proceeds.

## Stage-C v2 and compiler-flag isolation, 2026-09-08

On the user's continuation, a new `sdk_spmv_baseline_v1/stage_c_v2` preserved the entire v1 package/evidence and changed only the separately generated source and revision tooling. Four fixed directional output queues replace the old two shared output queues; all eighteen horizontal fabric DSR loads explicitly retain send microthreads 2/3. Independent review additionally found that the original transmission-done flags become true before final switch-reset callbacks. Two reset-complete flags and a one-shot reduction latch now gate shared send-context reuse. This is a source-level interleaving concern, not an observed device race. All 37 source replacements are reversible; FP32 arithmetic, routing setup, matrix data, numerical policy, exports and the five runtime files remain unchanged.

All 34 new local tests passed: sixteen port/control tests, twelve complete mocked raw-analyzer tests, and six authenticated-reuse/target tests. The phase model covers 1,260 valid completion orders and repeated initialization; it does not simulate the fabric. The raw analyzer's success path was exercised on historical-array mock responses and semantic corruptions were rejected after temporary checksum repair. No mock is reported as device evidence.

A read-only probe authenticated the current VM/SDK and new namespace. The 76-file package, archive SHA-256 `61ea305ce5679e2c7a0a0973108db938e7326982f7b315a70e69544894ccfc4a` and manifest SHA-256 `991046bd44e89ddd3a794db22f09143b0c5b8a810d99efeeda6912f14a9c1b36`, was deployed once at 18:48:12 UTC. The compiler again exited 250 at the same generic StringAttr assertion, this time with no color warnings. No simulator call followed. All 83 evidence files were retrieved; archive SHA-256 is `860cc280a80cc2e4c719c06440648758040f4292968e6b1e7fb4600bef4622cd`. Removing the deprecated-color usage was therefore insufficient to resolve the assertion.

The next action was a distinct, announced compiler-only diagnostic rather than another speculative source port. It copied the exact eleven v2 source/license files to `/home/ubuntu/qeq-sdk-compiler-diagnostic-20260908-v1` and removed only `--out-routes` from the authenticated compiler arguments, apart from necessary fresh source/output paths. A conditional second compile of the exact public topic-15 WSE3 example was prepared, with no runtime script permitted. The first diagnostic compile returned exit 0, so the canary was not compiled. Only one diagnostic compiler invocation occurred and zero SDK runtime calls occurred. The 59-file evidence snapshot has archive SHA-256 `6a6ca12cd0132b865ebc4ea4a7906e6467ecebbbbd8eef1b2728a5b7099a9b41`; exact source and command-difference checks pass in `compiler_diagnostic_v1/analysis.json`.

This is evidence of a source/diagnostic-flag interaction in the fixed SDK, not proof of the internal failing compiler pass or a globally broken flag. Prior custom kernels used `--out-routes` successfully. The successful build emits twenty compute ELF files plus RPC metadata, exposing an invalid inherited assumption that compiler filenames directly enumerate 105 PE coordinates. A first local diagnostic analysis stopped at that assumption before writing any result; the corrected compiler-only report inventories files observationally and leaves placement qualification open. No runtime/scientific acceptance threshold was changed or bypassed.

The immediate next gate is to validate grouped ELF placement and allocated-section bounds, then adapt the runtime qualification to the actual compiler image structure and successful no-routes configuration. The current turn produces a working compile and a useful diagnosis, not a new numerical result, speedup or publication contribution. All scientific input, preserved versions, user presentation files and failed evidence remain intact. Remote diagnostic work has completed; remaining inspection is local and the VM can be stopped by the user.

The subsequent independent ELF review passed low-address allocated-section non-overlap and the 48 KiB bound for all twenty stored images, with maximum section end 16,496 bytes, maximum `.text` 13,328 bytes and maximum `.bss` 1,706 bytes. This is not a dynamic stack bound. PT_LOAD headers contain 105 disjoint destination tokens with matching seventeen-segment templates within each shared image. Interpreting `p_paddr >> 40` as a linear destination gives exactly `y*22+x` for physical x=4..18 and y=1..7. The byte pattern is verified; the coordinate-decoder meaning is inferred rather than sourced from an authoritative ELF-format specification, so placement/runtime qualification remains open. The new `compiler_diagnostic_v1/MEMORY_REVIEW.json` SHA-256 is `ec55b15d251acfbf9a4beff53e444025fd6c9f3642459f53b322d1c0667d5310`. Existing evidence was not changed.
