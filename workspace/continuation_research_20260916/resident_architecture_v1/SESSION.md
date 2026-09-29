# Resident solver continuation: 16 September 2026

The user explicitly requested starting the pinned VM and continuing experiments
to obtain meaningful progress. This is a new manual continuation; the expired
15 September heartbeat remains paused. Prior sources, documents, captures and
failed attempts are preserved. No hardware execution, cleanup, deletion, IAM
changes, or relaxed numerical acceptance is authorized or planned.

Immediate objective: obtain a viable route to a working two-update resident
PCG pilot on the exact 3000-row problem, followed by actual numerical validation.
A compile-only byte reduction alone is not the success criterion. Full accepted
QEq solves and matched end-to-end costs are separate later requirements.

Review two structural options before one fresh bounded compiler experiment:
1. Relocate replicated global scalar operations to a coordinator, accounting
   for its memory, packet widths, error ordering and scratch lifetimes.
2. Increase or reshape the PE grid to reduce matrix storage per PE. This is an
   explicit resource/mapping change, not an equal-resource speedup. Recompute
   ownership, capacities, permutation and arithmetic association; no silent
   substitution into a previously frozen result.

Use the ordinary-specialized source as the clean reference. Do not accumulate
retired trace-copy or shared-engine changes automatically. Preserve the 1024B
reserve and all numerical gates. Selected stub grids are compile-only and must
never execute. If neither structural route is feasible, report that conclusion
instead of launching another low-value helper annotation trial.

VM start: one invocation of the existing pinned controller, with a fresh local
capture. Discover its public IP from the response; do not reuse yesterday's IP.
Future remote experiments each require a fresh namespace, reviewed bounded
runner, durable guard job, exact evidence retrieval and no automatic retry.
No shutdown is requested in this continuation. Remind the user when VM work
is no longer needed. No remote scientific operation has started at this entry.

## Prospective selected-grid compiler decision

VM start and read-only inventory succeeded; current address is 16.171.5.14.
The exact 3000-row matrix and seed-0 symmetric permutation are unchanged.
Choose 50x30 PEs, L=2, capacities Z/C/R=953/60/100. This uses 1500 rather
than 1000 PEs and is a capacity experiment, not a matched-resource speedup.
The count-based raw footprint projection is only 206 bytes below the 48128
endpoint gate and does not prove compiler/linker fit.

Source preparation completed with exact coefficient, ownership, literal and
wire checks. Frozen manifest:
52e0cee7706890878e8245ad9e939bbb606da4cec974268a31bfa4b724b8e607.
Selected owners are 0,49,51,621,775,1450,1499; 1493 compile-only stubs must
never execute. Updated transpose phases contain 749,749,0 exchanges and use
11 owner bits. Numerical association changes require a fresh L=2 oracle.

Next operation is one fresh selected-grid compiler invocation, bounded to
360 seconds, with no retry or runtime. Compiler exit success is insufficient:
every selected ELF must retain its exact matrix payload and revised capture
ABI, all required state, and static endpoint at most 48128. Only a successful
selected audit can justify a subsequent full-real-grid compile. Full-grid fit,
dynamic stack sufficiency and two-update numerical correctness remain unproven.

## Selected 50x30 result and full-grid continuation

Selected compile completed in 121.295s, exit 0, known terminated. Complete
3046-file retrieval receipt f9e3d5d79351aafae112d9b9a021cb465d16afdfeeee7695ea44974f60fca911.
Independent linked audit passed all seven exact matrix-payload owners and the
strict revised backing ABI. Maximum endpoint 46864; minimum headroom 2288B.
This is a genuine selected-program fit improvement relative to the failed
40x25 resident pilot, at the explicit cost of 50 percent more compute PEs.
It establishes no runtime correctness or speedup.

The receipt was acknowledged by one separate SSH operation, preserving all
other jobs and cancelling the installed guard's implicit shutdown countdown.
Acknowledgment result SHA256:
025446e8aae06d7c7435c72a67e9253d48ec3589307011bca76bd6b49faadb9f.

Fresh full candidate manifest:
5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e.
The independent source-only preflight proved 1507 unchanged source files,
including all 1500 matrix modules, and only 1493 stub-to-kernel layout changes.
All coefficient/padding and 6000 chi/B input words are preserved. Zero stubs.
Prospective next operation: one full-grid compile bounded to 1800 seconds;
runner/outer/transport bounds 1980/2040/2220 seconds, fresh namespace. No retry,
runtime, cleanup or shutdown. All 1500 real images must independently satisfy
the same 48128 endpoint and ABI gates before a runtime pilot is considered.

## Prospective runtime and interpretation gates

The full compile is still pending. Runtime has not been launched. After a
successful all-owner linked audit and exact receipt acknowledgement, allow one
fresh runtime operation: the same 1500 compiled images, one SDK session, one
chi/B input upload, one start, two ordinary H calls at most, and terminal-only
readbacks. Runtime/runner/outer/transport bounds are 1200/1380/1440/1680 seconds,
within a 2400-second deadline. No within-operation retry or compiler invocation.
The runtime package excludes host numerical oracles and matrix campaigns.

Freeze numerical interpretation before observing a runtime capture:
- Complete all-owner protocol, poison, epoch, transpose and timing checks.
- Audit both actual captured p/Hp pairs against the original frozen CSR with
  the reviewed L2 source-derived gamma112 bound and unchanged normal-range,
  product-quantum and overflow requirements.
- Verify the actual 50x30 ADD association and local two-element contributions.
- Replay the two vector updates using captured div/sqrt results; report their
  equation-error diagnostics without claiming a universal scalar accuracy bound.
- Bind the capture bytes through the separately verified runtime receipt.
- No full accepted endpoint, convergence, pure-SpMV timing or speedup claim.

The root timing account contains setup, two updates, terminal work, mathematical
SUM intervals and H-wrapper intervals. Non-SUM remainders also include guards,
instrumentation and orchestration; they are not pure vector compute measurements.
The two updates are different algorithmic states, not repeated timing samples.

Independent review found that a full accepted solve is a substantive later
implementation: a looped state machine and paid checkpoint/restart/first-accept
logic are absent. The ordinary-only specialization enabled fit. Restoring the
canonical checkpoint path may exceed memory again; old 40x25 savings of roughly
9KiB are a warning, not a size prediction for the new 50x30 program. Runtime fit
does not establish a general dynamic-stack or auxiliary-loader placement proof.

## Full 1500-PE static result

One full compile completed successfully in 1338.690967 seconds, no timeout,
with process group known terminated. The complete 3048-file return is bound by
receipt 54227ceefcdcd97550ad3cb24f2fb77df2f2446d9649d142465f982019b1df30.
The independent all-owner linked audit passed, with maximum endpoint 46976B
and minimum SRAM headroom 2176B (1152B beyond the required 1024B reserve).
Every exact matrix payload and strict L2 backing was checked, with zero stubs.
Static result: grid_pilot_v1/full-audit-v1/result.json, 69718588 bytes,
SHA256 2c2b76b2a3fb908672aeedcddc1997d7e1f3cf8ae32c880cba5dd10a4e757e65.

One exact acknowledgement succeeded and its implicit shutdown countdown was
cancelled; all other jobs remained unchanged. Acknowledgement result SHA256:
65221048e1cab137592f044d94b364f1d425ecac0ccbbee8523f9c7ec88b8528.

This clears full-grid static admission, not runtime qualification. The revised
pilot driver is b8cc378b402cfcc641d4a8ad9746828df495cc1bf76ef8f550ab952ac01bf1ef.
The complete numerical checker frozen before runtime capture is
d013f18ce13dde9392635b35a9db9a8b86cc54b5f841d715a638780db3d6d24a;
it independently binds its protocol, Hp, recurrence and native-ADD helpers.
The 50-percent increase in PE count remains part of every comparison.

## Runtime active; budget reassessment

Runtime transport entered its fresh namespace once and registered at about
11:38:24 UTC. The authenticated driver started at 11:38:53 UTC, launched once
at 11:38:55, and was waiting in the first terminal D2H when one separate bounded
read-only observation was made at 11:45:43 UTC. No complete status or scientific
capture existed at that observation. The observation changed no remote files,
guard state, or runtime parameters. Transport sources are frozen at:
launch 515e33266654ea2cb158e9298b604a251dcc3627fc944193d123a9f534bda28c,
remote 1333324d477cf579cd9cdfc1197df81fc5eede2ca55c83694768bb6f27876348.

Review of the preserved prior single-H runtime exposed a budget-planning miss:
its wall duration was 1266.933 seconds, including about 600 seconds in the first
post-launch blocked read. The new pilot's seven D2H calls transfer 703500 widened
elements, versus 383000 in the old 41 calls. Fewer calls therefore do not imply
shorter readout; the current 1200-second bound may be inadequate. It remains
unchanged during this attempt. A timeout establishes an incomplete bounded
simulation, not mathematical failure, deadlock, or evidence of poor chip speed.

Refinement of the checkpoint memory warning above: the historical 8724-9156B
saving was cumulative versus the original program, including prior outlining.
Mode specialization alone saved 4924-5060 raw bytes (3860-3996 code, 992 BSS,
72 initialized data). The new full-grid minimum headroom is 2176B, of which only
1152B exceeds the reserve. Restoring checkpoint mode is still a real code-size
risk; historical deltas do not predict the newly linked 50x30 full solver.

## Runtime v1 closed; one fresh budget-only v2 decision

V1 returned complete evidence (1543 files), receipt
d3e786ddeb9692e812670bdcf645f786d604b04461954e0526dba592b30b5b64.
The 1200-second command watchdog expired; actual orchestration duration was
1210.212588 seconds including termination. TERM then KILL established known
termination, with exit -9, no remaining descendants, and no spawn, monitoring,
trace-size or simulator-log faults. The first terminal read never completed;
no output files were returned. sim.log records termination at cycle443585,
which is not proof of useful algorithm progress or liveness. No mathematical
verdict or performance comparison is available. The too-short budget was a
planning error, now preserved explicitly instead of rewriting this attempt.

V1 was acknowledged once; all jobs received and countdown cancelled. Result SHA:
4cecad70e944ef00fdb7ba275d769527d749f60204420f08ea28e8b8c926a9e8.
Independent source review found no concrete empty-third-phase or second-H
reentry defect; this is not a runtime liveness proof.

Choose one fresh v2 completion experiment on the same exact build, driver,
input and qualification evidence. Every payload byte except the remote runner
must equal v1. New runtime/runner/outer/transport limits:5400/5580/5640/5880s;
deadline6600s, pre-write margin5700s. No in-flight extension, compiler, automatic
retry, threshold change, cleanup or hardware execution. The longer bound follows
actual simulator throughput and the previously underbudgeted terminal readout.
If it still fails to complete, investigate a targeted liveness observation;
do not keep increasing the bound or repeat an observed scientific failure.

Final v2 launcher e19b62fc5406d542246aa3301aeac2ebe119ded5b7dc4cbd6c10ff788b0d7b0e;
runner b90296c2d533f2d1c981be171cbc4697eb39522c54064637b553e3c73548ce82.
Thirteen offline tests and actual212449042-byte local payload review passed.
The root and independent reviewer reverified the exact v1 timeout admission,
closed custody, unchanged payload, and all nested bounds before launch.

## Local work while runtime v2 remains active

A second independent source review found no concrete startup/SUM callback defect.
The valid chain is100->0..7->102->H1->8..17->103->H2->18..23->101.
pilot_armed clears before the next collective, and the allreduce STATE_DONE
callback has no trailing state overwrite. This is source review, not a liveness
proof or an observation of which phase the running simulator has reached.

Prepared a separate compiler-capacity-only Hq candidate. It retains the complete
ordinary pilot observation/math fragment and all1500 exact matrix modules, adds
a separately exported guarded hq_probe entry, restores mutable native mode and
the existing Q_READY->begin_carry path. The probe's DONE returns without entering
pilot_h_done. Native status[1] remains the reset acknowledgement1 for both modes.
This restores source reachability only, not compiled or numerical qualification.
Fresh ordinary mode0 math is unchanged; arbitrary exceptional-state equivalence,
compiled timing and memory are not claimed.

The selected capacity grid contains eight full owners0,49,51,621,775,1249,1450,1499
and1492 explicitly non-runnable stubs. NEVER execute that grid. One local source
generation followed root and independent review and19 passing source tests.
Generator SHA1ff890d1426ae0cbbeb547b1bf05e3b5faa1397d251a1a6dd9133082ece95f1c.
Candidate manifest SHAabba635d40f2e4f07462fa9d77cf79570b071cbdbcf300933f5937f587fda6ac.
An independent on-disk lineage checker verified all1514 files, all matrix bytes,
all parameter blocks, exact permitted reversals and unchanged numerical fragment:
checkpoint_capacity_v1/lineage-v1/result.json
SHA9a572c0884ecf0241756a269d40457e6c13b0cde36b76c3429ceb20e4e672bd4.
No compiler, SDK, network or scientific computation was used for this candidate.

Linked audit preparation must not require an hq_probe STT_FUNC name: the working
parent has no start symbol even in the complete symbol table. Source exports
and bound clean compilation establish declared-entry compilation; RPC runtime
binding and executed Kahan arithmetic remain unproven by a capacity test.

Timing interpretation from the frozen source: coarse mark1 is after initial
preconditioning/rho, mark4 is after the second direction's preconditioner/beta,
and mark7 is after the second updated residual norm. Consequently update1_cycles
includes preparation of the next direction, whereas update2_cycles does not.
They are not like-for-like iteration samples. The legacy H interval is root
READY pre-broadcast through DONE pre-broadcast; the full H wrapper interval also
includes setup, terminal broadcast, guards and pilot capture. Neither is pure
SpMV, and simulator wall time is not wafer performance. No timing result exists
until the corresponding capture is returned and qualified.

One reviewed v2 read-only observer ran at12:35:39 UTC, with no remote writes,
guard operations, compiler or runtime invocation. It read bounded tails of only
runtime.stderr, runtime.status.json and output/result.json. The first terminal
D2H was still pending; status/result files did not yet exist. No conclusion of
deadlock or successful progress follows. Observation is preserved at
grid_runtime_v2/progress-v1. No further observation retry is planned.

If v2 exhausts its5400-second bound, the local SDK evidence supports a future
same-ELF trace-enabled diagnostic via suppress_simfab_trace=False, but selective
capture controls and bounded custody still need review. Existing simtracer tile/
cycle filters are post-capture, not acquisition limits. Current transport excludes
traces. Do not claim unsupported live state/PC peek or reconstruct state from
the untraced sim.log. No such diagnostic has been launched.

## Prospective next operation remains fail-closed

Prepared checkpoint_capacity_v1/compile_transport_v1 with a single240-second
compiler-only invocation, same48128B endpoint policy, exact source/lineage pins,
and no stub-grid runtime. Root reviewed both transport sources and21 tests;
root tests and the actual source-only payload review passed. The next launch
requires the current runtime's fully retrieved receipt and completed receipt
acknowledgement; both pins are intentionally blank. No attempt directory or
remote namespace has been created for it, and no automatic launch is scheduled.
Launcher SHA874a03b0f8c0c353e279871238f16b508c27f52b7f5888e5c6dd29b90749e9a8.
Runner SHA2f050b01f74013d1849d42a3edaad830720244ae14aa78b89a0da71255bdd220.

Priority after current runtime closes:
1. Verify complete returned custody, command termination and terminal readbacks.
2. If complete, apply the frozen protocol/Hp/ADD/recurrence checker, then the
   receipt-bound descriptive q0/q1/q2 quality diagnostic. No full-solver claim.
3. Acknowledge only the exact received receipt and cancel the implicit shutdown
   countdown; no VM shutdown requested in this turn.
4. A timeout or failed scientific result takes priority over the Hq capacity
   branch: diagnose the observed failure; do not repeat a longer uninstrumented
   simulation. If the pilot qualifies, review and bind the deferred capacity test.

Fresh capacity linked checker is prepared and root-reviewed, with28 passing
offline tests. It retains the previous matrix/pilot/stub/endpoint checks and
adds17 source-derived Hq/probe storage requirements. The exact compile job,
receipt returncode, namespace, bounds, capacity-only scope and source-lineage
artifact are required. NOBITS names alone cannot certify zero initialization:
every intersecting PT_LOAD file region must be zero and remaining covered memory
is a zero-fill tail. Missing/split private state requires compiler/source review,
not a mathematical-failure claim. No candidate ELF has been produced or audited.
Auditor SHA55c3d84f2b0c12031e638460e9d9ad87f5cf585d595f68241ee5e594ce5c187e.
Tests SHA53aeeb65cea72ff3eb4d762a57b0c134fad7b41b227e1f61bd3568a5a6ea6662.

## Status inspection at16:50 TSİ: runtime v2 complete, timing gate fails

The sole runtime completed and returned evidence at about16:09 TSİ. Transport
wall3768.109s; runtime3673.710429s, exit0, timeoutfalse, known terminated with
no descendants. Driver completed one start, two reported updates, seven terminal
reads and stop, with no host roundtrip between updates. This is execution/readback
evidence, not numerical qualification. Receipt:
9916f0e98d29055631d7a188908c9f45ff493b27f2d5e8bcab3bd3d3df4d6c1f.
Capture209578B SHA c7ed1387f26b6e867ef472979be3d83a4c6171e495484912a2ffd2084630ded0.
Root rehashed all1553 receipt-listed files plus the receipt and checked all
packaged input identities unchanged. No new remote operation was performed.

The frozen local numerical auditor was invoked once, unchanged. Output:
grid_pilot_v1/runtime-v2-numerical-audit-v1/result.json.
It returns UNQUALIFIED_CAPTURE_NO_NUMERICAL_AUDIT because its protocol/timing
gate fails: time: nine strictly ordered nonzero coarse markers. Root status
reports completed_updates2 and terminal_reason1, but Hp/ADD/recurrence checks
have NOT run. No descriptive quality computation or acceptance claim was made.

Actual root coarse clocks, in documented little-endian word order:
4720,37550,53642,247655,292748,308822,247608,281199,285878.
The backwards step is explained by source: kernel start_operator calls
timestamp.enable_tsc() at line583 on every H, while pilot_start also calls it
at line934. Preserved installed SDK2.10 time/internal.csl lines36-40 explicitly
resets the timestamp counter inside enable_tsc. Authenticated local copy:
halo_transport_prototype_20260909/v1/resource-inspection-v1/011-internal.csl,
SHA4a0cf8108833e22d7bb6b3e91b8ab6dba775f03cafb522dc0a835719988d2c8a.
Thus whole-pilot monotonic timing is invalid across H resets. This does not prove
the numerical answers wrong or right; the complete numerical verdict is pending.

Status inspection only: no kernel/auditor threshold changes, remote retry,
new experiment, guard acknowledgement or shutdown. Existing failure evidence is
preserved. Next continuation must address the timing-reset issue and independently
qualify numerical evidence; do not advance the Hq capacity branch as if this pilot
had passed. The successful retrieval still needs its reviewed explicit receipt
acknowledgement (with implicit shutdown cancellation if keeping the VM running).

## Continuation: exact runtime receipt acknowledged; separate math diagnostic passed

The reviewed runtime-v2 receipt acknowledgement completed in one SSH connection.
All jobs are received; the guard is idle, its implicit countdown was cancelled,
and no compiler/linker/container/simulator was live. No shutdown was requested.
Acknowledgement result SHA:
de7e8707fcd26ceb1e279cbf56152df22ad3767bb80729c9a20b54d0a39b64ae.

A new explicitly post-hoc local diagnostic reverified all1554 returned files and
retained the original full-audit failure. It reused the unchanged Hp, ADD,
recurrence and quality functions without weakening their checks or thresholds.
Nine offline tests passed. The single diagnostic invocation passed in4.60s:
grid_runtime_v2/math-diagnostic-v1/result.json,
SHA ee492234cb103748139a66868d4a2bdc60b535a31c9f43caede990fab22f6a49.
Both Hp vectors pass the source-derived gamma112 bound;24 global SUM results
match the authenticated native association, and both update traces match the
recurrence using the captured division/sqrt results. Native div/sqrt correctness
is not universally certified. HostFP64 represented-system relative residuals are
q0:1, q1:0.45674269064075707, q2:0.19517954082116148; q2 charge sum is
-8.940696716308594e-8, scaled neutrality6.113035392010124e-11.

These are two captured updates with a post-hoc numerical diagnosis, not a full
pilot-gate pass, converged solver, performance result or algorithmic novelty.
Whole-pilot timing remains invalid. Next, prepare an exact one-line clock-only
candidate in a fresh tree: delete enable_tsc inside start_operator, preserve the
pilot_start initialization and every mathematical/input/layout byte. Validate
offline, then review a fresh bounded full-grid compile and strict1500-owner
linked audit before considering another simulation. The Hq-capacity branch is
deferred; no failed attempt or original source is changed.

## Clock-only full-grid source and manually reviewed compile attempt

Prepared clock_fix_v1/candidate-full-v1 with exactly28 kernel bytes removed:
the enable_tsc call inside start_operator. The entire pilot math fragment,
matrix, inputs, layout and48128B static limit remain unchanged. Inner/outer
manifests were refreshed in the new tree only. Candidate manifest SHA:
18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9.
Kernel SHA525cad36d58b1cb06ea84aee1d75e500f8159b36b775f1253f56417e0b371fb3.
The source relation is reversible and the one remaining clock initialization
is inside unchanged pilot_start. This is source evidence, not a timing result.

Root reviewed the fresh transport against the preserved full-grid compiler
transport.12 source/tamper/model tests and14 transport/custody tests passed.
Payload review passed with1526 files and77675937 unpacked data bytes before
package-manifest overhead. Exact runtime-v2 receipt and cancelled-countdown
acknowledgement were checked locally, including all1554 returned files.

Manual compile-only launch follows this entry: one SSH process, one compiler,
no simulator/science/retry/cleanup/shutdown. Namespace:
/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1.
Job resident-clockfix50x30-compile-v1-20260916.
Bounds: compiler1800s, runner1980s, outer2040s, transport2220s.
Launcher SHAab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef.
Runner SHAbbcd7f0b4bf51e2a2e2d63e26896ba5fb0bf2b01130cc7d12522f6ace67d1da8.
Do not infer launch completion from this entry; inspect its exclusive receipt.
All1500 linked images must pass the existing strict matrix/ABI/reserve rules
before considering a runtime. Neither compiler exit nor the clock model proves
monotone captured timestamps, full-solver convergence or a speedup.

## Offline preparation while clock-only compilation is in flight

The sole compiler transport registered the intended new job; its local stdout
contains only that registration so far. No second SSH observation, compiler,
simulator or guard transition was issued while compilation is pending.

The new all-owner static adapter retains the exact existing ELF initializer,
private-backing, export, PT_LOAD and48128B reserve checks. It adds exact new job,
namespace, bounds, package/candidate and producer binding.13 offline tests and
the actual full-source-only check passed. Auditor SHA:
6c937e47351d142fdb24bb98907d72e2fd372d6d8f6f2712a5902d4a3219d0d7.

The prospective numerical adapter admits only the exact reversible clock-only
source change. The original protocol/timing/Hp/ADD/recurrence functions and
tolerances remain unchanged; no captured clock is repaired or reinterpreted.
It does not claim runtime custody from a supplied receipt string. Six offline
regressions pass, including continued rejection of the actual original v2
capture at its original monotonicity assertion. The first test-harness run had
three Python method-binding errors; that failed capture is preserved. The only
test-harness correction wraps stored functions as staticmethod; no assertion,
source candidate, scientific gate or original evidence was changed.
Numerical adapter SHA:
0dc3cb0ab059f77c126fb51f042ca13a59f84529eff7151130d95cb987abfca1.
A complete packaged-source search shows one remaining enable_tsc call, in
pilot_start before the first reduction; ordinary SpMV and allreduce sources
only read timestamps. Imported SDK/library behavior still requires runtime.

Prepared runtime_transport_v1, with13 passing offline scope/provenance tests.
This future operation remains fail-closed: compile receipt, all-owner static
result and compile acknowledgement pins are intentionally blank. No runtime
intent/attempt/namespace exists. Same unchanged driver and same5400s runtime
bound as the completed old v2; no compiler, retry, checkpoint or full-solver
entry is included. Fresh compile qualification/acknowledgement and separate
manual review are required before any such launch.
Draft launcher SHA85f55b80713a67d6afe3a53694136954f0aec0a68ad8e31e924c9cd3dbf4534c.
Draft runner SHA2f7ef936e0078993f6bfcebfbea2edc3c61f554459c90bb60ee6131af6538c26.

The exact successful-compile acknowledgement helper was adapted to this new
namespace and root-reviewed; four offline tests passed. It performs no science
and cancels the guard's implicit shutdown timer, with all other jobs unchanged.
SHA0bd91f12290c14605c084ff11003f3595b97d4c3436acb965ba78d0dfdbe8f0f.
It has not run yet. A failed compile would require outcome-appropriate custody
review rather than bypassing its successful-compile precondition.

## Clock-fixed full compile and all-owner static audit passed

The one compiler exited0 without timeout in1323.239098447s; no descendants
remained. Transport returned all3051 files, rehashed the closed inventory and
all packaged inputs, in1400.282s. Receipt:
b38c08eeff75415801540c42a49d4a0a8fd68303c6412ca373fe0232fdf6a874.
No simulator, runtime or scientific entrypoint ran during compilation.

The actual all1500-image static audit passed in28.73s, using the reviewed
unchanged strict matrix/initializer/ABI rules. Maximum endpoint46864B, minimum
headroom2288B, with1264B above the required1024B reserve. All owners pass the
same48128B endpoint limit. Relative to the full parent, endpoint changes are
-128B on926 owners, -112B on544, -96B on29 and -32B on1. These small static
changes are not a speedup or algorithmic research result. The full solver and
dynamic stack remain unqualified. Static result69909099B SHA:
53fa2ae5e513759d53d84019a2fe852e06029192a4203783f6364bd47eb8a721.

After exact local receipt re-verification, one reviewed acknowledgement SSH
succeeded. All jobs are received; there are no live compiler/linker/container/
simulator processes, and the implicit shutdown countdown was cancelled.
Acknowledgement SHAea70b68a46f06bb66abdceda397e8e467d02fe58d6933884d8ea1770fed46879.

## Separate manual clock-fixed runtime decision

Preserved the fail-closed runtime_transport_v1 draft. Created runtime_launch_v1
as a fresh copy binding only the actual compile receipt, complete static PASS
and exact acknowledgement.13 tests and the actual local payload review passed.
The review binds1518 compiled files,1528 package files and211953927 raw data
bytes before package-manifest overhead. Exact old chi/B inputs and driver are
unchanged; no oracle, compiler or new scientific campaign is packaged.

Reviewed launcher SHAea33c0d862ff3623d0c60f8482327c02767b75ce486991d9ba7e4b6d42bd5967.
Reviewed runner SHA0c5e9828dcb9646a5f0ac42b7b92badb97d7e5fe47e931888ca4fde419326730.
Manual runtime launch follows this entry, in fresh namespace
/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-runtime-v1,
job resident-clockfix50x30-runtime-v1-20260916. One SSH, one SDK session,
one external start, at most two ordinary H applications, seven terminal reads,
no retry, cleanup or automatic acknowledgement. Runtime limit5400s, runner5580s,
outer5640s, transport5880s, fresh deadline6600s. This is the same runtime budget
as the previously completed old v2; it is not an extension of a live operation.

No timing or new numerical result follows from launch. Completion must be
retrieved and receipt-verified, then run the new source-bound pilot_audit.py
with the unchanged timing/Hp/ADD/recurrence rules, and bind its capture identity
to that exact runtime receipt. Acknowledge only verified custody; keep failed
outcomes unchanged. Do not treat this as full-solver acceptance or a matched-PE
performance comparison. The50-percent PE increase versus old1000PE remains.

## Clock-fixed runtime registered; no new scientific result yet

The exclusive runtime intent was created at17:50:16 TSİ. Its single SSH process
returned REGISTERED resident-clockfix50x30-runtime-v1-20260916 at about17:50:44.
At the last local inspection the transport is still active, stderr is empty,
and no completed result/capture has been retrieved. Registration establishes
operation admission, not completion of runner preflight, useful progress,
numerical qualification or timing qualification. There was no extra remote
observation connection. Running local exec session:80232. Continue by polling
that existing process or reading its completed local result, not by relaunching.
Local attempt: clock_fix_v1/runtime_launch_v1/runtime-v1.

Prepared an exact namespace/job/depth adaptation of the reviewed runtime-v2
custody acknowledgement helper. Eight offline tests passed, covering failed
science, terminated timeout, unknown termination, guard-ledger preservation,
and one strict SSH. Helper SHA:
90ec886c174bfef5b309cac30c421b445ae74c39a125ece0cb9585e819f84836.
It has NOT run; require the exact complete retrieved receipt first. Its
acknowledgement does not imply scientific success, and cancels the implicit
shutdown countdown during authorized continuation. VM remains open for this
bounded run; no shutdown or recurring automation was scheduled.

## Clock-fixed full runtime completed and passed its original audit

Runtime receipt dbfdf5bb3b14691e77e894da1bf2e710e6820333c07065e65fc1cef63753c75a
returned all1554 files. Command3644.694587788s, transport3759.609s, exit0,
known terminated, no timeout. Exact capture SHA:
537b5eb5a3c71d20ae5204e0375ed1fd98a809578067cd81c699a01c10e75450.
Separate closed-inventory verification passed. The source-bound unchanged
Hp/SUM/recurrence/timing gate passed: PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY.
Both Hp products passed every entry, all24 SUMs passed, two vector updates
were consistent, and root timing accounting passed with765425 instrumented
cycles. This remains a two-update simulator pilot, not a converged full solver.

On the user's later request to improve turnaround, the exact runtime custody
was acknowledged using the reviewed one-shot helper. Prior files/outcomes
were preserved and the implicit shutdown countdown was cancelled. No poweroff.

## Existing-VM simulator throughput tuning started

New work is isolated under simulator_speed_v1. One read-only host inspection
confirmed4 logical CPUs/2 physical SMT cores, about15GiB RAM, no existing
compiler/container/simulator, and ample available memory. Baseline used the
SDK default5 simulator threads. A larger VM or more threads is not assumed
to help without measurements; no instance configuration/cost changes made.

Prepared a strict one-argument driver change to simfab_numthreads=2. Reuses
the identical1518-file compiled build, matrix/input and seven full readbacks.
10 fake-SDK tests,13 transport tests and the real closed payload review pass.
One fresh bounded runtime was registered20:21:36 TSI, job
resident-clockfix50x30-threads2-runtime-v1-20260916. No compiler, no retry,
no automatic acknowledgment. Local exec session68746. At this entry it is
still running; no speedup or fresh numerical pass is claimed.

A separate compact development-only driver is prepared locally, retaining
all-owner input/status/q/r/local SUMs and root-only scalar/time data, omitting
H trace internals and nonroot scalar/time arrays. SDK wire volume falls from
703500 to78217 words (88.88%). This is a byte-count reduction, not yet a
wall-time measurement.9 driver tests,6 reduced-audit tests and3 real-baseline
comparison plumbing tests pass. The full auditor rejects the compact schema.
Compact launch preparation fails closed until the full thread-2 capture has
passed and its custody is acknowledged. No compact runtime has run yet.

## Two-thread screen aborted; one-thread full screen running

The user explicitly approved force-stopping only the slow owned2-thread trial
after being warned that unwritten output could be lost. A previous TERM did
not produce completion. The separately approved one-shot SIGKILL rechecked
all three process identities and start times before signalling. Original
session68746 returned complete custody:1543 files, receipt
ff4c16a2943c4da75321924bb0c1c4b27ec1a00c890259a61cde93c67889070a.
Runtime exit-9, known terminated, wall3264.580s. Scientific status remains
FAIL_RUNTIME. This is an aborted screen, not a completed timing measurement.
Exact receipt acknowledgement passed and cancelled implicit shutdown; no VM
poweroff, resize, cleanup or retry occurred.

Prepared/tested runtime_t1_v1 was launched once, local exec session51104,
registered21:18:48 TSI. Identical full build/input/seven-read scope, only
simfab_numthreads1 and prospective1800s runtime cap. Read-only observation
thread1-progress-v1 confirms actual numThreads1, no debug/trace and first D2H
still waiting. This includes computation wait and is not pure transfer time.
Do not relaunch or run another workload while this job is unresolved.

Compact thread1 source is prepared with9 driver tests and5 factory tests
passing. It keeps explicit reduced validation scope. Its transport factory
must wait for a successful full1 comparison and exact custody acknowledgement.
Full2-dependent compact2 remains blocked, not bypassed. No compact runtime or
measured host-time speedup exists yet. Continue under simulator_speed_v1.

## Compact5 prepared; waiting for SCA full compilation by user choice

Thread1 timed out and all1543 files were returned, receipt
73d7024d2663c1c992ef72f5336ea9302a7b811a44e01e947bf04ef2c92f6c2e.
Another user task had already verified/acknowledged it. Our redundant ack
failed before mutation and the preserved read-only guard diagnosis confirms
the same exact receipt received. No scientific pass is inferred.

The separate SCA2027 task now owns the next full compilation. The user chose
that compilation first and our simulator speed test afterward; coordination
was sent. Compact5 uses the successful unchanged full5 reference reverified
through original math/timing gates, reduced readback, same build and inputs.
Nine driver tests,13 transport tests and real payload review pass. It is
prepared but NOT launched; runtime limit3600s, no compiler or retry.

Follow-up heartbeat qeq-compact5-after-sca-build checks every10minutes and
follows simulator_speed_v1/COMPACT5_HANDOFF.md. At most one prepared run after
shared-host handoff, no launch after2026-09-16 22:30UTC. Pause on terminal
completion/failure or required user action. Old experiment heartbeat remains
paused. No new scientific result or measured wall-time gain yet.

## Compact5 sole runtime invoked after SCA handoff

At2026-09-16 20:17UTC the SCA task had completed its full compile, retrieved
and verified1525 files and both full static audits, then acknowledged receipt
995554c4a1b439a7f3ccfcaa1e64ef75e1598aee467e1506a544abcf2385d100 and explicitly
released the VM with shutdown disarmed. No further SCA AWS work is to start
until this test closes. Its resident_solver_full_v2/SESSION.md and guard_ack
record and current task messages corroborate that handoff.

The compact5 launcher/driver hashes and offline tests were rechecked. Sole
launch invoked, local session24382, fresh runtime_compact_t5_v1/runtime-v1.
Observe this existing process; never relaunch. Runtime cap3600s, transport4080s,
unchanged build/input,5threads, compact terminal readback, no compiler/retry.
No completion or host-speed result at this entry. COMPACT5_HANDOFF.md remains
the exact continuation record for the active heartbeat.

## Compact5 finished: measured development-turnaround improvement

The sole reduced-readback5-thread trial completed normally with runtime
2363.864727071s versus the completed full5 reference3644.694587788s. This
single comparison saves35.1423% host time (60.7449 to39.3977minutes); no claim
of repeated statistical significance, full solver acceptance or device speedup.
Compiled code/input are identical. All retained inputs/status/q-r/local sums
and root scalars match the full reference bitwise, raw wire/ROI checks pass,
and root computation remains765425cycles. Omitted H traces and nonroot
instrumentation are not freshly qualified. Lower total simulator cycles include
the reduced readback workload and are not a compute-optimization result.

1553 returned files were verified against receipt
8efb0223981abd0d3e47c82f77ac1d86d83d0c089c602a898c8ada93ae88d295.
Runtime exit0, no timeout, known terminated. Exact receipt acknowledgement
passed, all jobs received and shutdown disarmed; shared VM left running.
The SCA task was informed that it has the host again. No more workload launched.
Heartbeat qeq-compact5-after-sca-build paused after terminal verification.
See simulator_speed_v1/comparison-compact5-v1/result.json and the appended
terminal entry in COMPACT5_HANDOFF.md. Full diagnostic qualification remains
required where its omitted checks matter, especially scientific kernel changes.
