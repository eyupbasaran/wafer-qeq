# Native 192-row source progress review

## Decision

The returned run is a **kernel/completion timeout after verified input readback**, not a measured slow SpMV and not a proven deadlock. Do not extend the same run or interpret its wall-clock timeout as native performance. A fresh, bounded phase-observation diagnostic is justified before further baseline qualification.

This review changed no frozen source, fixture, launcher, runner or evidence and performed no SSH, compilation or scientific execution. No nested `AGENTS.md` was found in the overnight directory.

## What the returned evidence establishes

`device-evidence-v1/logs/runtime.stdout` contains completed readbacks of all nine matrix fields, the output sentinel and the first input vector. The first `f_spmv` host call was queued at 23:01:12.973845 UTC; its immediately queued output readback never returned. The host call's return is not a device-completion event. `logs/runtime.status.json` reports timeout, return code -9, 490.0039486885071 orchestration seconds, no trace-limit, monitor or termination error. `sim.log` ends at cycle 3,594,426 following SIGTERM, with no earlier reported kernel assertion. There is no returned `y` to evaluate.

Thus the full-water run's possible incomplete-upload explanation does not explain this case. The remaining possibilities include kernel progress failure, a port/compiler issue, command completion failure, or unexpectedly long kernel execution. The log does not distinguish these.

## Reviewed source and narrow findings

All line references below are to `source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, SHA-256 `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`. The entire PE and its layout/kernel imports were read. A direct diff against authenticated `profiling_20260905/sdk_spmv_baseline_v1/vendor-v1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl` confirms that queue/UT changes, the north cursor bounds correction, and the reset-completion guard are local adaptations; this is not an unmodified official SDK run.

### One source-ordering concern needs observation

`rx_north_done` / `rx_south_done` (677, 685) activate `compute_local` as soon as their receive chain ends. Receive completion can precede consumption of the last buffered segment: payload callbacks mark the buffer ready and reactivate the next receive (962, 976), while separate compute tasks consume it (1592, 1625). `compute_local_task` (1547) selects the north cursor when `is_rx_south_done`, otherwise the south cursor. It does not check that the selected compute chain has completed.

Consequently, the source alone does not establish that this cursor already points at the local interval. If local computation is scheduled first while the selected cursor still names a remote interval, the north routine (601) can skip local work; the south routine (632) can evaluate an unsigned `local_col_idx - x_low_idx` below zero before indexing the three-value input. The latter relies on the comment's lower-bound invariant, which is not explicitly checked there. This ordering dependency is inherited from upstream, not introduced by the current 192-row fixture.

This is a concrete missing ordering guard in the source, **not evidence that the adverse schedule occurred**, and not a demonstrated cause of this timeout. A task-picker/compiler guarantee could exclude it; none is established by the inspected code or public task semantics. The next diagnostic should record the selected cursor, selected remaining compute count and flags on entry to `compute_local`, before any proposed correction. Do not silently change the algorithm based on this hypothesis.

### No additional definite liveness or range bug found

- **Vertical progress:** each PE receives from the far endpoint toward itself, then sends its own three-value segment (677–735, 990–1041, 1238–1303). For row `r` in this eight-row case, the receive counts are `r` and `7-r`, each in 0–7. The endpoint starts the corresponding train without waiting for input. The two directions have disjoint queues/microthreads. There is no source-level circular application dependency between the two endpoints.
- **Phase handoff:** `compute_done` (739) requires both reset-complete flags, both train-stop flags and local computation, then latches `reduction_started`. Interior reset-complete flags are set by the reset-send callback; edge PEs use a second local activation (693–735). The final compute callback also rechecks the handoff. No missing notification was found in these paths. This proves neither actual switch delivery nor compiler lowering.
- **Horizontal trains:** for column `c`, west sends `(8-c)%8` coaches and receives `7-c`; east sends `(c+1)%8` and receives `c`. Every internal sender therefore sends its own coach plus each forwarded coach. Endpoints consume without forwarding. The two-buffer ready/free transitions and length/rows/values states have matching sender/receiver branches, including zero-length coaches (1044–1231, 1306–1543). `start_reduce` initializes opposite TX/RX buffers (747–843). All row buffers have capacity 24; forwarding only removes entries, so source-consistent coach lengths cannot increase beyond that capacity.
- **Completion/reset:** horizontal counters decrement after payload completion; the final local callbacks stop each train and call `post_processing` only after both stop (845, 924–957). `iter_counter=1`; `post_processing` calls the host callback last (658). Task states return to zero on normal transfer completion. This remains contingent on every expected callback occurring once; no empirical four-call/reset qualification was obtained.
- **Resources:** vertical sends use output queues/UTs 2/3; vertical receives use input queues/UTs 4/5. Horizontal sends use output queues 4/5 with explicit UTs 2/3, while horizontal receives use input queues/UTs 6/7. These share send DSRs only across the guarded handoff. Memcpy uses queues/UTs 0/1. Fixed colors 1–6 and alternating horizontal neighbor colors match the source layout. No direct concurrent queue/UT collision was found. Compilation passed, but that alone cannot qualify runtime behavior.
- **Exact case bounds:** the independently audited fixture has 7,180 entries across 64 nonempty blocks, at most 200 entries and 24 distinct rows/columns per block, and local vectors of three values. Its validated descriptors remain in the declared 16-bit ranges. The corrected descending cursor uses a one-past count, preventing the upstream unsigned-decrement wrap. This does not close the separate local-compute ordering concern above.
- **No intentional delay:** `TSC_VALUE_TO_WAIT_UNTIL` and `is_less_than` remain unused in the inspected PE. They do not establish a deliberate million-cycle wait.

## Minimum useful fresh diagnostic

Use the same 192-row fixture, grid, arithmetic and port, with a new namespace and a documented diagnostic-only source delta. After authenticating the installed `<simprint>` API, emit newline-terminated, finite event records into `sim.log`: entry/init; each completed vertical receive; RX-chain done; local-compute entry/exit with selected remaining count/cursor; compute-chain done; reset request/completion; reduction entry; completed horizontal coaches and train completion; final callback. Record coordinates and counters, not per-wait-loop messages. Set a source-level per-PE event cap and a separately monitored log-size threshold; keep full simulator traces suppressed. A first-call-only diagnostic is sufficient for localization; repeated-call correctness remains a later gate.

This avoids relying on a D2H command that cannot run while the command stream is blocked. Printing changes code size and scheduling and must never provide performance numbers. If it completes, it qualifies only the instrumented revision and may have perturbed the failure. If it stops, the last recorded phase narrows the next isolated check without proving the unobserved cause.

Do not use `stop()` followed by `read_symbol()` as an assumed escape from the hang: the public API says `stop()` waits for pending commands, and `read_symbol()` requires a flushed simulator core after stop. A core-based plan requires a separately authenticated bounded stop/dump mechanism.

## Primary references

- [Cerebras WSE-3 microthread semantics](https://sdk.cerebras.ai/csl/language/microthreads_wse3): explicit `.ut_id` in an explicit DSR overrides the queue-derived default. This supports the resource calculation above, not successful execution.
- [Cerebras task execution semantics](https://sdk.cerebras.ai/csl/language/task-ids): activation/unblocking determines task eligibility; the inspected documentation does not establish the stronger cursor-consumption ordering used here.
- [Cerebras simulator printing library](https://sdk.cerebras.ai/csl/language/libraries#simprint): newline flushes per-PE messages to simulator logs; installed availability still needs authentication.
- [Cerebras debugging guide](https://sdk.cerebras.ai/debug/debugging): simulator logs and device-side printing are supported debugging routes.
- [Cerebras runtime API](https://sdk.cerebras.ai/api-docs/sdkruntime-api): `stop`, `read_symbol` and core-dump preconditions constrain the proposed observation mechanism.

The independent bundle reconstruction and exact-rational reference checks are preserved separately in `review/bundle-audit-v1/result.json`; they qualify inputs and references, not device progress.
