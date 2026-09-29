# Independent SDK message-protocol review

## Authoritative installed-SDK addendum

The following findings supersede the public-document uncertainty below. Reviewed local retrieved files under `compiler-inspection-v1/` and the resource modules under `resource-inspection-v1/`; no execution. Installed toolchain root is `/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea`.

Independently rehashed compiler-inspection files:

- `000-cslc`: `2d903209146ed98b90ad324ce8cb27b62f5f36020536198d65556c90acc0b94d`.
- `001-message_passing.csl`: `0649e9a79ef9db00cb054cfa4c64dbadd3314f23a6f5267b9cb32d3f6dde52dd`.
- `002-internal.csl`: `5a5ebc066c9a1a5da907c5e50c7e3ab6b1aac435617c27a804c58e77386f13c5`.

### Exact API and enable/addressing behavior

The selected import parameters are `enable_asserts:bool`, `bank_id:u16` (default 14), `input_queue_id:u16` and `output_queue_id:u16`. Compile-time checks require WSE-3 and bank 14 or 19. Bank 19 explicitly conflicts with memcpy; choose bank 14.

The module initializes both chosen queues to color `bank_id+2` at compile time. At runtime, `mp.init()` calls its internal initializer, which writes the five color configurations, switching configurations and the bank-enable bit. Therefore this implementation provides its own enabling/configuration path: no separate message-passing layout module or extra compiler flag is requested by the retrieved library or cslc wrapper. Do not add an invented enable flag or manually override colors 14–18. Ordinary WSE-3 compilation and the declared rectangular layout remain required. Exact backend compatibility still depends on the authorized compile result.

Destination arguments are **rectangle-relative** u16 coordinates. `encode_header` verifies them against rectangle width/height when assertions are enabled, then adds the compiled rectangle's offsets to encode fabric coordinates. Do not pass physical/fabric coordinates or add offsets twice. Use `enable_asserts=true` for the correctness prototype and initialize every transit/endpoint PE before the first message; an initial scalar barrier after all `mp.init()` calls gives an explicit boundary.

### Fixed message length, buffers and callbacks

`send_message` delegates to `send_partial_message(..., msg_done=true, ...)`. Fixed nonempty payload length is **1 through 31 words**; the library asserts `length<32` and emits one additional header word. Thus nine u32 application words occupy ten fabric words including the header. Zero length selects control-terminated streaming semantics and is not an empty-message representation. The prototype must not use zero length or the partial-message path.

For this fixed-length path, the sender emits the header synchronously, then starts the payload transfer asynchronously. SIMD is disabled. `recv_message` first performs a **synchronous, potentially blocking** one-word header read into internal storage; it then starts an asynchronous transfer of exactly the decoded number of payload words into the supplied buffer. The user buffer does not include the header and requires no extra control-tail padding for this path. The receive completion callback indicates that payload transfer, not merely header arrival. RX capacity nine u32 is sufficient for the generated three-row packets. Callback structs support `.activate` or `.unblock` (and an internal on-control option); use the declared completion tasks.

There is no receive-capacity argument or automatic check against nine words. Keep the actual transmitted count bound in the authenticated host schedule, retain poison/bitmap/tag checks, and make no oversized-message safety claim. Synchronous header waits are compatible with the staged source-owner protocol because the active sender is another PE and receivers need not issue sends while blocked. This assumption would fail for some unrestricted send/receive call orders.

### Exact resource conclusions

The installed message-passing files bind no fixed task IDs and allocate no explicit DSR IDs; their DSDs are compiler allocated. They own bank-A colors 14–18 (CE communication color 16) and the selected queues. Their internal helper also accesses tile-configuration registers. Code/register allocation remains a compile gate.

Installed memcpy defaults, from `004-sys_params.csl` and `005-memcpy.csl`, are colors 21/22/23, context color 20, input/output queue 0 for data and queue 1 for command machinery. Local tasks 24, 27, 28, 29 and 30 are system-reserved declarations; 29 is the shared teardown entrypoint and must not be user-bound. Control tasks 33–37 and 40 are reserved. Memcpy defaults to explicit destination DSR 0 and source-1 DSR 0. Scalar-allreduce queue 2/color 8/tasks 17–20 and explicit DSR 1 are distinct from those fixed reservations. MP queue 3 or other unused selected queues can avoid fixed queue collisions; the compiler must still resolve MP's automatic DSR allocation. All local MP transfers finish before that PE enters the phase allreduce. No additional fixed color/task conflict was found in the reviewed modules.

The retrieved cslc wrapper requires `--channels>0`; use the selected one-channel memcpy setup. With a 2x2 core, offsets (4,1), and zero east/west buffers, its own infrastructure check requires fabric dimensions at least 9x4. The wrapper recreates an existing output `bin` directory through deletion; the launcher must therefore require an exclusive fresh output namespace. One cslc invocation with memcpy normally calls the driver for the core and east/west support code; this is one build invocation with normal subcompiles, not an automatic retry.

Remaining gates: final source resource ledger, host send/receive reciprocity, compiler/backend result, bounded simulator completion and captured bitwise/tag/bitmap/barrier evidence. This review identifies no source-level fixed-resource collision for the staged proposed assignment; it does not claim successful compilation or runtime.

## Earlier public-document review (preserved)

2026-09-09. Read-only review of public Cerebras documentation and the official `rel-sdk-2.10.0` examples tree, plus the local preserved Cerebras scalar-allreduce source. No SSH, compilation or runtime. The installed SDK library is authoritative; public 1.4 documentation below is a lead and does not establish 2.10 API compatibility.

## Publicly established API facts

The WSE-3 library exposes `init`, `send_message(dest_col, dest_row, buf, len, on_term)` and `recv_message(buf, on_term)`. Coordinates and length are u16. Send and receive complete asynchronously through an activation/unblock callback; buffers must remain live until their corresponding completion. Initialize before communication. The public API accepts both 16-bit and 32-bit element types. [Cerebras SDK message-passing documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/libraries_wse3).

The public release notes specify a **32-wavelet message-size limit**, increased from a previous effective limit of 16. A u16 length argument does not imply support for 65,535 payload words. The proposed three-row batch has at most nine u32 application words and is below either historical limit. Installed source must establish whether header/control words reduce that limit. A future twelve-row tagged batch would have 36 application words and require chunking if the 32-wavelet restriction remains. [Cerebras SDK 1.3 release notes](https://cerebras-sdk-docs-140.netlify.app/sdk-release-notes/sdk-rel-notes-cumulative#version-1-3-0).

Use explicit u32 buffers and bitcasts for FP32 preservation. Each application entry is a u32 slot/epoch tag plus two unchanged FP32 bit patterns. A high-16-bit index leaves only 16 bits for data in a single wavelet; it cannot also carry an independent full FP32 value. [Cerebras sparse-wavelet tutorial](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/tutorial-topic-04-sparse-tensors).

## Receive framing is the most important API trap

Prefer `recv_message` for this prototype. Public documentation distinguishes it from a raw data task: a task bound directly to the message input queue sees a library header and does not receive the final control-marked word, requiring sender padding in that path. Do not combine that task-oriented padding/parser with assumptions about `recv_message` buffer contents. The callback API has no public buffer-capacity argument or returned length; size its buffer for the largest valid message and use the authenticated phase/subscription count when decoding. Confirm exact header stripping and tail behavior from installed implementation before compile.

Host malformed-packet tests do not make an overlength device receive safe: a too-large message can write past a buffer before application checks execute. The simulator test should send only generated, frozen, valid-sized packets; sentinel guards and exact expected-count checks can detect accidental corruption. Never reinterpret a library header as the first slot tag.

## Resource coexistence

| Component | Known reservation / requirement | Remaining inspection |
|---|---|---|
| Scalar allreduce | Requested queue 2, color 8, local tasks 17–20. Preserved source actually binds four tasks, despite an older comment saying three. | Explicit dest/src0/src1 DSR IDs, teardown/control machinery and callback binding. |
| Message passing | Public defaults reserve colors 14–18; input/output queues must be selected. | Installed queue parameter types, microthread/DSR use, hidden task/control IDs, any route setup. |
| Memcpy | Uses its generated/imported resources. Public WSE-3 examples reserve input queues 0/1 for its machinery. | Installed import parameters, actual output queues, task/color reservations. |
| Prototype | Separate tx-complete, rx-complete and phase/barrier state. | Choose unused local task IDs; do not rebind allreduce tasks. |

Different colors alone are insufficient. Preserve allreduce queue 2; choose other MP queues only after checking installed memcpy and MP requirements. Allreduce has caller-selected explicit DSRs. An MP asynchronous operation can conflict with those even when colors and queues differ. Ensure every PE has completed its own MP operations before entering a reduction that uses potentially shared resources. Hardware resource qualification remains part of the tiny compile/runtime gate, not a consequence of the host packet test.

## Four-owner, three-epoch correctness schedule

For each epoch, run source owners 0, 1, 2, 3 in order. Only the active owner sends. For peer batching, each other PE expects zero or one message in that phase, carrying exactly its required subset of the active owner's at most three rows.

- Skip zero-length and self transfers; use local values directly. Do not post a receive for an empty expected set. Self-message support and zero-length semantics are not established by the public documentation.
- Precompute expected payload lengths from the frozen subscriptions. Distinguish message count from entry count: one batch may contain three entries, each shared by many CSR nonzeros.
- The sender chains sends from completion callbacks, retaining the active transmit buffer. A receiving PE validates slot range, epoch, duplicate bitmap and exact value bits before declaring its phase complete.
- Every PE participates in the scalar-allreduce phase barrier, including PEs with no sends/receives. No-work PEs may reach it early. The sender enters only after all its send callbacks; receivers enter only after their expected receive completion. Do not mistake local send completion for remote validation.
- Reinitialize the next epoch only after the final phase barrier and after local asynchronous operations have completed. Before final host return, verify the full expected halo bitmap, error flags and source/destination capture for all three epochs.
- Invoke task activations through the SDK task mechanism, not ordinary function calls. A staged schedule establishes bounded correctness only; it does not test concurrent many-sender traffic, large-scale routing, latency or a complete PCG solver.

## Still unresolved: enabling the feature

The public 1.4 compiler page lists a limited wrapper interface and does not establish an exact message-passing enable flag or layout hook. The official 2.10 examples tree has no named message-passing example, and its README warns against assuming version compatibility. Therefore no compile flag or layout import should be invented. Retrieve and authenticate installed `message_passing.csl`, direct imports, relevant compiler option/help declarations, and route-initialization code. Establish: feature availability, required enable option, any layout module/configuration, rectangle-relative addressing, reserved colors, payload limit and receive framing. Only then finalize source and the one-attempt command. [Cerebras compiler documentation](https://cerebras-sdk-docs-140.netlify.app/csl/csl-compiler), [official SDK examples](https://github.com/Cerebras/sdk-examples/tree/rel-sdk-2.10.0).
