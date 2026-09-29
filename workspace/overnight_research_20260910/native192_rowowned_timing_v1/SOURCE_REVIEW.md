# Row-owned native192 timing source gate

The fresh source is ready for the parent-controlled compile and simulator gate. No compiler, SDK session, SSH connection or scientific solve was executed by this source implementation/review.

## Frozen source and delta

The source tree contains thirteen files. Ten remain byte-identical to `native192_timing_v1`; the enclosing kernel, enclosing layout and copied common-allreduce PE are the only changes. Full hashes and a readable diff are in `review/source-gate-v3/result.json` and `source.diff`.

| Changed file under `source/benchmarks/spmv-hypersparse/src` | Bytes | SHA-256 |
|---|---:|---|
| `kernel.csl` |23254|`42dcde8d9acc8c38456f7a24f25e8bd43fc39f5e4ccac6c377762b0c1ee59f6e`|
| `layout.csl` |7002|`0c864ada0edb031e621f4b3943c1565853c6cdbc2dcda12aebc2fa037255fe93`|
| `third_party/cerebras_allreduce/pe.csl` |39984|`9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3`|

The complete qualified `hypersparse_spmv/pe.csl` remains byte-identical: 80411 bytes, SHA-256 `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`. No numerical, native reset, row-scratch, horizontal/vertical transport or reduction operand is changed. The unused original allreduce2R1E files remain preserved and are not newly imported.

Removing the two marked hook additions restores the entire prior common-allreduce source exactly after ordinary text newline decoding. Removing layout exports likewise restores the complete previous layout. The test reverses all explicitly enumerated kernel additions/replacements and recovers every original token and comment; only blank-line multiplicity is normalized. All ten unchanged files are compared as bytes. The initial source-gate-v1 failure was a test expectation error (eight CSL files versus thirteen total source-tree files); no CSL change was needed. Both the failed record and subsequent passing records are preserved. Final source-gate-v3 also aligns the abstract native-buffer poison with the exact ABI.

## Frozen ABI

Host entry remains `start` only. Per epoch the host uploads `run_config[2]u32` and immutable `row_input_bits[3]u32`; it must not upload native `x_tx_buf`. Existing matrix fields, wrapper outputs and numerical validator are retained. Final wrapper phase is still2 and `wrapper_status` remains `[1,epoch,2,0,is_root,is_root,1,1,1,mode,epoch,completed_epochs]`. Body status remains `[1,mode,mode,mode]`.

New status order is epoch, mode, init calls, completed phases, sends, receives, diagonal copies, tag checks, committed values, callback count, local errors, native-start permission.

| Case | Exact `transpose_status[12]u32` |
|---|---|
| mode0, every PE |`[epoch,0,1,0,0,0,0,0,0,0,0,0]`|
| mode1, x=y |`[epoch,1,1,2,0,0,1,0,3,0,0,1]`|
| mode1, x!=y |`[epoch,1,1,2,1,1,0,1,3,2,0,1]`|

`transpose_init_result[3]f32` is `[64,64*epoch,0]` for every successful call. `transpose_phase_results[6]f32` is `[28,28,0,28,28,0]` in mode1 and all zero in mode0. `transpose_received[4]u32` is `0xdeadbeef` in all four lanes for diagonal/mode0 PEs. At off-diagonal destination(x,y), it is `[(epoch<<16)|(y+8*x),native_x_bits0,native_x_bits1,native_x_bits2]`.

Both native x and y are poisoned with exact FP32 `-12345.25` during preparation. Mode0 leaves those values untouched. Numerical mode converts x bit-for-bit into the existing native input layout, then invokes the unchanged native module. Native y already has the canonical row-owned distribution. `row_input_bits` never changes during either phase or the native call.

## Protocol, dispatcher and error behavior

The measured path is READY release, ordinary preparation and MP initialization, common INIT acknowledgment, phase0, common phase0 acknowledgment, phase1, common phase1 acknowledgment, native SpMV, DONE gather. Mode0 includes preparation/MP initialization/INIT and bypasses both transpose phases and native work. It is a row-interface wrapper-only control.

Input owner(x,y) holds global lanes `24*y+3*x+l`; native input owner(y,x) needs those exact lanes. The eight diagonals copy locally. Phase0 sends x<y to(y,x); phase1 sends x>y to(y,x). Each phase has28 senders,28 receivers and8 idle diagonals. Every active endpoint has one fixed four-u32 packet and one local completion per phase. The immutable row-owned input prevents a phase0 receiver from mistakenly sending its overwritten native x during phase1.

Before either MP API, the wrapper sets TRANSPOSE_PAYLOAD and arms exactly one completion. The previous collective is locally complete in STATE_DONE. The copied collective checks its new hook only within `cur_state==STATE_DONE`; ordinary states execute the entire preserved original body. The wrapper hook returns false without mutation outside TRANSPOSE_PAYLOAD. On a normal MP callback it clears the arm, records physical completion and validates data, then changes to TRANSPOSE_BARRIER before calling allreduce. Returning true consumes the MP activation and prevents stale STATE_DONE timestamp/callback fallthrough. No new local task is bound.

A received bad tag/nonfinite value is retained and rejected; it does not change the predetermined remaining traffic. Phase1 still runs after a phase0 common error. Local final count/commit checks are included in the final common error sum before any PE can start native work. A common error uniformly skips native and completes a rejected DONE. Unexpected inactive/unarmed callbacks record sticky errors and may cause bounded timeout rather than falsely completing. The design assumes the SDK's one-completion-per-transfer contract; it does not promise recovery from arbitrary duplicate hardware task activations, oversized packets or fabric faults. The receive API has no capacity/returned-length parameter: fixed sender length4 is a source/package gate, not a device-side adversarial size validator.

Root timing still reads only the original READY/DONE endpoints at(7,7). INIT and both phase barriers explicitly skip timestamp reads. Dispatcher branch overhead, initialization, reset, validation and phase collectives remain in the observed interval. No host operation occurs inside it. Differences from separately compiled controls must not be presented as isolated pure-transpose costs.

## Resource and declared-memory ledger

| Component | Input queues | Output queues | Colors | Local tasks |
|---|---|---|---|---|
| Native module, unchanged |4–7|2–5|1–6|10–20,24–26|
| Common collective |3|6|7|8,9,22,23|
| Memcpy/system, unchanged |0–1|0–1|20–23|21,27–30|
| Transpose MP |2|7|14–18|existing task22, guarded sequential dispatch|

Installed memcpy explicitly binds D2H's local task21; it is not free. The MP bank14 and queue parameters match the authenticated installed API. MP adds no hardcoded tasks. Collective/native explicit DSR1 use remains sequential; MP's compiler-allocated descriptors/DSRs and microthread resources need the actual compiler gate. Every PE initializes MP before the common INIT finishes, so endpoints and diagonal transit tiles are initialized before traffic. Each local MP transfer completes before its phase allreduce, and native starts after the final phase collective.

| New explicit array | Elements | Bytes per PE |
|---|---:|---:|
| `row_input_bits` |3u32|12|
| `transpose_status` |12u32|48|
| `transpose_init_result` |3f32|12|
| `transpose_phase_results` |6f32|24|
| `transpose_received` |4u32|16|
| internal `transpose_tx` |4u32|16|
| **Feature-array subtotal** ||**128**|

New scalar declarations are `transpose_phase:u16`, `transpose_role:u32`, `transpose_armed:bool`, `phase_sends:u32`, `phase_receives:u32`, plus six typed pointer variables. MP's imported source adds its existing one-u32 dummy array, pointer and library state. The copied collective adds no new array or mutable state. These additions are separate from the existing native module,160-byte wrapper-array subtotal, and existing enclosing matrix/vector/legacy timestamp storage. The128-byte subtotal excludes scalar/pointer representation, imported code/state, alignment, compiler spill and stack. All stored ELF images must be inspected prospectively; old22608–23008-byte compute-image bounds do not qualify this build.

All fixed index ranges are small: owners0..63, vector lanes0..2, packet indices0..3, phase0..1, phase receipt index0..5, status index0..11. Epoch is guarded1..65535; tag shifting stays in u32. Sticky error counters saturate65535 and `64*65535<2^24`, preserving exact integer collective sums. Normal completion counters are at most2 per epoch.

## Local evidence and remaining gate

Fourteen final local tests pass: thirteen-file closure, whole-module reversals, source resources/ordering, unchanged timestamp reads, declared arrays/bounds, all192 mappings across six epochs,28/28 role reciprocity, normal status ABI, bad epoch/source/nonfinite data, error-independent phase1 drainage, ordinary-dispatch no-op, unarmed callback rejection and prospective fixed-length checking. The protocol model is not a CSL interpreter or compiler proof. The independent reviewer also read the complete new kernel/layout and exact allreduce hook diff and reported no concrete source blocker.

The parent still owns source/package freeze, one bounded compile, static-image gate, one six-epoch runtime session and independent actual audit. A valid outcome would qualify a scalar SpMV row-owned interface on this one192-row principal matrix. Full PCG/QEq, water3000 scaling, physical hardware speed, robust communication recovery and publication novelty remain unestablished.
