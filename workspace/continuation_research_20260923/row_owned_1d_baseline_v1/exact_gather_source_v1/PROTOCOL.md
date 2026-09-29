# Exact gather source-review preview

This directory contains a local prototype and an offline copy/order model. It does not contain a frozen complete candidate, compile/runtime controls, or native results. The ABI5 baseline remains unchanged.

`derive.py` authenticates the exact frozen parent and CHO transport ancestors. It replaces the single 3,000-word SUM gather with 39 horizontal three-word exchanges followed by 24 vertical 120-word exchanges. The existing zero fill, signed-zero normalization, input/CSR checks, final gather validation, Neumaier dots, PRECHECK/READY/DONE, clocks, scalar collectives and full solver math remain fixed. All exchange colors/tasks are fixed in the kernel, so the layout and all other source files remain byte-identical. The preview includes only the changed kernel, unchanged layout, diff and review manifest; it is not a compiler package.

Send and receive run independently. Each stream performs its first and second direction in order. Per-stream retirement flags prevent duplicate retirement from satisfying the two-stream requirement. Only the stage task advances after both streams retire. Final completion rejoins the old gather validation and arithmetic, with no host unblock. Persistent completed-epoch state is checked against the existing operator lifecycle before each call. Newly added internal counters are source guards, not claimed native-readback evidence.

The allocation is color0–6/8, input queues2/4/5/6, output queues2/3/4/5, tasks14/15/16, send DSR2/UT2 and receive DSR3. This avoids visible collective allocations but does not qualify imported SDK reservations. DSR2/3 overlap with arithmetic is valid only after both exchange streams retire. A future compile must validate actual reservations, route/task admission, every initializer and static memory fit. There is no claim that the current source preview compiles.

## Offline model

The fixed full-size model has1,000 owners, three words per owner, and two distinct epochs for each of four prospective schedules: FIFO with send-first or receive-first paired completions, and randomized event order with seeds17 and43. Every move carries explicit source/destination global word tags. The model rejects sending an unreceived word, mismatched descriptor coordinates, duplicate remote writes, excess stages, pending messages, and missing/duplicate completion. It checks all3,000 words at all1,000 replicas each epoch, including both signs of zero. Buffers are reused and reset between epochs.

Matching messages are copied atomically with rendezvous backpressure; their send and receive completion callbacks are queued separately and may execute in either order. Boundary no-ops also schedule callbacks. There is no global stage barrier, and evidence records observed local-stage skew and overlapping horizontal/vertical phases. This is a source-order/ownership model. It does not emulate flits, finite queue depths, compiler scheduling, native instructions, or all possible event schedules. Tiny tests also exercise both retirement orders and duplicate callback rejection directly.

Run the bounded tiny test suite first, then the one fixed four-schedule/two-epoch model, then produce one exclusive review preview. Failures are preserved; do not adjust schedules or source to select a successful case after observing a failure. Any justified source repair must receive a new test/model output namespace and clear explanation.

The model makes no native correctness or speed claim. Payload counts, SDK simulator wall time and root device cycles remain distinct. Exact-copy transport is existing prior work; this prototype tests whether it is a useful stronger baseline for the present full-row solver.
