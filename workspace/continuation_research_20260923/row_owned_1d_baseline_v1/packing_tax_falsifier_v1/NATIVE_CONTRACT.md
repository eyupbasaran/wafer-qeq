# Deferred bounded native interface

Source-readiness window authorized at 15:44 UTC, ending **16:29 UTC, 23 September 2026**. Missing that deadline means preserve drafts and stop native promotion today. Native launch additionally requires the separate 12-PE concurrent-halo qualification to pass. This document authorizes no operation.

Fixed fixture manifest: `254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040`. Exactly 14 cases in manifest order: geometric owners430/235/254/223 and random574/807/760, each RHS1 then RHS2. The random maximum-work and maximum-capacity selectors chose the same owner574. The maximum selected compact capacity is1,276 entries. All seven selected owner traces have6,120 membership positions in the current separate-scatter/forward implementation; this is a work count, not measured cycles.

## Storage and entry protocol

One PE, one binary and one SDK session. Exactly25 entry calls per case: `begin_case` once, then `step_band`24 times in the fixture's near-to-far band order. Total350 planned calls; no repeat or retry after failure. No NoC or collectives are exercised by this microkernel.

The host streams one received packet at a time. On-chip arrays are bounded to: row input240u32, incoming241u32, two TX buffers241u32 each, compact2,552u32, validity40u32, local masks100u32, farther masks104u32, rank prefix26u32, incoming counts25u32, outgoing counts26u32, and fixed configuration/status/clock arrays. The host deliberately widens saved u16 rank/count fields: rank storage increases52 bytes and count storage102 bytes. The complete25-band input archive and26-band output archive remain on the host. They are never simultaneously allocated on the PE. This is approximately15KiB of declared arrays before code/DSDs/tasks/alignment; the compiler must establish the48,128-byte reserved fit gate. This MAX_RHS2 stride-two microkernel does not qualify the separately sized RHS1 production proxy, the already-failing larger RHS2 proxy, or resident paired-solver fit.

`begin_case` requires the next case ID and matching owner/RHS/epoch/capacity; it authenticates all descriptors, rank/count consistency, four-word mask tails and active row-input regularity. Reset compact, validity and TX padding outside the timed segments. Then measure own-band scatter and the two initial directional packs as three separate synchronous segments. An empty initial packet remains poison. Read all three segment clocks, both complete241-word TX buffers, complete row/metadata echoes, and status before another entry.

For each `step_band`, upload the next immutable241-word input packet and a configuration containing the exact required band/step. Require strict step order and unchanged case identity. Reset both TX buffers outside the timed segment. Measure the current checked `scatter_packet` followed by checked `pack_forward`; the timed functions retain header, cursor, rank, slot, duplicate-validity and forward-count checks. Empty receive/forward paths remain explicit. Every step reads the full input packet echo, full TX packet, raw clock words and status before buffer reuse. The unused second TX stays poison and is read to prove that boundary.

After the24th band, read the entire2,552-word compact array,40-word validity bitmap and all input metadata/row echoes. Require all demanded slots exactly once, exact inactive/tail poison, every expected initial and forwarded packet, all26 rank boundaries and unchanged metadata. The host reconstructs these against the local-only fixture oracle; no expected compact/forward outputs go to the device. A failed entry stops the remaining session and preserves partial evidence. Subsequent cases reset only after the previous full capture passes.

## Timing and interpretation

Only the synchronous local array-processing segments are timed. Host calls/readback, packet availability, metadata validation, resets, NoC, horizontal copy, callbacks/guards, arithmetic and solver work are outside those segments. Their exclusion is explicit and prevents reporting a whole-halo cost. The native source will expose metadata-validation and reset timing separately if straightforward; otherwise those costs remain unpriced, never assumed zero.

All TSC values are retained as raw MEMCPY16 wire words, with the qualified low16 decoding convention. No cross-PE clock alignment exists because this is one PE. Within each owner case the segment sums describe paid serial local work. Timer overhead remains included unless separately measured. No statistical speedup is claimed from one case observation.

`DENSE_BASELINE.json` pins the accepted RHS1 profile, source and same-owner `local_durations[y,x,3]` interval from after insertion/before gather to gather-completion entry. The31,663-cycle median from the old profile is not a global interval or automatic speed target. RHS2 has no matched timing comparator and remains descriptive. Isolated packing is not a formal integrated-kernel lower bound, nor does compact value storage guarantee full-solver fit.

Future compiler bound600s/two workers; future SDK bound600s, with the existing independent publication/custody bounds and19:00UTC hard deadline. Root controls all actual generation/admission/launch. No native action before source review, compiler receipt/ACK, full initializer/input checks and halo-qualification admission.
