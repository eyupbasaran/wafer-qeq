# One compact5 turnaround comparison after the SCA full compile

The user explicitly chose: SCA2027 full compilation first, then this speed
test. Do not start our runtime while that build is pending, active, or awaiting
retrieval. No resize, new VM, shutdown, cleanup, compiler, scientific code
change, new campaign or automatic retry is authorized by this follow-up.

## Shared VM and coordination

VM i-05427334d0e0bf830, ubuntu@16.171.5.14, crbrs.pem. The existing launch uses
strict host checking under HostKeyAlias13.48.56.68 and ConnectionAttempts1.
The other task is01a0ab70-b9cc-77e1-b3d3-4bd58ee2a2ed, host local. A coordination
message explicitly conveyed the user's order: finish its planned full compile,
retrieve/verify/acknowledge, then leave the VM running without another workload
until this one speed test finishes. Use compact wait_threads snapshots and
read only relevant final messages/results; avoid dumping its entire history.
Require its full-compile completion and host handoff, not just current idleness
while that task is preparing the build. If unclear, do not launch.

## Previous screen closure

Thread1 timed out at1800s; process group terminated after1810.197s, exit-9.
Receipt73d7024d2663c1c992ef72f5336ea9302a7b811a44e01e947bf04ef2c92f6c2e
contains1543 files. A redundant acknowledgement attempted here failed before
any mutation at the pending-job check. The separate read-only diagnosis
thread1-ack-guard-diagnosis-v1/result.json established it was already received
with that exact hash, closed by the SCA task. Do not retry that acknowledgement
or overwrite its failed capture. It remains a failed science run.

## Prepared and checked

prepare_compact5.py created a fresh branch; compact1/2 remain unlaunched and
blocked by their unsuccessful full references. The completed five-thread
reference passed full receipt verification plus the unchanged Hp, reduction,
vector and timing audit again. See compact5-reference-v1/result.json and
full-audit.json. Reference runtime3644.694587788s, full capture, actual5threads.

The compact5 driver changes only terminal readback scope and explicitly sets
the same5simulator threads. Compiled code/matrix/input remain identical.
All-owner input/status/q/r/local sums remain; scalar/time fields come from
root1499; H traces and nonroot instrumentation are omitted.703500 to78217
widened SDK wire words; this count is not a wall-time speedup.

Nine fake-SDK tests,13 transport/provenance tests and the actual closed payload
review passed. Captures:compact5-driver-tests-v1,compact5-transport-tests-v1,
compact5-payload-review-v1. Derived file hashes are recorded in
runtime_compact_t5_v1/derivation.json. Launch SHA:
ac52478b0847f73ef7bf0368bd0bdcddb28116b7e402d32ec8eb13b4de797da8.
Driver SHA:08aca6fe64c48f29dc5f9ba350a52e827305cbbd52b44f89dac95b835851664a.

## Execute once, only after shared-host handoff

Use Python C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe
and cwd C:/Users/eyupa/Documents/Cerebras 2.

1. Confirm completed/verified/acknowledged SCA full compile and no competing
   compiler/simulator. Inspect prepared hashes and tests. A fresh runtime-v1
   directory must be absent; if present, observe that existing operation only.
2. Invoke `-B continuation_research_20260916/simulator_speed_v1/runtime_compact_t5_v1/launch_once.py --launch-approved`
   once. One SSH, no retries, no compilation; runtime3600s, runner3780s,
   outer3840s, transport4080s, fresh deadline4800s. The launcher checks remote
   process census and all guard jobs received before registration. Preserve
   its returned local exec session ID and every output, including failures.
3. On complete successful runtime retrieval, execute compare_compact_t5.py
   through the existing bounded local_once.py wrapper with a fresh output
   compact5-comparison-capture-v1 and limit120. The comparison creates
   comparison-compact5-v1. It rechecks both closed inventories, actual5threads,
   exact same build/input, all retained arrays bitwise, raw ROI/wire alignment
   and root timing. Missing omitted diagnostics are never fabricated.
4. On complete known-terminated retrieval, including failed science, use
   runtime_compact_t5_v1/acknowledge_once.py with its exact receipt and
   --acknowledge-approved. This preserves the verdict and cancels the guard's
   implicit shutdown timer. If any custody/ack step is uncertain, stop and
   report; do not retry or rewrite the ledger. Do not power off the shared VM.
5. Report actual full5 versus compact5 host durations and retained-state result.
   One sample, reduced development scope, no WSE speedup, full solver or novel
   science claim. On timeout/failure, report no qualified speedup. Send the
   SCA task a narrow host-handoff update only after this operation is closed.
   Pause the follow-up when terminal reporting is done or human action is needed.

Keep follow-up silent on unchanged waiting state. No new launch after
2026-09-16 22:30 UTC; if the SCA handoff is still pending then, pause and report
the delay. An already launched job may finish/retrieve within its fixed bounds.
The older expired QEq experiment automation must remain paused.

## Live launch checkpoint, 2026-09-16 20:17 UTC

SCA task explicitly released the VM after the full compile and both all-owner
static audits. Its resident_solver_full_v2/SESSION.md records1525 retrieved
files, receipt995554c4a1b439a7f3ccfcaa1e64ef75e1598aee467e1506a544abcf2385d100,
known compiler termination and received/disarmed guard. Its guard_ack.json
reports PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED. The task stated no further
AWS work until our test closes. This satisfies the required first-build handoff.

The exact compact5 launcher and driver hashes and three offline PASS captures
were rechecked. The sole compact5 launch was invoked; local exec session24382.
DO NOT RELAUNCH. Poll that session or inspect runtime_compact_t5_v1/runtime-v1
for its terminal result. At this entry the transport is still running and no
new numerical or speed result is claimed. Record registration/completion when
observed. Runtime cap remains3600s with4080s transport; no compile or retry.

Registration observed at20:18:15UTC (23:18:15TSI):
REGISTERED resident-clockfix50x30-compact5-runtime-v1-20260916.
This proves operation admission, not runtime completion. Original exec
session24382 remains live. Continue observing it through the existing heartbeat.

## Terminal result, 2026-09-16 21:10 UTC

COMPLETE. Session24382 returned1553 files with receipt
8efb0223981abd0d3e47c82f77ac1d86d83d0c089c602a898c8ada93ae88d295.
Operation PASS_COMPACT_RUNTIME_READBACK_ONLY; runtime exit0, known terminated,
no timeout. Runtime2363.864727071s, complete transport2476.766s.

Prepared comparison passed: comparison-compact5-v1/result.json records
PASS_COMPACT_DEVELOPMENT_SPEED_COMPARISON. The unchanged full5 reference was
reverified again. Same build/input, actual5threads, raw ROI/wire alignment and
all retained input/status/q-r/local-sum/root-scalar bits match exactly. Root
compute765425cycles and root math SUM114244cycles match the reference.
H products and omitted nonroot diagnostics are not independently rechecked by
the compact capture. Simulator total969463cycles includes a different readback
scope and must not be presented as a compute-cycle improvement.

Full runtime3644.694587788s versus compact2363.864727071s:60.7449 versus39.3977
minutes,35.1423% less time,21.3472minutes saved,1.54184x single-observation
host ratio. This is development-throughput improvement from less diagnostic
readback, not new scientific work, full-solver acceptance, or WSE speedup.

Exact acknowledgement passed in runtime_compact_t5_v1/acknowledgement-v1.
All guard jobs received, no live compiler/container/simulator, implicit shutdown
cancelled, VM remains running. SCA task received the host-handoff/results
message. Heartbeat qeq-compact5-after-sca-build is now PAUSED; old heartbeat
remains paused. No further trial or relaunch is authorized by this workflow.
