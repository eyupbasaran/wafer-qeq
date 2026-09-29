# Matched exact-gather comparison, prospective

The tool compares the preserved standalone1D q55 run with a future accepted exact-gather q55 run. It does not execute a scientific case. The baseline final-audit SHA is fixed in source; the caller must supply the actual future final-audit SHA. Both must be accepted, simulator-executed, acknowledged one-session/one-H runs. The future audit must pass the already frozen all3,000 output-word equivalence gate and unchanged numerical gates.

Before comparison, the tool binds the needed operation, driver, complete raw output and pre-runtime memory files to each runtime receipt, checks its exact ACK, and replays the unchanged26-read raw-session checker. The driver hashes fix the same sequence, eight gather-replica samples, five simulator threads and timestamp convention. All output words are independently hashed again. Numerical helper, thresholds and endpoint metrics must agree exactly. This comparison uses the existing final numerical audits; it does not rerun their scientific arithmetic.

The root interval is the same before-READY-broadcast to before-DONE-broadcast interval in both arms. It includes gather, row arithmetic and local validation; the tool reports both cycle counts, their signed difference and ratios. There is no speed or improvement threshold. A slower accepted exact-gather run remains a valid comparison result.

Host-time accounting separately reports launch-call duration, the first post-launch input D2H (which may contain queued H execution, protocol waiting and transfer), the remaining18 D2H calls, the eight-replica subset, complete driver session, bounded runtime-process wall time and complete transport-operation wall time. Complete monotone begin/end event pairs are required. None is labeled pure computation, and launch returning quickly never implies the kernel completed quickly.

Memory statistics separate the1,000 compute images from I/O/helper images. The same1KiB static reserve remains required. The result retains the eight-replica and matrix-prefix limitations, single-run/one-checkpoint nature, simulator-only scope, and lack of a full-solver speedup or hardware claim.

After the future runtime, its exact ACK and accepted final audit have completed, the parent may run `compare.py --exact-final-audit-sha256 ACTUAL_SHA --output ABSOLUTE_PATH_IN_THIS_DIRECTORY`. Output is exclusive and no-clobber. No actual comparison is authorized or performed during this source-preparation task.
