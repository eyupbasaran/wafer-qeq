# Prospective concurrent bitset/rank halo qualification

Status: design only. No candidate, compilation, SDK session, or new numerical result is authorized by this file. Implementation is conditional on the separately frozen four-mapping host screen passing its stated admission gates and root review. This is a small transport qualification, not a QEq solve, SpMV benchmark, or proof of full-scale progress.

## Fixed experiment

- One 4-by-3 mesh, 12 PEs, 36 owners' words, three owned vector entries per PE. Owner `o=4*y+x` owns global entries `3*o..3*o+2`. There is no matrix.
- One binary with `MAX_RHS=2`; one SDK session with exactly three planned calls `(epoch,RHS)=(1,1),(2,2),(3,1)`. These are separate planned entries, not retries. Each completes and is read back before the next upload. No concurrent host calls.
- Input words are finite-normal FP32 encodings or signed zero, tagged by epoch/global entry/lane. Epochs must differ bitwise. Include signed-zero cases in both a local and forwarded entry. Active negative zero becomes positive zero, matching the existing exact-gather policy; input echoes retain the original bits. Inactive lanes and unused capacity remain explicit poison and cannot influence active results.
- Fix the following remote demands before source generation; all owners additionally demand their own three entries. All omitted owners have no remote demands.

| Owner `(x,y)` | Additional global entries |
|---|---|
| 0 `(0,0)` | 24, 25 |
| 4 `(0,1)` | 1, 25 |
| 8 `(0,2)` | 0, 1 |
| 1 `(1,0)` | 24 through 35 |
| 9 `(1,2)` | 3, 7, 11 |
| 2 `(2,0)` | 15 |

This exercises transit-only and local-plus-forward words in both vertical directions, unequal opposing packet sizes, a full 12-entry source band, boundaries, and a completely empty vertical-demand column (`x=3`). Horizontal row gathering still occurs on every PE. “Empty” means no remote packet, not an owner with no output. Maximum compact capacity is 15 entries; the generator must verify this bound rather than silently truncate.

## Schedule and wire format

Retain the pinned host schedule's three horizontal one-hop stages followed by two vertical stages. Each PE has independent send and receive streams. Their order is east then west / west then east horizontally, and south then north / north then south vertically. Only completion of both local streams permits the next local stage. There is **no global barrier per owner, source band, or stage**, and no assumption that neighboring PEs have equal stage numbers.

Horizontal packets contain `3*RHS` data words in source-owner order, with no header, as in the existing schedule census. Vertical packets contain one header plus `count*RHS` data words. Entries and lanes are ascending and interleaved. The existing header is:

`(2u32 << 30) | (epoch << 14) | ((RHS-1) << 13) | (source_y << 8) | count`.

Receive length is **always** computed from authenticated local descriptors as `1+expected_count*RHS`; the received header never controls the DSD extent. After the complete receive callback, require exact header equality. For an empty descriptor both endpoints skip the operation, issue no header, and never install a zero-length receive. Wrong epoch/source/count/width sets an error; completion alone cannot qualify the result.

Use exactly four maximum-size packet buffers: two TX and two RX, each `1+12*2=25` u32 words. Reuse them horizontally and vertically. Store the row buffer as 12-by-2 words and compact output as 15-by-2 words; explicitly pack/unpack the active width. At stage retirement, validate/scatter completed RX packets and prepare **both** next-stage TX packets before rearming either RX stream. This prevents a fast neighbor from overwriting transit data still needed for packing. Never overwrite a TX buffer before its send completion. At vertical stage zero, pack the two outgoing subsets from the complete row buffer; later stages pack the retained incoming subset and rewrite the header with the outgoing count.

For each source band use one 32-bit local-demand mask, a farther-demand mask, and a precomputed compact rank prefix. Scan bit positions `j=0..11` in ascending order using scalar shift/AND; do not use undocumented popcount/CTZ operations. The incoming set is `local | farther`. Advance the packet cursor for each incoming bit, copy to compact output for each local bit, and copy to the next TX packet for each farther bit. Local rank advances only for local bits. Verify final cursor/count and zero tail bits. Use the extra own-band mask for the opposite initial direction, as in the bitset screen; do not conflate its two outgoing subsets.

## CSL implementation basis and resource ownership

Adapt the asynchronous task/DSR skeleton from `../exact_gather_operator_v1/candidate-v1/source/kernel.csl`, lines 146–440, rather than the old globally serialized halo prototype. Reuse the static parity-colored one-hop routes and local send/receive/stage tasks; replace dense vertical copying with descriptor-sized packets and the scalar mask scan. Remove the parent's one-shot/epoch-one admission only through an explicit strict `epoch == last_completed+1`, range 1..3 contract. Retain a pending-stage flag and separate actual-post/actual-completion counters so manual task activation on skipped edges cannot masquerade as a transfer callback.

| Resource | Halo | Other phase owner |
|---|---|---|
| Local tasks | 14 send, 15 receive, 16 stage | Existing collective tasks 8, 9, 22, 23 |
| Input queues | west 2, east 4, south 5, north 6 | Collective 3; memcpy reservations remain untouched |
| Output queues | east 2, west 3, north 4, south 5 | Collective 6 |
| Colors | 0, 1, 2, 3, 4, 5, 6, 8 with existing parity routes | Collective 7 |
| DSRs / UT | send destination/source1 DSR2 and UT2; receive destination/source1 DSR3 | Collective DSR1; memcpy defaults DSR0 |

Every variable-length transfer loads both relevant DSR views anew, with `@set_dsd_length` applied to both memory and fabric DSDs. Use the already qualified `@load_to_dsr(... .async=true, .activate=task)` and `@mov32(... .async=true)` pattern. Retire both streams before scanning/repacking, invoking a collective, returning to host, or starting a new epoch. No arithmetic helper may borrow halo DSRs while a transfer is live.

The pinned official SDK 2.10 hypersparse source supplies the concrete dynamic-extent API: `profiling_20260905/sdk_spmv_baseline_v1/vendor-v1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, lines 1064–1106. It explicitly skips zero payloads and uses `@set_dsd_length`, async activation, and `@mov32`. Its recorded upstream commit is `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`. The authoritative `vendor-v1/SOURCE_MANIFEST.json` must also be bound when generating a candidate.

Do not use the Sep9 `message_passing` wrapper: its synchronous header receive and control-terminated zero-size convention are unsuitable for this concurrent state machine. Its 2-by-2 successful test serialized source owners and cannot establish this schedule's liveness.

## Guards, readback, and independent acceptance

Reuse the existing caller's PRECHECK/READY/DONE guards, resized to 12 participants, only at the epoch boundaries. Require equal epoch/width, zero errors, and an exact 12-PE census. No PE enters DONE before its local halo is retired. These paid guards make re-entry explicit; they are **not** a latency model for a production halo. No TSC speed comparison is needed for this qualification.

For every epoch save raw initial/final owner inputs, **all** 15-by-2 compact words on all 12 PEs, compact validity bits, complete static masks/rank/count metadata before and after the session, per-stream post/completion/skip counts, received/sent header histories, local stage/epoch/retirement state, errors, and guard counters. Keep inactive lanes and all padding in the readback. Each incoming vertical source band has at most one packet; retain two RX header slots and at most four TX header slots per PE, with explicit used counts. The host independently reconstructs reciprocal messages and exact counters from the frozen demand fixture, not device-reported masks.

Pass requires all three calls: exact canonical active bits for every demanded entry, every required validity bit set once, poison preserved outside active capacity, unchanged source metadata and owner echoes, exact headers/message/word counts, all posted operations completed, both streams idle, five local stages completed, zero errors, and exact guarded epoch progression 1→2→3. Failed, timed-out, truncated, or unresolved calls remain failures; no within-operation retry or best-epoch selection. A successful final callback without complete readback is not evidence of pass.

Before any native call, run bounded tiny host tests for reciprocal descriptors, DAG acyclicity, send-first/receive-first callback orders, the four-buffer overwrite invariant, local-plus-transit rank scans, all-empty edges, ragged masks/tail bits, malformed headers, stale epochs, and 1→2→1 poison independence. These tests do not substitute for router/queue liveness.

The prospective native operation is one bounded compile, then one bounded SDK session only if source/resource/static checks pass. Suggested ceilings are 600 seconds for compilation and 600 seconds for the three-call runtime, fixed before launch; outer termination/retrieval/ACK must use the existing disconnect-safe controls. No automatic extension. Verify every stored compute image and all requested 12 owner initializers, with the existing 1,024-byte reserve (`static end <= 48,128`). Record source bytes, linked code/task/DSD/data sections and maximum static end; do not infer compiled fit from an array estimate or equate stored-image count with logical PE count.

The known transport-array subtotal is 400 bytes of packets + 96 row bytes + 120 compact bytes = 616 bytes per PE. Bitsets/rank/count metadata add 48 bytes before validity, inputs, state, traces, guards, DSDs, tasks, and linked code. This is a lower-bound inventory, not a fit claim. The matrix and solver state are intentionally absent.

## Pins and interpretation

- Schedule: `../concurrent_halo_feasibility_v1/schedule.py`, SHA-256 `1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79`.
- Bitset draft inspected: `screen.py`, SHA-256 `735a4e676d31ffcc3c85dda3dd3320a1fcb3ad2b2fbcbd6e6920ec82b0ad1354`. The eventual candidate must bind the final admitted screen, not silently retain a draft identity.
- Exact-gather parent manifest: `efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580`; kernel: `81d164775a1293a672397ace31c13d08c3f1ed3672a2a9fd1d5220e5f6f3e76e`.

A pass supports this exact 12-PE fixture, resource allocation, packet format, and three-call lifecycle. It leaves full-scale finite-queue liveness, metadata/code fit with resident CSR, SpMV arithmetic, accepted solver performance, and any benefit over strong allgather alternatives unqualified.
