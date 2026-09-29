# Research window: 26 September 2026

The user explicitly authorized restarting the existing VM and continuing experiments
until **2026-09-26 19:00 UTC / 22:00 Europe/Istanbul**. This is a new window after
the completed shutdown, not an extension inferred from the expired 23 September
window. No new scientific operation may be admitted after this deadline.

## Objective and evidence standard

Pursue a publication-worthy result without guaranteeing one. The first substantial
milestone is a complete 3,000-row operator comparison with a dense-distribution
baseline and integrated sparse halo, followed by a independently accepted full
solve if the operator result justifies it. Use the same ownership, matrix,
changing vectors, row order, arithmetic and safety contract. Measure setup plus
two changing-vector operations; distinguish component timing from complete
operator and accepted-solve cost. Actual linked per-PE memory must fit before
execution. A scalar reference is not automatically a competitive SDK baseline.

Previous evidence is in continuation_research_20260923/RESEARCH_WINDOW_OUTCOME_2200.md.
That window produced no publication-ready result. Its negative packing result and
corrected small-system solves remain preserved; no current improvement is assumed.

## Execution and ownership

- Root owns VM lifecycle, remote launches, retrieval, custody and final decisions.
- operator_source_0926 owns operator_source_v1 only: integrated CSL candidates.
- operator_harness_0926 owns operator_harness_v1 only: fixture, harness and oracle.
- operator_review_0926 owns independent_review_v1 only: independent design review.
- No subagent may run SSH, AWS, compiler or simulator without root coordination.
- Preserve all prior sources, failures, scientific evidence and user documents.
- Use fresh namespaces, bounded processes and no blind retries of uncertain launches.
- No instance purchase/resizing, physical WSE execution, unrelated cleanup or weaker
  acceptance requirements is authorized.
- Keep the VM running and shutdown timer unarmed until the deadline. At the
  deadline preserve terminal results, stop admitting science, pause the heartbeat,
  and tell the user the VM may be stopped once idle. Automatic shutdown at 22:00
  is not configured by this record.

## Initial authoritative state

The preceding turn merely rechecked the already-stopped VM: no research progress.
Following the new authorization, the scoped AWS controller returned running for
i-05427334d0e0bf830, public IP **13.49.240.46**. Remote identity/boot and idle-state
verification is the next operational check. Old boot IDs and IPs are not reusable.
The existing QEq research heartbeat has been updated to this date and is ACTIVE.

## Critical checkpoints

1. Source and host interface agree; fresh local tests pass.
2. Compile both arms, inspect all linked compute images and retained live buffers.
3. Run two changing-vector applications with independent numerical verification.
4. Compare complete paid intervals, not isolated copy or communication-volume wins.
5. If a real gain survives, qualify the accepted full-solver path and a competent
   arithmetic/comparator implementation before a publication claim.

Each operation needs a deadline margin for termination, evidence publication and
retrieval. Do not spend the window repeating validation-only adjacent-frame sweeps.

## Checkpoint: 15:40 Istanbul

The boot was verified as `f8e6ec29-0289-483e-b26e-de0fb325fd54` on
`13.49.240.46`. Shutdown remains unarmed. No native runtime has executed yet.

- Original dense compile passed, all 1,000 PE initializer images were replayed,
  and its receipt was retrieved and acknowledged. Admission is
  `dense-compile-admission-v2.json` (SHA-256
  `c918dfd4c373c1a5ccb07bce68da71c72c9b6d047bdd841a6add8ce6b9f14691`).
- Original sparse compile hit its 600-second bound. Its complete failure evidence
  was retrieved and acknowledged in `sparse_compile_v1`; no runtime or retry of
  that operation occurred.
- Before observing any new native timing, the primary pair was changed to the
  checked natural-CSL arithmetic variants. See
  `PRIMARY_COMPARISON_DECISION_1534.md`. Exact arithmetic qualification is still
  required; source simplification is not an observed speedup.
- Active job: `qeq-operator3000-dense-compile-v2-20260926`, controlled from
  `dense_natural_compile_v1` using `experiment_control_v1/control.py`.
  Bootstrap PID 3916, start ticks 246219. It has a 600-second compile bound.
- Next prepared, unlaunched job: `qeq-operator3000-sparse-compile-v3-20260926`,
  in `sparse_natural_compile_v2`, using `experiment_control_v2/control.py` with a
  prospectively fixed 1,200-second compile bound. Launch only after the active
  compile terminates and is fully preserved/acknowledged.
- `sparse_natural_compile_v1` (600-second package) and original `dense_runtime_v1`
  are superseded, preserved, and must not be launched.
- Natural runtimes must use fresh actual compile admissions and
  `runtime_control_tools_v2/adapter.py`, namespaces runtime-v2, the v2 portable
  harness, and the identical 5,400-second runtime bounds for both arms.
- `operator_harness_v2/pipeline.py` joins raw captures, all 6,000 outputs,
  status/counters, exact admission/source identities and independent clock
  arithmetic. Outer receipt/ACK/fatal checks remain mandatory.
- `operator_harness_v2/MEASUREMENT_CRITIQUE.md` records validation/instrumentation
  overhead and claim limits. The distribution phase is not network-only time.

There is still no newly measured native speedup or publication-ready result.

## Checkpoint: 15:48 Istanbul

The natural dense compilation completed in 455.96 host seconds. Its complete
receipt `7e6fa12b9b78f2431a131526f3f7d10961f86c2f871dc63cbc3afb2223412b83`
was retrieved and acknowledged. All 1,000 compute initializers passed exact
replay (4,000 objects, 7,982,000 bytes). The fresh admission is
`dense-natural-compile-admission-v1.json`, SHA-256
`8b8f47f7c6e1a197a840d305cf67f99f603a6d9b486f70276cc2e8e0507aabdb`.
This does not prove a runtime speedup. The first compute image's text actually
increased by 44 bytes; source-level removal of explicit DSR reloads does not
establish what the compiler emits or its dynamic cost.

**Current active job:** `qeq-operator3000-sparse-compile-v3-20260926`, remote
`/home/ubuntu/qeq-operator3000-20260926-sparse-compile-v3`, bootstrap PID 4725,
start ticks 303668, on the same verified boot. Observe/collect/ACK with
`experiment_control_v2` and local folder `sparse_natural_compile_v2`.
It was live at the last read-only observation, with no receipt. Do not launch
another compiler or simulator until this operation is closed.

`dense_natural_runtime_v1` is now fully prepared, **not launched**, using the
v2 runtime adapter and namespace `/home/ubuntu/qeq-operator3000-20260926-dense-runtime-v2`.
Package is 37,100,688 bytes; it binds the actual natural dense admission and
unchanged v2 portable harness. After the active compile is closed, run the
qualified dense arm first, then sparse if its own compile/initializer admission
passes. Every numerical/performance conclusion still needs native results.

Source agent is preparing one fresh, bounded, cold geometric host-solver screen
to test whether the old ownership's 52-update convergence survives this ownership
and modeled SDK reduction association. Review agent is checking it independently.
No saved charge endpoint may become an initial guess, and host results remain
separate from native acceptance. Existing sources/results are untouched.

## Checkpoint: 16:16 Istanbul

Natural sparse compile passed in 636.53 host seconds; evidence was retrieved and
acknowledged. Its 1,000 compute initializer images passed exact replay. Admission
`sparse-natural-compile-admission-v1.json` SHA-256 is
`37c87f1c8645a4708d09495a08a9f8e5bc3b680caf4eeba94d2663a05cebf38f`.
Compute static memory peaks are 34,592 bytes (dense) and 39,072 bytes (sparse).
These are linked-image measurements, not full-solver fit or speedup proofs.
See `STATIC_MEMORY_COMPARISON.md`.

Current active operation: natural dense two-H runtime, local
`dense_natural_runtime_v1`, remote
`/home/ubuntu/qeq-operator3000-20260926-dense-runtime-v2`, controlled by
`runtime_control_tools_v2/adapter.py`. Bootstrap PID 5685 and supervisor 5686
have start ticks 398275; runtime PID 5687 has ticks 398589, on the unchanged
verified boot. The driver began 13:01:05 UTC and invoked its sole start entry at
13:03:38 UTC. At 13:16 UTC all three handles were live and no receipt existed.
Do not restart or launch another remote compiler/runtime while it is live.

`sparse_natural_runtime_v1` is prepared, unlaunched, with the same portable v2
harness and 5,400-second runtime bound. Collect, numerically audit and acknowledge
dense before launching sparse. The old prepared original arithmetic arm and
600-second natural sparse compile package remain superseded and unlaunched.

Both fresh cold geometric host screens passed independent endpoint acceptance:
all-Neumaier and selective arithmetic each used 52 updates and 57 H applications.
This matches the older ownership's iteration count: feasibility, not improvement
or native solver acceptance. See `GEOMETRIC_COLD_HOST_OUTCOME.md`.
All these local processes terminated. Source/review subagents hit usage limits;
root completed the remaining fix, seven regressions, both runs and audits.
Do not repeatedly retry unavailable agents or redeem reset credits without consent.

No new native speedup or publication-ready result exists. Continue the matched
native pair and choose subsequent work from the measured bottleneck. Keep the
shutdown timer unarmed and VM on until the authorized 22:00 deadline.

## Checkpoint: 16:25 Istanbul

Dense runtime remains active. Its last read-only driver-stage observation found
the same pending `final_input_bits` read after the one start call; there is no
terminal scientific result yet. Do not infer deadlock or success from this.

A new bounded host-only structural screen completed in
`block_granularity_screen_v1`. Six fixed transfer granularities preserve every
matrix reference and reciprocal edge demand. One-PE three-word grouping reduces
copy-descriptor count by 31.27% but increases total link words by 15.83% and local
copy words by 19.63%. It is conditional follow-on work, not a speedup or a native
candidate. Keep the current frozen pair unchanged. See its `RESULT.md`.
Clarification: 1,165,210 word-level link words includes 23,075 headers; payload
alone is 1,142,135. Never label the former as payload-only.

The older SDK-derived full3000 operator is already qualified for one ordinary
chi product with a seed-0 ordering (249,380 instrumented cycles). Do not repeat
that as a new discovery or divide it into the present two-Neumaier-H bracket:
inputs, arithmetic, placement and timing scope differ. The prior integrated
compensated 2D resident candidate failed linked PE memory; details are in
`continuation_research_20260923/resident_compensated_probe_v1/RESULT.md` and
`LINK_MEMORY_DIAGNOSIS.md`. These histories matter when choosing a follow-on.

The next native action remains dense completion/retrieval/numerical audit/ACK,
then the already prepared sparse runtime. The active 20-minute heartbeat was
verified to target this window and to require keeping the shutdown timer unarmed.

## Checkpoint: 16:44 Istanbul

The natural dense native runtime is now COMPLETE, retrieved, numerically audited
and exactly acknowledged. Its receipt SHA-256 is
`bd51e33100aa9ca60646f8a7a66b707bdc9551c01ca589981cfb4fd2f66c3b01`.
All 6,000 output words and 40,000 status words passed; no simulator fatal,
known termination, and the full raw/source/admission/clock joins passed.
Root common paid bracket: 877,803 simulator cycles. Root first-H distribution
and row intervals are 185,476 and 192,991 cycles. They include their respective
checks/protocol overhead; distribution is not pure network time. Host runtime
was 2,200.03 seconds. See `DENSE_NATIVE_RESULT.md` for limits and evidence.

CURRENT ACTIVE JOB is now `qeq-operator3000-sparse-runtime-v2-20260926`, local
`sparse_natural_runtime_v1`, remote
`/home/ubuntu/qeq-operator3000-20260926-sparse-runtime-v2`.
Bootstrap PID 6798 and supervisor PID 6799 have start ticks 648223; runtime
PID 6800 has start ticks 648543, same verified boot. The 13:44 UTC read-only
progress check confirmed all three exact handles live and no receipt. Observe
with `runtime_control_tools_v2/adapter.py progress`, then collect on completion.
Do not restart or overlap another compiler/runtime. Use
`audit_single_runtime_v1.py --arm sparse` after successful collection, then ACK.
The helper performs only local closed-receipt and exact numerical/clock audits;
its result explicitly still requires the actual remote ACK. For the final pair,
run the frozen `operator_harness_v2/pipeline.py` with both actual admissions and
join both actual runtime receipts/ACKs. No native speedup is known yet.

LOCAL FULL-SOLVER PREPARATION: `resident_integration_v1/candidate-v2` contains
both source-only resident arms, one cold setup, bounded dynamic H epochs and the
unchanged strict P2 recurrence with all-Neumaier H. ABI27 adds the actual first p
to 12-word snapshots, permitting independent first-Hp replay without assuming
native scalar division equals host division. Eleven source/abstract bridge tests
and four cold-input tests passed. `inputs-v1` binds only original chi/B in exact
geometric ownership; no saved solution/reference was read or packaged.

These full-solver sources are UNCOMPILED and NOT LAUNCHABLE: they still require
callback review, a new runtime grammar and endpoint auditor, fresh all-image
memory/initializer qualification and a credible execution-time bound. Do not use
the two-H adapter for them. candidate-v1 (9-word snapshot precursor) is preserved.
Dense candidate-v2 manifest SHA is
`885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609`;
sparse is `eae2b7a279c0698e5d88925ed92d10dc9161d87adc5095809e406d8cf1555d9e`.
Input artifact SHA is
`d292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a`.

Measured simulator wall cost now warns against promising a full 57-H solve in
the remaining window. Keep full-solver preparation useful, but finish the actual
paired operator measurement and choose any further native work from its measured
bottleneck and the hard deadline. Publication readiness is still unproved.

## Checkpoint: 17:16 Istanbul

The sparse native runtime remains the only remote scientific job. Its 14:06 UTC
progress snapshot had all three exact handles live and no receipt; the later
read-only stage observation was still waiting for the first final-input read
after the 13:48:58 UTC start call. Do not infer deadlock, success or a timing
result from that partial observation. No compiler/runtime has been overlapped.

FULL-SOLVER LOCAL PREPARATION now includes `resident_integration_v1/endpoint_audit.py`,
`raw_audit.py`, and `portable-v1`. Twelve endpoint/ledger tests and nineteen
combined endpoint/mock-runtime tests passed. They cover independently computed
original-coordinate endpoint metrics, exact first-Hp replay from actual first p,
last-Hq replay, and preserved failure/cap outcomes. Synthetic rounded-reference
fixtures are unit-test data, not a cold solve. The portable driver uses one
chi/B-only H2D, one SDK session/start/stop, and complete ABI27 terminal readback.
It still requires new actual compile/admission/custody evidence and callback
qualification. No new solver has been compiled, run, or accepted. Portable
contract SHA is f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6;
driver SHA is a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a.

CONDITIONAL FOLLOW-ON: `block3_operator_v1/candidate-v1` is a prepared three-word
transfer-granularity sparse arm. Its kernel/layout/collective files are byte-
identical to the current word-level control; only compiled metadata, compact
column indices and buffer extents change. Matrix, ownership, two inputs and
local numerical oracle are unchanged. Five independent static tests, including
the full 24,000-edge descriptor-driven routing replay, passed. The derived fixed
readback harness also passed nine mock SDK tests. No native compile or launch.

Its candidate manifest SHA is
16e21f94b11f3a8a59f6db6b7035681b4e955594b347182567ec36a18318c1ae;
fixture SHA c2cf85aaf22cabd0d7cb4d085bdf3fcc4d2ab412a4f50f9f4f47eb35605e17b8;
initializer SHA 6a8a76558324727b75b198bc8a10ec2c469741f169e060b62b12f9b749e57175.
The descriptor allocation deliberately stays at 203 triples, despite max usage
139. Therefore declared compact/bitmap storage rises by up to 664 bytes per
same owner, rather than the 280-byte resized-array scenario in the older screen.
Source/fixture/runtime harness pins and limits are in its PREPARATION.md.

Finish the frozen native pair before deciding whether to compile this follow-on.
Existing compile controller v2 and ELF audit support unchanged object extents,
but the compile admission assembler and runtime adapter still need explicit new
fixture/harness binding before this variant can run. Do not repurpose old
admissions or treat mock sessions as evidence. Keep the VM on and shutdown timer
unarmed until 22:00; no publication-ready result or sparse speedup is claimed.

## Checkpoint: 17:32 Istanbul

Previous goal turn was progress (new block3 source and fixed harness). This turn
also made local preparation progress. The 14:26 UTC sparse progress check again
confirmed bootstrap6798, supervisor6799 and runtime6800 live on the same boot,
with no receipt. Elapsed supervisor time was 2,617.94 seconds. A subsequent
read-only stage observation still had the first final-input read pending after
the 13:48:58 UTC launch. Wait for actual termination/receipt; never restart it.

Block3 now has an exact fixture audit, generated `controls-v1/admission`,
`controls-v1/portable` and `controls-v1/runtime`. The full initializer contract
retains all1327 CSR words and609 descriptor words; it must not be confused with
the sampled runtime readback contract. Six admission primitive tests, fourteen
runtime-control tests and five binding tests passed. The latter compare all
11,000 expected initialized objects and reject the actual old sparse compile
as a block3 admission. All these processes terminated; no native result.

Independent block3 fixture audit SHA:
a6a9a3ed46fc9ecb96bf252d186c5b2b18eb75a59eec38cca750af6910ec9d31.
Complete controller pins are in `block3_operator_v1/controls-v1/FREEZE.json`.
The underlying remote runtime and portable driver are unchanged; fixture pins,
path bindings and the explicit independent fixture audit are updated. No check,
runtime bound, deadline, input or retry rule was weakened.

A compile package is prepared locally in `block3_operator_v1/compile-v1` using
the unchanged `experiment_control_v2/control.py`, reserved versionv4 namespace
`/home/ubuntu/qeq-operator3000-20260926-sparse-compile-v4` (10,112,755 package
bytes). It is UNLAUNCHED and remains conditional on the active pair's result.
After a later successful compile: use the original all-owner ELF auditor, then
the new `controls-v1/admission/compile_admission.py`; use `controls-v1/runtime`
and `controls-v1/portable` for any fresh runtime. Old runtime/admission artifacts
cannot be reused. All native operations still require serial guard admission.

`audit_matched_pair_v1.py` is ready to join the current dense/sparse native pair
after BOTH actual receipt ACKs. Seven terminal-custody/dependency tests passed in
`matched-pair-tests-v1`. It independently rereads the full closed inventories,
terminal supervision/SDK outcome, actual ACK captures and the frozen numerical
pipeline. It has NOT been run on the incomplete pair. Its eventual native
comparison would remain a single-frame, two-vector simulator component result,
not a whole solve, hardware benchmark or publication-ready finding.

Two additional primary sparse-kernel references were checked; see
`RELATED_WORK_ADDITIONAL_1720.md`. They reinforce the need for an end-to-end
boundary and a credible SDK comparator. The older block-preconditioning screen
already found only modest idealized gains; do not repeat it as a new discovery.

## Checkpoint: 17:57 Istanbul

The 14:50 UTC sparse progress observation again confirmed the same bootstrap6798,
supervisor6799 and runtime6800 handles live on the verified boot, with no receipt.
Elapsed supervisor time was 4,016.29 seconds. The 5,400-second runtime bound is
unchanged. No concurrent compiler/runtime or retry was launched. Collect only
after terminal publication and dead owned handles, then audit and acknowledge.

Two new bounded local spectral-preconditioner screens completed, preserving all
prospective plans, source identities, vectors and endpoint evidence. The first
(`spectral_coarse_ceiling_v1`) removed lowest projected-H modes and returned
45/46/45 accepted FP64 updates for Jacobi/rank8/rank32. That negative result
applies only to that basis, not all deflation methods.

The second (`preconditioned_spectral_screen_v1`) corrects that limitation using
the actual constrained-Jacobi spectrum, with five algebra tests passing first.
Fixed cold trajectories returned Jacobi45, low32=45, high8=43, high32=36 and
low16+high16=41 updates; every endpoint passed the original independent quality
requirements. The largest observed reduction is 20%, below the prospective30%
cost-follow-up threshold. Retire these fixed candidates for today; do not expand
rank searching to chase the target. The full costs and interpretation are in
its DECISION.md. This is host-only FP64 feasibility, not native improvement.

The high32 candidate's actual eigensolver/setup H work and 72 extra rank32
reductions prevent treating its nine fewer CG updates as a speedup. No cross-
frame reuse or native fit was tested. The first screen's all-low-mode rejection
must not be generalized beyond its tested candidate. No publication-ready result.

Current turn made genuine decision progress through these fixed tests. The next
native decision still waits for the frozen main pair: complete its custody and
numerical audit before considering block3 or instrumentation ablation. Keep VM
on and shutdown timer unarmed until22:00; the 19:00UTC deadline is unchanged.

## Checkpoint: 18:22 Istanbul

The prior goal turn was progress (fixed host spectral tests and decision). This
turn completed the native pair. Sparse runtime ended normally after4913.751s;
all1117 evidence files were retrieved, every numerical/clock check passed, and
the actual ACK kept the VM on with no shutdown deadline. Receipt SHA256:
ddb66cfa5aedf78003b5e0d8986429c467aa80e6f09424a9be751ce638899153.
No scientific job remains active at this checkpoint.

`matched-native-pair-v1.json` PASS joins both actual terminal runtimes, complete
closed inventories and ACKs. Dense877803 versus sparse2084214 primary cycles:
sparse is2.37435x slower. Root-local setup is89050 versus940926, and the two-H
post-setup span is788957 versus1143509. All6000 numerical output words and40000
status words per arm are exact. See MATCHED_NATIVE_PAIR_RESULT.md for scopes.
Do not promote the sparse design or call its traffic reduction a speedup.

DO NOT LAUNCH the previously prepared block3 compile-v1/versionv4. Independent
review found it retains the dominant structural scans and per-word work while
adding19.63% copied words. The package is preserved, not deleted. Counter
hoisting alone is also not the main loss mechanism.

NEW LOCAL CANDIDATE: `prevalidated_executor_v1/candidate-v1` is source-only.
It declares a new, matched immutable-metadata trust boundary for both arms,
replaces repeated static semantic scans with cheap guards, and uses sparse
range bitmap checks/commit with final complete normality/coverage checking
before rows. Numerical arithmetic, outputs, fixture, packets and clocks remain
unchanged. Six root source-scope tests and exact derivation passed; independent
range testing/source review is in progress with operator_harness_0926. That
agent may write only its range_validation_review folder; no remote authority.
This is NOT the old debug fault model and must be reported separately.

Root owns fresh compile/runtime admission if the review passes and the entire
operation fits the19:00UTC hard deadline. Use the unchanged compile controllerv2,
original full1000 ELF auditor/admission and runtime adapterv2 with new actual
admissions (fixture/harness unchanged). Suggested unused namespaces: dense
compilev3, sparse compilev5; runtimev3 for each (block3 runtime was never made).
Verify fresh namespace guard admission. Do not retry uncertain launches.
Keep the VM running/unarmed until22:00. No publication-ready result exists.

## Checkpoint: 18:25 Istanbul

The new-policy source pair passed six root scope tests plus nine independent
range/acceptance tests (475345 legal ranges,583680 overlap cases, all1000 actual
owner plans). Root read both independent REVIEW.md and CANDIDATE_REVIEW.md.
Compile-only review is GO, without native correctness or speed claims.

ACTIVE SOLE REMOTE JOB: qeq-operator3000-dense-compile-v3-20260926, namespace
/home/ubuntu/qeq-operator3000-20260926-dense-compile-v3. Bootstrap PID9228,
start ticks1250507, same verified boot. The15:24UTC progress observation
confirmed bootstrap_live=true and no receipt; compiler supervision was live.
Local control folder: prevalidated_executor_v1/dense_compile_v1.
Use experiment_control_v2/control.py (1200-second compile bound), original
all1000 ELF auditor, compile ACKv2 and original compile_admission_v2.py.

Prepared and UNLAUNCHED next sparse compile is
prevalidated_executor_v1/sparse_compile_v1, reserved sparse-compile-v5 namespace.
Do not overlap compiler/runtime. Proposed order after dense compile closes:
qualify/run the new dense arm first, then compile/qualify/run new sparse if it
still fits. Existing runtime adapterv2 and original v2 portable harness/fixture
remain exact; use fresh runtimev3 namespaces and actual new compile admissions.
Both new-policy arms are required for their matched comparison.

Exact candidate manifest SHAs:
dense b9a8ccd573dca43f89d588d89d67fba4858eb7baf3fe98af7da8c85b3fccfa57
sparse5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18.
Sparse kernel3e43b2c4fc62cc156bb8b42866ad7f36917f2249295cd71e30695f96d5606b73;
dense kernel29b5491fbb5d6999825bc4b9df44246a67334cdf0e4257f305dd0298c14ae856.

operator_harness_0926 is independently preparing local-only single/pair custody
audit helpers in prevalidated_executor_v1/native_audit. Root must inspect them
before use. No agent has remote authority. The existing old-pair audit helper
has fixed old directories/pins and must not be applied to new results unchanged.
No runtime is currently active; keep shutdown unarmed and honor19:00UTC.

## Checkpoint: 18:39 Istanbul

Supersedes the active-job/order details above. New dense compile-v3 finished
normally in442.157684211 host seconds. All2040 files were retrieved and all1000
compute ELFs passed4000 static-object checks covering7982000 bytes. Actual ACK
completed with shutdown unarmed. Its admission SHA256 is
b5ef887bf5590432ca589ee914b14279c306c766a04a2a45458b3f67069ce412
at prevalidated_executor_v1/dense-compile-admission-v1.json. The new dense
runtime-v3 package is PREPARED AND UNLAUNCHED at dense_runtime_v1.

ACTIVE SOLE REMOTE JOB: qeq-operator3000-sparse-compile-v5-20260926 in namespace
/home/ubuntu/qeq-operator3000-20260926-sparse-compile-v5. Bootstrap PID10030,
start_ticks1311828, same boot f8e6ec29-0289-483e-b26e-de0fb325fd54. Local control
is prevalidated_executor_v1/sparse_compile_v1. The15:38UTC observation showed
bootstrap live, no receipt and last supervisor progress at300.13 seconds.
No runtime is active. Await terminal publication, collect, audit all1000 ELFs,
ACK, and construct the actual sparse admission before starting dense runtime.

Root fully inspected native_audit/audit_native.py and its tests in the previous
turn. Its SHA256 is e7b0099b94bb0a070413fbc782ae3d0fe97bd1164cf75ffa865ed0fe952d3348;
nine tests pass. Use its new-policy single/pair commands, not the old fixed-root
audit commands. Both actual runtime ACKs are mandatory before pair release.
The policy assumes immutable static data; post-admission static-memory
corruption is outside this new policy's contract.

operator_harness_0926 has a bounded local-only memory/code-interpretation review
under native_audit; no agent has remote authority. Keep VM on and shutdown
unarmed. All new remote admissions must fit the19:00UTC hard deadline.

## Checkpoint: 18:47 Istanbul

This goal turn made actual progress. New-policy sparse compile-v5 completed
normally in553.647258703 host seconds. All2040 files were retrieved, all1000
compute ELFs passed11000 static-object checks covering10276000 bytes, and actual
ACK verified all jobs received with shutdown unarmed. Evidence SHA256 pins:
receipt bb04419aa37b2af9565811a1cdd33046c2b834ff7344af9c9af7dc5440e767cc;
ELF replay eb07b18f1fa785c91c80b048ad7551737e68f5f66a50ec1ee4b8ed092d39a9e0;
ACK a4ea64471ec1196f45a9bbd8ec43d008d8169a40f2c9425b4dbd84af17dfe608;
admission08f6fca7a4757731661a61bb94f12b3a37481916ac5074230dca36eb4492af71.
Admission path: prevalidated_executor_v1/sparse-compile-admission-v1.json.

ACTIVE SOLE REMOTE JOB: qeq-operator3000-dense-runtime-v3-20260926 in namespace
/home/ubuntu/qeq-operator3000-20260926-dense-runtime-v3. Local control folder is
prevalidated_executor_v1/dense_runtime_v1. Launched15:44-15:45UTC, bootstrap
PID10743/start_ticks1381971, supervisor10744/start_ticks1381971, runtime10748/
start_ticks1382288, same verified boot. The15:46UTC observation confirmed all
three handles live, no receipt, last supervisor progress60.457s. No retry or
concurrent compiler/runtime. Frozen runtime bound5400s and deadline19:00UTC.

New sparse runtime-v3 is PREPARED AND UNLAUNCHED at
prevalidated_executor_v1/sparse_runtime_v1; package44743206 bytes/1058files.
After dense terminal publication: collect, use native_audit/audit_native.py
single dense with admissionb5ef887bf5590432ca589ee914b14279c306c766a04a2a45458b3f67069ce412,
then actual runtime ACK. Only then launch the prepared sparse runtime if its
complete bound+publication margin still fits. Latest nominal admission17:23UTC;
use actual controller checks, never reduce bounds to squeeze it in. Sparse
single audit uses admission08f6fca7a4757731661a61bb94f12b3a37481916ac5074230dca36eb4492af71.
Pair release requires both actual terminal captures, unchanged numerical/clock
audits and actual ACKs. No new-policy performance result has been observed yet.

Independent dense memory review joins all1000 actual compute images per build,
excluding14 SDK helpers. Old dense SRAM high-water34096-34592B; new33584-34080B.
Every compute.text shrank504B; all CSR bytes match, but their addresses shifted.
The row-containing emitted task kept its size/address and changed bytes, so
equal machine instructions are not proven. Do not attribute all measured
differences solely to traffic or treat whole-build helper35952B as compute peak.
The agent is adding new sparse compute extrema in native_audit/MEM_AND_CODE_REVIEW.md.

Keep VM running/unarmed. Publication objective remains unachieved; the old
checked sparse pair is still a negative performance result. This new matched
immutable-plan policy is a separate experiment, not a renamed old result.

## Checkpoint: 19:03 Istanbul

Previous goal turn was progress (sparse compile closure/admission and new dense
runtime launch). Current turn also made evidence/decision progress while that
same native runtime remained live. The16:01UTC read-only check confirmed owned
bootstrap10743, supervisor10744 and runtime10748 live on the same boot, no
receipt, last supervisor elapsed971.24s. Sparse runtime-v3 remains next and
UNLAUNCHED. Do not interrupt/restart the current job or overlap remote science.

Independent MEM_AND_CODE_REVIEW.md is complete and root-read: new sparse
compute endpoints32944-34944B versus dense33584-34080B; sparse's worst total
static endpoint is864B higher, despite a smaller vector/BSS. It does not show
total-memory superiority. Note SHA3def93651965dce648c8a7cf427a8bc3bae279d0e5488d5b950f185940f5739f.

Independent BASELINE_QUALITY_REVIEW.md is complete/root-read, SHA
869d2bdbb9bfdf1a31012a6b4dc1e7d7f118a1a2b1c6360c356efbfa90b6adae. A full3000
SDK-derived 2-D ordinary SpMV baseline was already qualified for one chi input
in Sept13,249380READY-to-DONE cycles; it is not directly comparable to today's
two q55/q48 Neumaier calls/root bracket. The current internal dense arm is not
that established-algorithm baseline. The matching bridge and accepted full-solve
comparison remain mandatory before competitive/publication claims.

checked_pair_diagnostics_v1 re-ran the entire accepted old pair audit and
reproduced it exactly, then joined1000 owners to raw clocks/fixture features.
An independent exact integer probe found dense rowcycles154*nnz+337 and sparse
171*nnz+337 for every owner in both epochs. This is observed, post-hoc and not a
causal instruction model. See its READOUT.md and saved complete descriptive cuts.
Data metric-diagnostics/source-quality instructions governed the local diagnostic;
no causal claims or independent-sample statistics were used.

NEW SOURCE-ONLY prospective follow-up: typed_vector_view_v1/candidate-v1 changes
only sparse vector_value to a runtime f32 pointer view of the unchanged u32
compact_bits storage. Same prevalidated policy, arithmetic, packets, checks,
counters, exports and fixture. Manifest2ba9c4a63bfea6625ce3eb1ebbaf77a8272b2fc7089c88da4c2a28ed69547d23;
kernel3ba4505b86d10d608af70503db85baf4bb4c8499bdbdc349fb3ad53e58a7b39e.
Five root source/index/host-view tests pass; independent review is underway with
operator_harness_0926. No compile/package/runtime has been launched for it.
Promotion requires completing the current pair first, observing a relevant row
penalty in that new pair, independent compile-only review and full deadline fit.
Do not displace the prepared current sparse runtime with this unqualified variant.

Publication objective remains unachieved. Keep VM running/unarmed until22:00.

## Follow-up source preparation, approximately19:09 Istanbul

Root read the complete typed-vector independent review and test script. Its
compile-only GO is conditional on the current pair finishing first and retaining
a relevant row penalty. Five independent tests pass in capture-v2 without skips,
including all2519340 actual term accesses. Test-only archive-key error in capture-v1
is preserved; candidate/fixtures were not changed. Review SHA
3253ee3427263682a2cdc8409d02a99856c24a55de7fd0193a1b0cd57f59acd5.

typed_vector_view_v1/sparse_compile_v1 is locally PREPARED AND UNLAUNCHED,
reserved namespace/home/ubuntu/qeq-operator3000-20260926-sparse-compile-v6,
package10394872bytes,1004sources. There is no typed-view remote job. Do not
launch it before current prevalidated dense and sparse runtime-v3 are closed,
audited and ACKed. Allow the entire compile bound plus possible runtime bound
and evidence-publication/retrieval margins before19:00UTC; do not shrink bounds
merely to fit. Current sole remote science remains dense-runtime-v3.

operator_harness_0926 is doing a bounded local-only SDK bridge feasibility review
under sdk_bridge_review_v1. Preliminary source inspection found the retained
seed0 SDK wrapper hard-codes ordinary mode at epoch1 but compensated mode at
epochs2/3, plus monotonic epochs. Therefore simply feeding two ordinary calls
to the retained compiled wrapper is invalid. A matched continuous ordinary
two-H bridge needs source/wrapper changes and fresh compilation, not only new
host inputs. Wait for its complete note; no SDK bridge launch is authorized by
an inferred compatibility assumption.

## Checkpoint: 19:37 Istanbul, SDK bridge preparation and dense closure

The new prevalidated dense-runtime-v3 completed normally in2059.165202502host
seconds. All1103receipt files were retrieved. ReceiptSHA
025d5ce055b0e3351728663d49a1147097dcd09bf149d91caefc328e02b3b648.
The new-policy single audit passed all6000exact outputs,40000statuswords and
all clocks/custody checks in native_audit/dense-preack-v1.json (SHA
99edea47c8be82339878bd0c6f7ce93702eefa0c3a95ddae7c30761c0da74400).
ActualACK then succeeded, SHA043abd5cf54e1b68e738a675bedd91f76c1032603641d75ab5b033be2288292d;
shutdown_requestedfalse, deadline_uptimenull, alljobsreceivedtrue. The preACK
artifact deliberately remains labelled pendingACK; finalpairauditorwilljoinit.
Newdense commonroot792997cycles; rowphase unchanged fromoldcheckedpair.
Do not compare the changed-policy coldtotal as unchanged-fault-model gain.

ACTIVE SOLE REMOTE JOB is now qeq-operator3000-sparse-runtime-v3-20260926,
namespace/home/ubuntu/qeq-operator3000-20260926-sparse-runtime-v3,
local prevalidated_executor_v1/sparse_runtime_v1. Launch~16:21:40UTC.
bootstrapPID12024/start_ticks1603033,supervisor12025/start_ticks1603033,
runtime12026/start_ticks1603353, samebootf8e6ec29-0289-483e-b26e-de0fb325fd54.
16:35UTC read-only check: allhandleslive,no receipt,elapsed789.955s,~724MBRSS.
No restart/concurrentcompile. Onterminalcollect, newsparse singleaudit with
admission08f6fca7a4757731661a61bb94f12b3a37481916ac5074230dca36eb4492af71,
actualACK thennewpairrelease. Denseadmission remainsb5ef887bf5590432ca589ee914b14279c306c766a04a2a45458b3f67069ce412.

SDK bridge is the priority follow-up, ahead of the typed-vector micro-ablation,
subject to actualpairclosure and unchanged whole-window admission. Root read
sdk_bridge_review_v1/FEASIBILITY.md fully. The oldseed0wrapper cannot ordinary
epoch1->ordinaryepoch2, hence a source-preserving native-algorithm wrapper was
prepared; no oldSDK timing is claimed comparable.

sdk_bridge_fixture_v1/fixture-v1 is PASS_LOCAL_SDK_BRIDGE_FIXTURE_ONLY:
manifest91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5,
runtimeinputs15917B/b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880,
LOCAL-ONLYoracle462012B/54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e.
Generator643451a78999b5cb008f99f23c30076bb1e660f5d1401761404a7e00c4cae56d.
All6000exactdot/abssums independentlychecked, productgrid>=2^-99,
inputgrid>=2^-75, strict enlargedoverflowpass, all1259670seed0packedmatrix
coordinates/bitsverified, exactq55/q48checkpointgatherroundtrip, zeroactualsigned
zeroschanged. Independent reviewer sdk_bridge_numeric_review added sixpassed
tests including independent as_integer_ratio integeraccumulator. Root read
completeREVIEW.md andtest_fixture.py. Gamma117prospectivequalityrule unchanged;
Neumaier sourcereferencepassescommonrule, notnewnativeSDKresult.

sdk_bridge_source_v1/candidate-v2 is SOURCEONLY. Manifest4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8,
kernelb0d5f2ee279f3c59d1f5f096b59114f8e70f600020d28efd6f03615c77f9e5e5.
1009sources; onlykernel+layout(exportdeclarations)change; all1000matrixmodules,
nativehypersparsealgorithm, transposeplans andallreducecopiedbitexact. Native
ordinaryepoch1->2internally, 14collectives, bothoutputsretainedbeforeDONE,
onecoldrootbracket. Extraarrays928B+6Bclock/code/pointers; compiledfitunknown.
Root readgenerator, kernel, ABI.md, DIFF_AND_RISKS.md andsource tests; seven
hosttestspass. Compile-onlysourceGO, notnativerepeated-callqualification.
Rootbracketchargesfirstprotocolhistorycopy, excludesfinalpostDONEhistorycopy;
bothactualoutputcopiesinside. Instrumentationdiffersfromrowownedpair.

sdk_bridge_compile_tools_v1/adapter.py SHA
3cd83400b2548631bea2bd67bf461f393e4266cb9d8ae233b1f75059c27e93de.
Sixofflinetestspass, independentREVIEW_V2.mdrootread and GOexactcandidate.
Reusesunchangedguard/bootstrap/custody,1200scompile,2workers,1024Breserve;
only3remotechangesforfull10SDKparams. DistinctSDKpolicy/faultmodelretained,
notmislabelledasrangevalidityoridenticalarithmetic. Compilepackage locally
PREPARED at sdk_bridge_source_v1/compile-v1,9577427bytes,namespace
/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v1. UNLAUNCHED.
Adapterrequires1680+5820secondsbefore19UTC, so strictlaunchbefore16:55UTC.
Do notbypassthiscutoff/shrinkbounds/callbasecontrollerdirectly. Current sparse
mustfirstfinish,collect,auditandactualACK. Ifdoesnotfit,keepSDKsourceforlater.
typed_vector_view_v1/sparse_compile_v1 remainsUNLAUNCHED; do notstartitfirst.

Active localagents: operator_harness_0926 building sdk_bridge_harness_v1
(driver+contract+numerical/protocol audit, synthetic tests only; noSSH);
sdk_bridge_numeric_review building sdk_bridge_elf_audit_v1 andactualcompile
admissionassembler. They coordinate schema sdk-ordinary-two-h-compile-admission-v1.
Transposeplaniscompile-time source, noexportedELFplanarray: proveall1000source
plansandmatrixELFbytes separately, requireallowner runtimehistories; never
inventdirectELFplan/physicalplacementproof. NoSDK runtimeadapter/provenance
hasyetbeenimplemented. Rootreadoldruntime_control_tools_v2 adapter,remote_runtime,
provenance completely forminimal futureadaptation. Needreview/testnewharness,
ELFadmission andfreshSDK custodybeforeanySDK runtime.

Historical singleSDKchi runtime1266.933417807hostseconds isdiagnosticonly,
notauthoritytoreducetoday'sprospective5400sbound. VMstaysrunning/unarmed.
No publication/fullsolve/SDKspeedupclaim. Goalremainsactive.

## Checkpoint: 19:51 Istanbul, prospective SDK-only resource revision

This entry supersedes only the prior SDK reservation and strict16:55 cutoff.
The active custom sparse-runtime-v3 retains its original5400s runtime bound;
no launched attempt or preserved compile-v1 bytes were changed. At16:50UTC
its three owned handles were live, last progress1702.439s, no receipt yet.

Before any SDK bridge launch, its separate prospective resource bound was set
to3600s runtime,3780s runner,3840s outer plus180s publication. Historical
accepted SDK single-H orchestration took1266.933417807s; twice that is2533.867s.
The new3600s limit leaves42.1% headroom over that doubled observation, without
guaranteeing completion. All two-H work, readbacks, numerical and custody
criteria remain unchanged. Timeout is failure; partial timing is not success.
Root disclosed this resource revision to the user; independent runtime reviewer
agreed it is defensible. No change to19:00UTC deadline or active custom pair.

New sdk_bridge_compile_tools_v2/adapter.py SHA
b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1
differs from reviewed v1 only in reservation1680+5820 to1680+4020. Six local
tests pass, and an independent exact-delta test passes. compile-v1 remains
preserved UNLAUNCHED/superseded. sdk_bridge_source_v1/compile-v2 is PREPARED
UNLAUNCHED, package9577429B, remote namespace
/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v2. Whole-window admission
requires compile launch strictly before17:25UTC, after current sparse closure,
retrieval, audit and actual ACK. Do not bypass the controller cutoff.

SDK ELF/source-plan admission code delivered in sdk_bridge_elf_audit_v1:
audit.py7f69d2b3e3931a3e8d01ffc96806b981ebebfcd876cd510c6aed7861182a10e5;
admission.pyfb0279d014494ea0b85b03f9c7112afdb8bb738a3956877f18a4aa262ed0ca2d.
13 tests and historical1000ELF/9000object regression pass. Main-agent review
pending; no new SDK compile exists. Source-only transpose proof is explicit.
sdk_bridge_harness_v1 driver/contract/audit now exist,10 synthetic tests pass,
63 all-owner reads/665000 wire words. FREEZE/main review pending. Runtime
custody agent builds sdk_bridge_runtime_tools_v1 with stdlib-only supervisor
session verification because external host Python cannot assume NumPy.
No SDK runtime package/launch yet. VM remains running and shutdown unarmed.

## Checkpoint: 20:01 Istanbul, SDK local integration checks completed

Current sole remote job remains sparse-runtime-v3. At16:58UTC all three handles
were live, latest progress2187.192s, no receipt. No new remote compiler/runtime.
SDK compile-v2 prepared package was read-only reverified locally at17:00UTC;
exact candidate4bb015... and namespace unchanged, no network in that check.

The SDK ELF/admission gate had a local integration defect: prepared(path) did
not match adapter.prepared(controller,path). Both callsites were fixed before
any new build or runtime was accessed. Fifteen tests pass in tests-capture-v2,
including autospec actual-entrypoint signature tests; historical-regression-v3
passes. New audit.py d6ee142a51e0d424a1bedffa9b3e9309e90c4d559670e6cb0bb1131df52c8687;
admission.py87df86debb11896269913665ec00a6a0355958a9023876946b673f319eafbbaf;
testcapture569f8355a77def28700b4ef9a962b6f51356c342753811971a24f765d1992738.
Root read full original modules plus correction/test deltas. Prior files/captures
remain evidence of the old local checks, not final gate pins.

SDK harness now frozen: FREEZE30f8ce0d2191b89087c3bc8e4ec4b30e0c3b7f4182f4cfed609fdf241e53073a,
driver7374B/0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38,
contract16205B/c077f96a9588258f532b182eb779b1bbaff107a0069cd72e490d53e1f028d6ec,
local audit10360B/ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698.
Root read all three modules, all tests and README/FREEZE;10synthetic tests pass.
Independent numeric reviewer reports source status/gamma117 consistency so far.
No native correctness or compile fit inferred. Final review note pending.

SDK runtime custody is source-only final with16passed tests, including synthetic
actual prepare and full10param ELF-inspector call. Adapter08de761d78a78327122408c813701cc0cac86f4e510e7adaa7e94fb90498cf5a;
provenancefe1445fdb26ed5cb3a762427600ec72336cf3edb7a2eebf03aff2878b53d3cc7;
remote3795a9f6d405dd896b5d606c55c4f831a716b3b0f75c0333d15ba0961782fa0d;
testcapturev4bdf927281dec9150709cf557f4a84c5e09ccb7fa053f5e4fc8a5139f4ae22be3.
Root read full code and final structured-freeze/producer-pin deltas. No actual
SDK runtime preparation yet. operator_harness_0926 builds separate outer native
audit preACK/final release; numeric agent independently reviews source/contract.

Root added qeq_operator_quality_v1 secondary LOCAL ONLY screen and PLAN. It
reuses unchanged Sept23screen_numerics.py6d249a... to evaluate captured q55/q48
products under the old residual/charge thresholds. Explicitly chosen after new
dense completion, not retroactive primary criterion. Source018eac8e788833e2542c089189d6a0355541725fd1fd2149fea4655844c89217.
Runtime custody agent reviews its coordinate inversion/input binding and adds
local mapping tests. No diagnostic outcome yet; no active remote science read.
Existing ordinary q55 screen had error7.08397e-7 and proxy7.63448e-7 versus5e-7,
so operator gamma117 acceptance must not be equated to a full QEq endpoint.

## Checkpoint: 20:11 Istanbul, matched pair CLOSED; SDK compile ACTIVE

Sparse-runtime-v3 completed successfully. All1117receipt files retrieved, receipt
76e1a74af0371f5e45644990f20ca4baa08ae6c139cde1193c0b6f7f0bce8f75.
Single full preACKauditpassed, sourceunchanged, outpute25985973d9a7bacfb31646ecb0a812a39804ffdeadf3d5e734ae6b024dec4d1.
ACTUAL ACKpassed1516c383d6257d1024e98d75961c9c59e2b8df65ccfbc50b5d1d3f34ef4dbe8d,
alljobsreceivedtrue,shutdownfalse/deadlinenull. No active custom runtime now.
Fullnewpair release PASS_MATCHED_PREVALIDATED_NATIVE_SIMULATOR_TWO_H_PAIR at
prevalidated_executor_v1/native_audit/matched-native-pair-v1.json,
SHA c53d7928e659153613aaab822867ed9f63910c5d1a5194b41eee884de9f4cd01.
All6000outputs and40000statuswords perarm, clocks and actualreceipts/ACKs pass.
Dense commonroot792997cycles; sparse887739cycles: sparse11.94733397%SLOWER.
Reject sparse implementation as winner for this fixedtwo-use regime. Prior
oldchecked2.084M->new887739 is changedpolicy engineering, not matchedfault gain.
Numeric reviewer now prepares independent raw-clock decomposition; no remote.

CURRENT SOLE REMOTE JOB qeq-sdkbridge3000-compile-v2-20260926 launched~17:09UTC,
namespace/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v2,bootstrapPID13337,
samebootf8e6ec29-0289-483e-b26e-de0fb325fd54. Local SDKsourcecompile-v2.
One detached launch returned, no retry. Compile1200s/2workers. Use only
sdk_bridge_compile_tools_v2/adapter.py progress/collect/acknowledge for it.
After successful terminalcollect: actualallELF/sourceplanaudit, actualACK,
admissionassembler, fresh SDKruntimeprepare/launch if full3600+420margin fits.
Compilefailuremustbe preserved/ACKed, not promoted. No concurrent science.

Root read SDKouter nativeaudit andall11tests completely, source
59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838,
under sdk_bridge_native_audit_v1. single/final modes distinguishactualACK;
fullrawgamma117/process/log/launch/archive/compile/source/memoryjoined, plus
same-rootclockinterleaving. 11synthetic tests pass, capturev3aff92a69b4ce98c577dad8e7765ba764c0a0baa0a7645674161d493ed5fa39a9.
Final independentharnessreview056709d2d8a8b5b583b9bc9763af431015b30bf78558615ab1c79379468ced89
rootread. Important limitation: nearbyq55/q48 output swap passesgamma117,
maxerror/bound0.008296336689. Frozencriterion/inputsunchanged. Outerreportsets
numerical_epoch_identity_proven=false anduniversal_repeated_call_correctness_proven=false.
Exactsource/input/xhistoriesandnativeentry/callbackcounts supporttwo-invocation
observation; qualityboundalone isnotepochidentityproof. Future separated-vector
resettestneededforstrongerrepeatstatequalification. No frozenharnesschange.

Secondary QEqqualitydiagnosticcompletedbothdense+sparse, separatelyafteractualACK
andprimaryaudit. Bothbitexactoutputs giveq55 proxy3.59862497738539e-7,error1.8706109052938934e-7;
q48proxy9.609947946907922e-7,error1.8955925064178693e-7. Bothscreenpass;
q48stillaboveonline5e-7, no newlycomputedcharge/nativeonlineacceptanceclaimed.
qeq_operator_quality_v1/dense-v1.json SHA76aa035ce91c98efeb4edd6d867d127565c13c96ee768638414160bdab0c0801;
sparse-v1.jsonb840aeb4416b435aa9db38a035fe20358e79fcc9c3292cb7bca055370e11620c.
Rootread8testindependentreviewandtests; exactoriginal↔geometric↔seedqinputjoins.

Secondary SDKpartitioncapacitycount completedlocally in sdk_partition_capacity_v1.
Same40x25,120x75blocks: geometricmaxNNZ3258 vsseed01380; uniformninearrays20244B
vs8976B, +11268B/PE. Allcoefficientbitsandcountsverified;6tests. HistoricalSDK
staticend43616 has5536Brawheadroom, so pressurecrediblebutnewcompiledfitunknown.
Rootreadcapacity.py/READOUT; noSpMV/compiler/VM. Resultc77c6cebc3c6666917b93b1cd65241cfa00f688b1c1b9bc8a42697c14a624489.
No publication/fullsolver/physicalhardware claim; VM remains on/unarmed.

## Checkpoint: 20:32 Istanbul, SDK compile admitted; runtime launch pending

SDK compile-v2 completed normally in 842.789444333 host seconds. Complete
2,045-file retrieval receipt: 2914c4e92bf5b4892192d57e51400ff3c668fa907b04721ce654ba2ca8866b1b.
All 1,000 compute images / 9,000 matrix objects / 8,976,000 initializer bytes
pass exact replay; source-only transpose plans pass for all owners. New static
endpoint 45,488 bytes. Actual audit result8c4b1621be25e93e6070ba4312b41cdf13e765c97abbae888e0d6deb729065cc.
Actual compile ACK105e7cf0185b53b09e8eae0899a5aaa5d4ef173bd5407e7116ba498c238ad1bf
passed with shutdown unarmed and all jobs received. Admission
sdk_bridge_elf_audit_v1/sdk-compile-admission-v1.json SHA
d048a621b3fba06fdaf9c1d47bbfe10809e316c5ac81604755b87c958df6058e.
No runtime placement or full-solver fit inferred.

Fresh local sdk_bridge_runtime_v1 preparation passed. Package56,467,611 bytes,
SHA5cf2fcffdaefa0e96340a31a30bdb6f30ad2830cc3cbf9e0457e59b4f0bb83de;
1,070 closed files, 1,018 compiled-tree files. Exact frozen two-input harness,
no oracle/output arrays shipped. Single runtime launch dispatched around17:32UTC
to /home/ubuntu/qeq-sdkbridge3000-20260926-runtime-v1, pending response at this
checkpoint. Controller sdk_bridge_runtime_tools_v1/adapter.py, never relaunch.
Runtime3,600 / runner3,780 / outer3,840 + publication180 seconds, deadline19UTC.

Independent raw new-pair cost decomposition completed and root read:
prevalidated_executor_v1/native_audit/NEW_PAIR_READOUT.md
3b9cdff12d8fb6a44bcd45d25be375cf1404b7c9b2d6d51eec6b8fb483d33141.
Sparse-minus-dense gap94,742 cycles = startup25 + distribution63,914 + rows42,534
- completion/waits11,731. This is clock accounting, not causal isolation.
Post-SETUP root intervals: dense788,569 vs sparse883,286; no amortization claim.
Every owner still matches dense154*NNZ+337 vs sparse171*NNZ+337 for row compute.
No repeat-trial statistics or publication result.

Future local reset diagnostic completed; root read full analysis and six tests.
sdk_epoch_separation_v1/FEASIBILITY.md SHA70d766b4656d8a551f342096809d4b6bb3a8ad61fe94473b4f14787d9086a2e1.
Exact q55/-q55 gamma117 intervals disjoint on all3,000 rows, minimum|dot|/bound
1602.335; current q55/q48 intervals overlap on every row. Future complementary
test needs fresh fixture/harness/admission bindings; today's workload unchanged.
No new executable fixture, compile or remote test created from this diagnostic.

## Checkpoint: 20:36 Istanbul, SDK runtime ACTIVE

The sole runtime launch completed successfully, one SSH process,22.469s local
transport. BootstrapPID14243/start_ticks2019598; supervisor14244/2019599;
SDK runtimePID14245/start_ticks2020501, all on the same pinned boot. No retry.
At17:33UTC read-only progress showed runtime live,60.49s elapsed, no receipt.
Use sdk_bridge_runtime_tools_v1/adapter.py progress/collect/acknowledge with
--output continuation_research_20260926/sdk_bridge_runtime_v1. No other remote
compile/runtime is active or authorized concurrently. Runtime outcome unknown.

After terminal success: collect completely; run sdk_bridge_native_audit_v1/
audit_native.py single with actual admission d048a621...; inspect raw correctness
and clocks; actual acknowledge; repeat audit final to fresh release-v1.json.
Then run qeq_operator_quality_v1/screen.py --arm sdk against actual receipt;
no gate or input change. A failing secondary QEq screen is reportable and must
not be hidden or reclassified. Native gamma117 qualification and QEq endpoint
utility are distinct questions. New sdk_comparison_readout_v1 diagnostic-v2 is
being independently prepared to retain this distinction; root must review before
using. v1reader was reviewed but requires all secondary screens pass, so v2 is
needed for a descriptive failed-quality outcome, not to change native acceptance.

Existing ACTIVE20minute heartbeat qeq-bounded-experiment-continuation was verified
against its configuration. It reads this file and expires19UTC today; it does
not extend the research window or stop the VM automatically. Keep VM on/unarmed.

Root re-read prior Sept23 results to avoid rediscovery: stopping-policy1e-6
ordinary SDK-structured host models already passed endpoint gates67/74H versus
compensated51H; strict5e-7 cases are separate. Parallel-compensated native q55
checkpoint previously passed at42.59% more cycles than matched ordinary. Neither
fact is a newly completed full native solve. Blind noinline/specialization and
memory integration failures also pre-exist. Mechanism reviewer is checking them
before recommending the next session. No claim that compensation is universally
required, no claimed new speedup from these historical numbers.

## Checkpoint: SDK runtime pending; full-solver compile-only prepared

Previous goal turn made progress: actual SDK compile retrieved/all-owner-verified/
ACKed, runtime admitted and launched. Current turn retains that same live job;
17:43:56UTC progress had728.48s elapsed,3liveprocesses, no receipt. Do not restart.

Root read full comparison diagnosticv2 code/spec/tests and unchanged numerical
classifier. compare_diagnostic_v2.py SHA27be4f9db37475963caf3228f801d5e4ca13202e326b367f7139b2f3f5585307,
SPEC_V2.md d2b81f57825bbe9dc87aa76b4e2565640f1082727386bba398345ae3eb24adc6,
six-test capturef6ba65b1a07004c30a7acf728a47664ba853a138b36beb085cda1d7f092a23c1.
Use this after actual SDK finalrelease and secondaryscreen. Nativeprimarypass and
actualACK stillrequired; legitimate secondarynonpassesremainvisible beside raw
cycles with quality-qualified-ratio=false. No gate/threshold/fixture change.

sdk_geometry_capacity_v1 completed12static cases,6tests; root read fullsource,
tests, plan and readout. No alternative geometry reduces the fixed geometric
ordering's20,244B nine-array capacity; seed0best saves30B only. Result
76b52b7119af335dd8a21164112d56d8499b6e10ccea2d9fd5919b2290970d3a.
Do not prioritize geometry-only rebuild or inferfullfit/speed from these counts.

root read sdk_next_mechanism_review_v1/REVIEW.md
17458bbfda78bc50cc0994c176ec89f1a6bf0af83dbbcd3faddd27a4a0e1da08.
SelectiveordinaryHp/accurateHq andscalarpacking are established techniques;
firstacceptednativefullsolve remains missing. Prior memoryspecializations/noinline
are not new ideas. No additional native gains claimed.

NEXT POSSIBLE REMOTE OPERATION (NOT LAUNCHED): unchanged resident full3000 dense
candidate-v2, manifest885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609.
Prospectiveplan resident_integration_v1/COMPILE_ONLY_PLAN_20260926.md.
Localpreparepassed into resident_integration_v1/dense_compile_v1, package8,603,181B
e6bff5c4785e1d4116018e0af661ec381f074947e14af47ab65d0a9cd38334fc,
using UNCHANGED experiment_control_v2/control.py. Freshremote
/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4. Root read generator,
bridge, source tests and full compile-only controls; independent reviewer agrees
compile-only reuse is valid. Exact source unchanged: old checked coldCSR policy,
all-NeumaierHp/Hq,full3000,coldq0,strictP2recurrence. No currenttwoHruntimeadapter.

LaunchONLY after SDK runtime terminal, complete evidence retrieved and ACTUAL ACK,
no conflictingjob, and strictlybefore18:32UTC so unchanged1680sbound fits19UTC.
One compiler1200s/2workers, no runtime/retry/cleanup/VMstop. If no window, retain
preparedUNLAUNCHED. Beforeactualdispatchread finalresident_compile_feasibility_review_v1
and check currenttime. Oncompile success all1000CSR+PT_LOADstaticauditneeded;
resident_compile_static_audit_v1 is being authored locally and must be read/tested
byrootbeforeuse. No runtimeadmission oracceptedfullsolve followsfromcompilealone.

The exact geometric all-Neumaier cold host case already exists; no rerun was
performed. Root read the saved audit ledger, online criteria and endpoint:
operator_source_v1/geometric_cold_screen_v2/all-neumaier-audit-v1.json,
SHA5285f8be97f0bd8ddc336064f3ccd9ac4bf48896bb14822a96399cbc64d04666.
It passed with52updates,5checkpoints,57H,559numericalSUMs; onlineeta3.93425438e-7,
independentresidual3.675046815e-7, chargeerror3.960198853e-7, neutrality5.884728e-10.
This is retained host-model evidence, not a new result or native convergence.

## Checkpoint: 21:00 Istanbul, SDK runtime still live

Read-only progress-v6 was captured successfully at18:00UTC. Local console
filtering failed because formatted JSON was parsed line-by-line; no remote
operation failed and no job was restarted. Root recovered the preserved local
result: elapsed1701.532s,3liveprocesses,same bootstrap/supervisor/runtime identity,
no terminal receipt. No scientific outcomes read while the job was live.

Root read full resident compile feasibility review and new static audit source,
tests and README. Independent source review GO applies only to unchanged bounded
compile-only fit; runtime/endpoint/performance remain unqualified.
resident_compile_static_audit_v1/audit.py SHA201cb956d6a40ed8c325d22fdb0f445846322b444e6fd5356f17c933d1f0663b,
13tests passed in0.573s. Actual checker awaits actual complete compile evidence.
It pins the real resident schema without relabelling it, replays all1000owner
CSR initializers and section/load extents, and keeps all runtime claims false.
Independent read-only integration review found no fatal issue. No additional
remote operation launched. Compile cutoff remains strictly18:32UTC afterSDKACK.

## Checkpoint: 21:12 Istanbul, SDK terminal evidence retrieved

At18:09UTC progress-v8 showed terminal receipt and no live owned handles.
Actual collect PASSED:1156files, receipt
9c9a8269cdbacde8de222a846d22f5795fef862061939eab2061a0ae28920a45.
Runtime returned0, known terminated,2096.060618638s; no timeout or simulatorfatal.
This is successful readback only; numerical/clock/custody acceptance still pending.

The original local native auditor failed before scientific checks because the
frozen75,433,069B bootstrap exceeds its default64MiB read ceiling. Failure record:
sdk_bridge_native_audit_v1/PREACK_V1_READ_LIMIT_FAILURE.md. No preack-v1 output,
remote restart or evidence mutation. Original audit remains immutable. Custody
agent prepares a narrow v2 for the bootstrap and executed launch-source reads;
numeric agent independently reviews it and prepares a separately pinned v3
descriptive comparison reader. Root must review before use. All scientific,
receipt, clock and actualACK gates unchanged. Remote SDK ACK still pending.

Existing simulator tuning already uses5threads,tracesoff,one session and fixed
readback prefixes. Root read retained tuning README and old fullsolver stop:
old fullsolver2068.11s completed2updates/H3launch only. Host57H ledger is not
nativeconvergence. Simple twoH wall scaling suggests hours-scale planning, not a
measured forecast or bound; no proven new simulator speed knob. Full native
runtime is not budgeted this evening. Next possible operation remains compile-only.

## Checkpoint: 21:20 Istanbul, SDK comparison accepted; resident compile ACTIVE

Root read complete audit_native_v2.py and8focusedtests, independentreviewGO.
The correction wraps only two exact frozen launchfile paths at96MiB, each must
match75433069B/c62cf44e...; preservedv1gates allunchanged. Source
ddb1ff522ca711f5b6e58cf7127d27350c8c3be949365cd9863914359a3c7391.
Actualpreack-v2 PASS SHA d9ccab97257b57aab2133a52f40941ca1cc8010c823c1133965304fb88e3be57.
ActualSDKACK complete SHA fd84fd8b2fbb9f236c8759ad8a4c76b1a43ebf32aa27d46263afa2659e8563c8;
alljobsreceived/shutdownfalse. Finalrelease-v2 PASS SHA
2f07474a9f1a7c0269acc9139507a215a61e6c2346ad0a3639116229049d56d7.
All6000exactgamma117outputs,1000ownerstatus/clock/transposehistories passed.
SDKcommonroot509463cycles. Its q55/q48 closeness still cannot independently
prove epochidentity; no fullsolve,physicalexecution orcausalpartitionadvantage.

SecondarySDKscreen sdk-v1.json SHAe71db1186e7eedbda14baf92feddfe75554a39eac556b8beedd83252a51f721c:
q55proxy7.634841424e-7,projectedproducterror7.097032417e-7;
q48proxy1.183584846e-6,error7.024419214e-7.
Both INDETERMINATE_HOST_FP64_PROXY_ERROR_BUDGET; threshold5e-7 unchanged.
Nativegamma117PASS isdistinct fromthissecondaryQEqnonpass. Nofailedsolverclaimed.

Root reviewed comparisonv3producer-onlyadapter and10tests; originalv1/v2preserved.
compare_diagnostic_v3.py SHA38659045de75773fe970936ef089b044f76f015a98424af419e0fef9bdd53b05.
Actualcomparison-v3.json SHAae9141f2629ec111d5220fb2350fc8a463de79345c2d71397ccdbf5179c3949f.
Primarycycles dense792997,sparse887739,SDK509463. SDKhas35.75%fewercyclesthandense,
but SDK comparisons explicitly NOTqualityqualified/acceptedsolvespeedups.
Differentpartition,arithmetic,andhistoryinstrumentation preventcausalattribution.

AFTERSDKcompleteaudit/actualACK,root launched unchanged residentdensecompile-v4
at18:18UTC usingoneSSH,5.673s,knownterminatedtransport. DetachedPID15597,
startticks2302055,bootf8e6ec29-0289-483e-b26e-de0fb325fd54. Freshnamespace
/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4.
Local resident_integration_v1/dense_compile_v1. SOLE currentremotejob.
At18:20UTCprogress no receipt,compilerlive60s,4processes,about3.03GBRSS.
ControllerusesRUNTIME_PROGRESS genericlabel thoughthisisCOMPILEONLY.
Next: basecontrolprogress/collect; ifsuccessfulactual all1000CSR/memory audit
resident_compile_static_audit_v1/audit.py, then exactactualACK. Onfailurepreserve
andACKwithoutqualification. No runtime/retry/cleanup/VMstop. Wholeboundfits19UTC.

Independent read-only review confirmed actual comparison/release/quality/ACK
identities and conclusions. SDKsecondary INDETERMINATE is not provenQEqfailure;
q55proxy suggests potentialfalse rejection, q48alreadyfailsstrict5e-7trueonline.
Suppliedcheckpointchargevalidity is inputevidence, notanewsolvedchargevector.

Root also read retained MEM_AND_CODE_REVIEW.md and rawSDKmemorysummary. Exact
compute-only (1000owner-attributedELFs,helpers excluded) endpoints:
dense33584..34080,sparse32944..34944,SDK43472..45488B.
Text ranges11628..12092,16212..17520,26280..28208 respectively.
SDK9arraypayload8976B vsdense4array7982B; matrixpayloadalone doesnotexplain gap.
Worst reservedheadroom dense14048,sparse13184,SDK2640B below48128.
Do not use wholebuild35952helpermaximum ascustomcomputemaximum. Extrema on
differentPEs mustnotbesummed. Codecomponentcausality, strongestSDKbaseline,
dynamicstackpeak andfullsolverfit areunproven. This SDKbridgehasourinstrumentation,
differentpartition,andretainedoptionalpaths; itisnot SDKminimumpossiblefootprint.

## Checkpoint: 21:38 Istanbul, ALL REMOTE OPERATIONS CLOSED

Residentdensecompile-v4 succeeded in668.988970657s. Complete2040file receipt:
02960bda7f5b4b86fabb5898da66182d686a88443fe860bc96def394a616074b.
Actual all1000owner/4000CSRobject/7,982,000initializedbyte replay PASS,
resident_compile_static_audit_v1/result-v1/result.json SHA
11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86.
Staticsection andeveryELF lowPT_LOAD maximum46000B, preserving1024Breserve
with2128Badditionalheadroom below48128. No ABI27runtimeadmission, solverendpoint,
dynamicstackpeak or performance proof. This is a real fullsource integration
milestone, not firsteverfullsolverfit (relatedstrictfullpreviously46048B).
ActualcompileACK SHA2a04a2cdf842db32a1e4c22302f7c65c15238268444a77a1121ad88c11636675:
alljobsreceived,true; shutdownrequested,false; deadline,null. VMstillrunning.
No remote job or unifiedexecsession remains. No further remotecompile/runtime
fits the originalboundsthiswindow. KeepVMunarmedthrough22:00 asrequested.

Root read previous accurateSDKpairedcomparisonandcompileoperation. SDK-derived
parallelNeumaier q55 already passedsecondaryscreen at345282cycles vsmatched
ordinary242147; producterror2.65185e-7/proxy4.10743e-7. All1000compilemax39424B.
This was our earlierSDKbasedmodification, notvendorstock. OnecallREADY-to-DONE
cannotbedoubled/comparedastoday'smatchedtwoHBOOT-to-DONE2. Accuracy-onlynovelty
isunsupported; futurefullsolvecomparisonsmustincludeaccurateSDKbaseline.

RemainingLOCAL workonly: arithmetic_range_feasibility_v1 prospectivemathcheck,
assignedtocustodyagent withindependentnumericreview, finishby18:48UTC. No current
candidate/source changes, no compiler/runtime/remote. Goal is to discharge5hot
regularcheckspernonzero using certifiedfixedH + perHreceivedinputdomain,
allNeumaierintermediateoverflowbounds and lattice normal-or-zero proof. Existing
fixedqproductlatticeworkisprior; do notcallnewmath. Checkq55/q48only, nottrajectory.
Compilerreassociation/roundingsemantics remain explicitblocker for implementation.
Root is readingprimaryCSLdocs for a possiblefutureemptytied-registerasmbarrier;
no guessedmnemonics, no claimthatitcompiles orremovesallorderingrisk.

At19UTCstopresearchwindow,preservealllocalresults,pauseexistingheartbeat. No
publishable result or acceptedfull3000native QEqsolve hasbeen achieved.

## Checkpoint: 21:56 Istanbul, final local feasibility decision

No additional remote compiler or runtime was launched. Actual AWS status at
approximately21:55Istanbul: pinned i-05427334d0e0bf830 RUNNING,13.49.240.46.
All previous remote evidence remains retrieved, audited and actuallyACKed;
lastguardstate has alljobsreceived and shutdownunarmed. No sciencejob remains.

Root fullyread finalarithmeticcertificate code, proof, tests and boundedcaptures.
Independentnumericreview GO for LOCAL mathematics only. Checker14b5e81cce09da4615c9024b9c06cd29669950bfc7af3b8f14fe25576bb2f8dc;
resultb6bcd49bf3621b340ad6fb6b96a374bee12448ba37dcbcaf99f9dda32524dbc7.
EH=-52,EX=-28,productgrid2^-126,maxactualrow448,allfiniteintermediates.
All1004sources/4000initializeridentities/1259670coefficientcoordinatejoins checked.
NinefinaltestsPASS; onecertificate3.771s. Neithercompilerordering norallPCGinputs
wasestablished. No source/ELF/runtime change or performanceclaim.

The subsequent RETAINED HOST TRAJECTORY check rejectsall-H use ofthisdomain.
52p vectors have900nonzero components below2^-28 across22calls; firstbadHcall28,
minimumword0x2d73f201(about1.3867e-11). All5checkpointq vectors pass. This is
insufficientdomaincoverage, NOTactualunderflow or nativefailure. Rootread the
fullsmallcheckerandconfirmed producer saves step_p immediately beforeHp and
checkpoint_q_after immediately beforeonlineHq. No solver/SpMVreplay.
trajectory_domain.py SHAa8b265f7ad0156cd926d88378b2f1bd8faa318745f51ba88959b13b6467086ef;
trajectory-domain-v1.json SHA0ba4877f74a038e7c881bb3b6ba92cee00fae810b298bf5aa9ec4a738e8c2023;
singleboundedcapture8f7eb5ec692bed91b999b6a9d934e1db9883c4e2a16ed62e6c38b8edaa27ddb9.

NewRESEARCH_DECISION_2150.md records actualcomparison andrankednextsteps.
Independentpriorityreviewagrees: stop furtherguardcertificateoptimization;
nextscientificgap ismatched SDKparallelNeumaier twoH control, thencomplete
acceptednativecoldsolve/selectiveaccuracycomparison. EarlieraccurateSDKbaseline
mustnotbeomitted. Beatingourheavilycheckedbaselinealoneisengineeringcleanup.
Nooperationfitstoday'sremainingwindow; nextwindowrequiresuserdirection.

PRIMARY_PRIOR_ART_2150.md adds primarySC25csDF andSCA/HPCAsia2026OriharaSpMV
posterchecks, existinginexactKrylovtheory, andunqualifiedCSLemptyasmbarrrieridea.
No first2DSpMV,firsthigherprecision,orfirstselectiveaccuracyclaim. PosterPDFtext
read; screenshotsunavailable, noheatmapcolorinference. ExactproductionSDK2.10
compilersemanticsremainunprovenbypublicSDK1.4docs. No barriercompilewasrun.

Deadlineunchanged19UTC26September. Pauseheartbeatthen; do notmarkpublication
goalcomplete, launchnewscience, orsilentlyextendwindow. NoautomaticVMstopwas
configured; reminduserVMisidleandcanbestopped.

## Window ended: 22:00 Istanbul / 19:00 UTC, 26 September 2026

Authorized science window has ended. No new scientific operation is permitted
under this expired window. All assigned agents completed; no compiler/runtime
remains. Root requested PAUSED for the existing heartbeat using its full saved
fields, with prompt/interval/target unchanged. VM was last freshly observed
RUNNING at approximately21:55,13.49.240.46. No VM shutdown was requested.
No complete acceptednative3000solve orpublicationqualityend-to-endgain achieved.
Finaldecision: RESEARCH_DECISION_2150.md; prioritize accurateSDKmatchedcontrol,
thenacceptedfullsolvercomparison, notmoreall-Hguardrangeoptimization.
Any automatic goal continuation must respect this deadline and cannot reopen
the window. A new user direction is needed for the next experimental window.
