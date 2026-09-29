# Simulator turnaround improvement

The user authorized improving experiment turnaround on the existing VM. No VM
resize, new instance, extra paid service, cleanup, or physical WSE is included.

## Evidence before changing anything

- Host inventory: 4 logical CPUs, 2 physical cores with SMT; about 15 GiB RAM;
  no live compiler/container/simulator. Original simulator used 5 threads.
- Preserved clock-fixed baseline: 3644.695 s runtime command, 3641.739 s
  simulator time, 3759.609 s full transport. Local numerical audit: 4.653 s.
- Full baseline capture passed the unchanged timing/Hp/SUM/vector-trace gates.
- Fully retrieved baseline receipt dbfdf5bb3b14691e77e894da1bf2e710e6820333c07065e65fc1cef63753c75a
  has now been acknowledged; its implicit shutdown timer was cancelled for
  this authorized continuation. All previous files and scientific verdicts remain.
- Root timing is not host wall time. The first blocking D2H includes waiting
  for prior execution; its 2195.45 s cannot be labeled pure transfer time.
  Subsequent readbacks took about 1446 s; reducing them is a separate candidate.

## Bounded first comparison

One fresh runtime-only operation, exact compiled clock-fixed build, exact
chi/B inputs and unchanged seven-symbol full capture. The driver differs only
by the explicit SDK constructor argument simfab_numthreads=2. All other
changes are fresh namespace/job/source-location and driver identity bindings.
No compiler or retry. Existing 5400 s runtime/5880 s transport caps remain.
The comparison is a single observation, not a repeated statistical benchmark.

The exact derivation is recorded by prepare_threads2.py and derivation.json.
Ten fake-SDK tests, thirteen transport/provenance tests, and real closed-payload
review passed before launch. The original complete numerical auditor must
pass again after receipt verification. Compare host wall time separately from
simulated cycles; neither faster simulation nor fewer diagnostic readbacks is
an algorithmic/device speedup.

## Next implementation

Prepare a separate compact development capture that retains all-owner status,
inputs and both q/r vectors, but avoids downloading extensive H internals and
1500 copies of root-only instrumentation. It must carry an explicit reduced
validation scope and must never satisfy the original full-capture gate.
Full qualification remains mandatory for major changes and reported results.

Do not increase thread count above available CPUs blindly. Do not buy more
CPU capacity until measured scaling or a separate user budget decision.

## Critical review during the full two-thread trial

The two-thread trial has exceeded30 minutes without complete retrieval. It
cannot by itself deliver a threefold reduction relative to the61-minute
baseline. No conclusion about its final ratio or numerical validity follows.
A one-thread full-capture candidate is therefore prepared as a separate
host-configuration experiment.10 driver tests,13 transport tests and real
payload review pass. It is NOT launched at this entry and must wait for all
current job custody to close.

Its prospective runtime cap is1800s, with1980s runner,2040s outer,2280s transport
and3000s fresh deadline. Timeout is an unsuccessful throughput screen, never a
numerical pass, and does not authorize a retry. Code, inputs and seven-readback
scope are unchanged. A thread-only source change cannot establish a WSE speedup.
Select the qualified measured host configuration before launching compact mode;
the currently prepared compact2 transport is not a committed default.

## Operator-stop status and approval boundary

The first stop control failed at its leader-argv check before sending a signal.
A separate read-only inspection showed Apptainer rewrites its parent argv/cwd:
owner PID/PGID7165 start2455397, child appinit7187 start2455400, actual driver7215
start2455405, all in the recorded session/group. The reviewed second control
matched that exact chain and sent one TERM to the owned group. Its local proof
is thread2-operator-stop-v2/result.json. No scientific retry or cleanup occurred.

The existing transport had not completed at the following observation. An
attempted bounded SIGKILL escalation was blocked by the automatic safety review
because forced termination needs explicit user authorization due to loss of
live state/unwritten outputs. NO SIGKILL was executed; the entire rejected
command (including proposed helper creation) did not start. Do not bypass that
rejection. Ask the user before force-stopping. Alternatively let the original
bounded operation reach completion/its original watchdog limit.

Current original transport session68746 remains the one to observe. Do not
relaunch it or start thread1 while its guard job/custody is unresolved. Thread1
is only prepared and offline-tested; compact mode has not run. Preserve all
stop-control attempts and all runtime evidence. No wall-time speedup has been
established yet.

## Explicitly approved force-stop and one-thread launch

After the force-stop risk and precise scope were explained, the user replied
"devam". stop_thread2_screen_kill.py rechecked the exact three-member process
group and start identities, then sent one SIGKILL. This was not a workload
retry. Original session68746 returned all1543 files, receipt
ff4c16a2943c4da75321924bb0c1c4b27ec1a00c890259a61cde93c67889070a.
The operation remains FAIL_RUNTIME, runtime returncode-9, known_terminated true,
runtime wall3264.580s. It is manually aborted and scientifically unqualified.

The receipt was acknowledged with the failed verdict preserved. All jobs were
received; no live compiler/container/simulator remained. The implicit shutdown
countdown was cancelled and the VM stayed running.

The already-tested one-thread full-capture launcher started once, local
session51104. Its1800s runtime cap and all original numerical gates remain.
Do not launch another runtime until this job terminates and custody closes.

## Compact5 ready; user-selected shared-host order

The one-thread runtime timed out at1800s and terminated in1810.197s with exit-9.
Complete receipt73d7024d2663c1c992ef72f5336ea9302a7b811a44e01e947bf04ef2c92f6c2e
was already acknowledged by the separate SCA2027 task. A redundant ack here
failed safely before mutation; read-only guard diagnosis confirms received
with that exact hash. No ack retry occurred.

The user chose SCA2027 full compilation first, then our speed test. Coordination
was sent to task01a0ab70-b9cc-77e1-b3d3-4bd58ee2a2ed. Compact5 is prepared,
not launched. Same compiled build/input and actual5threads reference, reduced
terminal readback only. Original full reference reverified,9 driver tests,
13 transport tests and actual payload review pass. Fixed runtime cap3600s.

COMPACT5_HANDOFF.md contains exact boundaries and continuation commands.
Heartbeat qeq-compact5-after-sca-build is ACTIVE every10minutes in this task,
with no new launch after2026-09-16 22:30UTC and at most one compact5 runtime.
It waits for the full compile to finish and custody to close, then runs/checks
the one prepared trial and pauses after terminal reporting. The old expired
qeq-bounded-experiment-continuation remains PAUSED. No host-time improvement
has been measured yet. Do not launch by mistaking current idle preparation
time for the required shared-host handoff.
