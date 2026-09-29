# Checkpoint progress diagnostic, 22 September 2026

## Scope and current decision

The user authorized proceeding after the previous checkpoint probe timed out.
This separate build adds simulator log markers to distinguish observed progress
through the ordered checkpoint path from a silent stall. Instrumented timings
are diagnostic only. No complete QEq solve or solver speedup has been established.

The existing VM is i-05427334d0e0bf830, public IP 13.60.34.91. The read-only
environment check recorded boot 41b13af5-1e8d-451a-95b9-897015cb561b, no pending
guard jobs and no active compiler/simulator before this diagnostic. No new VM,
resize, cleanup, physical hardware execution, or shutdown is in this operation.

## Preserved outcomes

1. The preceding all-real checkpoint probe compiled and passed its 1024-byte
   static reserve gate on all 1500 PEs. Its runtime reached the 7200-second cap;
   the supervised process was terminated and all retained outputs acknowledged.
   Receipt: 2678e4ed941e5aef3d42366b585c05b2b0187d663ae2850ed843dc2158d5239d.
   The first D2H never completed; no terminal numerical arrays were returned.
   This does not identify a D2H bottleneck or prove deadlock.
2. Source inspection found that checkpoint Hq serializes 50 column blocks per
   row band. The 30 row bands operate concurrently. This is a plausible source
   of long runtime, still requiring direct observation.
3. Trace v1 selected compile succeeded, but owner 1249 had only 1008 bytes
   of static headroom, 16 bytes below the unchanged required reserve. It was
   never simulated. Its complete evidence remains in checkpoint_trace_v1.
4. Trace v2 removes only the redundant h_mode guard from the logging helper.
   All calls already lie on the mode-1 compute_block path. Matrix data,
   arithmetic order, communication, solver decisions and numerical ABI are
   unchanged. Six source tests, three compiler-control tests and fourteen
   runtime-control tests pass locally. Earlier artifacts are preserved.

## Candidate identities

- Full manifest: 6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff.
- Selected manifest: d55ec9a46978a0e7f677d235f71b3d92da8112f59dfc18218a1417e73bb0eb0b.
- Trace parser: 21d4d780f2fd9b4e4665d42e8f69f1f79797a993a2e34f585d327bfe1aa6f2e1.

## Execution gates

The selected compile is running through compile_control.py selected run,
local exec session 99004. Do not duplicate it. Its fresh remote namespace is
/home/ubuntu/qeq-checkpoint-trace2-selected-20260922-compile-v1.

An all-real compile may follow only after selected static checks and receipt
acknowledgement pass. No selected/stub grid may be simulated. A runtime may
follow only after all-real static/custody checks pass. That diagnostic is capped
at 3600 seconds, with one SDK session and no automatic retry. It retains and
parses sim.log even if numerical readback does not complete.

The expected trace has root-stage markers and entry/exit markers at five sampled
columns in every row band. Partial markers establish only the corresponding
observed progress. Missing markers alone do not establish deadlock; even a
complete marker sequence requires separate numerical checking.

## Subsequent verified updates

- Selected v2 compilation and custody passed. Owner 1249 is exactly at the
  48128-byte static limit, with the required 1024-byte reserve; no reserve was
  relaxed. All eight selected real images passed. The stub build was not run.
- Full-compile-v1 was rejected before compiler invocation and guard registration.
  Its sole conflict was pre-existing SDK filesystem helper PID5277/start691426.
  All three receipt-listed output files were retrieved and authenticated under
  receipt 924344e1e7a92255e97ac2a977f3cc29c3b0fcf8a49ff47ff045c38778807cc8.
  The pipeline's attempted acknowledgement correctly refused because no job
  had been registered. This does not leave an active compiler or guard job.
- One read-only inspection identified the helper's exact arguments, executable,
  FD3/4 bindings to the pinned SDK image, and read-only filesystem mount. No
  remote file or process was changed. Eighteen adversarial tests and independent
  review cover the narrowly scoped admission exception. It grants no signal
  ownership and does not exempt child workers.
- A fresh full-compile-v2 started through full_compile_v2.py run, local exec
  session 69011. Namespace: /home/ubuntu/qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1.
  Initial before/post-begin/during samples passed with no foreign work. Do not
  duplicate this operation or open another remote Python session during it.
- The unchanged one-hour diagnostic is now prepared via prepare_runtime_v2.py
  only after this new full compile passes. Sixteen adapted runtime tests passed
  in runtime-control-tests-v3. The earlier v2 test capture is preserved; its
  failure was an incorrect test expectation that both launcher and remote code
  embed a namespace. The launcher binds the namespace; remote code binds the
  exact compile receipt and job. No runtime package or simulator has started.

## Full build passed; diagnostic running

The fresh all-real full compile completed successfully in 1483.362 compiler
host seconds. All 1500 images passed static inspection; maximum endpoint is
48128 bytes and minimum headroom is 1024 bytes. All outputs were retrieved and
acknowledged. Compile receipt:
e6806acb1760a1c6781fe16c533566bbe91650e0127fbd4617a8f5c2997e73ed.
Static audit SHA: 790c9cfd5934e5aa3fde59edff3b4bdd17ab2d06df3de72cbd897ad38c2763dc.

The runtime pipeline is now active as local exec session 80708. Do not launch
it again. Remote namespace: /home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1.
Guard job: qeq-checkpoint-trace2-runtime-v1-20260922. Command cap: 3600 seconds.
At registration the live capture reported TRACE_MARKER @7373 QTR R 1 0,
confirming that the instrumented start marker reached the local log.

The retained parser was clarified before launch: terminal events now explicitly
mean the point before command-stream unblock, and H-done events mean callback
entry before validation. Parsing behavior is unchanged and 42 tests pass.
The runtime preparation authenticates this final parser SHA:
21fdba71aadc6b13838d6309dda99b699f9690c23b6826b1c77af521b29572b7.

Read bounded prefixes of runtime_control_v1/runtime-v1/stdout.txt for live
progress. Never dump bootstrap.py or the final base64 evidence frame. Final
interpretation must use the authenticated retrieved sim.log, not an incomplete
live snapshot. No solver speedup or convergence claim follows from this run.

## Diagnostic completed and evidence closed (2026-09-22)

Local runtime session 80708 finished. The single SDK runtime timed out at its
unchanged 3600-second cap; supervisor termination completed with TERM then KILL,
runtime return code -9, known_terminated true, and 3610.201 host seconds including
shutdown. No retry, cleanup, compiler invocation or VM shutdown occurred.

The entire receipt-listed capture was retrieved and acknowledged. Receipt SHA:
688c62d758c50847b14482b22869a08ca479ee9abe12458826b648f19d92c432.
The pipeline status is PASS_TRACE_DIAGNOSTIC_EVIDENCE_ONLY; the underlying
operation remains FAIL_RUNTIME. This is not a solver success.

The final-only summarize_evidence.py passed receipt/acknowledgement verification,
rehashed its three receipt-bound inputs, authenticated the prepared parser, and
reproduced the saved trace-evidence JSON. Its 18 synthetic tests passed. Summary
script SHA: 2dcd0a989dac9661e7ccdad70f1bf563d5415a0dd5b6dd1a2b36bde00072a685.
Retained sim.log SHA: 758fad6e2de2584223ba6591d2fd3bd5240f080d1478a5804759e938080c4f86.
Trace-evidence SHA: 37d4c861ce71dfc04393cc414bb8a9fc6cc7acdc474744a675d73a0ba7de23a6.

Verified observations from all 84 markers:

- Initial ordinary Hp wrapper call to completion-callback entry: 307117 cycles.
  Subsequent scalar phases and checkpoint launch occurred.
- Checkpoint Hq wrapper call to root Q_READY release marker: 120379 cycles.
- All 30 row bands entered and exited column-zero compute. Observed compute
  spans: minimum 194884, median 209216.5, maximum 220609 cycles.
- No column-12 entry, Hq completion, terminal probe marker or numerical readback
  occurred. The simulator stopped at global cycle 2205190. The Hq launch remained
  outstanding for 1786979 observed global cycles up to that stop.

These are instrumented control-boundary intervals, not uninstrumented performance
measurements. The outstanding Hq interval includes work and any waiting, so it
does not isolate arithmetic cost. Missing column-12 entry cannot identify a
first-transfer failure: columns 1-11 contain eleven unobserved compute blocks
and their transfers. Read-only source review found no definite transfer defect;
frozen block counts show similar nonzero work in these blocks (NEXT_DECISION.md).

Critical assessment: localization improved, but no new full-solver convergence
or speedup was demonstrated. Sampling only columns 0 and 12 around this interval
was too coarse to distinguish slow serial accumulation from a transfer stall
within the chosen time budget. Do not repeat this unchanged timeout. A focused
column-1 diagnostic could narrow protocol uncertainty; an independently audited
ordinary-SpMV checkpoint-product screen could test a faster implementation
choice. Neither is launched by this record, and no numerical threshold is relaxed.
The VM was left running; the experiment process group is known terminated and
the guard result acknowledgement succeeded.
