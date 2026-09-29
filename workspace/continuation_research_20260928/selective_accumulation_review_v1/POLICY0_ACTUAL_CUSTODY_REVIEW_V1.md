# Policy 0: independent actual custody join

**PASS for this completed CHO105 simulator run.** The frozen local endpoint
audit is joined to the actual retrieved runtime evidence and completed ACK.
This is a successful accurate control, not a performance improvement or a
publication result.

| Evidence | SHA-256 |
| --- | --- |
| Runtime receipt, 191 listed files | `11e20fa349763909adcb0333437710aa10fa348f831b03b1e5c8e3817f2ef8d6` |
| Frozen numerical audit output, `actual-allcomp-v2.json` | `54ae77c1027144a2036f0148fe5c0264f5be12e4a2942e2a9925d0e14b85b818` |
| Actual runtime ACK result | `5af7f5f336a7f917cfb79a5b39fa7628a46f52ff0a904664f40ab1add62282d3` |
| Runtime process-status record | `186696478dfce2b492085df05568e6ec372d375b16353fc4659a623d237a55a7` |
| Terminal simulator log, 9,826 bytes | `e837a131675135d9868b44d0d3c3cbaa8d803e3fbcfebab14e6c39873967ef85` |

The local returned tree is exactly the receipt inventory plus the receipt
itself, with every file hash checked and no links. Every frozen input matches
the prepared package. The operation and retrieval records agree on policy 0,
one runtime session, no compile, no retry and successful completion.

The recorded command is the exact frozen driver with policy 0, the admitted
build and method-only fixture. Its process group is recorded as terminated,
return code 0, with no descendants, timeout, termination intervention, monitor
error, spawn error, output-limit failure or simulator-fatal record. The pinned
fatal-record scanner was independently applied to the retrieved terminal log
and found no matching fatal record. The trace inventory is empty.

Bootstrap PID 53640, supervisor PID 53641 and runtime group PID 53642 have
distinct recorded identities and ordered start ticks. The detached launch
stdout matches its result and preserved bootstrap identity. Launch, retrieval
and ACK intent/source/command/bounds and terminal one-SSH-process records were
checked. The ACK result equals captured stdout and the exact generated ACK
source; it acknowledges this receipt with all jobs received and shutdown
unarmed **at that ACK**, without modifying remote evidence. This is not a
claim about the current guard state during the later policy-1 run.

All 49 original stored ELFs remain byte-identical. The independently rerun
read-only ELF recheck matches the recorded post-runtime result, including the
three explicitly allowed SDK-generated auxiliary ELFs. A first review assertion
incorrectly expected the pre- and post-runtime report dictionaries to be
identical; the latter intentionally includes those auxiliaries. Correcting that
review assertion changed no evidence or execution.

## Numerical-audit binding and result

The actual local auditor invocation, terminal process record and stdout bind
the frozen auditor, externally supplied prospective binding, exact admission,
retrieved capture and three-file retrieved fixture. The result joins the actual
session-result and capture-metadata hashes, all 85 raw reads, full matrix
persistence and all35 arithmetic censuses `[0,51,1,1,0,51,1,0]`.

The first local audit output remains preserved. It failed because the supplied
fixture directory also contained source files. The second command differs only
in `--fixture` and its fresh `--output`; it uses the retrieved three-file fixture.
The auditor, binding, source, numerical rules and native run did not change.
No native retry occurred.

The completed control took 48 updates and 51 H applications, with three
checkpoints and two restarts. Root time is **3,714,513 cycles**, 6,225 cycles
(0.168%) slower than the preserved ABI29 accurate control's 3,708,288 cycles.
The endpoint metric dictionary is identical to that earlier control:

- True projected relative residual: `4.5748025408444327e-7`.
- Maximum absolute charge error: `6.251924557221233e-7`.
- Scaled neutrality: `3.26187105110429e-9`.

The 487.031-second host runtime is simulator/orchestration duration, not device
performance. Policy 1 still needs its own terminal numerical and custody joins.
Any improvement should be reported against both controls and with convergence
counts, endpoint margins and the small-system limitation visible.

This reviewer performed local read-only custody, hash, fatal-log and stored-ELF
checks. The numerical auditor was not rerun and the reference was not loaded or
recomputed. No remote action, native execution, cleanup or preserved-file edit
was performed; this note is the only new artifact.
