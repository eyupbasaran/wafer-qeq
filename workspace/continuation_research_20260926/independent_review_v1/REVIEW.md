# Independent complete-operator design review

26 September 2026. Read-only review of the preserved sources and evidence. No
SSH, compilation, simulator invocation, source change, or new performance result.
This review concerns the prospective frame-997, geometric, one-RHS, 40-by-25
complete operator. It does not admit an uninspected generated candidate.

## Decision

Integrate the existing staged halo with one-RHS storage, rather than introduce a
new routing protocol. Its 39 horizontal and 24 vertical stages already have a
qualified small-scale state machine. The consequential test is all 3,000 output
rows, including matrix work, admission, copies, retirement, and completion.
The existing 12-PE qualification does not prove 1,000-PE queue liveness.

The source foundations are compatible if descriptor copies only borrow DSR2
before either stream is armed or after **both** streams retire. This is the most
important integration invariant: the packing microkernel and asynchronous TX
both use destination/source1 DSR2. Moving local scatter into a receive callback
while TX is still active would violate it. Keep TX UT2 and explicit RX UT4,
separate RX DSR3, and reload every DSR view after a phase change.

## Actual capacities, not the selected-fixture capacities

The complete saved geometry metadata has the following distinct maxima:

| Allocation | Uniform geometry capacity | Payload bytes |
|---|---:|---:|
| CSR values plus u16 columns | 1,327 nonzeros per owner | 7,962 |
| Compact active vector | 681 FP32 words | 2,724 |
| Compact arrival bitmap | 22 u32 words | 88 |
| Descriptor records | 203 records of 3 u16 | 1,218 |
| Descriptor offsets | 54 u16 | 108 |
| Local and farther masks | 100 + 104 u32 | 816 |
| Rank, incoming and outgoing counts, as microkernel u32 arrays | 26 + 25 + 26 u32 | 308 |
| Physical row buffer | 120 u32 | 480 |
| Two TX and two RX packets | 4 times 121 u32 | 1,936 |

These selected arrays total 15,640 bytes, before row pointers, inputs, outputs,
headers, status, clocks, lifecycle, DSD/task state, allreduce, memcpy and code.
This is an inventory, not a linked-fit estimate. Compact maximum is owner 235;
descriptor maximum is owner 565. They need not coincide with maximum linked PE.

The earlier 14-case fixture used 1,276 compact slots and 834 descriptor records
because it mixed geometric and random cases. Those are different capacities,
and neither should silently define this geometric binary. Merely running RHS1
with MAX_RHS2 stride-two arrays does not obtain the memory figures above.

Require actual static-end evidence for every linked compute PE, including
alignment, with the existing 48,128-byte limit. Report compute images separately
from SDK helper images. A standalone operator fit does not prove resident-solver
fit; the latter needs its own complete linked inventory.

## Scale-up and correctness hazards

- Replace the qualifier's 12-bit masks with four u32 words over 120 positions;
  require the high eight bits of each final mask word to be zero. Expand bitmap
  handling past a single word. Do not use a shift by the whole compact capacity.
- Preserve distinct initial upward/downward subsets. The extra own-source-band
  index changes from 3 to 25. Initial and forwarded groups remain different.
- Vertical counts are at most 120 and source rows at most 24. Validate the
  existing packed header fields explicitly. Received data must never determine
  the receive extent; authenticated expected counts do.
- Pack both next TX buffers before either RX is rearmed. Otherwise a faster
  neighbor can overwrite transit data still needed for forwarding.
- Empty edges skip both endpoints and never create a zero-length fabric DSD.
  Completion counts must distinguish a skipped task activation from an actual
  fabric completion.
- Keep input/error consensus before data consumption, complete epoch coverage,
  safe buffer retirement, output finiteness, and sticky session errors. Resetting
  per-call diagnostics must not erase a previous failure. Require setup once
  and exact subsequent epochs 1 then 2.
- CSR compact addresses must correspond to original geometric global columns
  without changing term order. Reordering H preserves real arithmetic but can
  change rounded row sums. Recompute host oracle products in the geometric CSR
  order; permuting the old random-layout output is not a bitwise oracle.

## Matched safety lifecycle

Freeze the lifecycle before execution. Matrix and descriptor semantic checks
may be setup-only only while those exact bytes and their interpretation remain
immutable, with no host DMA or aliased device write between products. A later
matrix/frame update revokes that setup qualification. Read back immutable state
before and after the two changing vectors and bind it to the compiled source.

Changing-vector validation, epoch agreement, complete current coverage, buffer
retirement and arithmetic checks remain per call. If the contract changes from
checking every replica to checking origins and exact copying, make that change
explicit and apply an equivalent contract to both arms. A deterministic
no-bit-corruption simulator contract is different from detection of arbitrary
post-validation memory faults; successful finite-value scans do not establish
the latter either.

Do not treat every repeated static check in an exploratory prototype as a
necessary production requirement. Its removal can be correct under a stated
immutable inspector/executor contract, but setup must remain paid and the same
logic must be applied to dense and sparse arms. Such hoisting is not novelty.

## Prospective decision gates

1. **Admission:** authenticated same matrix, mapping, vectors q55 then q48,
   arithmetic and source scope; full all-owner linked fit; fixed runtime bound.
2. **Correctness:** both complete products on all owners, all 3,000 output words
   per vector exactly match the independent rounded oracle and the other arm;
   full metadata/input readbacks, exact epochs, zero sticky errors, complete
   posted/retired counts, unchanged static state, and accepted native custody.
   Missing or truncated readbacks are not passes.
3. **Measurement:** record setup, each complete H, and paid setup plus both H.
   A single root bracket around a common start broadcast through final consensus
   is a clear critical-path measure. If separate host-invoked entries are used,
   sum their **complete** bracketed intervals and label this as summed resident
   entry cost, excluding intervening host gaps. Summing different PEs' maxima
   for subsegments is not an observed whole-program elapsed interval.
4. **Two-use speed support:** require lower paid setup-plus-two-complete-H cost
   with all correctness and capacity gates passing. Faster copying alone, fewer
   link words, a lower payload count, or lower scatter time cannot satisfy this.
   Report each complete H separately so a cost transfer cannot be hidden.

There is an important limitation to the old two-use veto: two products are an
integration falsifier, not a representative QEq reuse count. If complete H is
faster but setup plus two H is slower, the supported conclusion is a negative
two-use result. An estimated reuse break-even is only a hypothesis for a new,
prospectively frozen test or a complete solve. It is not grounds to claim a win,
nor proof that every longer solver invocation must lose. If complete H itself
does not improve, faster inner packing provides no such amortization argument.

## Alternatives and research significance

Changing topology again before this test would add queue/state-machine risk
without resolving the measured packing/validation problem. A natural SDK-style
row-arithmetic implementation is a useful subsequent comparator: the present
explicit scalar DSR helpers are a correctness reference, not an established
efficient baseline. Keep arithmetic identical for this communication isolation;
then test a competent arithmetic implementation in both arms if the mechanism
is promising. A slow arithmetic baseline can dilute a communication win or
obscure a bottleneck, so the result must remain implementation-specific.

The strongest next step after a qualified complete operator is an independently
accepted full 3,000-row solve, with complete costs and memory. Even a positive
operator result is not a publication-ready contribution. Reordering, sparse
communication, setup reuse and descriptor copies are established techniques;
the eventual contribution needs demonstrated useful behavior under actual
capacity and performance constraints, with competent comparators and genuinely
new structures beyond the used development trajectory.

## Sources inspected

Paths below are relative to `continuation_research_20260923/row_owned_1d_baseline_v1`.

- `concurrent_halo_native_v3/review-v1/source/kernel.csl`, SHA-256
  `b74c1111a9b97a068ffb7cca872882eb0c2c65a07dbbb2c9918fa4334dfaaf67`.
  Explicit RX UT4 is at line 211; packing/stage retirement is at lines 299–344.
- `packing_tax_falsifier_v1/candidate-descriptor-v1/source/kernel.csl`, SHA-256
  `73e3c2023d5e7566a384d05ee7c93b88aaf3bffb425162b90c9479b088f4dd62`.
  Descriptor validation begins at line 111; DSR copy and group bounds at 160–172.
- `all_owner_descriptor_metadata_v1/result-v1/result.json`, SHA-256
  `121c3dc26d79eea347696247347055a1f8028cc9d9c92d751b522f3be70d2ebf`.
  The maxima above were independently extracted from all 1,000 geometry owners.
- `mapping_bitset_screen_v1/result-v1/result.json`: geometry CAP 1,327 and
  compact capacity 681 agree with the descriptor evidence.
- `exact_gather_operator_v1/candidate-v1/source/kernel.csl`: original complete
  3,000-row baseline, including static CSR and dynamic replica checks.
- `VALIDATION_LIFECYCLE_REVIEW_1853UTC.md` and `../REDTEAM_1845UTC.md`:
  useful prior scope checks; the two-use interpretation is refined above.

## Draft ABI improvement during this review

The source and harness owners agreed to add `root_time: u16[6]` on root (39,24).
It begins in the initial BOOT reduction's root-before-broadcast callback, before
any PE starts setup, and ends in the final epoch-2 DONE root-before-broadcast
callback, after every PE has completed row work. This resolves the unmeasured
local-entry skew for the paid work bracket. It includes initial broadcast, setup,
both H operations and intervening agreements, plus the final reduction; it
excludes the initial BOOT reduction and terminal broadcast delivery tail. That
precise boundary is not host-entry latency or complete final broadcast latency.
The generated source still requires verification of these hook placements.

`cost_summary.py` independently decodes the local ten-timestamp ABI and this
root bracket, handles a single 48-bit wrap, rejects reversed/ambiguous intervals,
and distinguishes sum-of-phase-maxima from max-of-complete-local-spans. Its
comparison labels cannot establish native correctness, linked fit or custody.
The common paid bracket is the direct prospective two-use cost gate; local spans
remain diagnostics. The helper declines to infer a general reuse break-even from
just two different-vector observations.
