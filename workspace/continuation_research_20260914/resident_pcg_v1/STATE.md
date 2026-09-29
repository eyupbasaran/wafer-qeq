# Resident projected-PCG pilot

2026-09-14. This directory is a fresh implementation; previous sources, reports,
compiled images and scientific evidence are preserved.

## Purpose and claim boundary

Implement two cold projected-PCG updates inside one simulator launch, using the
qualified 3,000-row seed0 matrix on 40 x 25 PEs. Three row-owned vector entries
belong to each PE. The second H application receives the actual updated search
direction. The pilot explicitly defers the paid acceptance checkpoint and does
not establish full-solver convergence, hardware performance or publishability.

The previous measured result remains a 9.737% reduction in instrumented
ordinary-H READY-to-DONE cycles for one matrix/vector/run under the seed0
permutation. It is neither a full-PCG speedup nor a novel partitioning method.

## Implemented and checked locally

- Separate FP32 multiply/add updates, two-pass p/r projections, one-pass Hp
  projection, constrained Jacobi and both curvature checks.
- Successful path: 24 numerical SUMs, 19 divisions, three square roots, two
  ordinary H calls, one beta transition and two committed q/r updates.
- Three extra ADD admission guards and one terminal MAX collective. Their
  costs are paid and kept separate from the numerical SUM count.
- Common error handling. Early recursive acceptance candidates return
  NEEDS_CHECKPOINT; no pilot result can certify accepted-endpoint success.
- Both p/Hp pairs and q/r updates, scalar bits, full compact H protocol records,
  and root-clock intervals are retained for independent audits.
- All 1,000 matrix initializer modules and six supporting CSL files remain
  byte-identical. Only the top-level kernel/layout are extended.
- Source/input preparation: 32 tests. Numerical/source/reduction review: 64 tests.
  Capture/protocol/timestamp audit: 29 tests. Compile-only contract: 10 tests.
  Linked-image inspector: 12 synthetic ELF tests and all 1,000 baseline images.
  Terminal-readback driver: 10 fake-SDK tests.
  These are local tests, not device execution evidence.

Named new backing is 1,740 bytes/PE, excluding compiler-generated code, pointer
objects, alignment and stack. Static gate: endpoint at most 48,128 bytes on every
stored compute image. This leaves a prospective 1,024-byte engineering reserve;
it is not a stack bound or runtime-memory proof.

## Frozen candidate

- Candidate: `candidate-v1`; preparation receipt: `source-generation-launch-v1`.
- Math fragment SHA-256:
  `9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c`.
- Exact evolving-p Hp audit: `math_review/dynamic_hp_audit.py`.
- Captured-scalar recurrence replay: `math_review/recurrence_replay.py`.
- Exact source-derived SDK reduction association: `math_review/native_reduce_model.py`.
  Each row starts with its rightmost PE, then adds columns 0 through 38;
  the final accumulator starts with row 24, then adds rows 0 through 23.
  Real captured outputs must still agree with this authenticated model.
- Compact H/status/time audit: `memory_review/capture_audit.py`.
- Independent linked-image gate: `memory_review/linked_pilot_audit.py`.
- Combined local numerical audit: `math_review/audit_pilot_capture.py`.
  It does not certify its supplied receipt; the outer transport verifier owns
  custody verification. Native divide/sqrt accuracy and full-solver acceptance
  remain explicitly unqualified even after a trace-consistency pass.
- `pilot_driver.py` is ready for a later separately bounded runtime operation.
  It uploads only chi/B, launches once, then reads seven terminal exports and
  preserves raw/partial failure captures. It has not been run with the SDK.

## Completed compile-only operation: memory-link failure

Compile-only `compile-v1` completed through one SSH process to the
already-authorized EC2 instance `i-05427334d0e0bf830`. A read-only AWS status check
confirmed its current public address is `13.60.206.150`; a reboot changed the IP.
The earlier safety-rejected command created no attempt or remote connection.

Remote namespace: `/home/ubuntu/qeq-resident-pcg-20260914-compile-v1`.
Guard job: `resident-pcg-compile-v1-20260914`.
One compiler invocation ran for 940.706 seconds and returned exit 1. It did not
time out. The outer operation returned exit 2. Runtime sessions, scientific
entrypoints, retries, cleanup and shutdown requests were all zero.

The linker reported `ran out of PE memory` for `.data`, `.bss`, task-table and
`.data.hi` placement. No compute ELF was produced; the retained build contains
only `bin/out_rpc.json`. This proves the current extended implementation did not
fit. It does not quantify the overflow, identify the largest added code/data
component, establish that an individual matrix row is too large, or rule out a
different resident design. The independent linked-image gate could not run.

All 1,031 returned files were retrieved and their custody verified:
`04fa585a1638d9bf9fa0306f785e5f293ff98449cac003b1447c999981e06bd1`.
The local retrieval status is `PASS_COMPLETE_RETRIEVAL`; the actual experiment
status is `FAIL_COMPILE`. These must not be conflated. Overall transport and
retrieval took 981.734 seconds; neither duration is device performance.

The compiler stderr ends with a linker-worker termination complaint. The
independent process supervisor nevertheless observed exit, no remaining
descendants, and `known_terminated=true`; there is no observed live compiler in
that custody record. The guard job remains `awaiting_results`, unacknowledged,
and automatic shutdown was not armed. The VM has not been stopped.

No resident PCG runtime was launched. No new numerical or speedup result exists.

## Next decision

First obtain an explained code/data footprint for a small set of representative
PE programs while retaining the real capacities and 40 x 25 module context.
This should reduce iteration cost compared with recompiling all 1,000 unique
matrix-initializer programs. A reduced compile-only probe would be diagnostic,
not a substitute for the final all-PE gate. Preserve intermediate/link-map
evidence if the compiler supports doing so through a reviewed option.

Then choose targeted savings based on measured sections and live ranges. Do not
blame the 1,740-byte named arrays alone, remove required checkpoint support from
the final solver, add unreviewed buffer aliases, or lower the prospective static
reserve to turn a failing design into a pass. A smaller diagnostic capture may
reduce instrumentation cost but must retain enough independent correctness
evidence and be described as a different prospective ABI.

Only after a revised candidate passes compilation and independent linked-image
inspection should the prepared driver run a bounded two-update simulator pilot.
The previous compile and candidate namespaces remain immutable evidence.

Reasoning guidance: known launches/readbacks are routine. Numerical-method,
memory-layout, asynchronous-protocol or research-claim decisions require high
reasoning; notify the user before those stages.

## Selected-PE memory diagnostic prepared; launch awaiting approval

`memory_probe_v1/probe_once.py` now prepares one baseline/pilot compile-only
pair in a fresh namespace. The real 40 x 25 parameter context and exact matrix
initializers remain unchanged. Owners 0, 41, 519 and 999 retain their original
kernel assignments; the other 996 assignments use explicit inert stubs. The
stub grid must never execute. This is a memory diagnostic, not full-grid fit.

The baseline must compile and reproduce the selected owners' authenticated
matrix payloads and exact allocated-section footprints before the pilot may
compile. Each compiler is bounded to 240 seconds. A bounded read-only collector
preserves coherent temporary ET_REL objects only when their nine-array payload
matches a selected owner. Object bytes do not establish linked SRAM endpoints
or final compiler-object identity. No simulator, runtime, science, cleanup,
threshold change or shutdown is included.

Installed frontend/backend help queries completed; no compilation was performed
by those queries. Supported verbose and maximum-parallelism flags are used.
There is no discovered supported coordinate filter or temporary-object retention
flag. See `memory_probe_v1/COMPILER_OPTIONS.md`.

Local regressions: 66 tests ran, 65 passed, one skipped because Windows symlink
creation privilege was unavailable. Source preservation, exact selected layout,
ELF parsing, object filtering, archive bounds and lifecycle ordering were checked.
The paired return ceiling is 8,192 files plus the receipt locally, with the
unchanged 512 MiB unpacked / 192 MiB compressed byte limits. Previous transport
files and both original source trees remain byte-identical.

The requested launch was rejected by safety review before process creation.
Read-only follow-up proved that `paired-v1` did not exist, AWS still mapped
13.60.206.150 to the authorized instance i-05427334d0e0bf830, and each case's
1,008 unchanged source/data files matched its preserved prior remote receipt.
Only layout.csl and the new stub.csl differ within each source tree; Python/JSON
diagnostic scaffolding is also new. Re-review of the same command with that proof
was also rejected because explicit approval for the modified payload/destination
was required. No SSH, compile operation or experiment was started by either
rejected command. Do not retry through another tool or transport.

Next step requires explicit user approval to upload these reviewed diagnostic
files to ubuntu@13.60.206.150 with crbrs.pem and run the bounded compile-only pair
under `/home/ubuntu/qeq-resident-pcg-memory-probe-20260914-paired-v1`.
The previous full compile guard remains awaiting_results; it has not been
acknowledged or replaced by a diagnostic job. The VM remains running, and no
shutdown was requested. No new performance or resident-PCG result exists.

## Paired-v1 completed after explicit approval

The user explicitly approved the payload, host and bounded compile-only pair.
The unchanged reviewed launcher then ran once: one SSH, two compiler invocations,
no simulator/runtime/science, no retry, no cleanup and no shutdown. The baseline
passed in 83.748 s and exactly reproduced the four prior allocated footprints.
The pilot failed PE-memory linking in 84.639 s. Both processes were independently
observed terminated with no surviving descendants. Total retrieval took 200.328 s.

All 3,092 returned files were verified under receipt
`9ff9a02d7007c90b7c6e46eb6741e85f6fd480ee1e61461531f9a496a5f4d05c`.
The collector preserved four payload-authenticated objects per case with no
capacity limit or missing owner. Retrieval and raw capture passed; pilot fit did
not. No final pilot linked image, simulator result or speedup exists.

The bounded offline object audit passed. Added raw .text is 15,200 / 15,200 /
15,248 / 16,316 B for owners 0/41/519/999; BSS adds 1,748 / 1,748 / 1,748 /
1,756 B, and initialized data adds 28 B each. About 90% of raw storage growth
is code. `barrier_done` accounts for 84--86% of code growth; native SpMV function
sizes are essentially unchanged. Raw sums are not final linked endpoints or
overflow counts. Matrix-section relocation safety and compiler-object finality
remain unqualified.

The next optimization target is emitted callback/helper code. A one-helper
`noinline pilot_reduce` ablation is plausible, with no demonstrated saving yet.
Do not assume outlining the entire callback helps: the callback already has a
separate emitted body. Preserve arithmetic/order/ABI and evaluate stack costs.

New audit issue: pilot_clock6B scratch is optimized away on nonroot owners;
the preserved prospective linked gate expects it everywhere. A future gate
correction must express its root-only requirement without weakening full export
checks or changing SRAM limits. Existing validators remain unchanged.

Full findings: `memory_probe_v1/OUTCOME.md`. The approved operation is complete.
Current guard job `resident-memory-probe-paired-v1-20260914` is awaiting_results;
the prior compile receipt was acknowledged after this job began. Automatic
shutdown is not armed. The VM remains running. Any subsequent remote experiment
requires a new scoped launch; paired-v1 must never be overwritten or retried.

## Outlining pilot_reduce tested: negligible benefit

The next source-only ablation added exactly `noinline ` to pilot_reduce and
preserved all other source bytes. Correct source output is
`outline_reduce_v1/candidate-v2`; the earlier incomplete candidate-v1 was not
overwritten. Source, scope and prospective linked-gate tests all passed (66).

After the user's explicit new approval, `outline_reduce_v1/compile-v1` ran through
one SSH and exactly one compiler invocation. Compiler exit 1 after 80.938 s,
no timeout, known terminated, no remaining descendants. Four complete raw
objects returned. The 19 partial linked ELF files are all stubs, not selected
full kernels. Runtime/science/retries/cleanup/shutdown were zero.

All 1,053 returned files were verified under receipt
`175664a38273d0be8f6220c2a569232379a23231b22afc61a9cdd93e51c074c4`.
Total retrieval: 102.000 s. The raw object comparison against the previous pilot
passed locally. Code reductions were only 192 / 192 / 196 / 0 B for owners
0/41/519/999, with no data/BSS change. Most of those bytes came from the RPC
function; barrier_done shrank only 4 B on nonroots and zero on the root.
This ablation did not address the dominant growth and did not establish fit.
Do not promote it as a significant gain or infer final linked overflow from
raw object sums. No new speedup or solver result exists.

See `outline_reduce_v1/OUTCOME.md` for measured details. The next investigation
is local DWARF/instruction-to-source attribution of the large callback, not
another unmeasured outlining assumption. Project-private, hash-pinned pyelftools
0.33 was installed under `dwarf_attribution_v1/pyelftools_033`; existing Python
environments and the VM were not changed by that installation. Unsupported
relocations must fail closed. No extra remote execution is authorized by this
local analysis step.

Current guard is `resident-outline-reduce-compile-v1-20260914`, awaiting_results;
the paired receipt was acknowledged after this new job began. Automatic shutdown
is not armed, VM remains running, and no further SSH was issued.

The local DWARF capability check is complete: pyelftools with relocations enabled
rejects the target object with `ELFRelocationError('Unsupported relocation type:
6')` (machine248 reported unknown). Same error on prior owner519 and outlined
owner999. No architecture spoof, relocation skipping or source-line attribution
was attempted. The reproducible probe and2tests are under dwarf_attribution_v1;
see its OUTCOME.md. The remaining measurement step is SDK-target-aware
disassembly/DWARF inspection of preserved objects, as a separately scoped
diagnostic. No additional VM operation was performed this turn.

## SDK reader diagnosis completed; source attribution remains unresolved

After the user's continuation, five fresh bounded diagnostic operations checked
installed utility help and existing-object decoding. Each used one SSH with
ConnectionAttempts=1; no retries, compiler, simulator, science, cleanup or
shutdown. Guard state and selected preserved evidence were checked unchanged.
The VM remains running with the same awaiting_results job and no shutdown armed.

llvm-readelf and cs_readelf help expose no source-line decoder. The SDK's own
pyelftools 0.31 also rejects relocation type 6. A bounded inventory found the
actual target tools elf2jsondebug and elf2lst, and both help outputs were saved.
One elf2jsondebug call on preserved outlined owner519 returned exit1:
`elf2jsondebug: error: expected executable ELF`. Its JSON output was empty.
The child and container helper terminated without timeout or live process-group
members. No source-line/code-byte attribution was obtained. elf2lst was not
invoked on an object; its ET_REL support is unknown.

Details and exact result hashes: `dwarf_attribution_v1/SDK_TOOL_OUTCOME.md`.
Thirteen local regression tests passed. The prior noinline-pilot_reduce compile
remains a failed, negligible-saving ablation. There is no new fit or speedup.

Local source/symbol checks found pilot_add/mul/regular/inspect have respectively
7/8/8/9 direct textual callsites and no separate .text function symbols in the
prior owner519 object. This supports a possible isolated helper-outlining test,
not a byte-saving prediction. Next design work should preserve FP32 arithmetic,
diagnostics, DSR lifetimes and collective ordering, and assess call-stack risk.
Do not spoof an executable ELF header or bypass relocations to force attribution.
Any future compile needs its own scoped approval; prior compile approval is used.

## Isolated pilot_inspect candidate ready locally; compile approval pending

New directory: `outline_inspect_v1`. The candidate starts from the original
paired pilot, not the unsuccessful pilot_reduce variant. Exactly nine bytes,
`noinline `, were inserted before pilot_inspect; its body and all other source
bytes remain unchanged. Of1010files, only kernel.csl differs. All1000matrix
modules and the four-real/996-stub layout are unchanged. This grid must not run.

Candidate kernel43561B SHA
`b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa`;
fragment16372B SHA
`8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6`.
The candidate manifest is bound in `outline_inspect_v1/readiness-v1.json`.

35actual-source/consensus/generation tests passed, including110integer
bit-pattern subcases. An independent source review passed34read-only tests,
excluding only fresh temporary regeneration already covered by the35-test run.
These are overlapping checks, not69unique tests. Final20transport/scope tests
and review-only payload validation also passed. No compiled ABI/numerics claim.

Predeclared rules are in DESIGN.md and decision-rules.json. A selected linked
pass must satisfy the existing48128B endpoint gate; if linking still fails,
continuation of this isolated hypothesis requires at least2048B net raw
allocated saving on every selected owner with no unexplained state/scratch
change. Smaller callback size alone is insufficient. Raw totals do not prove
linked fit, dynamic stack safety, performance or publishability.

The new launcher separates original source receipt9ff9a02d... from the current
guard predecessor receipt175664a3.... Root reviewed the generated bootstrap,
added ld.lld to its prelaunch busy-process census, and reran the20tests and
payload review in fresh v2 records. Earlier review records remain preserved.

An asynchronous user approval question is pending for exactly one SSH to
ubuntu@13.60.206.150 with crbrs.pem, fresh namespace
`/home/ubuntu/qeq-resident-pcg-outline-inspect-20260914-compile-v1`, and at most
one240-second compiler invocation. No simulator, retry, cleanup or shutdown.
No compile attempt/package/transport has been launched for this candidate.
This entire preparation turn used zero network connections. Last observed VM
and guard state are unchanged observations, not a fresh remote status check.

## pilot_inspect compile completed; meaningful raw code saving, still no fit; VM stopped

The user approved proceeding with the single prepared experiment and explicitly
authorized VM shutdown afterward. All frozen readiness hashes were rechecked
locally, then the unchanged launcher ran once with one SSH and one compiler.
No retry, simulator, scientific runtime or cleanup occurred.

Compile exit1 after83.235seconds, PE-memory linking failure. Known terminated,
no timeout and no surviving process-group descendants. All1053returned files
and1019packaged inputs verified under receipt
`0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d`.
Total transport100.078seconds. All19partial linked images are stubs; no selected
full-kernel ELF. No linked-reserve/numerical/runtime/fit/speedup claim.

Original-pilot comparison: net raw allocated savings3800/3800/3800/4096bytes
for owners0/41/519/999, entirely .text. All static data, BSS, named allocations,
stack buffers and communication scratch sizes unchanged. Each owner exceeds
the fixed2048-byte continuation threshold. New .text35984/37648/37900/37396B.
Raw totals are not final endpoints or exact overflow counts. Dynamic stack
and compiled f32 behavior remain unproven. See outline_inspect_v1/OUTCOME.md.

The new100-byte pilot_inspect body accompanied broader compiler boundary
changes: pilot_b_times_r/div/dot standalone symbols disappeared and pilot_sub
appeared. Do not equate these symbol changes with removed arithmetic or count
validation copies from them. This is useful code-size engineering progress,
not a paper-ready scientific result. No follow-on experiment was launched.

After independent custody/memory verification, only the new job was acknowledged
with the exact receipt. Other ledger entries were unchanged. Global pre/post
census found no live compiler, ld.lld, container or simulator. The existing
controller then performed a separately guard-checked EC2 Stop, as requested.
Final AWS observation: i-05427334d0e0bf830 is STOPPED, public_ip null,
desired_state_reached true. Receipt and stop records are under outline_inspect_v1.
All prior artifacts are preserved. Any future remote work first needs VM start;
this experiment's sole compile authorization is fully consumed.

## 15September bounded continuation started

User requested VM start and a few hours of continued experiments. The pinned
controller confirmed running at13.60.240.29. Working record:
../../continuation_research_20260915/resident_memory_v1/SESSION.md.
Window ends13:15UTC(16:15Istanbul); heartbeat qeq-bounded-experiment-continuation.

First fresh trial outlined inspect+add+mul from original paired source. One
compiler74.331s exit1 (PE-memory link failure), no timeout/live descendants,
no runtime. Complete1053-file receipt
f0d6a0fb49aa615e45b4c81a5719291e27a4edd6da0b20b73ed6ddb8a632ff5f.
Net raw saving vsoriginal5700/5700/5708/6048B; vsinspect1900/1900/1908/1952B.
Data/BSS and static allocation shapes unchanged. Raw totals are not endpoints.
This misses the fixed additional2048B threshold: preserve as ablation, do not
accumulate add/mul flags for next fit intervention. No speedup/numerical result.
New guard job awaiting_results; VM running. Next different source hypothesis
under review is inspect+sum+dot, with leaf flags reverted. No second trial yet.

## 15September vector trial complete; structural specialization in preparation

Second fresh selected compile: inspect+sum+dot, one compiler74.232s exit1 due
to memory linking. All1053files retrieved under receipt
d61f46bddaa429f61c8ff29fd34e1d59293e9f6558a81d702e32fbfca7407b5d.
Savings vsinspect1152/1152/1152/1104B; same data/BSS/static allocation shapes.
Additional2048B threshold failed; stop isolated annotation probes. No runtime,
linked fit, speedup or numerical result. Scalar and vector are acknowledged,
all guard jobs received; latest census no live compiler/container/simulator.

Current reviewed direction is explicit ordinary-H-only private specialization
of inspect-only source, not accumulation of retired flags. See
../../continuation_research_20260915/ordinary_specialization_v1/SOURCE_REVIEW.md.
Keep exact matrix, ordinary arithmetic, communication checks and diagnostics.
VM13.60.240.29 running; bounded window still ends13:15UTC. Third trial not yet
launched at this entry. Preserved evidence must not be overwritten or cleaned.

## 15September resource blocker; no third compiler invocation

Ordinary-specialized compile-v1 transport completed with1023-file receipt
8cddf6254a6f3e7d986abefe6df936bb48cc1d1cb59914d1cdaf17aa31b50ef6.
All source/SDK checks before resource gate passed; free disk3,190,247,424B falls
below unchanged3GiB requirement. Compiler0/runtime0; specialization unmeasured.
No cleanup/threshold weakening/retry. Exact failure acknowledged, alljobsreceived,
no livecompiler/linker/container/simulator; VM13.60.240.29 runningidle.

Root requested20GiB EBS expansion approval; dedicated IAM cannotmodifyvolumes.
Await userdecision/consoleaction. Localfullgridsource and gate preparation may
continue, but no new remote trial until resource issue and fresh scope reviewed.
Boundedcontinuation heartbeat PAUSED. Details in
../../continuation_research_20260915/ordinary_specialization_v1/OUTCOME.md.

## Disk expansion verified; structural source saving measured

UserconsoleEBS120GiB confirmed; rootpartition/ext4 expanded in place once,
free22.34GiB, otherbootpartitions unchanged, noformat/delete. Shutdowncountdown
cancelled. Sameordinary-only source freshlycompiled undercompile-v2:
1SSH1compiler74.836s exit1memorylink,1053-file receipt
994093e645a79982b3e07d2fb36e9e6e8ec95d6b99cfb5fe7e012cfd846b2dd6.
Rawbytes49094/50826/51094/50398; savingsvsinspect4924/4928/4932/5060B,
vsoriginal8724/8728/8732/9156B. Protecteddiagnostic/ordinarybufferallocation
shapes unchanged. Everyownerpasses4096Bcontinuationthreshold; stillnofit/runtime.
Receiptacknowledged, alljobsreceived/globalcensusempty. HeartbeatresumedACTIVE
throughoriginal13:15UTCdeadline. Nexttargetedreview: synchronousbulkH-tracecopy,
not automaticflagaccumulation. Fullgridcandidate remains uncompiled/unpromoted.
Details:../../continuation_research_20260915/ordinary_specialization_v1/AFTER_GROWTH.md.

## Trace-copy candidate ready; stopped VM restarted with fresh approval

2026-09-15: AWS confirmed the VM stopped during local preparation. User explicitly
approved reopening it for the prepared candidate and the remaining experiment
window. One start succeeded; current IP is 13.60.227.158. The heartbeat was paused
and then resumed, still ending at 13:15 UTC. No extra duration was authorized.

Trace-copy changes only two helper bodies relative to the measured ordinary
source; 25 source and seven transport tests passed. New IP-only launcher review
also passed. No trace compiler or runtime result at this entry. See
../../continuation_research_20260915/trace_copy_v1/READINESS.md.
Raw savings and linked fit must be evaluated separately against the current
ordinary source and the original/inspect sources. Stub grid must never execute.

The installed received action implicitly rearms automatic shutdown; after future
acknowledgement during authorized preparation, cancel the timer with unchanged
job entries. Exact last shutdown events were not fetched. No guard code change.

## Trace-copy result negative; shared arithmetic prepared

Trace-copy one compiler77.432s exited1 memory link; complete receipt
7affd45303dfa4be61fcd0199401654120da916bacdbe31330f55c874aa9e895,1053files.
Code grew904/904/904/896B versus ordinary. Retire this candidate. Named allocations
and data/BSS unchanged. No resident simulator/fit/numerical or speedup result.
Receipt acknowledged and guard countdown explicitly cancelled during ongoing
authorized local preparation. VM remains running at13.60.227.158.

arithmetic_engine_v1 is a new shared checked add/mul/div source, based on ordinary
with no trace-copy change. Eight source and seven transport tests passed. Source
review preserves operation/guard/log order but compiled behavior remains unknown.
One selected compile is prepared, not yet launched at this entry. Session still
ends13:15UTC. No full-grid candidate is promoted; no thresholds were relaxed.

## Shared arithmetic failed qualification; session finishing

One compiler76.635s exit1 memory link, complete1094-file receipt
420caed81969a2219c2edf9579257907bf6d4c04ebc5a280a3caca0f48404833.
Raw bytes47410/49142/49398/48946 for owners0/41/519/999. Savingsvsordinary
1684/1684/1696/1452B; code only, but pilot_v split into three4B objects. The
predeclared2048B continuation threshold fails. Do not promote this candidate.
Partial linked owner0 ends48640B, only512B headroom; other59images are stubs.
The old ABI also reports missing pilot_v. No qualified fit/runtime/speedup.

All evidence verified and acknowledged; otherjobsunchanged/alljobsreceived.
The remaining launch margin is insufficient, so heartbeatPAUSED. User explicitly
approved VM stop; final controller evidence is
../../continuation_research_20260915/arithmetic_engine_v1/vm-stop-v1.
Next proposed design, not implementation or novelty claim:
../../continuation_research_20260915/resident_memory_v1/NEXT_DECISION.md.
It reviews placing replicated global scalar work at a coordinator, with explicit
root-memory, payload/error-order and DSR risks. Fresh user restart/window and
full source/protocol review are required before a new remote experiment.

## Final state: VM stopped, results preserved

2026-09-15: the user-approved controller stop completed successfully after exact
receipt acknowledgement. AWS returned stopped, public_ip null, and
desired_state_reached true. The stop process exited 0 and is known terminated.
Evidence: ../../continuation_research_20260915/arithmetic_engine_v1/vm-stop-v1.
Stop stdout SHA256:
954582bab85d64fb6d975cc7d1eb051631aa57ad365ae5a43742165ba1f693e5.
The heartbeat is PAUSED. All source/evidence versions remain preserved. There
is no pending remote computation and no qualified resident-PCG runtime result.
Do not restart or reuse the former public IP without a fresh user instruction.
