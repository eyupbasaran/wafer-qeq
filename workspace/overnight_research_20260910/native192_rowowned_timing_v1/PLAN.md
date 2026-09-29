# Prospective row-owned native SpMV timing gate

Status: **corrected plan only, awaiting parent review**. No source implementation, fixture generation, compilation, remote connection or simulator operation is authorized by this file. Preserve every earlier source and capture. If approved, the architecture agent may implement the enclosing device wrapper plus the narrowly specified collective dispatcher hook in this fresh namespace; the parent owns host fixture/driver, harness and launch. The initial unapproved task21 proposal is preserved in `PLAN_DRAFT_V1_SUPERSEDED.md`; installed memcpy D2H reserves that task.

## Question and fixed scope

Measure the adapted native SDK SpMV after paying the conversion from the same row-owned input interface used by the custom scalar kernel. The newly returned resident-native timing observations are27,490cycles for each numerical call; the independent native audit is still a prerequisite. Earlier custom control calls measured161,770–164,859cycles. Those observations currently exclude native input redistribution and do not establish an interface-matched speedup or solver result.

Keep the exact192-row principal slice,7,180coefficients,8x8compute rectangle, three scalar entries per owner, original two input vectors, common root-clock convention and six calls: wrapper-only, s, t, s, t, wrapper-only. Keep the qualified native rowscratch SpMV module byte-identical. This is an ordinary input transpose with SDK primitives, not a proposed novel communication algorithm.

## Exact ownership conversion

Use array indexing `[y,x,lane]`, owner ID `x+8*y`, and lane0..2.

| Interface | Global vector entry at PE(x,y), lane l |
|---|---|
| Canonical row-owned input and output |24*y+3*x+l|
| Native column-owned input |24*x+3*y+l|

Each source PE(x,y) therefore transfers its three values to destination PE(y,x), with lane order unchanged. The8 diagonal owners copy locally. The remaining56 owners each send one triplet and receive one triplet: **56messages,168remote scalar values** per numerical call. No output transpose is required: the qualified native row output already has the canonical row-owned mapping. This argument is fixed to the8x8square layout and must not be generalized to a rectangular grid without a new mapping.

The parent fixture must prove the mapping from the already authenticated `native_x_global_ids`, `native_y_global_ids` and global RHS bits, rather than relying on an explanatory diagram. The host uploads only the row-owned input field for each call; it must not populate the native input buffer with expected transformed values.

## SDK primitive and resources

Use the installed SDK2.10 `<message_passing>` fixed-message callback API, with `enable_asserts=true`, `bank_id=14`, input queue2 and output queue7. **Bank/color8 is not supported by this installed API:** its compile-time assertion permits bank14 or19; bank19 conflicts with memcpy. Bank14 reserves colors14–18, including CE communication color16. No extra compiler flag or separate MP layout module is invented.

| Component | Input / output queues | Routable colors | Local task IDs |
|---|---|---|---|
| Memcpy/context |0,1 /0,1|20–23|21,27–30; existing system bindings retained|
| Native rowscratch SpMV |4–7 /2–5|1–6|10–20,24–26|
| Common collective |3 /6|7|8,9,22,23|
| Proposed transpose |2 /7|14–18|sequential dispatch through existing collective task22; no new task|

Installed `006-memcpyd2h.csl` explicitly derives a local task ID from `MEMCPYD2H_DATA` and binds its send-data task at21. This is a real local-task reservation, not merely an unrelated color number. Native, collective and memcpy together occupy local tasks8–30. Do not use task21 or assume0–7 are ordinary local tasks. This requires one narrow source change to the fresh copied collective module:

- Add a wrapper-supplied `fn()bool` external-completion hook. At the beginning of collective `task f_state_entry`, call it only inside a nested `cur_state == STATE_DONE` guard. If the hook returns true, return immediately without executing the original collective state body.
- MP completion activates the already-bound `C_STATE_ENTRY` task22. Before each MP API call, the wrapper sets phase `TRANSPOSE_PAYLOAD`, fixes the send/receive role and arms exactly one expected completion. No collective is locally in flight then; its last completed state remains `STATE_DONE`.
- The hook returns false without side effects during all ordinary collective states/callbacks. In the armed transpose state it validates/consumes that one completion, clears the armed flag, records its data/counter results, and changes wrapper phase to the next collective **before** calling `allreduce`. It returns true so that this task invocation cannot fall through into stale `STATE_DONE` handling. The newly activated collective task then executes the unchanged row/column/broadcast state machine.
- Preserve the original task binding, queue/routing/DSR logic and complete original state body. No teardown or lock-task interception is permitted. Native SpMV code and callback source are unchanged apart from the enclosing wrapper call flow. The fresh collective hook and its ordinary-state overhead must remain inside the reported measured result.

This is a prospective sequential dispatcher design requiring parent approval, source reversal review, explicit callback-arm/phase tests and actual compilation. It is not already-qualified task sharing. The normal SDK contract supplies one completion per transfer; the design must detect wrong local state/counts and must not claim resilience to arbitrary duplicate hardware task activations. A single dispatcher suffices because each PE has only one MP operation per phase.

The MP module uses compiler-allocated DSD/DSR resources, while native and collective modules explicitly use DSR1 and other registers. Require strict local liveness separation: MP operations complete before the PE enters its phase collective; native work begins only after the final transpose collective. No MP operation overlaps a native operation on a PE. The installed collective reaches STATE_DONE after the local teardown/transfer lock, and its user callback is its final source action. This is the handoff boundary used by the proposed dispatcher; there must be no pending local collective transfer when its hook is armed. Native west/east UT2/3 use is unchanged. Compiler register allocation, imported code and ELF capacity remain actual gates; the resource table alone does not prove coallocation or fit.

Authoritative retrieved MP sources: `halo_transport_prototype_20260909/v1/compiler-inspection-v1/001-message_passing.csl`, SHA-256 `0649e9a79ef9db00cb054cfa4c64dbadd3314f23a6f5267b9cb32d3f6dde52dd`, and `002-internal.csl`, SHA-256 `5a5ebc066c9a1a5da907c5e50c7e3ab6b1aac435617c27a804c58e77386f13c5`. The independent installed-source protocol review and current native timing resource review remain dependencies.

## Fixed packet and two-phase protocol

Each application packet is4u32 words: `[(epoch<<16)|source_owner, value0_bits, value1_bits, value2_bits]`. Epoch is1..6 and source owner0..63. Values are bitcasts, without arithmetic. The library adds its own header, so the proposed communication carries224application words plus56library header words before any hop accounting. This is distinct from168scientific scalar values.

Use `send_message` with length4, never length0, self-send, partial-message streaming or raw data-task header parsing. Destination coordinates are rectangle-relative `(y,x)`, with no manual fabric offset. The receive buffer has fixed capacity4u32; its initial poison is reset before each expected receive. The installed receive API strips the header and invokes the callback after its payload transfer. It has no capacity parameter or returned payload length. The frozen sender length is therefore a launch gate; this test makes no arbitrary oversized-message safety claim.

The protocol runs after READY and inside the measured interval:

1. Reset transpose counters/buffers, poison the native input and output buffers, and call `mp.init()` on **every** PE, including diagonal transit PEs and mode0 controls.
2. Enter a measured INIT collective with fields `[1,epoch,cumulative_errors]`; require common result `[64,64*epoch,0]` before any MP send. This prevents a source from using an uninitialized endpoint or transit tile.
3. For mode1, copy diagonal input locally. Phase0 sends from x<y to(y,x), receives at x>y, and leaves diagonal PEs idle. There are28senders and28receivers.
4. A send callback records its completion; a receive callback checks its exact expected epoch/source tag and records the payload before committing the three values to the native input buffer. One fixed packet is expected, so no source lookup table or dynamic receive count is needed. A bad payload records an error, without erasing raw evidence or changing the expected traffic count.
5. Every PE enters the phase0 collective after its own MP operation completes, or immediately if idle. Its fields are `[completed_sends,completed_receives,cumulative_errors]`; the good global result is `[28,28,0]`.
6. Phase1 reverses the roles: x>y sends, x<y receives. Complete a second `[28,28,0]` collective. All off-diagonal owners have now completed exactly one send and one receive.
7. Check the final local/global conversion status before native SpMV. On a good common status, invoke the unchanged native module once. Its existing completion callback enters DONE. On a common error, skip native uniformly and still complete DONE; host validation rejects the call.

Mode0 performs reset plus MP initialization/INIT, then DONE; it performs no packet transfer, diagonal copy or native call. Label it **row-interface wrapper-only**, not a pure native reset measurement. INIT and transpose-phase collective hooks must explicitly skip timestamp reads: only the existing root READY and DONE hooks sample the common clock.

The two-phase schedule avoids the installed synchronous receive-header hazard. No receiver has a send obligation before finishing its posted receive. Roles reverse only after every previous MP transfer and callback has completed. Logical role separation does not independently prove all fabric progress properties; the bounded simulator qualification remains required.

Initial PRECHECK errors and sticky errors must follow a uniform common decision before entering a divergent traffic/native path. Update the enclosing wrapper's finite-input check to inspect `row_input_bits`, not `x_tx_buf`: native x is now device-written and poisoned. Row input is immutable throughout both phases, so a phase0 receiver later sends its original owned values in phase1 rather than the overwritten native-layout values. Once a phase starts, data failures must not suppress that phase's expected receive or collective. An error observed after phase0 is carried through the predetermined phase1 and rejected before native; this simple policy avoids error-dependent receive counts. Counters and epoch bounds must preserve the current collective's exact integer-in-FP32 range; do not introduce unchecked growing counts.

## Minimal prospective ABI and liveness

Retain all current native matrix fields, numerical output, common wrapper fields and root timestamps. Add:

- `row_input_bits[3] u32`: host input, immutable through a call and echoed before/after.
- `transpose_status[12] u32`: fixed named fields proposed as epoch, mode, init calls, completed phases, sends, receives, diagonal copies, tag checks, committed values, callback count, local errors, native-start permission. Final implementation must freeze exact field order and expected values.
- `transpose_init_result[3] f32` and `transpose_phase_results[6] f32`: common results; phase results remain zero for mode0.
- `transpose_received[4] u32`: last received application packet, poison on diagonals/mode0; preserve received bad data rather than substituting expected values.

Separate internal `transpose_tx[4] u32` from the RX capture. Native input `x_tx_buf[3] f32` already exists; it becomes the device-written conversion destination, not a per-call H2D target. For mode1, its D2H bits must match the authenticated native-layout input, and native y must satisfy the unchanged exact dyadic gamma34 gate. Its mode0 contents remain the declared poison. The row input must remain unchanged in all six calls.

The proposed new declared arrays total128bytes per PE:12row-input +48status +12INIT +24phase results +16RX +16TX. This deliberately excludes scalar state, pointers, DSDs, automatic registers, imported MP code, stack and alignment. Freeze a complete source array ledger and inspect every stored ELF before making any capacity statement. Do not report128bytes as the total cost of this feature.

TX remains immutable until its callback. RX is not reused until its callback has processed/captured it and the phase collective has completed. Conversion state is reset only after the preceding call's DONE/host return. The native input cannot be passed to native SpMV until all three required values and both global transpose phases are complete. No host step occurs between the measured READY release and DONE gather.

## Required local and actual gates

Before any launch: source-delta reversal against the preserved timing wrapper and collective module; byte identity of native rowscratch code; exact resource/field ledger; synthetic mapping proof for all192entries; diagonal/phase reciprocity and per-phase28counts; dispatcher ordinary-state no-op and one-completion liveness tests; packet tag, bad epoch/source, wrong size, callback-arm/count and stale poison negative tests; fake driver tests proving no per-call native-x upload or host gap inside the operation; common clock/status and exact-dyadic numerical validator tests. These must use fake data/API or existing authenticated fixtures only, not an unapproved source campaign.

After parent review and a separately frozen package, propose one compile capped180s and one simulator session capped480s, with the existing no-trace control, sampled log/resource guards, cleanup/stop checks, deadline headroom and bounded retrieval. Reuse the tested native harness's outer bounds rather than loosening them to force success. Any failure is preserved; no automatic or within-operation retry. Compile-time resource failure is a failed gate and requires review before any new version. No physical hardware execution.

The actual audit must cover all64PEs and all six calls: matrix custody, row-input echoes, received packets, native-x mapping, per-phase/global counts, numerical outputs and repeated s/t consistency, mode0 poison/no-body checks, wrapper completion, root-only48-bit timestamps, environment/capture identity and all stored ELF roles. Compare complete observed intervals against the preserved custom and resident-native controls. Differences between separately compiled arms are descriptive; do not subtract them into a certified isolated transpose cost. The final valid statement concerns this one small source-derived matrix and scalar SpMV interface. Full PCG/QEq performance, larger-system behavior and publication novelty remain separate questions.
