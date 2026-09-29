# Resident SpMV timing gate

## Decision

Start with one FP32 right-hand side per call on the same frozen H32 matrix and the same 40-by-25 compute rectangle. Measure a designated PE's **start-release to acknowledged-completion interval**, in simulator timestamp-counter cycles. Keep host transfers outside that interval. This gives a meaningful first kernel comparison without qualifying a new paired native implementation at the same time.

This is a design review, not an implemented or measured benchmark. The current custom kernel is a paired correctness instrument with duplicate arithmetic and packet validation; its elapsed time must not be presented as production SpMV performance. Neither kernel's correctness result establishes an optimization contribution.

## 1. Compare the same work

| Requirement | Selective row-halo arm | SDK-derived 2-D arm |
|---|---|---|
| Mathematical operation | One `y = H32 x` | One `y = H32 x` |
| Inputs | Same global FP32 input bits, row-owner distribution | Same global FP32 input bits, native input distribution |
| Output | Three contiguous rows per owner | The same three contiguous rows per owner |
| Matrix work | One traversal split into local/remote entries | Native column-oriented local products plus horizontal partial reduction |
| Timed resident costs | Per-call mutable-state reset, scalar halo exchange, required phase synchronization, scalar arithmetic, output completion | Per-call reset, vertical input forwarding, local arithmetic, horizontal reduction, output completion |
| Excluded costs, reported separately | Host preprocessing, compilation, H2D/D2H, immutable configuration checks | The same categories |

The custom arm needs a separately qualified scalar derivative: one value plus one tag per subscription, one-lane multiply/add operations, and one final output. Remove the extra original-CSR diagnostic traversal and the paired second lane. Keeping that extra work would answer a different question. Keep checks required for the chosen protocol, and disclose the resulting implementation as a checked kernel. Do not silently remove safety checks just to obtain a favorable number.

The native arm can keep its current numerical body. Replace its final host-unblock callback with a resident benchmark callback. Both arms must include ordinary per-invocation mutable-state reset after the start release; moving reset outside the interval in one arm would distort the comparison. One-time immutable input/configuration validation can occur before the ready gather in both arms.

Different accumulation orders are allowed. Compare both outputs against the same exact H32/vector reference using a predeclared cancellation-safe FP32 error bound. Do not require bit equality between the two algorithms. Check all 3,000 output values on every qualified input epoch.

### Kernel-only versus solver-ready input ownership

Native input ownership differs from row/output ownership. For row owner `r = x + 40*y`, the native input destination is `T(r) = 40*(r % 25) + floor(r/25)`. This moves 2,988 values per right-hand side. A kernel-only experiment may load each arm in its native layout before timing, provided that limitation is explicit. A resident solver comparison must include this redistribution in the native timed work, or maintain a separately justified vector layout throughout the solver. Host repacking is not a free resident operation. See `TRAFFIC_MODEL.md` for the source-backed counts and exclusions.

## 2. Use one clock and a causal start event

The authenticated installed `<time>` implementation enables and resets a **local** 48-bit counter. It reads three little-endian 16-bit words. Calling `enable_tsc()` on every PE does not establish identical counter offsets. Consequently, `max(end_on_any_PE) - min(start_on_any_PE)` is not justified by the present evidence. The public SDK broadcast example explicitly applies a propagation correction when comparing PE clocks; that calibration cannot be assumed for this experiment. [SDK time API](https://cerebras-sdk-docs-130.netlify.app/csl/language/libraries), [SDK broadcast timing example](https://cerebras-sdk-docs-130.netlify.app/csl/code-examples/benchmark-row-col-broadcast).

Use the existing allreduce's right-bottom PE as the designated reference, because it is the source of the release broadcast. The same reference PE records both endpoints:

1. Each PE finishes H2D/configuration preparation, enables its timestamp counter, sets a ready/epoch/error record, and enters a common ready reduction.
2. At the reference PE, after all ready contributions have arrived and **immediately before the ready broadcast is issued**, a hook records `t0`.
3. Each PE starts the resident kernel only from the ready-broadcast completion callback. This ensures that no timed work can precede `t0`.
4. Each PE finishes its arithmetic and its own asynchronous transport/reset operations, then enters the common completion reduction exactly once.
5. At the reference PE, after all completion contributions have arrived and **immediately before the completion broadcast is issued**, the same hook records `t1`. The completed-PE count, epoch sum, and error sum must match the expected values.
6. The completion broadcast is allowed to finish on every PE before unblocking the host command stream and performing D2H.

The primary result is `t1 - t0`: release propagation, resident work, and completion-gather cost are included; preparation/ready-gather and final acknowledgment-broadcast costs are excluded. Name it **reference-PE release-to-completion-gather cycles**, not pure arithmetic cycles or maximum PE compute time. Each completion contribution certifies local data completion; this endpoint does not assert that every PE has already received the final acknowledgment broadcast.

Sampling `t0` in the reference PE's ordinary post-barrier callback is insufficient: another PE may already have received the broadcast and started work. The pre-broadcast hook is the necessary narrow change. A second allreduce instance is unnecessary in the custom arm; its existing instance can serve ready, protocol phases, and completion sequentially. The timestamp hook must be active only for the two wrapper phases, not the 20 transport-phase barriers.

### Overhead and diagnostic timestamps

Use the same wrapper algorithm, root position, payload length, and timestamp hooks for both arms. Record an empty-work wrapper measurement on each compiled arm. Report its raw cycles separately; do not subtract it and call the remainder exact SpMV cycles, because communication overlap and state changes can make costs non-additive.

Per-PE local start/end differences are useful supplementary diagnostics. Their maximum is a maximum local interval, not global makespan. Do not mix that metric with the reference-PE interval. The native body already reads internal reduction timestamps; retain and disclose those reads for the first qualified derivative, or remove them in a separately identified change before timing both final variants.

## 3. Resource feasibility: plausible allocation, not compile approval

The working custom `third_party/cerebras_allreduce` is a better base for this wrapper than the older `allreduce2R1E` in the native source tree. It accepts four local-task IDs and explicit DSR IDs, and has no hardcoded control-task binding. The old native module binds control tasks 40, 41, and 42; installed memcpy already reserves control task 40.

The working allreduce currently uses one `queues[0]` value for both its input and output queues. The native kernel has no unused common input/output queue number after accounting for memcpy. Split that parameter into separate input/output IDs in a new copied module; do not change the preserved module.

| Resource | Current custom arm | Current native arm | Candidate common wrapper allocation |
|---|---|---|---|
| Route colors | 8 allreduce; MP bank 14–18 | 1–6 SpMV | Color 7 |
| Input queues | 4 MP, 2 allreduce | 4–7 SpMV | Input queue 3 |
| Output queues | 5 MP, 2 allreduce | 2–5 SpMV | Output queue 6 |
| Local tasks | 9–10 MP callbacks; 17–20 allreduce | 10–20 and 24–26 SpMV | Custom retains 17–20; native uses 8, 9, 22, 23 |
| DSRs | Allreduce explicitly uses ID 1; MP allocation is compiler-managed | Native uses multiple explicit destination/source DSR IDs, including 1 | Reuse ID 1 only in sequential wrapper phases after local completion |
| Teardown | Installed shared service at local task 29 | Installed shared service at local task 29 | Register route-7 handler through the existing service |

Both arms also have memcpy input/output queues 0 and 1; colors 20–23; local tasks **21**, 27, 28, 29, and 30; and system control tasks including 33–37 and 40. `SYS_EN_MAIN` additionally names local task 24, while the current native kernel already binds 24; do not infer a new collision or safe reuse from that parameter alone. The local-21 binding is explicit in `memcpyd2h.csl`: it derives its send-data local task from `MEMCPYD2H_DATA = color(21)`.

WSE-3 local task IDs start at 8. Proposed local IDs 4–7 would be invalid; those IDs occupy the data-task/input-queue range. Local-task IDs and routable colors are separate namespaces, so local task 22 does not itself collide with route color 22. [SDK task-ID rules](https://cerebras-sdk-docs-130.netlify.app/csl/language/task-ids).

This ledger identifies a plausible implementation path, not a final allocation guarantee. Qualify the copied sources by compilation, static memory checks on all stored ELF images, and tiny actual repeated-call tests. Automatic DSR allocation, microthread resources, generated code growth, and callback liveness remain compiler/runtime gates. The timing wrapper introduces a new allreduce code/state footprint to the native arm; the previous native memory result is not its memory result.

The native source's completion path checks both horizontal trains stopped; the vertical reset-completion fix gates entry to horizontal reduction. Its `post_processing()` calls the final callback last, with no subsequent source state mutation. These facts support a sequential completion-wrapper handoff. They do not replace an actual test that changing the callback preserves completion and repeated-call behavior.

## 4. Timestamp representation and repeated-call validity

Decode each timestamp with integer arithmetic: `w0 | (w1 << 16) | (w2 << 32)`. Preserve all three words. Enable/reset before the ready gather and never reset between endpoints. Reject malformed words, missing endpoints, an unexpected epoch, or a decreasing endpoint in an epoch deliberately bounded below the 48-bit wrap horizon. Do not silently apply modulo arithmetic to conceal a bad reset or decode.

The local source reads counter registers sequentially; it does not by itself document a latch guarantee or a one-cycle read cost. Use the supported timestamp API, test the host decoder across carries and boundary values, and capture back-to-back reads plus empty-wrapper intervals in the actual qualification. Report simulator TSC cycles; do not convert them to physical WSE frequency, seconds, power, or throughput claims. [SDK timestamp decoding utility](https://cerebras-sdk-docs-130.netlify.app/api-docs/sdkruntime-api).

One host entry point must execute the complete ready/release/kernel/completion sequence. Do not time across three separate host calls to `f_tic`, `f_spmv`, and `f_toc`. Host gaps between independently timed epochs are acceptable when inputs are loaded outside each interval and the ready gather follows the load.

First qualify several calls in one runtime session using alternating exact inputs, for example `s, t, s, t`, with poison/reset checks and all-output validation. This detects stale input/output or route state that same-input repetitions can conceal. Repeated invocation must reset wrapper phase, completion counters, error records, output buffers, and every protocol state that is per-call; it must not recompile or reconstruct the matrix. Native `spmv()` already reinitializes its input pointer and iteration counter, but the adapted wrapper still needs testing.

After correctness passes, predeclare a small bounded measurement sequence with any warm-up records kept and labeled. Save every valid epoch and report its raw reference interval, plus count/minimum/median/maximum for identical work. Do not select only the best epoch or interpret deterministic simulator repetitions as independent physical-hardware samples. If elapsed budget permits only a few runs, state that limitation rather than manufacturing a confidence interval.

## 5. Next gate and stopping rule

1. Finish the uninstrumented full-matrix SDK correctness and static-memory gate first.
2. In fresh namespaces, implement the asymmetric-queue allreduce copy and two root timestamp hooks. Qualify a tiny no-op/repeated-call wrapper in both resource environments before coupling it to full-matrix kernels.
3. Produce and numerically qualify the scalar custom derivative and native callback derivative. Review exact diff scopes, complete per-PE memory, and completion/DSR handoff before launch.
4. Compare single-RHS kernel-only intervals on both exact vectors with the same wrapper. Publish the no-op records and ownership limitation alongside the results.
5. If the row-halo arm is clearly uncompetitive, stop optimizing it on the basis of correctness alone. The next useful measurement is resident native redistribution plus SpMV, then the solver's actual cost breakdown. Paired batching is a later explicit ablation with two equally qualified inputs and outputs in both arms.

No code, compiler, simulator, SSH connection, or existing evidence was changed for this design review.

## Source anchors

Paths below are relative to the workspace; local installed-module provenance and hashes are in the cited inspection inventories.

- `halo_transport_prototype_20260909/v1/resource-inspection-v1/010-time.csl` and `011-internal.csl`: local enable/reset and sequential little-endian register reads; SHA-256 `7b839cb50622c788cddcfecd354018f7d683f85456c1dc2f1043c5e4b869e184` and `4a0cf8108833e22d7bb6b3e91b8ab6dba775f03cafb522dc0a835719988d2c8a`.
- `.../resource-inspection-v1/004-sys_params.csl:46`, `006-memcpyd2h.csl:161`, `006-memcpyd2h.csl:545`, `009-teardown.csl:13`: installed system color/task/queue reservations, including local task 21 and shared teardown 29.
- `halo_transport_prototype_20260909/v1/compiler-inspection-v1/001-message_passing.csl`: caller-selected queues, synchronous header operations, asynchronous payload completion callbacks, and no hardcoded local-task allocation.
- `overnight_research_20260910/water_spmv_v1/device/third_party/cerebras_allreduce/pe.csl:164`, `:234`, `:467`, `:508`, `:806`, `:994`: current shared queue parameter, pre-broadcast insertion point, final callback, four local bindings, and teardown registration. SHA-256 `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb`.
- `.../third_party/cerebras_allreduce/layout.csl`: four configurable local-task IDs and right/bottom coordinate predicates; SHA-256 `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.
- `overnight_research_20260910/water_spmv_v1/device/pe_halo.csl:33`, `:479`, `:486` and `layout_halo.csl:9`: current MP/allreduce resources and start/reset paths.
- `overnight_research_20260910/sdk_baseline_v1/source/benchmarks/spmv-hypersparse/src/kernel.csl:73`, `:95`, `:135`, `:158`: native callback, queue/DSR parameters, host-separated timestamp calls, and scalar entry point.
- `.../src/layout.csl:38`: native local-task assignment; `.../src/hypersparse_spmv/pe.csl:658`, `:735`, `:845`, `:925`, `:1843`: final callback, reset-completion guards, completion path, and per-call setup.

