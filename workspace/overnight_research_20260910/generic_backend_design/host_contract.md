# Compact generic paired-SpMV host/device contract

Design proposal, 10 September 2026. No new compilation, simulator execution, solver, physical trajectory, or performance result is claimed here. The numerical inventory is compared with the previously audited full-solver memory model; that model is a conservative budget reference, not an implemented PCG solver.

## Fixed scope and indexing

Keep three owned rows per PE and two complete FP32 RHS values per vector element. A matrix row and its vector element have the same owner. For the exact water3000 case, N=3000 and P=1000. A rectangular placement must satisfy width*height=P; owner=x+width*y. No replicated P-by-three peer-slot table is needed.

The saved permutation maps **ownership-permuted row index to original source row**. CSR columns and halo lists use that ownership-permuted index space. Sort each halo's distinct remote columns by ownership-permuted index, never by original atom ID. This makes the selected one-to-three words from any remote owner a single contiguous halo interval, even for non-contiguous strength-greedy groups. Owned slots are0,1,2; halo slots follow. Diagonal and all bidirectional source CSR entries remain present.

## All transfers remain 32-bit

Use explicit packed-u16 arrays stored and transferred as u32. Element2k occupies bits0–15 and element2k+1 bits16–31. An odd final lane uses sentinel65535 unless a different padding value is specified. This obtains the prior aligned-u16 storage size without introducing an unqualified MEMCPY_16BIT path. Index arithmetic widens to u32 before multiplication/addition. Coefficients and vector values use their unchanged FP32 bit patterns in u32 transfer buffers.

The existing packet remains three u32 words per entry: `(epoch<<16)|destination_combined_slot`, s bits, t bits. With three rows per owner, each peer batch contains one to three entries, hence at most nine application words. Retain separate nine-word TX/RX buffers. Epochs do not wrap in a run; drain traffic before resetting epoch state.

## Per-PE resident arrays

Let n be numerical CSR entries including the diagonal, h unique remote words, d outgoing scalar subscriptions, o outgoing peers, i incoming peers, and F=2ceil(log2P).

| Array | Logical length and bytes | Use |
|---|---|---|
| `csr_value_bits` | n u32,4n | FP32 coefficients shared by both RHS. |
| `csr_slot_packed` | ceil(n/2) u32,align4(2n) | Owned-plus-halo input index per CSR entry. |
| `csr_rowptr` | four u32,16 | Exact row ends; ignore padding beyond n. |
| `send_peer_packed` | o u16,align4(2o) | Destination owner for each peer group. |
| `send_group_ptr` | o+1 u32,4(o+1) | Prefix offsets into outgoing subscriptions. |
| `send_entry` | d u32,4d | Low16=source-local row; high16=destination combined slot. |
| `send_phase_ptr` | F+1 u32,4(F+1) | Peer groups sorted by phase, then destination; contiguous groups per phase. |
| `recv_group_owner_packed` | i u16,align4(2i) | Remote owner associated with each halo interval. |
| `recv_group_start_packed` | i+1 u16,align4(2(i+1)) | Prefix offsets in the halo-only array, terminal value h. |
| `recv_phase_batches` | F u32,4F | Expected physical receive count for each phase. |
| `recv_group_seen` | ceil(i/32) u32 | One bit per incoming peer, cleared per epoch. |
| `halo_seen` | ceil(h/32) u32 | Existing per-word arrival validation. |
| `staged_bits` | 2(3+h) u32 | Paired owned values followed by paired halo values. |
| TX and RX | nine u32 each,72 total | No reuse before completion; poison RX before every message. |

The receive arrays form a compact source map. Binary-search the first tag's halo offset in `recv_group_start`, then read its owner and interval length. This avoids an additional h-entry source-owner array and a P-entry reverse lookup. The memory saving relies on the explicit sorted ownership-index halo normalization above.

Each sender's entries within one peer group must be ordered by increasing source-local row. Because the receiving halo is sorted in ownership-index space, these entries must target the receiver's entire contiguous source interval, in increasing slot order. The host validates this reciprocal relation before packaging.

## Receive and phase rules

For an edge source→destination, choose `phase=2*ctz(source XOR destination)+source_bit`. Sources and sinks are disjoint within one phase. Do not infer a speedup from the logarithmic phase count.

For each receive, guard the first tag's epoch and slot range before any array access. Find its receive interval; require that interval's owner belongs to this phase, has not already arrived this epoch, and has expected length1–3. Validate all tags, their exact consecutive interval slots, unchanged full FP32 payloads where an external reference exists, and the poisoned unused RX tail. Mark source/slot bits only for accepted entries. Count physical messages separately from valid batches; drain the predetermined physical count even after an error, then report failure at the collective boundary. A malformed tag must never skip the remaining receives.

After all F phases, require complete peer and halo bitmaps and zero errors. Every PE participates in every phase collective, including idle PEs. The lack of local send/receive role cycles is a protocol invariant, not a proof of unrestricted fabric progress.

## Memory accounting changes

The prior peer-major model already counts CSR, paired solver states, the retained halo, one triangular preconditioner, halo bitmap, outgoing peer descriptors, and72 bytes of TX/RX buffers. It **omits** the compact receive interval/source map, peer bitmap, and explicit bitcut phase arrays proposed here.

For a saved owner record, add:

`align4(2i) + align4(2(i+1)) + 4ceil(i/32) + 4(F+1) + 4F`.

Replace the two separately aligned outgoing u16 subscription arrays with `send_entry[d]`: delta `4d - 2align4(2d)`, a saving of0 or4 bytes. Keep the peer-ID array and u32 peer-pointer array already counted.

For conservative qualification accounting, add128 explicit bytes for new configuration/phase/error scalars on top of the old unproven512-byte arena; do not silently claim they alias it. Add four one-epoch paired local output vectors,32r=96 bytes, when returning local/remote/combined/original-order diagnostics. A future production solve may reuse or omit diagnostic arrays only after proving actual lifetimes. Do not retain all-epoch packet, arrival, or phase traces at scale. Return final arrays and compact counters, with a host-side epoch loop if multiple epochs are required.

Compute each owner's joint total and then the peak. A common-size binary instead uses **all declared global capacities**, including maximum incoming-peer count, before summing. Capacity padding cannot be omitted because a different owner attains each maximum. Code, library state, stack/spills, layout gaps, and resource conflicts remain separate compile/runtime gates. The tiny executable's measured text/section sizes do not certify the generic program or the1000-PE case.

## First scale-correctness case

Recommended first non-toy target: the principal submatrix on the first192 original source rows, identity ownership, three rows per PE on an8-by-8 rectangle. Preserve each selected row's diagonal and all selected-selected source entries exactly; omit all outside columns explicitly. Freeze that192-row list before inspecting outcomes. This gives64 owners and12 bitcut phases, exercises sparse peer descriptors and receive intervals beyond four owners, and keeps compilation/debugging bounded.

This is an **induced-matrix algebra diagnostic**. It is not an independently exported192-atom QEq system, a molecular fragment calculation, a source-engine charge solution, or evidence about a physical water trajectory. Its SpMV reference is H[I,I]x[I]; it must not be compared with the full Hx restricted to I. No SPD or chemical generality claim is required to qualify paired SpMV.

First verify both original-order and split-order FP32 results using the same fixed arithmetic contract and cancellation-safe bounds. Confirm active communication on every intended bit level before launch; if the chosen induced graph lacks coverage, report the gap rather than silently changing the row set. A separate synthetic boundary-index fixture can test packed values near65535 and non-power-of-two owner arithmetic without altering the physical-source diagnostic.

After that bounded case, evaluate the exact full3000-row/1000-owner fixture under this same ABI. Only that full matrix reuses the earlier exact-source qualification. Start with a single paired SpMV epoch and compact diagnostics; a full PCG/charge result is a later, distinct gate.

## Final first-operation ABI addendum

The agreed first generic operation uses ONE epoch, uniform global capacities, and the source rows0..191 on8x8PEs. The independently checked source principal slice has7180 nonzeros. Capacities are K_MAX180, H_MAX102, SEND_GROUP_MAX40, SEND_ENTRY_MAX75, and RECV_GROUP_MAX40. The exact generated fixture is in `generic_spmv_v1/host/evidence-v1/fixture.json`, SHA256 `f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766`.

Add H2D `config[5]=[nnz,h,send_groups,send_entries,recv_groups]`, `epoch[1]`, and `owned_bits[6]`. Inactive u32 send-pointer entries are zero; inactive send-entry words are0xffffffff; inactive packed-u16 lanes are65535; unused coefficient bits are zero. The first fixed input pair is s[g]=1+g/256 and t[g]=(-1)^g*(2+((37g)mod257)/128), for g0..191, each exactly representable in FP32.

Return final `staged_bits[2*(3+H_MAX)]`, four six-element FP32 histories, `status[8]`, `error_history[8]`, `spmv_counts[3]`, `phase_counters[4F]`, `config_result[3]`, `final_collective[3]`, `halo_seen[ceil(H_MAX/32)]` and `recv_group_seen[ceil(RECV_GROUP_MAX/32)]`. Phase counters are role, completed sends, physical receives and accepted groups; status is completion,epoch,phase,send batches,receive batches,sent entries,accepted entries,totalerrors.

These named H2D/D2H arrays plus separate nine-word TX/RX buffers total3276 bytes per PE at the agreed capacities. Additional arithmetic scratch, scalar state, imported-library storage, code and stack are outside that number. The final full-water budget is `budget-v2/result.json`; it adds the subsequently agreed compact phase counters, collective results, entry counters and separate owned-input pair to preserved `budget-v1`. Uniform cold full-solver-plus-diagnostic enumerated storage is25488 bytes for identity,23476 for Morton and22124 for strength grouping. These are uncompiled budgets, not fit certificates.
