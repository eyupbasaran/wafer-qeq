# Full-width sparse-packet packing falsifier

Prospective source/input preparation only. No CSL candidate, compiler, SDK, network, matrix product or solver is created by this folder. The existing 12-PE transport qualification remains a prerequisite for any later native experiment. Root reviews this plan and the input/oracle code before any fixture preparation or native source construction.

## Question and fixed selection

Does the proposed scalar bitset implementation spend enough local work processing packets to erase its apparent traffic advantage at the actual 40-by-25 geometry? A pass permits further investigation; it cannot qualify a complete halo, compiled solver capacity or speedup.

Use exactly the saved `geometric_rcb` and `current_random` mappings, in that order. No new permutation. Each has 1,000 owners, three entries/owner, 25 source bands, and 120 positions represented by four u32 mask words. Authenticate the complete original mapping result, independent structural audit and both table archives before selection.

Select up to four owners per mapping, using only saved metadata and lowest owner ID for ties:

1. Maximum `(membership_positions_scanned, entries_copied)` lexicographically. No cycle weight is fitted. Counts cover own-band scatter, two initial packs, every nonempty incoming scatter and every nonempty forwarding pack, including the separate scatter and forwarding scans of the current source.
2. Maximum compact-slot capacity.
3. Maximum incident directed-link word load at RHS2, including headers and the unchanged horizontal exchange. This is a load criterion, not a latency estimate.
4. Lower median owner in the ascending `(scan_count, copy_count, owner_id)` ordering.

Deduplicate in rule order but retain all selecting labels. The selection is shared by both widths. Execute every selected trace at RHS1 then RHS2, preserving MAX_RHS2 storage stride in both. There are at most 16 cases; none may be dropped because its timing or output is unfavorable. Their numbered epochs are distinct. No RLE or alternative packing implementation is included.

## Input and expected outputs

Synthetic finite-normal words, positive/negative zero and inactive poison are deterministic functions of epoch, original owner-coordinate global entry and lane. They are transport tokens, not chemistry or a solver vector. Input echoes retain zero signs. Owner canonicalization changes either zero sign to positive zero before constructing received packets. Both inactive lanes and unused packet/compact storage retain `0xdeadbeef`.

Freeze input metadata and input packets separately from a host-only oracle archive. For each case retain its complete 120-by-2 own-row buffer, all 25 received packet slots, source-band masks/ranks/counts, expected complete compact array, validity bitmap and every initial/forwarded packet. Source bands are visited in the existing near-to-far stage order, lower band then upper band in each stage. No network arrival timing is assumed. A direct set/index oracle and a separate scalar four-word bit scan must agree exactly before a fixture can be admitted.

The oracle is never part of a future remote payload. Source tables, selection rules, all selected IDs, input/oracle hashes and software versions must be recorded before native code or timing exists. Existing artifacts remain unchanged; preparation writes one fresh no-clobber directory and rehashes all inputs/sources afterward.

## Prospective native timing boundary, not yet implemented

The proposed later microkernel measures **local packet-processing segments only**: own-band compact scatter, initial outgoing packing, and each received packet's compact scatter plus forward packing. All current header, mask/rank, bound, duplicate-validity and final-count checks remain. Local packet payloads are available before each segment, so router waits, communication, metadata upload and token preparation are excluded. Active-width wire packets remain dense while row/compact storage uses stride two. Report each segment and their sequential per-owner total. Preserve raw clock words and exact outputs.

Time checking the immutable descriptors and input tokens separately; do not silently remove those costs from a future production comparison. Separate timer-read overhead from implementation cost if measured; otherwise label the measured totals instrumented. Summing sequential segments for the SAME owner is valid. Summing maxima from different owners, comparing unrelated timestamp offsets, or treating a per-PE median as a global completion time is invalid.

This isolated cost is an optimistic model of the future local path. It is not a formal lower bound unless instruction/call/lifetime equivalence to the integrated binary is established. It excludes horizontal communication/copies, NoC waits, progress callbacks, PRECHECK/READY/DONE, matrix validation/arithmetic and solver state. A small compiled microkernel cannot prove that the full resident program fits.

## Decision and hard stops

Freeze a 45-minute source-readiness budget after authorization and a later SDK cap of 600 seconds, with no retry or automatic extension. Missing readiness, any packet/header/rank/validity/poison mismatch, overflow, unresolved process custody or truncated evidence stops promotion. These are infrastructure/correctness outcomes, never numerical failures.

No break-even cycle number is invented here. Before native launch, a separate reviewed timing contract must authenticate a comparable dense-copy interval and explain its endpoints. If no comparable interval exists, report local cycles only and leave the speed decision unresolved. For triage, local packing at or above that interval rejects a speed-first port of this scalar implementation today; at or above half that interval, defer the full port because less than half remains for the omitted work. These are engineering allocation rules, not proofs of whole-halo performance. A small packing cost is necessary evidence for continuing, not a sufficient speedup condition.

RLE remains unimplemented: the existing 554-byte maximum joint-action sensitivity excludes offsets, initial packing, alignment, code and descriptor execution. Do not replace the complete linked-memory gate with it. The potentially publishable missing element is a validated memory/critical-path cost model predicting an actual mapping/encoding crossover on independent complete problems, versus competent dense-copy and distributed-row baselines. Existing traffic reductions and this microbenchmark alone do not establish that contribution.
