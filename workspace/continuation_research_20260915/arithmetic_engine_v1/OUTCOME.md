# Shared arithmetic result: smaller code, no qualified fit

One SSH and one compiler completed in the fresh compile-v1 namespace. Compiler
exit 1 after 76.635 seconds, PE-memory link failure, no timeout, known terminated,
no surviving descendants. Complete retrieval: 1094 files, receipt
420caed81969a2219c2edf9579257907bf6d4c04ebc5a280a3caca0f48404833.
Transport/retrieval took 94.703 seconds. These durations are not device timing.

| Owner | Original raw bytes | Ordinary raw bytes | Shared engine | Saving vs ordinary |
| --- | ---: | ---: | ---: | ---: |
| 0 | 57818 | 49094 | 47410 | 1684 |
| 41 | 59554 | 50826 | 49142 | 1684 |
| 519 | 59826 | 51094 | 49398 | 1696 |
| 999 | 59554 | 50398 | 48946 | 1452 |

All net savings are code; total initialized data and BSS are unchanged. Owner519
barrier_done shrank from 14008 to 12328 bytes, with a 388-byte pilot_binary body.
Symbol changes elsewhere also contribute; do not attribute every saved byte to
one body or equate missing function symbols with removed arithmetic.

This is the smallest raw footprint measured in this session, saving
10408/10412/10428/10608 bytes versus the original pilot. It still misses the
predeclared additional 2048-byte continuation rule on every owner. Retire this
particular shared-engine candidate as the next fit intervention in this window.
Do not silently accumulate it with other retired changes or call it a speedup.
Ordinary remains the unpromoted reference for prospective structural work.

## Representation change and partial images

The raw object audit flags one protected shape change on all four owners:
pilot_v (12 bytes) became pilot_v.0, pilot_v.1 and pilot_v.2 (four bytes each).
On owner519 their BSS offsets are 2428, 2432 and 2436. This is consistent with
compiler scalar replacement. Equal total size and adjacent locations do not by
themselves prove runtime contents or replace the named-backing contract.

The failed compile left 60 partial ELF files. Independent read-only inspection
found 59 explicit stubs and one complete matrix-payload owner, owner0. Its linked
static endpoint is 48640 bytes, leaving 512 bytes. The unchanged required
endpoint is 48128, so even this partial image misses the 1024-byte reserve by
512 bytes. The old named-ABI check also reports missing pilot_v. No complete
selected grid or qualified runtime image exists. Do not infer other owners'
endpoints from owner0 or from raw section sums.

The first local partial-image diagnostic stopped because it required matrix
symbols in every stub. The preserved qualified stub rule also permits explicit
stub_value symbols when matrix symbols are optimized away. A fresh v2 diagnostic
uses that existing rule. Both versions/captures are preserved; no qualification
gate, reserve or compiler-success prerequisite was changed.

## Verification and custody

Eight source, seven transport and seven accounting/source-lineage tests passed
locally. Three acknowledgement tests passed. The source body comparison preserves
operation order, DSR loads, division guards and logging. It is not a compiled
numerical equivalence or dynamic-stack proof.

A separate one-SSH operation acknowledged the exact result and cancelled the
guard countdown during final local work. All jobs received, other jobs unchanged,
named compiler/linker/container/simulator census empty. The guard also reported
python3 PID1945; do not claim all processes on the VM were idle from that capture.
Acknowledgement SHA256:
2bbc6c19486bc310a02524b0d5676dd9e3410c8d55caabe918f0a648f3b691ee.
The user subsequently explicitly approved VM shutdown after verified retrieval.
See vm-stop-v1 for the separate controller operation and final AWS state.

No simulator, scientific runtime, physical hardware, cleanup or overwrite was
performed by either experiment. The existing 9.737% instrumented ordinary-H
result remains a one-case operator result, not a resident-PCG or full-solver
speedup. No publishable new performance result was established in this window.

## Final VM shutdown

The separate user-approved stop completed successfully after receipt
acknowledgement. vm-stop-v1/stdout.txt records AWS state stopped, public_ip null,
and desired_state_reached true. The controller process exited 0 and is known
terminated. Its stdout SHA256 is
954582bab85d64fb6d975cc7d1eb051631aa57ad365ae5a43742165ba1f693e5.
All evidence is preserved and the experiment heartbeat is PAUSED. No new remote
operation or restart is pending.
