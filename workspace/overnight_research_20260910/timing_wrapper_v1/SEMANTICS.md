# Tiny common timing-wrapper qualification

## Scope

New, uncompiled sources only. The first proposed geometry is 2x2; the sources and host contract also accept dimensions2..8 and at most64 PEs. This fixture imports memcpy and the copied allreduce, **not** native SpMV or custom MP. It tests a potential common wrapper using resource IDs that are disjoint from the inspected native source. A successful tiny run would not establish actual full-kernel co-allocation, full-matrix memory fit, physical timing, or a kernel speedup.

The parent has added a fresh bounded launcher and runner. No compilation or
remote invocation has occurred at this preparation stage. The first operation
is2x2, with compile120s/runtime120s, bootstrap360s and SSH480s bounds.

## Measured event sequence

Each host launch contains two sequential allreduces. The ready gather collects `[1, epoch, cumulative_errors]` from every PE. After this gather, the right-bottom PE records t0 immediately before issuing its broadcast. Only the completed broadcast callback enters the tiny body. The body copies work_input, executes16 loop-condition checks, and performs the configured0..16 FP32 additions of1. Each PE then contributes its completion record to the second allreduce. After all completion contributions arrive, the right-bottom PE records t1 immediately before the final acknowledgment broadcast. Each PE unblocks the host only after that broadcast completes locally.

The metric is t1-t0 in one PE's local simulator timestamp-counter cycles. It includes start-release propagation, callback/loop work, and the completion gather. It excludes the ready gather and final acknowledgment broadcast. No raw cross-PE timestamp subtraction is used. The0-add case is a **copy/loop-control baseline**, not an empty function. The16-add case is an observable body/reset control. Its interval is not required to exceed the0-add interval; scheduling and wrapper interactions can affect their difference.

Installed `<time>` returns three low-to-high16-bit words from a local48-bit counter. `enable_tsc` resets before each ready gather. No reset occurs between endpoints. The host retains integer words, validates their ranges and positive nonwrapped duration, and has synthetic low16/low32 carry tests. It makes no claim about a shared device clock, exact read-instruction latency, or physical frequency.

## Repeated-call and error contract

The single runtime session calls start for epochs1,2,3 with add counts0,16,0. Each PE receives input `4*epoch + rank/16`; all products/results are exact small dyadic FP32 values. The host checks every PE's observable result and all six output arrays after each epoch.

Per-call status, timestamps, result buffers and hook/callback counters reset. Persistent last_completed_epoch, total_completions and cumulative_errors do not reset. The host requires exact sequential completion counts and zero cumulative errors. An idle duplicate callback records a persistent error and returns without unblocking a later host command. This prevents that class of error from being erased by the next start. The source does not claim recovery from arbitrary injected duplicate callbacks during an active collective, network corruption, or overlapping host launches. No such device fault injection has been executed. Synthetic mutation tests validate the host rejection gates, not device fault tolerance.

The allreduce STATE_DONE path calls its callback last, with no subsequent state mutation. The wrapper callback sets DONE before beginning the next allreduce. The two root hooks are synchronous timestamp-only hooks with local counters; they do not launch another collective. These properties are the source-level argument for sequential callback chaining. Actual repeated-call completion remains a simulator gate.

## ABI

H2D: run_config[2]u32=`[epoch, add_steps]`; work_input[1]f32.

D2H: status[12]u32, time_words[6]u32, ready_result[3]f32, done_result[3]f32, work_output[1]f32, cumulative_errors[1]u32. Wire tensors use `[height,width,extent]` with column-major flattening and32-bit transfers.

Status fields are complete, epoch, phase, local_errors, start_hook_count, stop_hook_count, ready_callback_count, completion_callback_count, body_call_count, executed_adds, last_completed_epoch, total_completions. Final phase is2 (IDLE). Hook counts are1/1 only at the right-bottom PE and0/0 elsewhere. Callback and body counts are1 at every PE. All nonroot timestamp words remain0.

## Resource ledger

| Resource | This source | Inspected native/system allocation |
|---|---|---|
| Wrapper color | 7 | Native uses1..6; memcpy20..23 |
| Wrapper input queue | 3 | Native4..7; memcpy0/1 |
| Wrapper output queue | 6 | Native2..5; memcpy0/1 |
| Wrapper local tasks | 8,9,22,23 | Native10..20,24..26; memcpy21,27..30 |
| Wrapper control tasks | No explicit bindings | Memcpy33..37,40 |
| Teardown | Per-color handler using installed shared local29 service | Shared service, not another direct task29 binding |
| Explicit DSRs | Destination1, source0-1, source1-1 | Native also uses1; future sharing must be sequential after its own asynchronous completion |

The input/output queue split is needed because the native arm has no suitable common unused queue index in both namespaces. WSE-3 local task IDs0..7 are not usable local task IDs. Selected local22/23 do not conflict merely because memcpy has routable colors22/23; they occupy distinct namespaces. Compile-time geometry assertions are present. The full imported resource composition, automatic DSR allocation and microthreads still require compilation and actual execution.

The allreduce's source-level globals are also inventoried: tscRefBuffer[3]u16, state_seq[10]i16, ctrl_11[1]u32 (30 bytes of mutable arrays); seven16-bit scalar fields (functor, state_idx, cur_state, next_state, wvlts_per_pe, reduce_pes, count_recv_or_send); two bool fields; three f32 scalar fields (nrm2_x_copy, alpha, inv_alpha); one many-pointer x; and four mutable DSD descriptors (mem_x_buf_dsd, fab_trans_x_wdsd, fab_recv_wdsd, mem_ctrl_buf_dsd). Constant memory-backed objects include dummy[1]i16, teardown_buf[1]u32 and two constant DSD descriptors. Unused norm paths may be removed by compilation, so this source inventory is not an emitted-allocation total. Imported memcpy/system/time/math state and generated frame usage must be captured from compiled evidence rather than assigned guessed byte counts.

Explicit application array payload is140 bytes per PE: run_config8, work_input4, status48, time_words24, ready_result12, done_result12, work_output4, cumulative_errors4, collective12, and t0/t1 twelve bytes. Application scalar payload adds three u32 variables and one bool (13 bytes before alignment). Eight exported pointer aliases, compiler temporaries/spills, alignment, code, task tables, imports and stack are excluded from that153-byte source-level subtotal. The imported allreduce retains its timestamp/state/control buffers, scalar state, pointer and DSD descriptors; the copied module has not been pruned. Memcpy and timestamp modules are additional. All stored ELF low-memory sections must be checked after compilation; no static or stack-fit claim is made now.

## Exact source delta and provenance

The allreduce layout, LICENSE and NOTICE were copied byte-for-byte from water_spmv_v1/device/third_party/cerebras_allreduce. The PE derivative changes only:

1. One shared queue parameter becomes separate input and output queue parameters.
2. A synchronous callback parameter is added and called only at the right-bottom PE immediately before broadcast issuance.
3. A trailing blank line is removed by the patch tool; no routing/arithmetic state-machine logic is otherwise changed.

Original PE SHA-256: `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb`.
Copied layout SHA-256: `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.
Copied LICENSE: `c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c`.
Copied NOTICE: `4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448`.

Current review pins (before any compiler invocation):

- device/layout_timing.csl: `3a22f0ba724ffbcf6056395e782aa2af02d7f31b51ba3ae0553cce693db7ae8c`.
- device/pe_timing.csl: `79b619d80dd2c7752c15310f1200778959dafff5646f1d4bdc62d51bd0a6e00f`.
- copied derivative allreduce/pe.csl: `46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35`.
- simulator_driver.py: `23dfd51a488621465de921617c3585a128dd910608bcf1c586dd4b9a5b38189c`.

The host now requires exact width/height keys with canonical string values, matching the inspected SDK out.json representation. A failed D2H preserves its current poisoned/partly received buffer as an explicitly incomplete capture and stops further epochs. The nine local tests in review/evidence-v2 check both behaviors, repeated-session orchestration, all raw rejection gates, and low16/low32 timestamp carry decoding. They use synthetic data and a fake runtime; they are not device execution. The earlier seven-test evidence-v1 is preserved.

## Required next gate

Review the exact copied-module diff and callback protocol; run local host ABI/mutation tests; compile one tiny fresh image; inspect all stored ELF sections; then run the three-epoch host contract. Retain every epoch and all raw timestamps. Only after this passes should the same wrapper be composed with the native/custom numerical kernels and their full resource ledgers.
