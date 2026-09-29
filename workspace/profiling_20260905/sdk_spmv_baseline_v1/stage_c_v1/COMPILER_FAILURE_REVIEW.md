# Stage-C compiler failure review

The attempted WSE3 build failed before any native SpMV execution. The strongest source-level explanation is the incomplete conversion from DSD-bound output colors to WSE3 queue-bound colors. The terminal compiler assertion is generic, so the log does not prove that this source issue is its sole cause.

## Observed evidence

The retrieved `logs/compile-candidate.json` records one compiler command targeting WSE3, exit code 250, no retry and a 900-second limit. Its wall duration is custody information only. The 38,662-byte compiler log has SHA-256 `c6206e2afcadd8dd6ddf04da36ee377302db4bca41508a86a9aab03b8150b02b`, matching the command record. It contains 128 warnings and 128 accompanying notes across eight DSD declarations at PE source lines 293, 298, 303, 309, 315, 321, 329 and 335. They identify `fabric_color` as deprecated on WSE3 and require color on the corresponding queue.

The final line reports a failed `isa<U>()` assertion in `mlir::Attribute::cast()` with `U = mlir::StringAttr`, inside `Attributes.h:124`. This is a compiler internal assertion, not a numerical-error report, memory-fit report or device deadlock. Repeated warning locations arise during compilation; they are not 128 independent experiments.

The retrieved evidence has no compute ELF, `build-qualification.json`, native-correctness command record or capture directory. The preserved worker source raises on a nonzero compile result before those steps. These observations support “stopped during compilation”; they provide no output accuracy or performance result. Vendor, Stage B and the failed Stage-C source/evidence remain unchanged by this review.

## Source diagnosis

The previous correction resolved the input queue 1 conflict and removed unused synchronization. It intentionally left the output DSD mechanism as a compile gate. The eight output DSDs still carry `fabric_color`; no output queue is initialized with a color. Moreover, north/west share output queue 2 and south/east share output queue 3 while using different colors. Deleting the deprecated fields alone would therefore leave an incomplete queue configuration.

Official [`@initialize_queue` semantics](https://sdk.cerebras.ai/csl/language/builtins#initialize-queue) require a color for each WSE3 output queue and allow one initialization per queue at top-level comptime. The compiler's own notes directly corroborate this requirement for the pinned image. This makes output-color binding the first correction to review. No stack trace or minimized reproduction establishes the exact MLIR assertion trigger; a compiler defect handling incomplete/deprecated configuration may coexist with the source incompatibility.

A runtime color change requires more than observing the sending microthread's completion. The official [queue-flush example at commit `4866cf330333446cb5e529e10f36be4600d1df29`](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/tutorials/topic-16-queue-flush/queue_flush_sender.csl) warns that the output queue can remain nonempty at that point. It demonstrates a flush handler, `output_queue_config.encode_output_queue`, and a reset before the next RPC. The source blob read locally is `8707d9d2212478fca716cc8912f4226b2fd086d2`. This is supporting official example evidence from the inspected repository commit, not a replacement of the pinned benchmark branch.

## Recommended smallest clear correction

Prepare a new derivative with four fixed output queues and explicit send microthreads. Do not modify the failed candidate in place.

| Direction | Output queue | Bound color | Send microthread |
|---|---:|---|---:|
| North | 2 | `north_train` | 2 |
| South | 3 | `south_train` | 3 |
| West | 4 | `tx_west_train` | 2 |
| East | 5 | `tx_east_train` | 3 |

Initialize each queue exactly once, remove the eight DSD `fabric_color` fields, extend the output-queue parameter from two to four entries, and specify the west/east microthread IDs on every corresponding fabric DSR load. North/south can retain their existing IDs. Explicit W/E IDs are necessary because input queues 4/5 remain active resources; relying on the new output queue IDs would create implicit microthread-ID sharing. [Official WSE3 microthread documentation](https://sdk.cerebras.ai/csl/language/microthreads_wse3#relationship-between-microthread-ids-and-queue-ids) permits queue and microthread IDs to differ.

The original source already shares the north/west send DSR and south/east send DSR. Its `compute_done()` starts horizontal reduction after both vertical trains and local compute finish. The proposed mapping retains those send contexts and separates the output queues, so old queued vertical wavelets need no color rebinding. Before any new compile, review every W/E `@load_to_dsr`, both phase-completion callbacks, unchanged input IDs, control-wavelet DSDs, and repeated-call reset. Keep all arithmetic, matrix/vector data, ownership and numerical thresholds unchanged. Confirm the exact SDK2.10 supports the explicit `.ut_id` placement used; the official microthread example in the local repository is available for syntax grounding.

An alternative is to retain two output queues and implement the official queue-flush/rebind/reset protocol at each phase boundary. That adds callbacks and per-call state. A bare rebind at `start_reduce()` is not a justified alternative because send completion alone does not establish an empty output queue.

This is now a broader WSE3 queue/API port, beyond the earlier input-queue reassignment. It remains a bounded compatibility correction rather than a new SpMV algorithm. Any eventual comparison must retain the explicit SDK-derived identity. A new source review and one successful compiler result would still leave allocation, transfers, repeated calls and output accuracy to qualify. This review performs no patch, compilation, remote connection or simulator run.
