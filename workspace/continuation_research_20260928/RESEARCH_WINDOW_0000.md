# Renewed QEq research window, 28 September 2026

The user explicitly renewed work by answering "bu gece 00.00" after
clarification of 12 PM versus midnight. The window ends at 2026-09-28 21:00 UTC,
which is 29 September 00:00 Europe/Istanbul (epoch 1790629200).
This supersedes the expired 26 September window for new work today only.

## Scope and research decision

Pursue a genuine publication-quality result without promising one. First
target an independently accepted complete 3000-row QEq solution, then measure
cycles to that solution against the strongest feasible accurate control.
The current SDK-derived parallel-Neumaier two-H control passes both fixed
product screens and uses 715586 common-root cycles, compared with 792997
dense and 887739 sparse. Do not claim our mapping outperforms that control.
Those are one-frame/two-supplied-vector observations, not full solves.
Authoritative previous result: ../continuation_research_20260926/RECOVERY_RESULT_20260928.md.

## Parallel local work

- sdk_resident_0928: minimal accurate SDK full-solver integration and code-fit
  feasibility; owns sdk_resident_candidate_v1 only, no remote actions.
- dense_full_0928: actual cold-solve admission/driver from the already compiled
  full dense candidate; owns dense_full_runtime_v1 only, no remote actions.
- research_redteam_0928: at most two alternatives with explicit falsifiers and
  strong baselines; owns research_redteam_v1 only, no remote actions.
- Root owns ALL network, SSH, AWS, compiler/simulator dispatch, retrieval and
  receipt acknowledgements. One remote scientific job at a time.

Preserve existing source/evidence versions. Use fresh namespaces, exact input
and source identities, unchanged numerical requirements, finite deadlines and
whole-operation reservations including termination/retrieval. Never retry an
uncertain launch without establishing its actual terminal state. Do not resize
or buy resources, delete preserved evidence, weaken correctness/timing to get
a gain, or execute physical WSE. Keep the VM running and shutdown unarmed during
the window. At the deadline launch no new scientific work, recover terminal
evidence, report supported findings and gaps, pause the bounded heartbeat and
remind the user the idle VM can be stopped. This does not renew another day.

## Starting state

14:20 UTC: preceding experiments are terminal and acknowledged. The VM was
running at the last observation (14:11 UTC), instance i-05427334d0e0bf830,
IP 13.49.240.46, boot f8e6ec29-0289-483e-b26e-de0fb325fd54.
Fresh identity/process/guard observation is required before new dispatch.
The old goal API record remains blocked; the API cannot resume it or revise its
objective. That bookkeeping does not override this explicit user renewal.
The same bounded heartbeat will be updated for this new deadline.

## 14:35 UTC: active compile and first local falsifier

Fresh VM observation at14:22UTC confirmed the same instance/boot, no scientific
processes, all114jobs received, shutdown unarmed. Evidence: vm-observation-start-v1.
The same heartbeat is ACTIVE every10minutes with this28September deadline.

Full dense3000 cold solve was not launched: actual old2H compute/cycle evidence
suggests roughly13hours for a57H scenario, excluding resident reductions.
This is a planning estimate, not a certified bound. FewerPE dense repacking
(500PE,6rows) raises nominal CSR by7746B beyond the current static headroom.
Previously tested simulator thread1/2 alternatives did not give a qualified
speedup; compactreadback helps hosttime but cannot remove most compute cost.

The reviewed ABI28 SDK resident source composes unchanged nativeSpMV/matrix/
transpose/allreduce with a smaller dynamic bridge and full cold controller.
Onlykernel/layout changed among1009files. Scalar add/mul implementation changed
to checked CSLf32 and requires fresh arithmetic qualification; no runtime GO.
Manifest6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74.
Ten author source tests,nine independent source tests,six root transport tests
passed. Independent transport import/AST/mutation review found no blocker.

One compile-only operation LAUNCHED around14:33UTC, local sdk_resident_compile_v1,
remote/home/ubuntu/qeq-sdkresident3000-20260928-compile-v1,
jobqeq-sdkresident3000-compile-v1-20260928,bootstrapPID48748,startticks18228613.
Adapter52908f6ab1d8501510c20b145ae196a943332352102e084ff47b57a4da858fe4,
controllerd2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb.
Package9319127B/656a9898577494f2c1717fd32da899845c49ac923ad47a1e31b596b55f71b31b.
Bootstrap12561840B/03388a57912fa67dd2619cf8c7df09d85912d39782dc9c99989b41f3c19b8a18.
Compiler bound1200s,fullcompile/publication1680s,no runtime,no retry.
14:35 read-only observation confirms the exact bootstrap live,120s progress,
four live processes,no receipt. Do not relaunch. Root alone observes/collects/ACKs
using sdk_resident_compile_tools_v1/adapter.py. Exact1000ELF/source initializer
checks are still required before claiming full-grid fit; remote staticPASSalone
can cover fewer storedimages. No simulator launch is authorized by this compile.

Local red-team screen completed two fixed quadratic/cubic charge predictions
on the real20frame water3000 sequence with own accepted history and preserved
original-order FP32 core. All40posthoc endpoints passed unchanged thresholds.
Cubic uses566H over16evaluationframes versus745H for preservedlinear, but still
35H at the prospectively selected firstevaluationframe1001, failing the<=12H
native-feasibility cutoff. No native promotion from this branch. H-count savings
are host-only standard-control evidence, not native timings or algorithm novelty.
Screen result: research_redteam_v1/screen-result-v1/result.json,
SHA2cb96b918c4cb8a8d24421de0567ae5740e64d0e6215e1ee13d0ce23cd250825.
An independent saved-output/history review is in progress. Redteam is now checking
whether a fixed local sparse-approximate-inverse hypothesis is new to our tests;
no additional candidate screen is authorized by that review task alone.

## 14:47 UTC: independent host review and one new local falsifier

Independent saved-vector audit accepted the temporal operation-count result.
It bit-reconstructed every predictor from its own chronological returned charges,
recomputed all 40 endpoints, verified predecessor/trace joins and counted initial
and checkpoint H products. It did not rerun the solver or independently replay
the full recurrence. Evidence: dense_full_runtime_v1/temporal-review-v1.json,
SHA39c5f6815910aadcbda53d9a8705b14782c1f13ec86896d0f22c936c609efd6a.
The first-evaluation feasibility failure remains; no native temporal promotion.

Root authorized ONE fresh bounded local FSAI numerical screen after reviewing
research_redteam_v1/FSAI_REVIEW.md and the independent algebra/resource critique
in dense_full_runtime_v1/FSAI_PRELAUNCH_REVIEW.md. The final fixed pattern is
mutual31 strongest normalized matrix couplings, with original atom-ID ties and
the existing geometric order. It is not a distance-neighbor sweep. Compare cold
FP64 constrained Jacobi and FSAI on exactly represented frame997 H32/chi32.
Construction, all H diagnostics, two factor products per preconditioner action
and two factor products for w=M1 must be counted. References remain withheld
until both trajectories terminate and their outputs are saved. Existing endpoint
thresholds remain unchanged. Outer180s/internal150s, no parameter sweep/retry.
Independent prelaunch code/algebra review is required before the local launch.
This screen does not grant native admission or imply algorithmic novelty.

The same exact remote compile remains live at its latest observation (780s);
no scientific runtime has been launched. Exact all-owner ELF review tooling is
ready under sdk_resident_candidate_v1/elf_review_v1; it must parse the actual
new images and actual receipt. Never substitute an earlier static PASS.

## 14:56 UTC: compile terminal; strong but host-only preconditioner signal

The exact SDK3000 full-controller compile failed at linking after1048.906s,
returncode1, no timeout and no remaining compiler descendants. Errors name
PE .bss, task-table and .data.hi capacity. Complete retrieval has1025files and
receipt4d52a3f2728884635ef8c97624522bc04c7434a35f2fb61130c76e5478e02c5c.
Actual ACK succeeded: all jobs received, shutdown false, deadline unarmed.
No simulator ran. The fresh diagnosis parsed ZERO retained ELFs, so neither
exact overflow bytes nor failed-owner function sizes can be inferred.
Evidence: sdk_resident_candidate_v1/elf_review_v1/diagnosis-v1/result.json.
One read-only follow-up of exactly the two compiler-reported /tmp object paths
found both absent on the same pinned boot. Evidence:
sdk_resident_compile_v1/failed-object-observation-v1/result.json.
Do not repeat this failed source or claim a fit from earlier SDK operator ELFs.

The fixed FSAI screen completed once in1.674s outer wall time, rc0/terminated.
Matched FP64 cold frame997 Jacobi used45updates and91H (45Hp+46trueHq);
FSAI used10updates and21H (10Hp+11trueHq), plus22factor products including w setup.
Both posthoc endpoints passed. Pattern+factor construction took0.549s on this
host, so the one-off fully charged host solve was slower; tiny host timings are
not a benchmark. G has46397nonzeros, max prospective packed factor storage610B/PE.
The predeclared <=12 TOTAL-H gate FAILED. Do not reinterpret it as Hp-only or
automatically promote to native. Independent saved-factor/endpoint audit is
underway. Evidence: research_redteam_v1/fsai_screen_v1/evidence-v1/result.json,
SHA4dd68f30bd96b39f05f57c6ba88925eb692ab403934abafae81e7b959e448c72.
This is a strong numerical mechanism signal for an established method, not
native speed, novelty, amortization or publication acceptance.

Next LOCAL work only: redteam prepares a separately declared matched-FP32
same-factor screen plan, without execution yet or pattern tuning. SDK agent
prepares a fresh full cold CHO105 exact-export controller regression in
cho105_resident_v1 (5x7PE,3atoms/PE,n=105 exactly,noactive dummy padding).
This may isolate controller arithmetic/lifecycle in a complete real chemistry
case within the window. It is not water3000 success or a new scaling result.
Dense agent will coordinate independent CHO105 input/endpoint/admission review
in cho105_review_v1 after the saved FSAI audit. Root retains every remote action.
There is no active remote job after the acknowledged failed compile.

## 14:59 UTC heartbeat: FSAI independently verified; FP32 preparation only

Read-only independent FSAI audit passed: dense_full_runtime_v1/fsai-review-v1.json.
It checked frozen identities, the exact mutual31 graph, factor/transpose bits,
every local factor equation, saved recurrence transitions, first stopping point,
charged counts and original-order endpoints with independent math.fsum products.
No solver was rerun. The45-to10 update result is supported; the21H gate failure
and all native/performance/novelty limitations remain unchanged.

Root fully reviewed research_redteam_v1/fsai_screen_v1/NEXT_FP32_PLAN.md and
authorized source preparation plus bounded synthetic tests only in a fresh
research_redteam_v1/fsai_fp32_v1. Real-water execution waits for root's source/
test review. The candidate uses exact stored G32/G32-transpose, actually computed
w, the existing period16 FP32 core semantics, proper restarts, unchanged quality
limits and all2P+2 factor costs. This is a separately declared arithmetic and
checkpoint-policy screen, not reinterpretation of the old gate. No20-frame or
native execution is authorized by this preparation. CHO105 ABI29 source and
independent input/endpoint review remain active local work; no new remote job.

## 15:14 UTC: sole fixed FP32 pair completed, no native promotion

Root read the complete FP32 plan/implementation/ops/candidate/tests/freeze and
the unmodified qualified core. ROOT_PRELAUNCH_REVIEW.md records admission for
one local180s-bounded pair with freeze085e24a06c289dee65b83a0d4834646433d5b75a66ad9fc7fa0c9d031a1c88cc.
It completed once, rc0/known terminated, outer1.940s, no retry.

Matched geometric-order FP32 Jacobi:55updates,62H (55Hp+7Hq),5restarts.
Same fixed G32 FSAI:11updates,14H (11Hp+3Hq),1restart,24factor products including
w setup. Both independent-formula posthoc endpoints pass unchanged thresholds;
a separate saved-state auditor is still pending. Result:
research_redteam_v1/fsai_fp32_v1/evidence-v1/result.json,
SHA6e9310490d12f6109da1a8287bb8e04619e704598f73e594e6d41035e9a662d8.
FSAI endpoint eta3.6410e-7, charge error3.9731e-7, neutrality7.5081e-10.
The actual step10 explicit check failed (eta9.5197e-7), paid a restart, and the
step11 check passed. Do not hide that check or call this a12H solve.
The <=12TOTAL-H gate FAILED again; no20-frame campaign/native FSAI promotion.
The >=50% H reduction condition passed, but cannot override the failed gate.
Prior factor construction/setup remains charged; no timing/novelty claim.
Redteam is now making only offline fixed-factor graph/storage/cost analyses.

CHO105 independent source review passed (cho105_review_v1/source-review-v1.json):
all44 source files,315 initialized arrays across35owners, all105 input/output
placements and exact original H32/chi32/B. Compile-only GO for manifest
d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e.
Root and SDK author are preparing a fresh compile-only adapter; it is not yet
launched. Runtime/compiled arithmetic/ELF qualification remains absent.

## 15:20 UTC: independent FP32 confirmation and successful CHO105 compile

Independent FP32 saved-action/endpoint audit PASSED:
dense_full_runtime_v1/fsai-fp32-review-v1.json. It bit-replayed all24 factor
products including actual w and all66 constrained actions across the two arms;
verified counts/checkpoint/P2/first-stop evidence and original-order endpoints.
It did NOT bit-replay the full PCG recurrence or every H checkpoint product.
No solver was rerun. The55-to11 updates and62-to14 H result is supported;
the failed short-native gate,24extra factor products and charged setup remain.

Offline fixed-factor graph analysis (no solver) found max57 remote receive words,
at most946B/PE for the tentative factor/cache/w/intermediate/receive-ID layout,
but route/code/send-staging/stack remain unpriced. Max Manhattan distance49;
small volume does not imply short latency. Reusing24dense exchanges would cost
4451424observed-distribution cycles conditionally, not measured FSAI time.
Evidence: research_redteam_v1/fsai_factor_cost_v1/evidence-v1/result.json,
SHA40bd870dda45ddf0470241329ebbd1e653087f0afce38a56ff9df3fafcb75bd2.

CHO105 compile-only was prepared and launched ONCE by root. Source and all
transport adaptations/tests/remote compiler/bootstrap were reviewed first.
Local: cho105_compile_v1. Remote: /home/ubuntu/qeq-cho105resident-20260928-compile-v1.
Jobqeq-cho105resident-compile-v1-20260928, bootstrapPID49995,startticks18491664,
samebootf8e6ec29-0289-483e-b26e-de0fb325fd54. Initial guard/process checks passed.
Package102823B/6e1480c75929561dc37f58bd4f4fb0f2578d722b5f1558aeeb6c05abd160a50c.
Bootstrap152808B/553c60fafbca39a9ab25ddcb052c7ed1c0c5b2f8a1512402723621f4136f984a.
Adapterd6a763c9485747396e41fd26a46b13a498a106a4374c15b5411b19b005a940f0;
controllerbfc6035aa0bf23d575674602a5abda76f0a21f2f71ebb21422309938042fc6e0;
remotecompilerb2c16d35baa87e58208d0c3a9908c103384a4e1251230cc407dad1d0726c38ed.

Compiler PASS in37.240s, rc0/no timeout/no descendants;35stored images,
maximum low section/PT_LOAD endpoint42032B, below48128B reserved ceiling.
Complete115-file retrieval receipt:
4c569157662702a704c5be2ce428dc4e069028e1a5bf956f35cb09d1bf84421d.
Actual exact-receipt ACK succeeded; resultSHA
e737923a0f3444bb25bbb678a442003d2fe006bc240517283e2461dc97bed7b0.
All jobs received, shutdownfalse/deadlinenull. No active remote job.
This is compilation only; all35initializer/ELF review is still pending and no
scientific runtime has run. Do not claim a solved system or inherit ABI28 math.

Parallel local preparation now:
- dense_full_0928: cho105_review_v1 actual35ELF/315objects static audit and
  independent input/endpoint/admission review. May run local read-only audit;
  root constructs final admission after actual receipt/ACK join.
- sdk_resident_0928: cho105_portable_v1 one-cold-start ABI29 driver with complete
  static readback and raw dynamic wires; no references or host solver steering.
- research_redteam_0928: cho105_runtime_tools_v1 outer once-only transport using
  qualified custody helpers. Prospective science cap3600s and entire reservation
  4380s including termination/publication/retrieval/ACK, within21UTC. No actual
  prepare/remote actions by agent. Root reviews/dispatches only after gates pass.
The independent reference in cho105_review_v1/reference-LOCAL-ONLY-v1 must NEVER
enter the remote package. Runtime schema is cho105-sdk-resident-compile-admission-v1.

## 15:34 UTC heartbeat: actual static admission complete; runtime preparation

The first local ELF audit rejected its own overly narrow inventory assumption:
the actual build contains35compute images plus14standard I/O images. It did not
parse an initialized object before failing. Preserved v1 source/capture remain.
Root read the narrow v2 correction and authorized one fresh120s local audit.
v2 PASSED in0.628s:35compute images,315objects,67410exact matrix bytes; all14I/O
images also checked. Both maximum low section/PT_LOAD endpoints are42032B.
Result cho105_review_v1/elf-audit-v2/result.json,
SHAd7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad.
This proves static storage/initializer contents, not placement, dynamic stack,
compiled scalar arithmetic or a solved system.

Root authored cho105_admission_v1/assemble.py and received an independent source
review. Its sole unpinned executed dependency was then pinned to the frozen
portable contract. One local120s-bounded assembly PASSED in0.509s, joining exact
actual compile receipt, recorded ACK source/intent/stdout/transport, closed
source/build inventories, all49-image static audit and exact input archives.
Actual admission: cho105_admission_v1/evidence-v1/admission.json,16913bytes,
SHA67a040de9475766b09ee9244f2870a1c61469f4395afc8aaedca4a613caeeaec.
Evidence files are canonical-relative JSON siblings; no reference or numerical
output archive is copied. Source assembler SHA
6af97e13deeae4df5bc58376587ad889a2be46e39dcff226fd738416a8a1c1ff.

Portable driver/contract are frozen (FREEZE SHA
c0a9f5d59a3564a903958cb14f124996bd9e15b3cb518804f5fb14dd4a8a1040),
11fake-SDK tests passed. Root read both complete sources and all tests.
It preserves83D2H reads/65520raw widened words, including every41export at
initial/final state, with one chi/B input upload and one cold start only.
Readback success explicitly does not imply numerical acceptance.

Important prospective audit correction, confirmed by root in source:
pilot_begin_checkpoint saves pre-P2 q, then phases20/21 project live q BEFORE
pilot_launch_h(1). Last raw Hq must use final row_input_bits bound to canonical
post-P2 terminal q, NOT the saved pre-P2 snapshot. That snapshot is transition
evidence only. NUMERICAL_CONTRACT_V2.md supersedes the earlier operand sentence;
old text is preserved. FirstHp uses saved actual firstp. Numerical auditor and
mutation tests remain in preparation; no scientific runtime has launched.

Transport adapter source reviewed in full, including inherited supervisor and
custody templates. Fresh local synthetic tests are being finalized after an
initial test-fixture omission of H_applications_cap; the remote session verifier
now also checks exact400H cap. Root alone may perform actual prepare/launch.

Parallel local-only feasibility: SDK author will inspect exactly four1000PE
geometries(20x50,25x40,40x25,50x20) with identical existing3000-row input/order,
including matrix and dimension-dependent scratch/packet storage. The current
SDK baseline uses the authenticated seed-0 symmetric permutation, not the
geometric order used by the separate host FSAI screen. Do not silently equate
these arithmetic trajectories. No new source candidate/compiler/runtime or
factor run is authorized by this local feasibility subtask.

## 15:36 UTC: runtime package prepared locally; launch held for numerical audit

Transport's fresh tests-v2 passed10tests in0.753s. Root read complete current
test source, frozen portable driver/contract, custody adapter/provenance/remote
runner, inherited custody adapter/supervisor, and generated actual bootstrap.
Actual one-time local preparation PASSED in1.235s under120s bound:
cho105_runtime_tools_v1/preparation-capture-v1. No connection was made.

Prepared operation: cho105_runtime_v1; fresh remote namespace
/home/ubuntu/qeq-cho105resident-20260928-runtime-v1;
jobqeq-cho105resident-runtime-v1-20260928. It contains82packaged files including
all53actual build files. Source pins:
- adapter3da6abd3492461740fac5d8b57c26969fa3ba3cf07f01cb8baf0288aed17d82a
- provenance00778d1d57e73d99b751d170ab64b7670f1a747859c3cbba78717acb91c441e8
- remote wrapper874ee0370d3badb131df84c948c9ed807c95634d24b96128bd176ca82d61325a
- expanded standalone runnerf6aa12da4840be0c8bd658d79f41e53afa82374ec9f99478fa0071c5659734da
- package2059718bytes/c907d265a8a5910906c4270de9f997ad9bc0a8705d4485acec51fc5a6e5ed223
- bootstrap2766741bytes/2afc43456238d77cc7e0399b9d67f237e16fb57eb510dfb15fae65c4a24b8c62

Frozen3600s SDK command,3780srunner,3840souter,180spublication,240sretrieval,
120sACK =4380swhole reservation. Local launch and remote bootstrap must still
verify that reservation fits before21UTC. Bootstrap also rechecks actual boot,
instance, process census, exact prior received compile receipt and shutdown
unarmed state. No scientific runtime or launch attempt has occurred yet.

Next: dense_full_0928 is authoring prospective numerical/raw-wire/lifecycle/
clock auditor+mutation tests in cho105_review_v1. research_redteam_0928 is now
tasked with independently reviewing that auditor when ready; no edits to its
owned files, no remote. Root must review final auditor/tests before launch of
the prepared package. sdk_resident_0928 is independently doing only the fixed
four-geometry local memory feasibility scan. Existing VM remains idle/unarmed;
its most recent actual state is the acknowledged compile, not a fresh poll.

## 15:48 UTC: one CHO105 full-cold runtime launched and still active

Prospective auditor freeze complete. Root read full audit_terminal.py,
native_reduce_model.py and test_audit_terminal.py. All21synthetic/mutation
groups passed once in0.644s; redteam independent review also GO.
Auditor SHA7bd81f89090f872c3c6404840460fb200c520713b18eda0f7ce7bcace57d462c;
tests73d46c29cf81256c55c1704873347d088d7b0a7055cd5a6a47a9006b86a228a8;
test-resultfbb12d3f71b30c30c9ab6f9d60b68070ad0565c0ecaa65fa7ed319e912538f61.
Root recorded cho105_runtime_v1/ROOT_PRELAUNCH_REVIEW.md before launch.

Actual launch occurred ONCE around15:45:58UTC. Bootstrap prechecks passed and
returned one detached acknowledgement. Same pinnedboot
f8e6ec29-0289-483e-b26e-de0fb325fd54, instancei-05427334d0e0bf830,
ubuntu@13.49.240.46. BootstrapPID50759/PGID50759/SID50759/startticks18668592;
supervisorPID50760/startticks18668592; runtimePID50761/PGID50761/startticks18668859.
All three exact identities were live in progress-v1 and progress-v2. Latest
runtime progress120.89s,165326848bytes process-group RSS,3processes; no receipt
yet and no numerical outcome observed. Guard job active, shutdown stillunarmed.
DO NOT launch another scientific job, retry this namespace or reprepare it.
Next heartbeat observes this exact operation; collect/verify-ACK/ACK only after
terminal publication, then run the frozen local endpoint auditor on returned
output with returned closedfixture and actualadmission. Root owns all remote.

Root also checked indexed primary extracts for ICS2019QEq+SAI and HPDC2024GFSAI.
Direct PDF opening failed, so no complete-reread claim. Decision note:
PRIOR_ART_CHECK_1538.md. Preconditioning, reuse and architecture-aware FSAI are
established; the host iteration gain alone cannot substantiate novelty.

Four-geometry exact3000-row packing finished locally(33.47s), preserving current
seed-0 permutation. Nine-array bytes20x50=9354,25x40=9156,40x25=8976,50x20=8994.
No geometry-only compile is justified. Result7205fe3c2f15432deb1f07d3bdf8df2fbf490d1ab849e399a61b026fe8b71791;
sdk_geometry_capacity_v1/REPORT.md explains scratch costs and nonbinding fit
estimates. Root read full analysis code and report.

Concrete next LOCAL source hypothesis: kernel's Q_READY(8) branch still calls
spmv_mod.begin_carry although wrapper_phase is private and never assigned8;
native_q_ready is already a failure stub. Root confirmed this in current source.
SDK author now prepares a fresh3000-row ABI28 candidate removing ONLY that
unreachable branch, with exact unchanged remaining source/inputs/math/limits,
diff, reachability proof and tests. No other buffers/shared tasks are to be
deleted. Dense reviewer independently checks it. DWARF attribution suggests
1536instruction bytes plus some exclusive state may be retained, but is not a
promised linker delta. No new compile is authorized internally until root has
reviewed the new evidence and the current runtime is terminal/received.

## 16:00-16:12 UTC: complete cold CHO105 endpoint accepted; no speedup claim

The one CHO105 runtime finished successfully in490.6121s. Root observed terminal
state in progress-v3, then collected, locally verified and acknowledged its
188-file evidence once each. Receipt SHA
599f826f2124fc559f1fb41b4e49f678317f540dcbc55f5c012ef4075052f072;
actual ACK SHAee02dc965d47382c56f209aa8937bc46757f398ee61aca363f3392d16b00cb3e.
No timeout/fatal/monitor error/leftover descendants; exact original-boot owner
handles inactive. ACK reports all jobs received, shutdown false/deadline null.

Frozen auditor ran ONCE locally in0.3467s, no source or gate changes:
cho105_review_v1/actual-terminal-v1.json,
SHA7b5d271d842c131fda288dc451e0abe05f2d259ef64aebe4eea1e1ba874b47db.
48updates,3checkpoints,51H products,2restarts,560solver SUMs. Independent original
H32/chi32 endpoint relative projected residual4.574802540844433e-7, maximum
charge error6.251924557221233e-7, scaled neutrality3.26187105110429e-9: all fixed
gates pass. FirstHp/lastHq empirical gamma117 gates pass all210 entries. Cold
zero state, single chi/B upload, full static persistence and all83raw readbacks
join. The recorded specified whole-root bracket is3,708,288cycles, not device
wall time or a speed comparison; root end precedes final callbacks.

Independent reviewer rehashed all188receipt files, all admitted builds and8
admission evidence mappings, and joined source/ELF/process/session/receipt/ACK:
research_redteam_v1/CHO105_ACTUAL_CUSTODY_REVIEW.md. Root read the full review.
Conclusion: one complete cold CHO105 solve by the new2D resident controller has
an independently accepted endpoint. This is an integration milestone, NOT a
3000-row solve, an established speedup, a new arithmetic theorem or publication
readiness. The auditor's stronger full_solver_qualified=false remains unchanged:
full intermediate recurrence/allH products were not independently replayed.

Pruned3000ABI28 source reviewed: only434bytes of unreachable Q_READY branch
removed;1008other source files identical;manifest
316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566.
Independent source proof/mutations PASS(deadqready-review-v2.json). Root read
derive/tests/exactdiff and independent review. First local compile preparation
sdk_pruned_compile_v1 PASSED; no launch/remote write. Package9320671bytes,
SHAb03fb2b38d0f31a05b91fd703c49f11b74d3c515bb2708de7149a3997ba5fdd6;
bootstrap12563914bytes/78666063797bee3fb7df25c33c6ca23b739037d7ac239c5b3b57c9b8cad52d04.

IMPORTANT bounds review: inherited1680s admission is NOT a hard complete
compile+publication+retrieval+ACK bound. Child1440 plus collection180 andACK120
already exceeds it before other costs; publication could wait to absolute
deadline. Do not launch preparedv1 or label1680s complete. Preserve it untouched.
research_redteam_0928 now owns fresh sdk_pruned_compile_tools_v2 source/tests
with bounded publication and an honest conservative whole reservation, compiler
unchanged1200s. Root must review and prepare fresh local/remotev2, then launch
only after prechecks. Currently no remote scientific job is active.

New local hypothesis approved for SOURCE+TESTS ONLY: common-scaffold CHO105
all-compensated control versus ordinary-Hp/accurate-Hq selective policy, ABI30.
Root read selective_accumulation_v1/PLAN.md. Dense author owns derivation,
source/manifest/tests; SDK author independently reviews. Physical h_mode remains0;
separate internal selector covers train accumulation, merge, owner arrivals,
final correction with unconditional reset. No changes to matrix/input/solver,
quality gates/setup/conversions/root boundaries. Freeze both policies before
outcomes. No compiler/runtime for these candidates yet.48/51eligibleHp calls is
94.1% of H count, NOT time; communication and scalar reductions remain, and
rounding may increase iteration count. Known selective-accuracy/reliable-update
ideas are not themselves novelty. Any measured gain must be complete accepted
cycles and remain limited to the tested small system until scaling is shown.

## 16:16 UTC: fresh pruned3000 compile active; paired-policy local prep

Root reviewed the complete boundedv2 adapter/control/tests and inherited
bootstrap/compiler/termination sources.13tests pass. V2 preserves unlaunchedv1
and requires2400s before21UTC on both local launch and remote bootstrap;
publication is capped120s. Exact reservation includes120launch+1440child+
42termination+30guard+120publication+180retrieval+120ACK+348margin. It is a
conservative operational reservation, not a guarantee against external failure.
Compiler unchanged1200s; candidate unchanged, no runtime packaged.

One actual compile-only launch succeeded around16:15UTC:
sdk_pruned_compile_v2;
remote/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v2;
jobqeq-sdkresident3000-pruned-compile-v2-20260928.
PID/PGID/SID51585,startticks18845292,pinnedboot
f8e6ec29-0289-483e-b26e-de0fb325fd54. Fresh bootstrap reverified original host,
allpriorjobsreceived, no compute conflict and shutdownunarmed before writes.
Progress-v1 sees bootstrap live, no receipt; compile progress log has begun.
DO NOT launch another remote job or retry. Observe this exact operation, then
collect/verify-ACK/ACK when terminal. Full reservation fits with ample margin.

Prepared package9320679bytes/SHA
761ffac5405a6c50bfdd5282deee26768068cec8d094e011af2644e57a956409;
bootstrap12563943bytes/SHA
45a4463c1e13acf2f5422cceccf1fc5a338e44230f204acecf924aecc631dd49;
adapter3e7d96cbca7f573f89dd1ffa54f07c96d81bf81139f35aabb709e1b31311955b.
Prelaunch review: sdk_pruned_compile_v2/ROOT_PRELAUNCH_REVIEW.md.

Parallel local tasks, no remote authority:
- dense_full_0928: selective_accumulation_v1 pairedABI30 source derivation/tests.
  Same44sourcefiles betweenarms, compile parameter accumulation_policy0/1 only.
- sdk_resident_0928: selective_portable_v1 authenticated driver/contract+fakeSDK
  tests, after critique selective_accumulation_review_v1/CRITIQUE.md. API takes
  explicitexpectedpolicy in load_inputs/check_admission/verify_session and CLI.
- research_redteam_0928: selective_audit_v1 prospective numerical auditor/tests,
  exact old mathematical gates/immutable KKT reference, plus newpolicycensus.
  Source/static admissions will be pinned before launch using explicit binding.

ABI30 addsarith_status[8]u32, initiallyzero onall35PEs. Successfulfinalpolicy0:
[0,H,1,1,0,H,1,0]; policy1:[1,H,1,1,K,C,0,0]. Existingpilot[23]/bridge[14]=30.
42exports/85D2H/66080rawwords. Compilerparams add accumulation_policy; immutable
input/matrix unchanged. Portable remainsreadbackonly; fullendpoint auditor
requires externally selectedpolicy and exactprelaunchsource/staticbindings.
Root must read/review all final sources/tests and join actual compile evidence
before any selective runtime. No candidate compilation or runtime yet.

Critical feasibility caveat: oldCHO105online residual atupdate48 is only2.78%
below5e-7. ChangedHp rounding may add another checkpoint/restart and erase
arithmetic savings.48to64updates would illustratively need>25%lower average
updatecost, not a prediction. Compare whole acceptedcycles of both newmatched
arms; do not select winning kernel-only statistics or adjust thresholds.

## 16:24 UTC: pruned3000 compilation ongoing; ABI30 pair frozen locally

One read-only progress-v2 observation sees the same bootstrap identity alive,
no receipt. Compiler progress reaches420.17s,4processes,9.42GBprocess-groupRSS.
No terminal outcome is known. No new remote scientific job has been launched.

ABI30 paired sources are now frozen at selective_accumulation_v1:
candidate-allcomp-v1 manifest62560bytes/SHA
41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33;
candidate-selective-v1 manifest62568bytes/SHA
fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18.
All44sourcefiles byte-identical betweenarms, onlycompilerparameter differs;
three common files changed(kernel/layout/native),35matrixmodules unchanged.
24source/state/arithmetic tests pass. Root read full derivation,tests,commondiff
and latch/reset/READY/native-complete call order. SDK independent finalsource
review is pending, including machine-readable common-source evidence.

Root authored selective_compile_tools_v1/adapter.py andcontrol.py, required
explicit--accumulation-policy, exactbothpins, separateallcomp/selectivenamespaces,
source-onlypackaging,1200compiler/2400reservation/120publication. Dense agent
independently reviewing and authoring blocked-network/process tests; production
still prefreeze (last root edit rejectsbooleanpolicy/params). No prepare/package
or compile invocation for these policies yet. Root needs finaltests/review before
localpreparation; launch only afteractive3000job is terminal/retrieved/ACKed.

Portable ABI30 prepared locally: driver8285bytes/SHA
453ed959d48eec08f48c9d234c39bb11c80e01a701cb9272da1121f9a6988c53;
contract12347bytes/SHA
19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f.
27fakeSDKtests+3in-memoryadaptationtestsPASS. Root read full generateddriver,
contract,derive/testderivation/testgenerator/fulltestsource. No actualadmission.
Sameinput/matrixpins;85D2H/66080rawwords; crosspolicy andboolmasquerade rejected.

Redteam owns selective_audit_v1 prospective auditor+synthetic tests, stilldraft.
Explicitpolicy CLI, explicit prelaunchbindingpath+SHA andactualadmissionSHA;
binding must fixbotharms beforeoutcomes. Exactmathematicalfunctions inherited
from oldauditor, ABI30+policycensus added. Root review/tests still required.
Dense also tasked with selective_review_v1 all35initialized-ELF/static adapter,
coordinating source-review schema withSDK reviewer. Root will join actual
per-policy admissions after compiles; immutable localKKTreference is reused.

New prospective ROOT_COMPARISON_RULE.md: a gain must beat the strongestaccepted
accuratecontrol, minimumofpreservedABI29 3,708,288cycles andnewABI30allcomp if
accepted. Reportbothcommon-scaffoldpairandbestcontrolcomparisons. No credit
for merelyoutperforming a slowerinstrumentedcontrol.10%followup threshold is
againstbestacceptedbaseline; correctnessgates unchanged. NoABi30nativeoutcome
has been observed when this rule was fixed.

Prospective auditor is now authored/frozen: selective_audit_v1/audit_terminal.py
11904bytes/SHA4fff548212b79382462cc7a75387a66d780d8b2c83c2a22ce94e479eed5c2145;
tests82728b5ee780313b8b28266e24c20376eaebe5dae9d5a3f2b535559d08b4dd3c;
testresult2adcbf8104b09a10488969cc0a2d7ee34490a73c43647ea49e4a39fe273af021.
46outergroupsPASS(21inheritedgroupsperpolicy;19math/operand/clockfunctionsAST
identical),1.108s local. Root read fullauditorandtests: no requestedchanges.
Root-authenticated binding must pin BOTH actual compile admissions/source/static
reviews/receipts/ACKs plusfrozenaudit/portable/source identities before eitherrun.

Redteam next owns selective_runtime_tools_v1 SOURCE+TESTS adaptation of the
existingruntimecustody (explicitpolicy,85D2H,newportablepins, bothactualadmissions
prebound, separatefreshnamespaces, same3600runtime/4380wholebound or reviewed
largerreserve). NO preparation/remote byagent. Rootstillownsactualadmission
assembler, finalreview/preparation/dispatch. Dense andSDKsource/compile reviews
remainactive; next rootturn reads their completedreports beforepreparingpair.

## 16:49 UTC: pruned3000 failed; matched ABI30 cold runtime control active

The pruned3000 compile finished FAIL_COMPILE, rc1, 1011.39480876 seconds.
It again failed the PE-memory linker limits (.data.hi/.bss/task table); no ELF
was retained. Removing the unreachable branch was insufficient. No runtime was
executed. Outer process custody is known terminated, with no surviving children;
the linker's worker-termination diagnostic does not itself imply a live worker.
1025 files retrieved and exact receipt acknowledged; all prior jobs received,
shutdown unarmed. No repeat of this disproven small-pruning hypothesis.
Receipt: 3ceed806210393f2d6a7a2331e88c6cd9f607586eb220aa17630ed02d85ab2ef.
ACK: e24321618bff80d3fbd8bde5f240e3cc44009b474418b0c9e0bebd631cb847a0.

Both paired ABI30 policy compilations subsequently PASSED, one at a time with
complete retrieval and actual ACK before the next job. Each retained35 compute
and14 auxiliary images;115 retrieved files. Actual static all35 audits and the
actual admission joins also PASSED. No runtime outcome was used for these gates.

Policy0 (allcomp), selective_compile_allcomp_v1:38.491250689 seconds;
max section/load end42656. Receipt82ae4ded2018b86ed34e3f5c4b67f66177394951456c57c3961c277ed9269776;
ACK71f366447cefebded7edb575ef5aeeba0529e595e35aa4884a95aeba1de8a2c6.
Static selective_review_v1/actual-allcomp-v1/result.json:
552b86e1447c0343a43d6b3a79f303200987223627381cddbdb8e96f8f9d0ea2.
Admission selective_admission_v1/actual-allcomp-v1/admission.json:
17fc6daabc47b54bd29cc29bbc8a09fd83923baba0133d588cdf5ac5fe9af8fe.

Policy1 (selective), selective_compile_selective_v1:38.492598020 seconds;
max section/load end43264. Receipt41bb155998041e051cc4a41f52b960f89fe6fec1498180912f49b8ba665a520c;
ACK2bdd7231851da0c101e6983665bb4ae2b8644343adeebbbd1d199c29e3a40d1e.
Static selective_review_v1/actual-selective-v1/result.json:
d31a37da4e402b560ae8ad5b0877c9bba7d80ed31f1c3fd7db18395e2a2da29c.
Admission selective_admission_v1/actual-selective-v1/admission.json:
26e33f5e5f195afd1b461373960f583e75fe5e9fbe335dbd409f7469f00ad4a0.

Final static parser v2 SHA d4069a7874cc295cd7a498cf959e8da597faa9aeca3d1ebbf2758145d91c5132
preserves v1 and narrowly accepts SDK file-backed NOBITS zeros, checking every
represented byte and PT_LOAD coverage;6 synthetic groups PASS. Each actual audit
verified315matrixobjects/67410bytes plus35x32byte zero arithmetic-status objects.
Assembler b36c305370b8b522253b2b617b35c47503c93bdd87f36e92e4d794f9571e7772,
12 tests PASS. Root fully read final implementations/tests and inherited joins.
Independent paired source review a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e
has15 checks PASS. MANIFEST_READING_NOTE.md explains stale inherited descriptive
fields without altering frozen sources/manifests.

Root binding, fixed before either runtime outcome:
selective_audit_v1/ROOT_PRELAUNCH_BINDING_V1.json SHA
6997de9aaa47561cc1d646aec77a4c27af95239aefbf8370d9b723ab9482d98f.
Both actual admissions/static/source/receipt/ACK and frozen numerical auditor are
joined. No reference bytes/auditor packaged. All numerical gates remain fixed.

Runtime tools selective_runtime_tools_v1:adapter fd090cada38bf2e172ffbe2dbfb1b2f3b6584bef99b98ce5f874cb0867302e5a;
provenance b44d86cb429ca514062ede29d1d697bd8dcc3e39ab0577a0408c21d992dc9930;
runner4fecf8640a0f51a1608d8cb92e7f896858f02804ca59279b0078db452ae8e449.
12 synthetic test groups PASS, independent SDK reviewer GO, root read all source,
tests and expanded bootstrap. Honest whole reservation4800s, simulator3600s,
runner3780s/outer3840s, bounded180s publication. See ROOT_PRELAUNCH_REVIEW.md.
Both local runtime packages prepared before either outcome:
allcomp package5f9f401d61cf092c6aa169f2cbca7352e1d637161dfe4fe0af7c57597d53900e,
bootstrap5116b353ec90ba3b713f652f4e13eede7a8eb2a656908aeeb88ca0ecac661130;
selective package785cbe705db8823227d2c0a15a5d89217be6d4956cdd31295203a1d9d7fa03fa,
bootstrap0187dd0f09f71432011765dc92738e288d7fecb702dd27426ee9cccd978d71e6.

ACTIVE REMOTE JOB, launched once around16:48UTC:
local selective_runtime_allcomp_v1;
remote/home/ubuntu/qeq-cho105policy-allcomp-20260928-runtime-v1;
jobqeq-cho105policy-allcomp-runtime-v1-20260928.
Bootstrap53640/PGID/SID53640/startticks19043859;
supervisor53641/PGID/SID53641/startticks19043859;
runtime53642/PGID53642/startticks19044122; original pinnedboot unchanged.
Progress-v1 at16:48:43UTC sees all three identities live, no receipt.
DO NOT launch another job or retry. Observe this exact job, retrieve, verify ACK,
acknowledge, and run the frozen policy0 endpoint audit. Then launch already
prepared policy1 only with4800s remaining and clean prior custody. Runtime CLI
progress/collect/verify-ack/acknowledge take --output only.

No new speedup or publication claim. Best accepted control still3708288cycles.
Small matched selective test is justified as a cycles-to-accepted-solution test;
3000-row memory/scalability remains unresolved. Dense agent now inspecting local
evidence for a substantive memory/architecture change, not another tiny prune;
SDK agent independently reviews actual pair preparation/binding. Agents remain
local-only. Root owns all remote actions; VM shutdown remains unarmed.

## 16:51 UTC: unchanged active control; parallel local reviews

Read-only progress-v2 confirms the exact policy0 bootstrap/supervisor/runtime
identities still live, no receipt; sampled runtime progress120.92seconds,
three processes,165875712bytes RSS. No failure or numerical result is known.
Do not duplicate this launch. Policy1 remains prepared but unlaunched.

Dense agent is completing a source/ELF evidence-based3000-row structural memory
plan; preliminary inspection points to the large barrier/state dispatcher rather
than tiny divide/sqrt helpers. No new candidate/compile authorized by that agent.
SDK agent reviews actual paired admissions/binding/preparations read-only.
Redteam agent now checks primary-source prior art for the precise selective-Hp /
accurate-Hq hypothesis and its publication limits. No conflicting remote jobs.

## 17:04 UTC: paired control completed; selective runtime active

Policy0 runtime completed487.031204735seconds, rc0, known terminated, no fatal,
timeout, monitor, log-limit or surviving-child errors.191 files fully retrieved.
Receipt11e20fa349763909adcb0333437710aa10fa348f831b03b1e5c8e3817f2ef8d6;
actual ACK5af7f5f336a7f917cfb79a5b39fa7628a46f52ff0a904664f40ab1add62282d3,
all jobs received and shutdown unarmed.

Frozen numerical auditor PASSED on actual-allcomp-v2.json,
SHA54ae77c1027144a2036f0148fe5c0264f5be12e4a2942e2a9925d0e14b85b818.
48updates,3checkpoints,51H,2restarts,560SUMs; whole root3714513cycles.
Independent residual4.5748025408444327e-7, max charge error6.251924557221233e-7,
scaled neutrality3.26187105110429e-9, online residual4.861170168624085e-7.
FirstHp/lastHq all210 rows PASS; all35 arithmetic ledger[0,51,1,1,0,51,1,0].
Endpoint/counters match preserved ABI29; selector-bearing control costs6225extra
cycles (about0.168%). Strongest accepted comparator remains3708288cycles.
Independent outer-custody closure is assigned to SDK agent; no gain claimed.

Audit invocation v1 is preserved as failed: root accidentally supplied the source
candidate directory as --fixture; closed three-file fixture check rejected its
extra source files before numerical acceptance. V2 uses authenticated retrieved
fixture instead. Auditor, binding, thresholds, captured data and VM run unchanged.
This was a corrected LOCAL audit invocation, not a second scientific execution.
Future audits must use retrieved/fixture, not the source-candidate directory.

Policy1 launched ONCE after actual policy0 receipt ACK, around17:03UTC:
local selective_runtime_selective_v1;
remote/home/ubuntu/qeq-cho105policy-selective-20260928-runtime-v1;
jobqeq-cho105policy-selective-runtime-v1-20260928;
launch bootstrapPID54359, original pinnedboot unchanged.
No repeat or overlapping job. Next: observe exact identities, collect terminal
result, verify/ACK, then frozen numerical audit using policy1 admission/binding
and the returned three-file fixture. Both packages/source/rules were frozen before
either native outcome. Compare against paired3714513 and best3708288 only after
acceptance and full outer-custody joins.

Root read independent PRELAUNCH_CLOSURE_REVIEW_V1.md (GO, no outcome access) and
resident_split_feasibility_v1/ASSESSMENT.md. Actual standalone3000 operator ends
at46272B, leaving1856B below unchanged48128gate. A separate scalar/phase coordinator
needs a genuinely small worker continuation; merely moving divide/sqrt is weak.
Full3000 this evening remains NO-GO based on missing SDK residentELF and retained
simulator durations. Dense agent now works on local phase/packet/storage budget
only; no compiler/candidate. Existing dense full build in a longer future window
is the concrete full3000 route. Root read focused selective-accuracy novelty note:
reliable-update/inexact-Krylov precedent is clear, >=10%small-case gain is a
follow-up criterion, not publication evidence. No claimed new algorithm.

## 17:17 UTC: accepted modest selective gain; one fixed replication pair

Policy1 finished460.320003245seconds, rc0, clean known termination.191 files
retrieved and actual ACK completed; alljobsreceived and shutdownunarmed.
Receipt1b32c46c6752f591f1592bc711703a6e7ea70e15ecb5c50c56008f51904acf80;
ACK20cc084e83f5f625bd47196a35ca8adc12d3f02a5708b9adedd68601b1d89591.
Frozen audit selective_audit_v1/actual-selective-v1.json SHA
9b43c840011b8697b62e1005209f1774faa6f6fd49822d135992dac5b211df0c PASSES
unchanged endpoint/product/census/raw persistence requirements. This invocation
used the correct returned three-file fixture and required no correction.

Result:51updates,4checkpoints,55H,3restarts,602SUMs; complete root3492173cycles.
All35 arithmetic ledger[1,55,1,1,51,4,0,0]. Online residual4.2142696088376397e-7;
independent true residual3.874332515118132e-7; maxchargeerror3.495209736359417e-7;
scaledneutrality4.240431717726903e-9. FirstHp/lastHq all210 observed entries pass.
Whole-trajectory replay/universal arithmetic theorem remain unclaimed.

Independent actual custody review PASSED for both first-pair policies, including
closed191file inventories, exact retained payloads, process/group identities,
fatal-log scan, launch/retrieval/ACK sources+intents+stdout,49original ELFs plus
3declared SDK auxiliaries, and frozen numerical audit bindings. Root read notes:
selective_accumulation_review_v1/POLICY0_ACTUAL_CUSTODY_REVIEW_V1.md;
POLICY1_ACTUAL_CUSTODY_AND_COMPARISON_V1.md (SHAb64db2cfc7cf485e789e6aa4f7bcb33dc3e301e642b31b8a4180ffa3fa8268cc).

Accepted complete-root comparison, first pair:
- Preserved ABI29 accurate:3708288cycles,48updates/51H.
- Matched ABI30 accurate:3714513cycles,48updates/51H.
- Selective ABI30:3492173cycles,51updates/55H.
Selective saves216115cycles/5.8278914691% againstbest,222340/5.9857106436%
againstpaired. Best speedup1.0618855366x. This is a real modest single-case
engineering improvement, below prospectively fixed10%promotion threshold.
No3000-row solution, new algorithm, generality or publication claim follows.
Do not infer standalone-H costs by dividing these complete-solve totals.

Root and redteam agree to exactly ONE paired replication for verification,
not tuning/promotion. ROOT_REPLICATION_PLAN_V1.md fixed before replication.
No changed policy/checkpoint/gate/order, no newcompile, no outcome-dependent
third run. Reuse ORIGINAL binding bytes (false outcome flag records original
prelaunch chronology, not new ignorance of first-pair results). Report all runs.
A lucky faster replicate cannot erase first-pair below10%decision.

Both v2 packages prepared before either replication outcome; respective payload
identities exactly matchv1. Require9900seconds beforefirstdispatch (2x4800 plus
300localreview), checked beforelaunch; each dispatch stillenforces4800remaining.
allcomp-v2 package9cfec17e6535b0e17f7d6c3c07a477492dc7a8c98b3f0f32889ea13ef3b44515,
bootstrapd4ec1a5a9896af73c6a7eea8ab8d1cbf4ec516742e24c462351d261c461614ae;
selective-v2 packagee1da71c1069f2197bb472009810226ce9d12ade4bba8f76cd5e08ad133360286,
bootstrapfae2827b09ca016dce167b952a3dfcfc3f72b85290a9a496c35747ffe2714d94.

ACTIVE REMOTE replication control, launched ONCE around17:16UTC:
local selective_runtime_allcomp_v2;
remote/home/ubuntu/qeq-cho105policy-allcomp-20260928-runtime-v2;
jobqeq-cho105policy-allcomp-runtime-v2-20260928.
Bootstrap55012/PGID/SID55012/startticks19213256;
supervisor55013/PGID/SID55013/startticks19213256;
runtime55014/PGID55014/startticks19213519; pinnedboot unchanged.
Progress-v1 at17:17UTC:all identitieslive,no receipt. Do not overlap or retry.
Next observe/collect/verifyACK/ACK/audit with fresh output names; then launch
already prepared selective_runtime_selective_v2 if deadline/custody allow.
After that pair stop selective remote optimization for this window.

Root read NEXT_OPERATION_AFTER_SELECTIVE_V1.md: no qualified real intermediate
case ready. R1_1000 is MD STEP1000 of water3000, NOT1000rows.192rows is a principal
submatrix;1500PEbuild is still a two-update3000row pilot. Do not mislabel these.
Dense agent completes source-only phase/packet budget; preliminary438B worker
data leaves<=1418B additionalcode undercurrent1856Bmargin, with substantial
coordinator handshakes. No newarchitecturecompile is justified yet. VM stays on
and shutdown timerunarmed until21UTC, perauthorizedwindow.

## 17:21 UTC: replication control still running

Progress-v2 confirms the same allcomp-v2 bootstrap/supervisor/runtime identities
live, no receipt, sampled elapsed241.83seconds/3processes/166023168bytes RSS.
No new numerical result or failure. Selective-v2 remains prepared, unlaunched.
Dense source accounting refines the worker data floor to440bytes after alignment,
leaving1416bytes (not1418) for all added code/descriptors/spills. Final packet and
lifetime note is pending; this is not a fit proof or authorization to compile.

## 17:33 UTC: control replication matches; final selective replication active

Allcomp-v2 finished489.014300867seconds, rc0, clean known termination;191files
retrieved. Receipt e324b1fcd947cab7ed1a26cbccbc63dd60e3e4a5559ca1a2a279e767b487dc1f;
actualACK f623a750ca0241a715884f557eed2eb8496063c74a0319e3f23d09bf8998641d,
alljobsreceived, shutdownunarmed. Frozen local audit
selective_audit_v1/replicate-allcomp-v1.json SHA
c99c48f07f3e47dea2383a3c756d9347519bc6257d7c6d93bd026394aa728c6f PASS.
48updates/51H,3714513rootcycles and identical endpoint metrics to firstABI30
control. SDK agent now independently verifies actual custody and word-level
repeatability locally; no reference recomputation or numerical rerun.

Remaining deliberate selective replication launched ONCE at17:32UTC, after
control actualACK and with4800second reservation remaining:
local selective_runtime_selective_v2;
remote/home/ubuntu/qeq-cho105policy-selective-20260928-runtime-v2;
jobqeq-cho105policy-selective-runtime-v2-20260928;
bootstrapPID55791, original pinnedboot unchanged.
DO NOT overlap/retry. Observe exact job, collect/verifyACK/ACK, run frozen policy1
audit with returned fixture, and independently join custody. No third run or
selective optimization follows; report both complete pairs withoutbest-ofpicking.

Root read completed resident_coordinator_contract_v1/DESIGN.md and full
check_requirements.py.27phase/12opcode prospective design,440B addedworstworker
data,1416B remainingcode/resources,304B coordinatorrawdata. Conservative split
adds561handshakes/broadcasts atK48/C3; fullfailureprotocol/code/fitunproven.
Existing712B twoHhistory receives NO removal credit withoutnewobservationABI.
Decision remains NO-GO for speculative split compilation/currentfull3000launch.
Dense agent now independently audits LOCAL readiness of existing fitted dense
full3000 source/build/portable/numerical contracts for a future explicitly
authorized longwindow; no solver, newcandidate or remotework. Distinguish missing
proofs and actualbounds from13h planning estimate. This is preparation only;
today's21UTC deadline and unchanged correctness/custody limits remain in force.

## 17:45 UTC: final replication retrieved/ACKed; local full-size preparation

Selective-v2 completed459.394257661seconds, rc0, clean known termination;
191filesretrieved. Receipt e35e0fdacb56a043a71e74076c95e62fbd333cbf44ce8838369b86200652f1ee;
actualACK ee36af539058ab5d9b23d76f510acb3837efe68590164ef5af2432989e5b484e,
alljobsreceived and shutdownunarmed. No remote scientific job remains active.
Frozen numerical audit selective_audit_v1/replicate-selective-v1.json SHA
1f8f528e39186305e4343ccb56bd061dd3926f35a9a0a74114f0718e3491e975 PASS,
same51updates/55H/3492173cycles and identical endpoint metrics asfirstselective.
SDK agent now completes independent actualcustody and wholelogical/raw-word
comparison for this finalreplicate. No thirdselective run is planned/justified.

Root read POLICY0_REPLICATION_CUSTODY_REVIEW_V1.md: exact outerclosure PASS,
all85logicalarrays/66080words and85rawwirefiles/66080words matchfirstcontrol.
Onlyjob/namespace changed; source/input/build/driver/binding unchanged.
Bothcompletepair endpointresults currently support repeatable5.8279%fewercycles
againstpreservedbestaccurateABI29; finalpolicy1word-levelreviewpending.
This remains single105atomcase engineeringprogress, below10%promotionthreshold.

Root read dense_launch_readiness_v1/READINESS.md and distinction between
measured2200s twoH orchestration and illustrative57H/12.98h scenario. The57H
tuple is also a syntheticfixture, NOT a nativeiterationprediction.213Hcap scenario
~48.36h and400H~90.78h are planning estimates, notbounds. Nofull3000launchfits
today'sremainingwindow; future24hauthorization would permit anattempt, not
guarantee unchangedcapsfinish. No newwindow is inferred/authorized here.

Remaining work is LOCALONLY source/tests preparation for a futurefull3000 run:
dense agent owns dense_admission_tools_v1 actualABI27 evidence assembler and
20array+startRPC verifier; rootreview requiredbeforeactualadmissionpublication.
Redteam owns independent review/negative tests underdense_admission_review_v1.
Preserve1004source/1018build inventories, source/static/compileACKproducerproof,
closedfixtures, typedfields, and existingprefix-onlyruntimeCSRobservations.
No newcandidate,recompile,solver/reference,SDK orremote byagents. Rootownsall
remoteactions; VM remainsrunning/unarmed untilauthorized21UTCdeadline.

## 17:54 UTC: selective verification fully closed; dense preparation ongoing

Root read final POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md,
SHA dd74204c3dc96d1f7880b2e3d59076d1392f61fa20b9fe39beba21c2b34ca02b.
Independent actual policy1-v2 custody PASS, all85logicalarrays/66080words and
85rawwirefiles/66080words exactly reproducev1. BothABI30policies have two
matching acceptedruns. Allfour endpoints and actualreceipt/ACK/fatal/process/
source/ELF/rawjoins are closed. Supportedgain remains5.827891%vsbestABI29 and
5.985711%vsmatchedABI30. No confidenceinterval/generalization/physicalhardware/
publicationclaim. Selectiveverification COMPLETE; no furtherrun proposed.

Root read ABI27_CONTRACT_REVIEW.md and draftdense_admission_tools_v1/assemble.py
(first230lines separately to recover one truncated earlieroutput). Draft/tests
and independentreviewstillpending; no actualadmission has been published.
ABI27 differs materially:28D2H/20arrays+start/1000PEs, serial-row exactNeumaier
productreplay,16entryCSRvalue/columnprefixes, fullrowptr/tag. Do notborrowABI30
85read/gamma117/zero-upper-u16 assumptions. RawPASS maypreservecap/error;
release requires numerical.online_and_independent_endpoint_pass plusactual
outercustody. Successfuldriverhasno runtime_sessions_requested field; use
actualprocess/counters. Prefixproof mustnotbecome fullCSRruntimepersistence.

Denseauthor continues source/tests; redteam independentproducer/negative review.
SDKagent now assigned LOCAL SOURCE+TESTS ONLY dense_runtime_contract_v1:
externallybound ABI27 packageprovenance/returnedsession validator, no transport,
launch, prepare, futuredeadline selection or actualpayload. No actualadmission
publication byagents. Exactadmissionproducerpin willbe coordinatedafterfreeze.
No remotejobs; original21UTCwindowstillactive, VMshutdownunarmedatlastACK.

## 18:07 UTC: actual dense compile admission published locally

Root completed the full assembler/test source review and read the independent
ADMISSION_SOURCE_REVIEW.md. Frozen assembler SHA
44f05a75b9e933dbdaeb5845e85d534c372f327ab282456e626abddbe8df2bbf and test SHA
1b7841ac9607d74c5d36461eb7aa45a3eb7e7480a5de06709d9140b67d5c9524 matched.
The prior 13-group bounded test result was reused, not needlessly rerun.

Root invoked publication exactly once into fresh
dense_admission_tools_v1/admission-v1. Publication capture v1 records one
known-terminal process, rc0, no failure, 3.8428279999934603 seconds. Actual
admission.json is 297807 bytes, SHA
b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6.
The closed historical evidence set contains 17 supporting files and joins all
1004 source and 1018 build files, original compile/ACK, complete static
initializers, and the 20-array-plus-start source/RPC/portable mapping.
No remote operation, SDK invocation or numerical solve was performed.
Runtime admission, endpoint acceptance and performance claims remain false.
Dense author independently checks the actual publication and capture locally.

Root also read the full dense_runtime_contract_v1 contract/tests and exact
preserved ABI27 driver/raw-auditor source. Current validator is 22139 bytes,
SHA fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46;
tests are 18645 bytes, SHA
b6c02d8fd634a3732f648a64c68ffea34982620849cd621ef9cea4156930786d.
Author reports 19 synthetic groups PASS in 1.430 seconds, captured in
TEST_RESULTS_V1.json. Earlier synthetic SHA-transcription failures are recorded.
No actual trust document or runtime package exists. Independent final source
review is running. The validator preserves the exact 28 D2H / 34 operation /
68 event lifecycle and cap/error nonacceptance; reason-1 endpoint pass remains
pending independent audit-process and complete outer custody.

No remote scientific job is active. Selective CHO105 verification is complete;
there is no third run. Full 3000-row runtime still cannot credibly fit this
window. Local readiness work is not a new scientific or publication result.
Keep the VM running with shutdown unarmed until the unchanged 21:00 UTC limit.

### 18:09 UTC: independent local closure complete

Root read dense_admission_tools_v1/PUBLICATION_CLOSURE_V1.md (SHA
99f48671305bdcd08b51e5bc7d749034a82b7c6043a859fa3d09a218a1b59e19):
actual publication closure PASS, all 17 evidence files and closed inventories
join the preserved receipt/static evidence; exact publication result SHA
43fe76dcf5552730cad3d3f994bd0165383ae72098325c810d674089921a61ba.

Root read dense_admission_review_v1/RUNTIME_GLUE_SOURCE_REVIEW.md (SHA
00b6b1c3b369058989601208eae0fddd88df1ba7fa057fff96bad1732e48bb9a):
independent GO for the exact local validator source, no blocking ABI27 mismatch.
Reviewer checked the actual driver/raw/endpoint/inherited numerical branches.
No rerun of numerical analysis or remote action was made. These two local
preparation items are complete. Do not repeatedly revalidate the same unchanged
artifacts or present preparation as a new scientific gain. A prospective outer
runtime adapter, externally frozen trust binding, and an explicitly authorized
longer calendar window remain necessary for a full 3000-row attempt.

## 18:14 UTC: local future-runtime implementation in progress

No new scientific outcome or remote operation. Current window still ends at
21:00 UTC; a full 3000-row run remains inadmissible within the remaining time.
Root read the original runtime_control_tools_v2 adapter/runner and compile
bootstrap completely. Preparation now targets the missing outer runtime glue,
using the shortest existing dense-capable custody path rather than stacking
another ABI30/CHO105 string-rewrite layer.

Agent ownership (local source/tests only):
- sdk_resident_0928: new dense_runtime_tools_v1, explicit ABI27 outer adapter.
  Design accepted. Reuse proven launch/progress/retrieval/ACK semantics, preserve
  exact scientific subtree, bind the existing admission and validator, use
  28 reads / one cold input upload / one start / 400 H cap. Explicit externally
  authenticated future operation window required; no historical/default date,
  no actual package, binding, intent, transport or runtime invocation now.
- dense_full_0928: new dense_payload_reader_v1, read-only TreeReader and
  MappedReader callbacks with closed inventories, absolute roots, rejection of
  links/reparse points/aliases/hard links, open-handle and before/after identity
  checks, plus final inventory closure. Synthetic temporary-fixture tests only.
  Hashes remain the byte-identity authority; do not claim global filesystem
  immutability from metadata checks.
- research_redteam_0928: independent outer-adaptation requirements in
  dense_admission_review_v1/DENSE_OUTER_ADAPTATION_REQUIREMENTS.md, then source
  review when new code is ready. No repeated review of unchanged proofs.

All future-operation budget components must be explicit: transport, runtime,
supervisor, both owned-group termination allowances, guard completion,
alarm-bounded publication, retrieval, ACK and safety. The initial runner alarm
must also change from its inherited short-run value. Keep the 2047-file
scientific payload distinct from the authenticated transport envelope; local
oracle/auditor producer verification must not cause those sources or references
to be uploaded. Current boot and host are observations to bind to a future
authorized operation, not timeless constants. Root remains sole remote owner.

## 18:24 UTC: outer-adapter design reviewed; implementation remains local

Root read DENSE_OUTER_ADAPTATION_REQUIREMENTS.md in full, SHA
7b6fe9b0ed93b100a331fa5e96936fbada41a1ad029fa1eeb5b428aa6775748e,
and dense_runtime_tools_v1/DESIGN.md. The prospective structural reservation is
R+1635 seconds, with no selected R or authorized future calendar. This is a
budget envelope, not a convergence/completion prediction. All actual timer and
failure paths still need final source/tests review before any use.

Root read the complete draft window.py/provenance.py and the complete
dense_payload_reader_v1/reader.py, README.md and test_reader.py. They remain
under author test/review; no reader, actual contract invocation, package,
prospective binding, launch intent or remote operation was created by root.
Independent reader review is assigned to research_redteam_0928. SDK author
continues the outer adapter/runner/tests. Do not use unfinished pins or drafts.

One read-only size calculation used existing admission inventory entries and
the exact eight extra file sizes: source 54178639 bytes, build 111182659,
17 evidence files 6435690, and eight extras 8198064. Total scientific payload:
2047 files / 179995052 bytes, below the inherited 268435456-byte unpacked input
ceiling before envelope overhead. No compressed archive was created/measured.
Actual future packaging must still verify consumed bytes, envelope and archive
caps; metadata size arithmetic alone is not a package proof.

Root flagged a lifecycle distinction for the adapter: prelaunch scientific
closure is exactly 2047 files; postruntime adds three declared SDK-generated
ELFs under the build. Retain and classify those separately, while verifying all
original bytes. Do not accidentally reject expected generated files or let them
change the original compile inventory. Verify the closed returned session only
after the owned child group is known terminal. Scientific results, VM state and
the current 21:00 UTC deadline are unchanged; no user action is required.

## 18:36 UTC: reader closed; two concrete outer integration fixes pending

Root verified reader SHA d15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6,
read supplemental test_reader_v2.py, SOURCE_FREEZE_V1.json, TEST_REPORT_V1.md,
the actual v2 capture and the independent PAYLOAD_READER_SOURCE_REVIEW.md
(review SHA 49dac5cd21c320b5549d473726da72b6d7301e7b9652f252f728039827ccc337).
Reader source is unchanged; 33 synthetic Windows tests pass with zero skips,
one process rc0, known termination and 0.3076168999832589 s capture wall time.
Linux is source-reviewed only. Root accepts this local reader component with
its explicit metadata-race/consumer-hash limits; no actual payload was read.

Root read complete draft dense_runtime_tools_v1/adapter.py, remote_runtime.py
and the initial 15 source/policy tests. They are not yet final/launch-ready.
Author reported those tests PASS, but behavioral orchestration coverage is now
being added using isolated synthetic temporary fixtures only. No real trust,
future operation record, package, intent or remote invocation is authorized by
those tests.

Independent integration review found two real pre-use defects:
1. launch() rereads bootstrap.py after prepared() checked earlier bytes. The
   final consumed byte string must be checked against the verified identity
   (or retained directly) before run_once. Add a mutation regression.
2. Moving the build to scientific/build makes inherited ROOT/sim.log-only
   monitoring insufficient without proving SDK log placement. Root read the
   complete inherited process helper and confirmed this limitation. Author is
   to preserve the old helper and narrowly adapt the new one to monitor allowed
   namespace-local sim.log locations, preserve source paths, keep the aggregate
   original 1 MiB cap, reject unexpected paths/links and scan again after group
   termination. Add synthetic nested/late-fatal and oversize tests; no SDK run.
   All new helper pins, including fallback termination, must change together.

sdk_resident_0928 owns fixes/tests; research_redteam_0928 reviews complete outer
source; dense_full_0928 reviews scientific mapping/actual-byte consumption.
Caller-supplied exact path mappings are acceptable if every consumed identity
is verified; actual mapping instantiation remains a future root preparation
task. Avoid inventing extra infrastructure solely to turn that into a factory.
Existing scientific results and remote state are unchanged. No launch has been
attempted, and the VM remains reserved until the unchanged 21:00 UTC deadline.

## 18:43 UTC: fixes reviewed in draft; no scientific relaunch

Root read the complete new process_support.py and the consumed-bootstrap fix.
The latter now hashes the exact byte string passed to run_once. The draft log
monitor covers namespace-root, scientific-root and scientific/build sim.log,
rejects other log paths/links, keeps the aggregate 1 MiB ceiling and scans after
known group termination. Root requested a bounded handling/test for a new
allowed log appearing between initial and final discovery, so no final PASS
can silently omit its contents. Helper source and all pins are still changing;
no final outer-source acceptance has been issued.

SDK author owns production changes and log tests. Root explicitly authorized
dense_full_0928 to write the separate synthetic test_orchestration.py in the
tools folder, covering preparation/prepared consumption, expiry before writes,
tampering, uncertain launch and failure preservation. This uses test doubles
and temporary mock files only, with real network/child creation blocked.
Research redteam continues source review at final stable pins. No actual
operation record, trust binding, scientific package or transport is created.

Root also rechecked prior iteration-reduction evidence before concluding that
no ready faster full-size route had been overlooked. Existing block3/spectral
screens failed their promotion criteria. The fixed FP32 FSAI host pair used
14 H plus 24 charged factor products versus Jacobi's 62 H; it failed the
prospective <=12-H short-native gate. Its extra checkpoint/restart and factor
setup/cost cannot be removed to force feasibility. FSAI linked fit and native
cost remain unproved; no new factor, solve, threshold/fill retry or campaign
was started. These are preserved earlier host results, not new native gains.
Remaining work is the finite local outer-integration closure for a future
explicit long window; the current 21:00 UTC deadline remains unchanged.

Redteam additionally found the proposed fallback SIGALRM exception could be
swallowed by inherited terminate_group() BaseException handlers. Root approved
the minimum correction: a fallback-only handler using os._exit(124), armed
before helper entry after an exclusive small fallback-start record. This caps
that phase without claiming cleanup succeeded. On expiry, groups/guard/receipt
remain unresolved and require root-owned observation/recovery; never retry or
treat 124 as a normal rc0/2 receipt outcome. SDK author is implementing/testing
this fix. The reported 14 log tests and original 15 source tests are interim,
not final acceptance of the changing outer adapter.

## 18:53 UTC: preserved 38-test checkpoint; safer fallback correction selected

Correction to the preceding proposal: auto-review rejected the hard-exit patch.
It was NOT applied and must not be bypassed. Root selected a genuinely safer
alternative: a dedicated BootstrapTerminationDeadline exception propagated
through terminate_group's three broad handlers into existing outer failure
recording. No new hard-exit path or additional group action is authorized.
Use one shared 45-second phase deadline across helper authentication/import and
both group calls, installing the handler from the authenticated helper with the
remaining duration. Ordinary TERM/KILL/reap behavior stays unchanged. If this
alternative is also rejected, stop that correction and report the blocker;
do not cycle through variants around the denial.

The pre-correction source/checkpoint is preserved in TEST_CHECKPOINT_V2.json:
adapter SHA 394813adc043d14e05b19da3d5769c27c7e54a9aea44b345aee4b6b8d6254c76;
helper 43423ce08b70eb817bee709c7e3590321f8b07f514a1f63a8ad360961ef76266;
provenance a016596e2e9a8ef6ca578fc41b69691668b601d38b82ce4202088ec614b4a617.
Sixteen source/policy, 14 log and eight orchestration synthetic tests passed.
The eight orchestration tests ran once in 28.70280629998888 s, one process rc0
and known terminal; result SHA
f4ad2dfd75fbee6a062f5556b0988246b53d445579cb7cdbee35960e7b0b66a5.
Root read complete test_orchestration.py, test_process_support.py, both mapping
reviews, corrections and checkpoint, and reviewed the bounded scan of newly
created logs. These close the consumed-bootstrap and nested-log findings at
that revision. They do not close the fallback deadline issue.

SDK author implements/tests the cooperative correction; redteam reviews it.
No actual prospective trust/window/payload/transport or scientific operation
exists. All numerical requirements, scientific findings and deadline remain
unchanged; this is finite source-level preparation, not a scientific gain.

## 19:08 UTC: finite future-runtime source preparation closed

Root read the final independent DENSE_OUTER_SOURCE_REVIEW.md, SHA
2c2b897a0597580f17a47058efee6c192dea6e1277929d026954fe21a6c0ec5b,
and accepted its source-only GO. Root reviewed the final correction diffs,
full revised design, source freeze and saved test records. All 12 files named
in SOURCE_FREEZE_V1.json match their recorded byte sizes and SHA-256 hashes.
Freeze SHA: c1a008dcfff30e1dd647c98ee0a5f2738e5cc0c72512eacacbeb51ea307c67af.
Final adapter SHA: 0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6.
Final process helper SHA: 6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef.

The cooperative fallback correction is applied and source-reviewed: one shared
45-second deadline starts before helper import, and the exact authenticated
helper exception propagates through all three broad termination handlers.
Ordinary TERM/KILL/reap behavior is unchanged. Expiry records failure through
the existing outer handler; it grants no known-termination, receipt or ACK.
No new hard-exit path was added. The rejected proposal remains unapplied.

Final synthetic coverage is 45 groups: 17 source/policy, 20 process-log/expiry,
and eight temporary-fixture orchestration tests. The final orchestration
capture is one process, rc0, known terminal, 29.425374299986288 seconds;
result SHA 099cbd4ff28525076cab3f9b363bac98db79da8027741aad5cfcb93536886b73.
Root read its saved eight-test output. No unchanged suite was rerun by root.
These are Windows synthetic tests, not actual Linux process/signal or SDK
qualification. No actual future authority, binding, payload, intent, transport
or scientific operation was created.

The actual ABI27 compile admission, filesystem reader, scientific metadata
contract and outer-adapter source preparation are now closed. No further
infrastructure churn or repeat CHO105 run is justified in this window. A full
3000-row attempt still cannot credibly fit the remaining time. Future launch
requires an explicitly authorized longer calendar window, fresh VM/process/
guard observation, exact actual package/provenance validation, and complete
postrun independent numerical and outer-custody checks. No duration guarantees
an accepted solve. This preparation is not a new scientific result.

Scientific conclusions remain unchanged: two accepted runs per policy support
5.827891% fewer CHO105 solve cycles versus the preserved best accurate control;
this is one small case, below the prospective 10% promotion threshold. No
accepted native full-3000 solve, custom two-H advantage over the accurate SDK
control, scaling result, hardware result or publication claim is established.
No remote action occurred in this heartbeat. VM state is only last observed
running/unarmed at the 17:42 UTC ACK; do not present that as a fresh observation.
Keep the existing window/deadline unchanged. Subsequent unchanged heartbeats
should remain quiet; at 21:00 UTC do the authorized closeout and pause the
heartbeat, with no new scientific launch or inferred renewal.
