# Current experiment state — 11 September 2026

Latest completed unit: [Genuine twenty-frame source window](temporal_source_v1/RESULT.md). See the final closure below. Earlier completed unit: [Kahan full-solver control](kahan_solver_v1/RESULT.md).

- One new local candidate and one independent saved-trace audit passed.
- R1_1000 water3000: Kahan55updates /6checkpoints /5restarts /61H products /596FP32 scalar reductions.
- Max charge error3.1809986667e-7 e, true residual4.0809145556e-7, scaled neutrality2.0298905882e-9 pass current common quality gates. Old absolute neutrality1e-10 e still fails.
- Prior accepted controls: pairwise59updates /7checks; blocked58updates /7checks. Kahan has fewer solver events and much more checkpoint arithmetic. No device speedup or algorithmic novelty established.
- Independent audit SHA2569076f0ad3439788305fee56357b2d7701adafd1183a982805372d26ef2343b8b. Full trace and exact prefix through update16 verified.
- No VM connection this turn. User reports VM on at last known13.48.56.68 with crbrs.pem. Never infer a connection succeeded from that report. No shutdown authorized by this latest instruction.
- No active candidate/audit or recurring48-hour campaign. Prior report and presentation versions untouched.

## Next useful work

Prepare a bounded output-only source window capture for the genuine R1 MD lineage: history997--1000 and evaluation1001--1016. Do not treat a dump restart or late fix insertion as genuine history. The existing exporter writes~56.3MB every invocation and cannot be run unchanged through1016 without~57GB output. It requires a timestep output gate, with exact stock/source behavior preserved. Existing validator assumes timestep0/zero history; adapt the relevant checks explicitly before using later frames.

After source qualification, first measure ordinary previous-charge/history-predicted warm-start control at fixed quality. Preserve candidate-owned histories and charge all accurate checkpoints. A matched-state anchored-increment screen and any native port come later if conventional warm starts leave a meaningful opportunity. No threshold tuning or free FP64 anchors.

The separate five remaining preselected cold-start samples are still pending and not replaced. Previous scientific/source history remains in ../continuation_research_20260910/STATE.md.

## Temporal source operation started

At 2026-09-11 10:34:04 UTC, the fresh temporal_source_v1 operation entered launch mode after a successful read-only VM probe and local source/transport reviews. One execution SSH process is active until its launch-v1/result.json establishes termination. Do not launch this namespace again. The running command's tool session is65903 in this turn.

Frozen runner fc0bed347ffe081944835dd50a3d408690272617569d8977a166088bdbee956b; launcher909c0938e25a0e7d07b003675fd334b034e778f168a2ceb15e3c5087bc43569a. Remote namespace /home/ubuntu/qeq-temporal-source-20260911-v1. Scope: fresh pinned-source exporter build, then matched stock/exporter continuous1016-step R1 source runs, retaining operators/history997--1016. No candidate sequence or reference solve. See temporal_source_v1/PLAN.md and prepared/seal.json.

The launcher buffers small remote stderr messages until EOF; an empty local stderr file during execution does not locate the remote stage or prove a stall. Preserve any partial capture and do not infer remote termination from local transport failure. Expected scientific/output time is roughly7--10minutes plus a fresh build and transfer; wall limits and disk guards are fixed in the plan.

History/observable audit preparation is complete and synthetic-tested under temporal_source_v1/review. Full20-frame sparse-source validation is being prepared under temporal_source_v1/validation, with no actual saved-window parsing yet. Both require successful source retrieval first. No old result, source tree, binary, report or presentation was intentionally changed.

## Temporal source operation closed; sparse validation correction in progress

The historical active-session entry above is superseded. Session65903 finished: execution SSH exit0, known termination, all79files retrieved and verified. Both continuous source runs and the fresh build terminated normally. There is no active source job from this operation and no source retry. Three connections occurred: read-only preflight, one source execution/transfer and one read-only status diagnostic.

All20 genuine histories and19links passed the independent audit; all120,000 predictors matched exactly. The first full sparse qualification then stopped normally at frame999 after frames997/998passed. Its only failing gate was exact CSR support after zero elimination. A new read-only diagnostic isolated a matched raw pair with source coefficient1.1664405510134007e-14 versus independent0, below the unchanged2e-12 tolerance. No raw interaction was missing. Preserve the v1 FAIL; it is not a full-window PASS.

A narrowly corrected storage-equivalence validator is being prepared in fresh temporal_source_v1/validation_v2. No candidate warm-start sequence or new H32reference exists yet. See temporal_source_v1/RESULT.md and NEXT_EXPERIMENT.md. The next local-only work does not need the VM; do not shut it down automatically. Last observed VM free space was about1.018GB; do not clean up preserved files.

Revision2 was subsequently reviewed and launched once locally (tool session7544). Driver5e8029d7588be0b8d9a82017d6450e69fe8d7c9565dd8ca6b63a775af481f54f; plan6ea585bde691ff29fb2cee549f2ebef60a3554557c6c484ad52f065f82a05717; sparse libraryd058f9d17c8dff3a0838a5812747526aa53830ab4d9559b6b112498a9e30fe73. Twelve author tests and five independent root test groups passed. The first9frames997–1005passed at the latest progress read. Completion requires validation_v2/launch-v1/result.json, all20frame verdicts, and no final_resource_failure.json. Do not launch these output directories again.

## Latest closure: all20 source frames qualified

Session7544 terminated normally with exit0 and outer PASS (249.4674723wall /237.890625CPU seconds). All20frames997–1016passed complete raw-pair, matrix-value, source-residual, charge and history checks. Source/output inventories and code/plan/lineage identities passed final checks. No final_resource_failure.json exists. ResultSHA ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32; outerreceiptSHA302b6124090ef9b5d8b829932bf24781a7a452a29d8084d182b2b9250e8c90f5.

The v1failure remains preserved. Five frames had a zero-storage mismatch fully explained by matched raw coefficients within the original2e-12 tolerance; no source coefficient or scientific threshold changed. V2used100validatorH applications; v1used15; the isolated-pair diagnostic used0. These counts are validation overhead, not solver work.

No source/candidate/qualification process from this turn remains active. No candidate warm-start sequence, new H32reference, Cerebras simulator run, physical execution, shutdown or cleanup occurred. The VM source jobs are complete; following saved-data experiments are local and the VM can be stopped by the user if unused elsewhere. Do not open another connection just to repeat this status.

Next: implement the bounded candidate-owned previous-charge control described in temporal_source_v1/NEXT_EXPERIMENT.md and prepare independent represented-H32 references. Use all20frames, pay997–1000bootstrap, score1001–1016, pay initial Kahan checks and retain common output-quality gates. This is a standard-control test, not a novel method. A positive architecture claim still requires stronger dual-history baselines, wider workloads and native accepted-solve costs. Remaining five cold-start samples remain pending and have not been silently replaced.

## Warm-start control preparation started

Following the next user continuation, fresh work is under warm_start_v1: inputs owns20 represented-H32 bundles and separate cross-checked references; candidate owns the explicit previous-charge initialization; review owns independent reference/trace checks. Root PLAN.md fixes the question,20-frame accounting and quality thresholds. No actual new reference or candidate has launched at this preparation entry. Root five analytical initialization tests passed once; all real-data stages still require source review before their single bounded invocation. No VM connection is needed or planned.

Root subsequently launched the one actual20-frame input/reference preparation (tool session60780) using inputs/generate_window.py SHAebe10ec3540f896e5ad9e70ab3d14fc034d29ce3f6ad8b6e5004266d8712fe20 and inputs/PLAN.md SHA83c8b26a7c98e441a0702f49bf8b99bd52ed5e65fa6d705e2ee8f69c0a791912. Eight synthetic/source groups passed before launch. Output is warm_start_v1/inputs/evidence-v1; outer receipt will be inputs/launch-v1/result.json. Do not launch that namespace again. Candidate is prepared/tested/root-reviewed but not yet launched at this entry.

## Warm-start candidate completed; independent audit pending

Reference preparation session60780 completed with PASS/known termination:116.5006033wall/111.421875CPU seconds,40LU factorizations,60scalarRHS solutions,80reference-validation H applications. All20 represented references passed. ResultSHA2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb; outerdc6cf0e3c7210dfe30d8baa8c43436e591c00af50df4fe5b0c0e33979b3bd6fe; isolatedsequenceSHA98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b.

Root then ran exactly one candidate sequence, session29769; it also terminated normally with outerPASS19.7307668wall/18.6875CPU seconds. All20frames returned by the unchanged online thresholds. Bootstrap997–1000 had53/44/43/44updates; evaluation1001had46updates/7checks,1002–1016had44updates/6checks each. Every check count includes the paidinitialH. These are online outcomes ONLY until the independent audit passes; no accepted-quality or speedup claim yet.

Candidate resultSHA321d96228316b2457ef3c05fb8c6e26bf0f907da25dd9d4ee0e5735d41f15477; outerb3506a82849a1985300896eaa387b9e9296b6acced8aaa1ff7c704d21487e92e. All attempted totals:890updates+121checks=1011H applications and9827FP32scalar reductions. Evaluation:706updates+97checks=803H applications/7803reductions. No actual candidate or reference process remains active. Independent saved-audit preparation under warm_start_v1/review is still pending final review/tests at this entry; no audit actual launched yet. NoVM connection.

## Latest closure: previous-charge sequence independently qualified

Root reviewed the prepared audit, verified its six source pins and plan/watchdog identities, and launched it once locally in fresh review/launch-v1 and review/evidence-v1 (session 88698). It terminated normally: outer PASS, exit 0, 13.5566605 wall / 13.03125 CPU seconds. Status PASS_INDEPENDENT_WARM_START_SAVED_AUDIT and scientific_gate_pass=true; all 20 complete traces and accepted endpoints passed, with no invalid predecessor or dependent continuation. No final resource-failure record exists. Root rechecked the returned and on-disk six audit source identities.

Audit result SHA-256 f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee; outer receipt 91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c. The audit used 1,212 audit-only H applications, zero factorizations, zero solves and zero candidate invocations.

Validated evaluation cost is 706 updates + 97 paid checks = 803 H applications, 7,803 logical FP32 scalar reductions, median 44 / worst 46 updates, no immediate initial-checkpoint acceptance. Complete sequence cost is 1,011 H applications including 208 for bootstrap. Full operation counts remain in the evidence; Kahan products and ordinary Krylov products have different arithmetic costs.

Worst all-frame true represented-system projected residual is 4.503574972770063e-7; max charge error 3.5902744865978775e-7 e; scaled neutrality 1.74344369058403e-8. All pass the unchanged current gates. The old absolute-neutrality 1e-10 e criterion passes at zero endpoints; maximum absolute charge sum is 2.5570392608642578e-5 e. Do not conflate the criteria or claim physical force accuracy.

See warm_start_v1/RESULT.md. No process from this local reference/candidate/audit unit remains active. No VM connection, simulator/compiler execution, cleanup, shutdown, report or presentation modification occurred in this continuation.

Updated next step: insert the bounded candidate-owned linear-q predictor control specified in warm_start_v1/NEXT_EXPERIMENT.md before the stronger dual s/t-history baseline. This one-mechanism test distinguishes ordinary predictor benefit from the late stopping tail without changing thresholds/restarts. It is prospective, not launched. The same-window cold sequence, competent dual-history baseline, wider workloads, native performance and five pending preselected cold-start samples are still outstanding. No algorithmic novelty or publishable performance improvement is established by this standard-control result.

## Linear charge control preparation

Following the next user continuation, fresh preparation is under linear_q_v1. Its root PLAN.md preserves all twenty frames, own-history-only startup/prediction, unchanged core/gates, paid bootstrap and full cost accounting. Candidate and independent audit are being adapted separately with small synthetic tests before root review. No actual linear-q candidate or audit has launched at this entry. Reuse the existing isolated input bundles and represented references; no VM connection or regeneration is planned.

## Latest closure: linear-q control qualified, modest work reduction

Root reviewed the minimal predictor/driver change, byte-identical core/models and independent predictor/audit changes. Six root predictor groups, ten candidate/driver groups, ten audit groups and two JSON comparison groups passed on tiny synthetic data. The actual candidate then ran once (session 14354), followed by the actual independent saved-output audit once (session 77439). Both terminated normally within their bounds; there are no active processes from this unit and no final resource-failure sidecars.

Candidate outer PASS: 17.8514438 wall / 17.4375 CPU seconds, exit 0. Candidate result SHA-256 423ad70aebe08d381b5f0437d0b5309a74c0f6e181a327f773f4fa5244dc6be1; outer c9731ddb8d9291e98921cedd028f75bb495dd396891a7d60ea96584401beb349. Driver 764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22 and predictor aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199 were frozen. The invocation bound candidate/PLAN.md ad682f222011e36d94582a79119c143433d50d198e86ebba032e098ea138e31b.

Audit outer PASS: 13.9214174 wall / 13.640625 CPU seconds. Audit result 66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0; outer 48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c. All twenty endpoints/complete traces and own-history ledgers passed, scientific_gate_pass=true, no invalid predecessor/dependent frame. Root verified all seven returned/current audit source pins. Audit performed 1,148 audit-only H applications, zero factorization/solve/candidate invocations. The audit-plan example's candidate-plan path was corrected before first audit launch to match the actual invocation; final audit-plan SHA e65e4a9ec24215e92bcc609a1fa001aaae2832afe8f03c5a7169a10b5732ff6b. No scientific setting changed.

JSON-only comparison passed once under a ten-second bound. Evaluation: 649 updates + 96 checks = 745 H products, versus 706 + 97 = 803 previously (7.2229% fewer). Reductions 7,803 -> 7,226; updates/frame 44–46 -> 39–41. Bootstrap costs 203 versus 208 H; all twenty costs 948 versus 1,011 H. Extra prediction pays 54,000 multiplies and 54,000 subtracts over all twenty, two FP32 history vectors (24,000 bytes), plus all recorded copies. H/reduction savings are not runtime savings.

All-frame maximum true represented residual 4.1650848397741733e-7, max charge error 4.0263622214098405e-7 e, scaled neutrality 2.957631331123757e-8 pass common gates. Old absolute neutrality <=1e-10 e passes zero endpoints; max absolute total charge 4.3392181396484375e-5 e. No physical force/global SPD or coupled-MD certificate. The matrices are prescribed by source MD; candidate charges never drive that trajectory.

See linear_q_v1/RESULT.md and comparison-v1.json (SHA 84baa32df6ba2af1e60fc8a58a8cad81fbc380637e19bdb70c8e865263671ed4). This is a modest benefit from a standard predictor, not a novel or publishable device result. Next priority is source-level preparation of the competent candidate-owned dual s/t-history baseline at matched final charge quality, per linear_q_v1/NEXT_EXPERIMENT.md. It has not launched. Broader workloads, no-periodic-restart mechanism tests, native costs and five outstanding preselected cold samples remain pending. No VM connection, new source/reference generation, compiler/simulator, physical execution, cleanup, shutdown, old report or presentation edits occurred.

## Source-derived two-auxiliary screen: candidate completed, audit pending

New work is under source_dual_history_v1. Root read the pinned stock C++ and actual temporal input; source semantics include sequential s/t, own four-slot histories with cubic s/quadratic t predictions, weighted recursive stopping1e-6 and actual maxiter400. The new model is explicitly rounded FP32 canonical CSR, not bitwise double LAMMPS. A separately paid neutral projection/Kahan final check does not change its auxiliary history or stopping. Common-check failures continue only as a source-derived diagnostic sequence and cannot become a quality-matched speedup denominator.

Fourteen tiny kernel groups and nine mocked2x2 driver groups passed, after review corrections for cap precedence, partial evidence, cap-path accounting and forced final resource sampling. Root reviewed the implementation and launched exactly one actual local sequence using driver4f755bf8a7c950996aad7cf9924b14dd6cdd540d9e5f0de4bc1ea275c5c68fef, kernel43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8 and PLAN62aa2872ce0b63bee4a5cefecc3998e21263d77301f5ded4ac96516f866b3d1d.

The candidate terminated normally in5.5042617 outer wall/5.1875 whole-child CPU seconds, rc0, no final resource-failure sidecar. Candidate result478812f8f9d754c1c3dd65dfcca703d74538d2ea41041f91a32898bbec5d4e49; outer164ed01ba18ba0fdda2819f8a3e7b6261c251fa2becc0a71429f8b4ed26c1d33. All20source pairs reached their auxiliary predicates; all20online charge checks failed. Candidate-only evaluation ledger:355updates+32initialH+16Kahanchecks=403H; bootstrap264+8+4=276H; total679H. These are unqualified work counts pending independent saved-trace/charge audit; no source/native performance claim. No new candidate process remains active. Audit implementation under review/ is being prepared; no actual audit has launched at this entry. NoVM/network/compiler/simulator or original report/presentation changes.

## Latest closure: standard auxiliary-history screen audited, charge gates fail

Root and an independent reviewer read the complete audit and pinned helpers; six tiny analytic/corruption groups passed. Root then launched one actual saved-output audit with audit.py06d0b563392f4f896f3f903dd9eaa65ca26342913e92fddd77243abe0c03f37a and audit-plan e060ff5a5f7a652f2d9bf8b738c4a59023c7c12dcee995ace936888ffc1401fa. Outer PASS/known termination/rc0,4.2489534wall/3.953125CPU; no resource-failure sidecar. Audit resultc274956f4643a9d16e8ce2da40968539b23c50d43f2bba9ac2eabfda31bed465; outer89ce10df75028dd661c8921a964803016bb78b1e717bdf9fddc4e12419c8e0fe. Root rechecked source identities after execution.

Status PASS_INDEPENDENT_SOURCE_DUAL_HISTORY_AUDIT, audit_correctness_pass=true, scientific_sequence_quality_pass=false. All20complete traces, owned histories and cost ledgers verify; all20raw/checked charge endpoints fail residual and charge-error gates. Scaled neutrality passes. The old absolute-neutrality1e-10 fails all endpoints. Audit H859=659traceCSR+20Kahan+80reference-equation+100endpoint-diagnostic; zero new factorizations/solves/candidate invocations.

Audited evaluation cost403H and966logical reductions is below qualified linear-q745H/7226reductions, but quality is not matched. Bootstrap276versus203H; full679versus948H. Evaluation checked eta9.301713116e-6–1.421962450e-5 and max charge error1.359830834e-5e exceed1e-6. Remaining auxiliary-residual component9.309606734e-6–1.421133835e-5 dominates reconstruction+neutral-projection1.627073551e-7–1.848167175e-7; FP64decomposition closure<=2.2431e-15relative. Both true weighted auxiliary targets pass17/20pairs (15/16evaluation); false recursive convergence alone does not explain all failures. Do not call this stock LAMMPS failure or novelty.

JSON-only comparison passed once; comparison-v1/comparison.json SHA bf1e111fcedf5fc93e31aa3ef78d4178f7b3484d920fa081c8b24c8946a46abc. See source_dual_history_v1/RESULT.md. Next: fresh fully paid auxiliary-seeded projected-correction control described in NEXT_EXPERIMENT.md, with source-owned histories and unchanged qualified core; no hybrid has run. It tests whether the standard seed's low work survives common final quality, not a new algorithm claim. Wider workloads, a reliable pure auxiliary comparator, native timings and five pending cold samples remain open. No process from this unit remains active; noVM/network/source-generation/compiler/simulator/report/presentation changes.

## Latest closure: auxiliary-seeded correction qualified, no substantial H saving

The preceding no-hybrid-run statement is superseded. Root reviewed the fresh aux_seeded_projection_v1 candidate and audit with an independent implementation reviewer. Ten synthetic candidate/driver groups and six independent analytic/corruption audit groups passed. Before the actual run, root corrected only uncompleted-step metadata and added a nonzero-correction synthetic test. Numerical auxiliary/core policies remain unchanged. Driver14b84545358c7575f3f2169171cad35c7663afea4ad1ce87ec1ea99ef6e54e66; PLANfb3709ee1890ea3429c4cf598b239c8039b7f29fd6399882a5f4b87d32ea4353.

One actual candidate completed normally: outer PASS, one terminated child, exit0, 8.41784129998996wall/7.28125CPU seconds. Candidate result1051ec7f5cd96f9015d6cf14beece02240e0f3f8bdcd9aa5114a30827ba6de29; outerf3b3dd2432f5d638bf7e44ac5e89d40ebe39d5e48209c923ba1df7baf8c6b756. One independent audit then completed normally: outer PASS,7.201323000015691wall/6.984375CPU seconds; result235a73ab2b973797e30fd3d70aea56fc7072c841a426b7d897886cbaee9b4368; outer7617dfb6955a027d1a2c5fa4769453f27bdaf5977d46566df7807c568854b51c. No final-resource failures. Auditcodeb1f7add59b7e5590c322b50d02d65310f436dda5f97fc6397444d2216c498392/plan c7daba64ea87f919c9943479597afbbf602fd5977c849d30e5a06858acb7703b.

All20 common endpoint gates, complete traces, own raw-s/t histories and dependent links passed. Worst eta4.371338122521489e-7, charge error4.1722958132872634e-7e, scaled neutrality8.664753959675874e-9. All raw seeds fail before correction; no initial checkpoint accepts immediately. The old absolute-neutrality1e-10e criterion fails all20 endpoints for both hybrid and linear-q. Audit-onlyH1283, zero new factorization/solver calls.

Evaluation hybrid734H versus linear745H (1.4765% fewer); bootstrap362vs203; full1096vs948 (15.6118% more). Logical reductions4133vs7226 evaluation (42.8038% fewer),5547vs9200 full (39.7065% fewer). The full-window composition changes by+181 ordinaryH,−33KahanH,−3653logical reductions; these are not native time or actual collective rounds. Hybrid history96KB versus linear24KB, plus paid prediction/reconstruction/copies. JSON-only comparison passed once, SHA51657463150bd09daeec467cf528f1af7e2bf52efe07439bce944e0e1b00ffab.

This is a conventional, accuracy-qualified cost tradeoff on an already inspected prescribed trajectory, not a winner, novel method, native speedup or coupled-MD certificate. See aux_seeded_projection_v1/RESULT.md and NEXT_EXPERIMENT.md. Next proposed discriminator is a bounded native accumulation-order/accurate-checkpoint/collective-cost feasibility gate before further CPU predictor variants; no such gate has launched. A reliable pure auxiliary comparator, broader held-out workloads, native accepted-solve timings and five earlier pending cold samples remain open. No process from this unit remains active. NoVM/network/source/reference-generation/compiler/simulator/physical run, cleanup, shutdown or user report/presentation change occurred.

## Native cost preparation: read-only VM check, disk gate fails

During the next user continuation, root and two independent reviewers inspected the existing native192 compensated kernel/layout/transport and the projected/auxiliary reduction dependencies. The native path has8x8 stationary24x24 blocks, three outputs/PE and a square transpose; it is not the full3000/40x25 mapping. Directional Neumaier one-word partials are not canonical-row Kahan. Old Neumaier timing cannot price current host checkpoint work.

The smallest proposed new gate is same-binary three scalar SUM calls versus one three-lane SUM call in the existing8x8 resource context, with exact per-lane replay/reset and matched clock checks. The checkpoint's two charge means and two gradient means remain dependent; only its final norm/charge/absolute-charge sums are mutually ready for packing. Current pPHp determines alpha, whereas pHp is an additional guard that can share a packet with sum(Hp). Both solver controls must receive competent packing; logical sums are not native collective counts.

Root performed exactly one read-only SSH preflight to the authorized13.48.56.68. It terminated normally after1.125s, rc0, identity/helper hash valid, prospective namespace absent. Captured2026-09-11T14:07:52.475062+00:00: availableRAM15,594,868,736B; diskfree1,017,683,968B below the retained1,073,741,824B minimum. resource_headroom_pass=false. No compile, simulator, packaged script, scientific runtime, remote write, cleanup or shutdown occurred; no process remains active. The image itself was type/size inspected, not rehashed.

Fresh local scope is native_reduction_packing_v1. See FEASIBILITY.md and preserved preflight-v1 evidence. The proposed native candidate is not yet implemented or launched. Additional VM free space requires user direction; do not lower the threshold, delete evidence or resize storage implicitly. Local design is recorded, old source/results/reports/presentations remain untouched. The next actual VM step needs fresh headroom verification after the user supplies space.

## Reduction-packing implementation ready; disk blocker resolved

The preceding not-implemented/disk-blocked statements are superseded. At the
user's explicit approval, exactly two previously locally archived generic-SpMV
remote stream copies were rehashed and removed. Available disk became
6,232,498,176B; all local evidence and other remote files were preserved. Details
and terminal evidence are in ../vm_storage_review_20260911/FINDINGS.md.

The new native_reduction_packing_v1 implementation now compares three scalar
SUMs with one three-lane SUM, ten fixed calls in one8x8 binary. Seven source,
seven host, nine initial independent oracle and nineteen transport/ELF test
groups passed, with an additional independent frozen-fixture qualification.
Root and independent reviewers read source/driver/transport; no blocking issue.
Package63,537B SHA f0bf99986358df912d12fa80c9d160279c9e93a48224cd10a0f96f8f03fd8a1f
is frozen with deadline2026-09-11T16:00:00Z. See native_reduction_packing_v1/LAUNCH_GATE.md.
The next invocation is one bounded compile and conditional simulator session;
do not reuse its namespace after launch. No full checkpoint or solver is being run.

## Latest closure: native reduction packing measured and independently audited

The proposed primitive completed. One execution SSH connection, one compile and
one conditional trace-suppressed SDK simulator session returned normally, exit0,
outer PASS_NATIVE_OPERATION_RETURNED_REPLAY_PENDING. All ten fixed calls passed.
Compile23.6266s/runtime143.2148s; complete transport172.047s. No retry, timeout,
owned descendants, trace files, extra cleanup or physical execution. Session30937
is closed; no process from this operation remains active.

Root then invoked the frozen independent saved audit exactly once locally.
Outer PASS, exit0,0.2409845wall/0.234375CPU seconds. Status
PASS_INDEPENDENT_REDUCTION_PACKING_SAVED; all1,536 numerical output words,
20raw records,230operation receipts and161,920staging words passed, including
prospective fixture reconstruction, all64PE output equality, poison/reset,
repeatability and root-clock reconstruction. Audit resultSHA
b82a2fbbf5f08690e80b3e08ec457ac8075b023eef9e28125cd8f4e1f4b78be0;
outerbf116db7878ad192f02e1b2c209b5647434ebdacc083b8d4b483aba91499d32f.
Audit code/op-order reconciliation was corrected and15synthetic groups passed
before this first actual saved audit; no device source or input changed.

Observed same-binary intervals: three scalar SUMs10,654 cycles (4calls), one
three-lane SUM7,665 (4calls), wrapper6,113 (2calls). Packing saves2,989 cycles,
28.0552% of the instrumented interval, with bitwise identical outputs. Do not
subtract wrapper time or equate repeated calls with independent experiments.
All78 pre-runtime ELFs unchanged,64compute images,max static low-address
end35,952B; three generated auxiliaries separately inventoried with loader/SRAM
limits explicit. This is a standard reduction-packing primitive benefit, not
novel allreduce, complete checkpoint, full-QEq speedup or publishable result.

See native_reduction_packing_v1/RESULT.md and comparison-v1.json. Next: source
dependency ledger for both controls and specification of one complete accurate
native checkpoint on the same bounded fixture, preserving canonical-row Kahan
and independently checking all intermediate vectors. Stop if ownership/route/
memory feasibility cannot be established; do not substitute prior Neumaier cost.
Full solver integration, reliable pure auxiliary baseline, broader held-out
workloads and five earlier pending cold samples remain open. VM is idle with
respect to this operation; no shutdown or report/presentation edits occurred.

## Latest closure: canonical Kahan host carry qualified; native port specified

The next local-only unit is native_checkpoint_v1. Root and independent reviewers
inspected the native ownership/transport, canonical Kahan recurrence, structural
fixture and both controls' reduction dependencies. Nine final synthetic carry
groups passed. One actual bounded host carry qualification then returned
PASS_HOST_CANONICAL_KAHAN_CARRY, exit0, one terminated child, 0.5068132wall/
0.46875CPU seconds. Three candidate and three audit-only H applications matched
all9,216 prefix-state words and576 output words for the frozen s/t/q vectors.
All7,180 CSC-decoded coordinate/value triples also match the preserved source.
Source identities were rechecked after execution. No solve, VM connection,
compiler, simulator, scientific device run, cleanup or shutdown occurred.

Host resultSHA f4325724e9425bda3104c72fdfba1f28aa82d72ee826a7aa94f5e3aa62f1668a;
outer1221ab755fd142724604cca97967dbad72768a8a2c437795e538621b96d284e5;
saved states7ab4716292a1edba7a75e3102d2418669eb0b9435a0b91aae2f5eafad063df00.
Before first actual replay, a transcription error in the new archive pin was
corrected and regression-tested; no failed actual replay or old-source change.

Independent structural scan supports keeping the existing8x8 stationary blocks.
The proposed transport gathers only24 column-local q values, carries24 sum/
correction pairs east and returns24 sums west. Named payload subtotal292B/PE,
optional observations192B; total image/stack/resource fit remains unqualified.
Horizontal traffic4,144 application words including tags; transpose, vertical
distribution, reset and protocol/error boundaries are additional. Each row band
has eight serial block stages, a material latency risk. No CSL for this proposal
is implemented yet; host arithmetic success is not a native liveness/rounding PASS.

The independently tested source-conditioned phase ledger applies equal packing
rules to both qualified host controls. Full20-frame linear-q8,112 versus hybrid
4,943 prospective SUM phases; H948versus1,096. Evaluation6,369versus3,653 phases,
H745versus734. These exclude protocol/SpMV/error/local work and are conditioned
on saved successful host paths; guard-crossing failure semantics and native
reassociation remain unqualified. Twelve ledger tests passed. V2 clarifies those
limits without changing counts; v1 remains intact. ResultSHA
a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb.

See native_checkpoint_v1/RESULT.md and NATIVE_DESIGN.md. No new speedup is measured
in this unit, and no full checkpoint or publishable advantage is established.
Next bounded step is implementation/review of an ordered-Hq native derivative,
then emitted-resource checks and conditional simulator qualification against all
saved host states. Do not skip to the full solver. Native projections/global SUM
association/division/sqrt/decision remain separate full-checkpoint work. Canonical
Kahan is this comparison's contract, not proven necessary for QEq in general.
No local process from this unit remains active. Current remote state was not
reinspected; old reports, presentations, evidence and all remote files are intact.

## Ordered native-Hq preparation in progress

At the next user continuation, fresh native_kahan_hq_v1 implements the canonical
Kahan carry proposal on the same8x8 stationary layout. Root reviewed the new
arithmetic/ownership/wrapper, driver, saved audit and transport. Independent
resource review found no nominal lifetime blocker after internal-state guards
were changed to fail closed before writing live buffers. No network/compile/
simulator invocation has occurred at this entry; source tests precede freeze.

Input-only repack completed once with0H/solves: derivative31,892B SHA
437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff,
manifest986a11f4943a023ad6eab6951b898bf2689b62d4e3cb5eac0d2024b4fe352ae4.
Only nine unchanged matrix arrays and global_rhs_bits are packaged, no expected
outputs. Fourteen final host/audit groups and25transport groups pass; earlier
draft test records are preserved. Host v1 had a synthetic fake-noop allocation
error, corrected in test code only before v2; no production numerical change.

Root's separate finite-event model exhaustively checks2301states for8PEs plus
256seeded interleavings, and catches early west-receive buffer reuse. This is
supplemental source-protocol evidence, not fabric qualification. Fixed planned
device calls are s,t,q,s,t,q, one binary/session, all18,432prefix/1,152outputwords
and complete packet/input/counter receipts audited locally. Root timestamps split
READY->Q_READY->DONE, with all relevant protocol within those windows; PRECHECK,
host transfers and final DONE broadcast are outside the instrumented interval.

## Latest closure: native Kahan partial arithmetic match; runtime budget failure

The ordered native-Hq unit native_kahan_hq_v1 now has one completed transport
operation, with overall FAIL_RUNTIME. The sole SSH connection returned all
preserved evidence successfully. One compile passed in 32.232 seconds; the
simulator hit its 240-second bound, terminated with TERM/KILL and recorded known
owned-process termination after 250.127 seconds including shutdown. No retry,
cleanup, shutdown, physical execution or old-artifact modification occurred.

Three complete native s/t/q calls independently match all 9,216 canonical Kahan
prefix words, 576 output words and 12,096 packet-payload words. Four before-input
poison checks and the initial matrix echo also pass. The fourth call was issued,
but its first blocking read has no completion record. There is no completed
duplicate-input repeat, final matrix echo, complete capture/result or SDK stop.
The original six-call gate remains unmet; partial agreement cannot promote PASS.

Each completed call records 305,895 root cycles (front 14,965, tail 290,930),
diagnostic only, not accepted performance. The 192-row principal arithmetic slice
is not a standalone chemistry workload. The first three postlaunch blocking reads
took 36.30–36.57 wall seconds; epoch 4 reached the analogous read about 205 seconds
after construction. This supports an undersized full-session budget, not proof
of deadlock or proof epoch 4 would finish. Budget selection needs correction.

Independent infrastructure inspection authenticated all 132 returned files and
131 indexed hashes, zero exclusions/traces, unchanged 78 original ELFs (64
compute), and three generated auxiliary inventories. Maximum static low-memory
endpoint 35,952 bytes; dynamic stack and generated-loader semantics remain open.
Root reviewed the partial audit and infrastructure source/evidence; frozen kernel,
PE, driver and full numerical auditor hashes remain unchanged. Partial-audit
result SHA 0b98e8a48fe8b8d24adfbaabd5f0ef20bcb5f0ab81477861d4ef0befb3bc768d;
package d7438c4e40634a656b0fa71ebbc38275d854cfbf0025b410fff9f53b3c90524a.

Next: preserve native source and six-call contract, review a fresh operation's
whole-session budget (480-second runtime proposal with consistent outer limits)
and complete repeat/closure checks before optimization. No second dispatch this
unit. After that, full-checkpoint native-association and endpoint qualification
remain missing; the legal packed-phase ledger is already complete. No new full
solver speedup or publishable performance claim is established. See
native_kahan_hq_v1/RESULT.md and ROOT_DIAGNOSIS.md. No process belonging to this
operation remains active according to its saved termination receipts; unrelated
VM activity was not checked. The VM was not shut down.

## V2 unchanged-source six-call operation dispatched

At the next user continuation, native_kahan_hq_v2 was created without changing
v1. All 12 unchanged deployable files match the v1 frozen manifest; full local
auditor remains d51c9ee99eb94ca5fbd2575b8fa77649a93bb2f06da043f81911832a900afb7b.
Only fresh namespace and consistent runtime/outer bounds differ: 480-second
runtime, 780 runner, 1020 transport, with compile 180 and evidence 90 unchanged.
Root reviewed the complete transport diff, 27 passing bounded mocked tests and
independent unchanged-kernel readiness assessment before freezing.

The package has 14 entries plus manifest, 93,434 bytes, SHA-256
780e0815a01ae884e193801a1f8c869b36f9d4642125f205ae3ad894e5e9d8e7, deadline
2026-09-11T19:15:00Z. Root dispatched one SSH at approximately 18:29:52 UTC;
the remote bootstrap reported package authentication and bounded runner dispatch.
At this entry, the process is still running (local exec session 14031); no
complete compile/runtime evidence has returned. Do not infer success or a
specific current call. No retry, cleanup, physical run or numerical source edit.

On return, root must run the unchanged full saved numerical audit under a
60-second local watchdog, and inspect process/retrieval/ELF/trace closure before
accepting timing. Independent saved infrastructure auditor is prepared but not
yet executed. See native_kahan_hq_v2/ROOT_REVIEW.md for prospective details.
The separate read-only NEXT_QUESTION.md prioritizes a reliable pure-auxiliary
same-quality comparator after the native building-block gate; the completed
legal packed-phase ledger should not be repeated.

## Latest closure: V2 full native Kahan-Hq gate passed

The v2 operation completed successfully: one SSH, one compile, one simulator
session; six calls s,t,q,s,t,q. Compile 32.6279941 seconds, runtime 397.4257530
under its 480-second bound, complete launch 435.313 seconds. All command,
bootstrap and transport records show exit 0, known termination, no timeout,
forced signal/cleanup or live descendants. SDK stop completed. V1 remains failed
and preserved; v2 is a fresh unchanged-numerical-source operation, not a rewrite
of that failed evidence. No new operation is running from this unit.

The unchanged independent full audit passes all 18,432 prefix words, 1,152
outputs, 24,192 packet payload words, repeated-input identity, initial/final
matrix echo, poison/reset/protocol counters, 14 raw records and 267 SDK operation
receipts. One bounded local audit child, exit 0, 0.2590330 wall / 0.25 CPU seconds,
zero H products/new references. Result SHA-256
73ce6d4c940907c5d9356fe52a527ee240376907d9116511815f255df42a38f9.

Each call records 305,895 instrumented same-root cycles: 14,965 front and 290,930
tail. All six intervals agree. These are one-session fixed-input operator
measurements, not six independent experiments, pure arithmetic/communication
costs, full checkpoints, accepted solves, physical runs or an accuracy-matched
speedup over ordinary/Neumaier. The 192-row principal slice is not standalone
chemistry. Canonical Kahan is a controlled arithmetic contract, not established
chemical necessity.

Independent infrastructure audit passes integrity and dynamic overall operation
predicates. All 144 returned files / 143 indexed hashes match, zero exclusions
or traces. All 78 original ELFs (64 compute) unchanged; three generated
auxiliaries inventoried. Static low-memory end 35,952 bytes; dynamic stack and
generated-loader semantics remain outside the fit claim. Infrastructure result
SHA 73f0335da4172b4fb5e1fb7916d019328624551d47cf3ad595b66b0744785484.
Root reviewed the evidence and source diff and rechecked unchanged deployed
identities in both v1 and v2. The VM was not shut down; no global idle claim.

See native_kahan_hq_v2/RESULT.md. Do not repeat this unchanged microkernel gate.
Next scientific priority is a competent reliable pure-auxiliary comparator at
the same accepted-charge criteria, with one prospectively fixed policy and full
paid cost. Native full-checkpoint association/endpoint qualification is the
separate port prerequisite for accepted-solve runtime. The packed-phase ledger
is complete and should not be repeated. No publishable end-to-end advantage is
yet established. Reports, presentations and all prior evidence remain intact.

## Latest closure: reliable pure-auxiliary same-quality control qualified

The next user continuation completed reliable_auxiliary_v1 locally, without any
VM connection. The fixed source-predicted pure-auxiliary refinement policy and
common charge gates were frozen before the sole actual twenty-frame run. Thirty-
seven final tiny synthetic groups passed. Independent review caught and fixed
a prelaunch returned-numerical-breakdown partial-cost flag; earlier test captures
are preserved. No post-outcome numerical policy changes or retries occurred.

All twenty water3000 frames (997–1016) reached the first common online gate after
two refinement rounds and passed independent offline/reference checks. All forty
rejected checks and eighty correction solves are paid. Maximum true projected
eta 4.1503583e-7, max charge error 4.5661225e-7 e, scaled neutrality 5.7911592e-9.
Historical absolute-neutrality 1e-10 still fails all 20 and remains separately
reported. No new references/trajectory or coupled-MD claim.

New full cost: ordinary H 1532 + Kahan H 140 = total H 1672; logical reductions 3744.
Bootstrap H 482 / reductions 1044; evaluation H 1190 / reductions 2700. Same-quality
linear-q: full H 948 / reductions 9200; hybrid: full H 1096 / reductions 5547. The
hybrid uses 34.45% fewer H and 48.16% more logical reductions than this auxiliary
policy. Both H types are individually lower for hybrid; reductions are higher.
No overall winner or native speedup follows. Logical counts are not packed phases.

Projected q correction is not necessary for the current accuracy gates on this
window. A competent conventional comparator is now available. It is one fixed
policy, not an optimized auxiliary lower bound. Do not tune to this outcome or
claim novelty from iterative refinement. The next bounded implementation target
is common native checkpoint reduction association/endpoint requalification, then
accepted-solve simulator timing if it passes. Retain linear-q as the low-H reference;
extend packing accounting for the new arm without repeating completed ledgers or Hq gate.

Candidate one-child outer: 19.7398512 wall / 19.046875 CPU seconds; independent
audit: 8.2414256 wall / 7.984375 CPU seconds. Both have clean exit 0 and known
termination. The audit replays 1812 H, performs zero candidate/reference solves,
and verifies all cost/history/event/source identities.
Candidate SHA: d2c28515e95651a7beaee14824953c539dbd6f3b72ebb482f07d8e15cf49ebb7.
Audit SHA: 2378772f7f6c54965b72d8b768cf421879188862bf8486dedc81882e3dd0ac7f.
Comparison SHA: fc9620dbf245341d2f252f2718fbe0f05ea2c9f9a14dc9b00cc9cbf7a3bbe2ed.

See reliable_auxiliary_v1/RESULT.md, PLAN.md and FREEZE.json. This unit leaves no
owned local process running. VM state was not inspected; the VM was not shut down.
No measured full-solver speedup, publishable advantage, or held-out/chemical validation.

## Latest closure: native post-Hq scalar test completed; strict arithmetic FAIL

The next continuation completed native_checkpoint_scalar_v1. One local preparation
reproduced all 267 original checkpoint controls (120 linear / 87 hybrid / 60 reliable;
60 accepted / 207 rejected). The proposed 8x8×47 scalar association changed no stored
decision. Independent integer replay passed every model intermediate/scalar,
58.9116292 wall / 54.015625 CPU seconds, zero H/solve/reference work.

One diagnostic charge projection changes 2,000 entries of linear-1006-00; that
modified q was never paired with old Hq. Full native trajectory qualification
cannot be inferred from replay on fixed saved q/Hq.

One SSH/compile/simulator operation completed A,B,A on prospectively selected
saved inputs A=reliable-1009-02 and B=hybrid-1010-03. All protocol/reset/echo and
native vector/local/global packets match. All A scalar bits and its repeat match.
B has 128 mismatched scalar words: num and eta each replicated 64 times, both one
FP32 step lower. Num bits: observed 38854d50 vs oracle 38854d51; eta: 350a6383 vs
350a6384. Identical sqrt input 318ad2da localizes the first observed divergence to
the numerator sqrt32/SDK sqrt boundary, without isolating SDK implementation from
compiler lowering. Eta uses the changed numerator; no independent division defect
is inferred. B still rejects.

Strict qualification remains FAIL_NATIVE_SCALAR_EXACT_QUALIFICATION. The audit
completed normally with exit 2, not interrupted; no tolerance change or retry occurred.
Infrastructure/protocol separately PASS; their historical REPLAY_PENDING label
must not override the final numeric FAIL. All 129 returned files / 128 indexed
hashes verify; zero exclusions/traces, all 78 original ELFs unchanged and three
generated auxiliaries inventoried. Original static low-memory end is 35,952 B;
dynamic stack/generated-loader semantics remain unverified. Compile 15.7353 s,
runtime 219.9126 s, launch 241.2660 s; clean termination, no forced signals.
All three instrumented scalar intervals are 69,068 cycles, with no Hq, full
checkpoint or solver latency claim.

This is implementation evidence, not speedup or publishable advantage. A one-ULP
sqrt difference does not invalidate QEq; it fails our stronger exact-bit contract.
Before assigning general error bounds, inspect native semantics. Do not derive
bounds from two cases or spend open-ended work on host bit identity without a
solver-accuracy need. Preserve the failure; any new contract must be prospective.
Next useful deliverable: full frame-997 matrix fit/ownership/liveness census,
then one complete resident accepted solve if feasible. Matrix values alone
require 5,038,680 B, exceeding 8x8×48 KiB = 3,145,728 B. Start from the larger
40x25 proposal with fresh capacities and rectangular ownership conversion.
Current 192-row Hq and 3000-entry scalar times cannot be added.

See native_checkpoint_scalar_v1/RESULT.md, review/DIAGNOSTIC.md and NEXT_INTEGRATION.md.
Host audit SHA: 6c1fd43a76ae7b6b445ba511fb586ef178f897bc3656268282b60dde12da56bc.
Numeric audit SHA: c80e9ff54229675f64ed6be00443d363b10a64b6530f22eb9fee5e46f29ab12b.
Infrastructure audit SHA: 0ce819982fdb9d2da733c1c3601dcc863eb41c2f154f0449da48e907cf4ad54a.
No owned operation remains running; no VM shutdown, cleanup, scope expansion or
physical run occurred.
