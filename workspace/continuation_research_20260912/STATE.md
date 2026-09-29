# Continuation state — 12 September 2026

## Current state — 13 September 2026, Istanbul

The matched seed0 runtime and unchanged final audit are COMPLETE and PASS.
Root exec sessions86274 (runtime) and46945 (local final audit) are closed,
return0. No experiment or local audit from this milestone remains running.

Same frame997 H32 (3000 rows,1,259,670NNZ), same40x25grid, one ordinary chi
call per ordering: original276,282 -> candidate249,380 instrumented cycles,
26,902 fewer /9.737153% fewer /1.1078755x original-to-candidate ratio.
All3000 inverse-permuted output rows pass the unchanged exact gamma117 rule;
maxabs0.0005586302462926468 and maxerror/bound0.057668767692877446.
Measured maximum static endpoint48,320 ->43,616B; minimum headroom832 ->5,536B.
Text size/start unchanged in every one of1000 paired compute images.

Runtime receipt cdba0505d2d871ce56c0506b1f01a4d3513989b8ea252245bd5f2679d97b6ccf,
all1059files retrieved. Runtime knownterminated, no timeout/descendants;
host session1266.933s (not device performance). Final audit
full3000_operator_v1/permutation_known_answer_v1/final-audit-v1/result.json:
PASS_FULL3000_PERMUTED_SINGLE_ORDINARY_CHI_KNOWN_ANSWER, SHA
4e2579aa084ad2cb9b3915fb6939429e41e97cd146d7627529485d4ed8d5cbd2.
Unchanged audit completed12.36swall/11.78CPU under120s local bound.

This is one matched instrumented wrapper observation per ordering, not pure
SpMV/fullsolver timing or a variability/generalization result. Standard random
permutation is not novelty; seed0 selected after the three structural outcomes.
No isolated causal attribution to load balance. No arbitrary-input, repeated-
call, Kahan, fullPCG/QEq, dynamic-update or physical-hardware qualification.
See full3000_operator_v1/PERMUTATION_RESULT.md for compact evidence and limits.

NEXT: implement and locally validate a separate two-update resident PCG pilot,
then check actual compiled memory before any bounded simulator launch. Capture
both changing p/Hp and recurrence states and measure the cost decomposition.
Do not jump to a200-update solve. Pilot is planning only, not yet implemented.
Plan: full3000_operator_v1/resident_pilot_plan_v1/DECISION.md.

VM stays ON per user. Current guard job
permutation-ordinary-runtime-v1-full3000-operator is awaiting_results and
deliberately unacknowledged. Prior compile/ordinary guard jobs were acknowledged
only after beginning their successor. Never received-then-cancel; begin the next
durable job before acknowledging this receipt. Do not rerun completed attempts.
No cleanup, deletion, shutdown request or physical hardware execution occurred.

## Historical snapshots below (superseded by the current state above)

### Earlier completed runtime: full 3,000-row ordinary PASS

Latest update: `permutation-compile-v1` session25318 completed successfully,
compiler636.489s, all2,047 files retrieved; receipt
f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72.
All1,000 candidate ELFs and3,108,000 initializer words pass. Independent local
memory comparison PASS: max static end48,320->43,616B, minimum headroom832->5,536B,
measured improvement4,704B. Raw matrix saving4,710B/PE; data max shrinks4,712B;
code/text/BSS maxima unchanged. This is measured compiled memory, not a speedup.
`preloaded_review_v1/permutation-memory-compare-v1/result.json` is the evidence.
Both local audit sessions22081 and68701 completed successfully.

Active matched runtime: root launched `permutation-ordinary-runtime-v1` once,
exec session86274. One ordinary chi call, epoch1/mode0, runtime1800s bound,
zero matrix H2D, no Kahan/compile/solver/retry/cleanup/shutdown. Input coefficients
and both vectors are symmetrically permuted; numerical audit inversely gathers
the3000 output rows and uses the unchanged original exact gamma117 oracle.
Prelaunch audit PASS, SHA
1319ac1e83bf9088d3f684be8f43e1bb607a33678d2f57733129bfee20fee05c.
Root checked all tested transport source identities unchanged, with17scientific
and6transport tests plus actual compile-receipt verification PASS. Independent
peer reviews found no blocker. Do not relaunch. Monitor bounded PROGRESS lines,
avoid printing the eventual large EVIDENCE line. After complete retrieval run
unchanged permutation_known_answer_v1/audit_attempt.py --mode final, passing
the permutation-compile-v1 and original numerical-oracle-v1 directories.
VM remains on via durable new-job-before-prior-received handoff.
At this entry registration/result of the matched runtime is not yet observed.

Active follow-up: root launched `permutation-compile-v1` once, exec session25318,
using reviewed `permutation_compile_once.py`. Compiler-only,1200s watchdog,
zero runtime/scientific calls; no retry, cleanup or shutdown. All6 candidate
generation tests and6 independent semantic/transport tests passed. Tested
launcher/remote/gate/inspector bytes checked unchanged immediately before launch;
root and memory-review agent found no blocker. Candidate source/input preserve
all original coordinates/coefficient bits after inverse permutation; input SHA
9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1.
Only initialization payloads and the Z capacity assertion2165->1380 differ.
Do not relaunch. Wait for complete retrieval and independently inspect linked
memory before claiming a saving. New-job-before-old-received guard handoff is
embedded. VM remains on. At this entry registration/result is not yet observed.

`full3000_operator_v1/ORDINARY_RESULT.md` records the first accepted full-frame
ordinary H32*chi32 result in this continuation. All 3,000 rows pass the unchanged
exact gamma117 bound; max absolute error 0.0005806658, max error/bound 0.061005.
Instrumented wrapper interval 276,282 simulator cycles. One call, no Kahan or
full solver, and no measured speedup. Matrix initialization is compiled; device
matrix checks are prefixes, not complete persistence proof.

Session53864 completed: runtime process return0 and known terminated, 1,350.06s.
All1,057 files retrieved; receipt
0c01d31f2e1c9328e2fed6bcf17e4ada554ab8de065d117958025e5ab670778a.
Unchanged final audit PASS in ordinary_known_answer_v1/final-audit-v1;
session20310 completed. Do not rerun either attempt. Guard job
ordinary-runtime-v1-full3000-operator is awaiting_results, deliberately
unacknowledged, and VM stays on as requested.

Local structural comparison partition_balance_v1 passes coefficient/inverse
checks for identity and all three predeclared random seeds. Max block NNZ
2165 -> 1380/1428/1420; raw uniform matrix storage savings4710/4422/4470B per PE.
These are not compiled memory or performance gains. A separate seed0 candidate
and compile-only launcher are being prepared in fresh paths; no candidate
compile launched at this entry. Follow new-job-before-old-received handoff.

All sections below are historical snapshots; later completion above supersedes
older descriptions of the ordinary runtime as pending.

## Active continuation: compiler-initialized full matrix

Runtime update: root launched `ordinary-runtime-v1` once, exec session53864.
Remote REGISTERED at approximately20:44:28UTC after the53.38MB package upload.
One runtime-only SSH operation,1800s simulator watchdog; no Kahan/compile.
Prospective proof `ordinary_known_answer_v1/prelaunch-audit-v1/result.json`
PASS, SHAd3ac4f548e88b2ab6352e2cdcebfcf260f89bd9773d4731953c9853adbc139f2.
All eleven ordinary tests and six transport tests passed; root and independent
reviews completed. DO NOT relaunch this attempt. Monitor the local stdout's
bounded PROGRESS lines (avoid printing the eventual large EVIDENCE line).
On complete retrieval, run the unchanged ordinary audit_attempt.py --mode final
with --compile-attempt preloaded-compile-v1 and the original numerical-oracle-v1.
The current durable guard job holds the VM on. No accepted native result yet.

Later update: session44548 finished with complete retrieval of2041 files,
receipt9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173.
Compiler PASS in666.342s; containing operation remains FAIL_EXACT_INITIALIZERS
(`All nine matrix object symbols required`), return2, no simulator. The existing
data are intact: y_rows_init_buf has exact compiler base-address names32/33.
Independent memory inspection passes all1000 images, static end48320 unchanged.
A separate local `preloaded_storage_v2` inspector qualifies all4678000 elements
without modifying/recompiling anything. Its full proof SHAa63629bae752b88b6a93aeed016a3867dc0485dd3da57bf8965a5c407c14e14a.
The original inspector failure remains preserved.

The prepared four-call runtime is NOT launched. A critical simulation budget
review found full-size serial Kahan may take hours; do not run its2400s plan
blindly. New `ordinary_known_answer_v1` / `ordinary_runtime_once.py` first test
one ordinary(chi) product, all3000 rows, unchangedgamma117, all21observations
and initial/finalprefix checks. It is a separate gate, not a four-call PASS.
At this entry its preparation is in progress; no ordinary runtime yet. Current
guard job preloaded-compile-v1 is awaiting_results, deliberately unacknowledged.
Use durable new-job-before-prior-received handoff and keep VM running.

The later user request is to continue experiments and obtain a real gain. A
two-PE public-CSL initializer smoke completed successfully in a fresh namespace:
one compiler, one SDK session, 20 initial words checked before any H2D, 20
replacement words checked, no scientific entrypoints. Total host operation
8.594s. Receipt d765aa1c066efbd2b5fa6d79ff9e3a74130187e63a06e9eb6bd2cd3f410b5ecd.
This demonstrates input-loading feasibility, not an algorithmic speedup.

`full3000_operator_v1/preloaded_v1` now holds the exact frame997 matrix as
compiler initializers, all 4,678,000 elements / 13,686,000 bytes across 1000 PEs.
Independent source reconstructions pass. Only nine initializers, one import and
equivalent explicit coordinate bindings change; all numerical/communication
code remains unchanged. The 960B memory overlay is separate and is NOT included.

At approximately 20:20 UTC, `preloaded-compile-v1` launched one SSH/compile-only
operation with a1200s compiler watchdog, exec session44548. No scientific runtime
has launched in this continuation. Do not launch this attempt again. Await
its result and complete retrieval, then run independent prelaunch ELF/source/
oracle audit and linked-memory comparison. `preloaded_known_answer_v1` has the
separate fixed two-vector/four-call gate, zero matrix H2D, all original protocol
snapshots and unchanged numerical bounds. Its runtime launcher is prepared but
has NOT run at this entry.

Guard handoff starts a new durable active job before acknowledging the prior
receipt. The smoke receipt was handed to the compile job this way. Keep the VM
running; the current user explicitly asked not to stop yet. No old evidence,
report or presentation was removed or changed. Older state below is historical.

## Latest experiment outcome (read before older sections)

Read `full3000_operator_v1/RUNTIME_RESULT.md`. Full-dump runtime-v1 timed out
at the first full matrix D2H before any scientific entrypoint. One simulator
session,1200s watchdog, TERM/KILL, group confirmed terminated. All evidence
retrieved: receipt3bdf2a6aba918c139c242bd8a0bcffd671185eea9e8f912d7e3ba43d3a96abf0.
No native H output or QEq result. Independent oracle is prepared and reviewed;
that is local reference work, not a passing native result.

The separate exact-build io-diagnostic-v1 PASSED: one-PE control, all1000-PE
control, and16-word/PE synthetic matrix-prefix roundtrips;18,002 exact words.
One session, no H entrypoint,45.41s host runtime. Complete independent local
audit passes in `io-audit-v1`. Receipt
665ce7b6b476c96533a2d615b77587412746ffbbe1cdbd73f3947b574b449bb7.
Both tool sessions (58202 and67809) are complete. No experimental process left.

Guard handoff began the diagnostic durably BEFORE acknowledging runtime-v1.
Runtime-v1 is received. Diagnostic is finished/awaiting_results deliberately,
although its local capture is complete: do not acknowledge then casually cancel,
which has an avoidable failure window. Use a new durable job before receipt
acknowledgement if continuing, or the user's explicit shutdown workflow. State
requested=false, phase=idle, deadline=null; user asked VM stay running. Stop
attestation is now verified. Earlier unverified descriptions below are historical.

Next: resolve large simulator setup-transfer cost before another full science
attempt. A separate lower-transfer known-answer gate is written in
`KNOWN_ANSWER_GATE_V2.md`, but its driver is not implemented/run. Full upload is
still4.678million logical elements; do not assume another20min run will suffice.
Consider a bounded upload progression or reviewed supported static initialization.
The unchanged832B headroom and uncompiled960B overlay candidate remain secondary
integration constraints. No speedup, full solver or publishable result was added.

## Latest VM control update

The user explicitly observed **Stop** in the AWS shutdown-behavior dialog and
approved that behavior, while asking to keep the VM running for experiments.
`vm_autostop_20260912/stop-confirmation-v1/` captures the successful authenticated
attestation update on the exact instance. Timer enabled/active; requested=false,
phase=idle, deadline=null. No poweroff request. Keep it disarmed during this
continued experimental session. Earlier unverified-Stop statements below are
historical. Do not activate immediate shutdown or assume a countdown is running.

Current unit: `full3000_operator_v1`. Shared full-frame997 ordinary/Kahan operator
compiled on40x25; all1000 compute images retrieved and statically audited.
Max low-memory end48320B leaves832B, so the unchanged harness cannot accommodate
the planned4952B observation arrays. No native H product or full solver run yet.
Read its `RESULT.md` first. Prior native_checkpoint_scalar_v1 strict bitwise
qualification remains FAIL; do not rerun or relabel that operation.

Earlier structural-unit context follows; the later continuation section records
the implementation and completed compile attempts.

Read `full3000_layout_v1/RESULT.md` and `INTEGRATION_DECISIONS.md` first.
Exact current-frame capacities: maxZ2165, maxC75, maxR120, maxcolumnnnz55.
Matrix1,259,670 entries; no empty blocks. Uniform stock+counts+row-scratch17132B.
Fresh named fullsolver+bounded-observation proposal24000B/PE, not compiled fit.

Prospective first fullsolve: cold frame997 q=0, projected Jacobi, updatecap200,
period16/recursive-candidate/cap checks coalesced once/update, initial paid check,
failed-checkpoint fresh-residual restart. Ordinary SDK association with reviewed
row-TX scratch repair; canonical Kahan Hq. Native sqrt/div, no host-bitwise claim;
unchanged online and independent represented-system quality gates. Preserve the
older exact-bit failure. No scientific outcome is known for this native path.

Rectangular permutation f(k)=40*(k%25)+floor(k/25); cycle-matching phasecounts
496,496,4; fixedowners0,333,666,999. Tag16/6/10. Kahan qcolumn75/mask25bits,
carry241/return121. `transport_codegen` holds the layout-time parameter generator;
generated CSL remains compiler-unqualified. No full resident module exists yet.
Codegen generated-v1 completed once, with14 synthetic groups and actual emitted
tree readback passing (1000owners,3000phase roles,3000lane mappings). Root checked
every generated output hash/size. Structural producer6groups and independent
auditor7finalgroups pass; sole actual census and actual independent audit pass.

Next concrete work: shared ORDINARY/KAHAN task/resource dispatcher, resident PCG
state machine and exact32word eventABI. Bound201checkpoint q/Hq pairs; global
eventowner ID has<=804events over1000PE slots. Ensure common completion/error
decisions, no per-PE source-vector mutation during permutation, and physical TX
completion before packet reuse. Review compile memory including code/imports;
then one bounded complete-solve simulator qualification with independent endpoint.

Most recent VM authorization: ubuntu@13.48.56.68, key on user Desktop crbrs.pem.
No VM observation was made this unit; do not infer it is still reachable or idle.
Do not shut it down or clean evidence from this state note. User asks to be told
when VM is needed/unneeded. All old runs, reports and presentation versions stay.

## Later user-requested VM management update

The user requested guarded automatic shutdown 30 minutes after experiments finish
and results are retrieved. Installed `vm_autostop_20260912` via SSH on the same
instance i-05427334d0e0bf830. Timer `waferqeq-vm-guard.timer` is enabled/active;
real poweroff remains BLOCKED because the AWS shutdown behavior has not been
verified as Stop. No real poweroff or AWS stop/terminate request was issued.
The actual VM installation and harmless lifecycle smoke test passed; 15 local
state tests passed. The final guard state is idle/cancelled, with no countdown.

Read `vm_autostop_20260912/README.md` before future VM runs. New foreground jobs
should use qeq-guard-run, or explicit begin/finish lifecycle registration inside
their already permitted transport. Acknowledge received results only after local
retrieval/hashes are verified. Do not alter frozen wrappers or violate one-SSH
scope to add a guard preflight. Stop-setting confirmation must be based on a real
AWS observation or explicit user confirmation of that setting, never assumed.
Old research evidence and all user document versions remain unchanged.

## 12 September, later continuation: shared full3000 operator

New unit `full3000_operator_v1` implements the shared ordinary/Kahan H module and
40x25 ownership-permutation harness in `source-v1`. Original sources are preserved.
Ten source regressions pass. Native row-TX scratch repair is retained; legacy
Neumaier/history buffers are absent. There is still no resident full PCG kernel.

The input-only frame997 fixture `input-v1` is prepared with the pinned SDK packing
adapter and exact coordinate/value/wire round trips. 1,259,670 entries, capacities
2165/75/120. Archive SHA256
`3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b`.
Vectors are chi and a distinct signed-dyadic operator probe; no H output/oracle in
that archive. No H product or solve was performed during preparation.

Compile-v1 invoked the compiler once, hit its 600-second bound and returned143;
group termination was verified. No ELF was emitted. Its all-files return archive
exceeded512MiB because of temporary LLVM/object products. Read-only diagnostic and
recovery captures preserve the failure and authenticate the21 non-temporary
source/log/metadata files. 3,897 temporary files were hashed and retained remotely.
Recovered receipt `a1f0618c996f42ceb478c55bfa97b8f589a16769fce580ca68064df634660ed5`
was acknowledged to the VM guard. Nothing was deleted.

Compile-v2 stopped before guard begin/namespace creation/compiler: launcher
incorrectly rejected an autostop arming intent (`requested=true, phase=blocked`)
as if OS poweroff had occurred. The corrected check rejects only
`phase=poweroff_requested`; actual guard begin clears an arming intent atomically.
Three pure-state/launcher boundary regressions pass. This correction does not
change guard policy, the AWS Stop-setting prerequisite or any scientific source.

Compile-v3 launched at about10:08 UTC, one SSH and one prospective compiler call,
with byte-identical source-v1, a1200s compiler bound and consistent outer bounds.
Fresh remote root `/home/ubuntu/qeq-full3000-operator-20260912-compile-v3`;
guard job `compile-v3-full3000-operator`. It finished successfully: compiler0,
607.70s, all1000 stored compute images. Transport/retrieval and a local
stored-image replay plus separate section-bound cross-check pass. Max static
end48320B, min46368B. Worst `.text`27248B, `.bss`19504B, otherdata532B,
tasktable1024B, gap12B. Only832B static address headroom; planned observation
arrays alone exceed that by4120B. No dynamic-stack/runtime/full-solver fit proof.
The exec session is complete, and the retrieval receipt
`158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf`
was acknowledged. Both registered experiment jobs are received; nothing remains
running from this unit. VM remains on; actual Stop setting is still unverified.

Prepared `protocol_validation.py` and `simulator_driver.py` for fixed calls
ordinary(chi), Kahan(probe), Kahan(chi), ordinary(probe). Ten synthetic protocol
tests and four fake-SDK driver tests pass. These are not native execution or
numerical certification. Before native launch, still freeze an independent
numerical gate/oracle and reviewed bounded runtime-only transport; do not treat
the prepared driver as an authorized or completed runtime operation by itself.

The prospective ordinary exact-dyadic gamma117 and canonical FP32 Kahan bitwise
rules are written in `full3000_operator_v1/NUMERICAL_GATE.md`; the actual independent
oracle is not yet implemented/run for these vectors. Updated priority: qualify
this already-compiled H operator, then rework full-solver code/observation/scratch
memory before adding PCG. Do not blindly apply the old24KB named-data budget or
assume the201-checkpoint resident histories fit. No new scientific speedup exists.
