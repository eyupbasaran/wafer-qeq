# Canonical complete-row Kahan Hq: stationary 8x8 proposal

11 September 2026. Specification only. This document proposes an Hq transport and
arithmetic stage for a future complete accurate checkpoint. No CSL has been
implemented for this proposal, and it has not been compiled or simulated. Host
block-carry replay, if completed, is separate evidence; no result is assumed here.

## Scope and numerical contract

Keep the existing native192 mapping exactly: PE `(x,y)` stores represented matrix
rows `24*y .. 24*y+23` and columns `24*x .. 24*x+23`, on an 8x8 rectangle. Matrix
blocks stay stationary. Keep capacities max_local_nnz=200, max local nonzero
columns/rows=24, local input/output lengths=3. Final row-owned vector entries at
PE `(x,y)` are `24*y+3*x .. +2`; the native input ownership before column exchange
is `24*x+3*y .. +2`. Do not silently switch to a one-dimensional matrix layout,
replicate the complete matrix, or install a complete q[192] vector on every PE.

The target arithmetic is `linear_q_v1/candidate/kahan_model.py`: for each canonical
CSR row, start FP32 sum and correction at positive zero; visit represented
nonzeros in increasing global column order; perform these separately rounded
operations for every entry:

```
product    = round32(H[row,col] * q[col])
adjusted   = round32(product - correction)
updated    = round32(sum + adjusted)
correction = round32(round32(updated - sum) - adjusted)
sum        = updated
```

Return `sum`, not `sum+correction`. Each represented nonzero costs one multiply
and four add/subtract operations. Do not replace these with fused operations,
block-local Kahan summaries, directional Neumaier partials, or a reduction of
rounded block sums. Missing entries do not cause zero-add operations. Empty
block-row contributions preserve both state words unchanged. Native rounding,
subnormal, overflow and signed-zero behavior still need explicit qualification;
a source or host replay alone does not establish them.

The existing CSC-like stationary block encoding can preserve the CSR order
without a new matrix copy. Iterate `mat_col_idx_buf` in ascending local column
order, and each column's stored entries. The dense row offset is
`y_rows_init_buf[mat_rows_buf[position]]`: `mat_rows_buf` is a compressed row-list
index, not necessarily the dense 0..23 row offset. The fixture must verify sorted
unique local columns, canonical unique matrix coordinates, entry bounds and
this compressed-row decoding. Rows may interleave within a column: each row's
own product sequence remains globally column ordered when blocks execute x=0..7.

## Smallest first-safe stage schedule

The first port deliberately does not overlap asynchronous q arrivals with Kahan
arithmetic. It has eight sequential block-compute stages per row band. Eight row
bands run concurrently, but no later column may compute before receiving the
previous column's complete sum/correction state. This is a different dependency
depth from the previous independent directional-partial algorithm. Neither its
latency nor a speedup is established by this proposal.

### 1. Preserve row-to-native input ownership conversion

After the checkpoint's two charge projections, use the existing tagged square
transpose between `(x,y)` and `(y,x)`. Retain its two predetermined off-diagonal
send/receive phases and diagonal local copies. This transfers only each PE's
three owned q words. There are 56 off-diagonal application messages, each four
u32 words including the existing epoch/owner tag, plus eight diagonal copies.
Message-passing internal headers and routed hop counts are additional and are
not inferred from this application count.

Do not launch the transpose on stale host row_input_bits: in a full checkpoint,
its payload is the freshly twice-projected resident charge. The current
primitive fixture and a future full checkpoint have different input semantics.

### 2. Gather the column-local q block using the native vertical trains

Retain north/south routes, fixed three-word chunks and source-order counters.
Replace their directional numerical accumulation with copies into a new
`q_column[24]` buffer. Copy this PE's own chunk into slots `3*y .. 3*y+2`; copy
remote chunks into their fixed slots inferred from the existing train indices.
An eight-bit seen mask checks that the local chunk and seven remote chunks are
committed once each. Poison the buffer and clear the mask at every invocation.

The two streams may arrive interleaved and in different orders: this affects
only copying, not arithmetic. `q_column` retains one 24-column block per PE,
replicated within that column as required by the original 2-D computation. It
is not a globally replicated q vector. The existing double-buffer receive
lifetimes must still be honored before reusing or releasing a receive buffer.

Across the grid, the unchanged payload pattern has 112 injected three-word
chunks and 448 received chunks, hence 1,344 payload word-hops. These figures
exclude the existing switch-advance/reset controls. They distinguish source
injection count from replicated delivery/hop count and must not be summed as
if they were independent payload messages.

### 3. Establish a resource-safe Q_READY boundary

Require the full seen mask, completed local copy, both receive/consume paths,
and both **physical reset-send completions** before entering a common Q_READY
collective. The existing `is_tx_north_done`/`is_tx_south_done` request flags alone
are insufficient. The prior native source already distinguishes the later
`is_tx_north_reset_complete`/`is_tx_south_reset_complete` callbacks.

Q_READY aggregates preparation errors and prevents vertical traffic from
overlapping the horizontal use of shared DSRs. It is an additional protocol
collective in this first-safe port. It is **not** one of the complete
checkpoint's five mathematical reduction phases. Its cost, along with transpose
and error-aggregation barriers, belongs in a complete latency account.

A common failed Q_READY may suppress the entire carry stage through a uniform
failure path. After carry traffic begins, a local error must not independently
skip a receive/send expected by a neighbor. Record sticky errors, retain raw
observations and follow the predetermined bounded transport schedule; define
that failure path before implementing it.

### 4. Carry complete-row Kahan state east

Use a fixed 49-u32-word packet: one tag, 24 FP32 sum words, then 24 FP32 correction
words. For each row band, x=0 initializes the state to positive zero and processes
its block. It then sends to x=1. Every subsequent PE receives the complete
packet, validates its tag, processes its block in ascending local column order,
and forwards the updated state. At x=7, the state covers the complete rows.

A proposed explicit tag is `epoch<<16 | kind<<12 | y<<8 | sender_x`, with all
otherwise unused bits zero; kind1 means east carry and kind2 means west result.
Require the exact expected tag, with sender x-1 on carry reception. Epoch is
1..65535 and all coordinate fields are bounded by the 8x8 specialization.

There are seven adjacent east sends per row band, 56 across the grid: 2,688
state-payload words plus 56 tags, or 2,744 application words on adjacent links.
No products or matrix entries are transmitted. At most 200 local products are
processed after each carry reception under the frozen capacity contract.

### 5. Return row-owned results west

At x=7, use a fixed 25-word packet: tag plus the 24 final sum words. Correction
is not added to the sum and need not be sent west. Each PE extracts its owned
three rows `3*x .. 3*x+2`; if x>0, it forwards the same final sum words west after
updating only the tag. A west receiver expects sender x+1 and kind2. PE x=7
extracts locally before the first send; x=0 completes without a west send.

This adds 56 adjacent west sends: 1,344 final-sum payload words plus 56 tags,
or 1,400 application words on adjacent links. Together, east carry and west
return use 112 adjacent messages and 4,144 application words. These are not a
whole-checkpoint wire-traffic or collective-count estimate.

## Buffer lifetime and asynchronous completion rules

One 49-word carry buffer per PE is sufficient with these strict rules:

1. For x>0, arm exactly one east carry receive. Do not read or modify its packet
   until the receive callback completes. For x=0, initialize instead.
2. Perform local arithmetic only after both Q_READY completion and carry-ready
   state. Arithmetic itself is synchronous and launches no communication.
3. Before east transmission, optionally copy the 48 post-block state words to
   a separate observation array. Keep the send buffer immutable until its
   east-send callback has completed.
4. For x<7, **only that east-send completion** permits arming a west receive into
   the same buffer. Sending all data physically and receiving its callback are
   distinct events. A downstream west sender may start earlier; fabric
   backpressure must hold it until the receiver is armed.
5. After west receive completion, extract the three owned result words before
   forwarding. Do not overwrite the packet or return native completion while
   its west send is still active. No second receive overlaps that send.

The first-safe version uses no speculative product buffering and no busy
re-activation loop waiting for a missing carry. State advances from explicit
completion events. The last east receiver may begin its return while the
previous PE's east-send callback is pending; rule4 is the necessary protection
against same-buffer read/write overlap. The west packet overwrites only the tag
and first 24 state words; the remaining correction storage is stale and must not
be interpreted as a returned correction array.

Per-PE expected transport counts are east_receive=(x>0), east_send=(x<7),
west_receive=(x<7), west_send=(x>0), one local block computation and three owned
output commits. Numeric errors do not excuse missing completion counters.
The next full-checkpoint stage starts through a documented local/native-complete
callback only after this PE's required transports have physically completed.
Any additional global Hq/error boundary must be included explicitly in protocol
accounting, not hidden in the five mathematical phases.

## Candidate resource ownership

Extend the existing native module's phase dispatch or make one fresh derivative
with the same bindings. Do not import a second module that binds the same task
IDs. Ordinary and accurate paths must be mutually exclusive on each PE. The
following is a source-level assignment proposal, not a verified emitted-resource
allocation or fit claim.

| Role | Existing resources to retain/reuse | Existing local tasks |
| --- | --- | --- |
| Native initialization | Original native module | 10 |
| Vertical receive/copy/consume | IQ4: src1 DSR4/dest DSR6; IQ5: src1 DSR1/dest DSR5 | 11,12,15,16,24,25,26 |
| Vertical sends | OQ2: dest DSR2/src1 DSR3; OQ3: dest DSR3/src1 DSR2 | 13,14 |
| East carry receive | IQ6: src1 DSR6/dest DSR4 | 18 |
| East carry send | OQ5: dest DSR3/src1 DSR2, explicit UT3 | 20 |
| West result receive | IQ7: src1 DSR7/dest DSR1 | 17 |
| West result send | OQ4: dest DSR2/src1 DSR3, explicit UT2 | 19 |
| Common allreduce | color7, IQ3/OQ6, destination/source0/source1 DSR1 | 8,9,22,23 |
| Initial transpose | Existing message-passing bank14, IQ2/OQ7 | Completed-allreduce task22 hook |

Keep native north/south colors1/2. Existing adjacent east sends use color3 for
even source x and color5 for odd source x; west sends use color6 for even source
x and color4 for odd source x. Preserve their parity-dependent receive bindings.
Do not confuse the source's `rx_east_train` color name with the incoming queue
direction: IQ6 receives from the west using that color selection.

Use separate constant-length fabric/memory descriptor views for the 49-word
carry and 25-word return, both with offset-zero storage, avoiding the previously
problematic variable-offset row-payload path. For arithmetic, retain explicit
single-operation rounded helpers or define equivalent synchronous one-element
DSR operations. Their ownership must be assigned and checked against this table;
no new automatic DSR coallocation should be assumed safe merely because the
high-level expressions are scalar. There is no intended overlap between helper
use and any local fabric transfer or active allreduce operation.

Minimum named new payload storage is q_column[24] = 96 bytes plus carry[49] = 196
bytes, totaling 292 bytes per PE. A separate 48-word post-block state observation
adds 192 bytes. Owned Hq[3] is 12 bytes and may use the existing output buffer once
its prior lifetime is over. Scalar helper storage, tags/counters/masks, error
state, full-checkpoint vectors and all retained native buffers remain additional.
Do not treat this payload subtotal as a static image, total SRAM or stack fit.

## Required first qualification and stop conditions

The immediate bounded work is host-only replay of the exact saved matrix block
encoding against canonical complete-row Kahan, using a fixed prospectively
specified input set. The planned s/t/q inputs test the Hq operator; s and t are
auxiliary vectors and do not by themselves represent complete charge-checkpoint
calls. Compare every block-prefix sum/correction and every final owned output,
not only a norm or rounded aggregate. Record the fixture identities and exact
rounding policy; no native arithmetic claim follows from a host-only pass.

Before any future CSL launch, independently review compressed-row decoding,
full column coverage, per-row order, zero initialization, packet tags/counts,
all completion lifetimes, repeated-call poison resets and the Q_READY handoff.
Then qualify compiler resource allocation/static images and separately inventory
generated auxiliary ELFs under their existing structural rules. Physical native
intermediate/output bits must be checked independently if execution is later
authorized. Stop on any unsupported mapping, arithmetic mismatch, resource
failure, duplicate/missing packet, incomplete reset or unproven buffer lifetime.

This design changes native accumulation association relative to the prior
directional Neumaier/ordinary native path. If native global projection/statistic
SUMs also differ from the qualified host NumPy order, retain that as a separate
arithmetic identity and requalify endpoint accuracy before integration. A
complete checkpoint additionally requires the two charge projections, two
fresh-gradient projections, norm/charge/L1 statistics and acceptance rule; an Hq
carry proof alone does not qualify those operations.

Do not infer speedup from fewer logical reductions, smaller payload storage or
the separate reduction-packing primitive. The eight-stage horizontal Kahan
dependency, extra Q_READY boundary, transpose and final ownership return are
paid work. This proposal establishes neither complete-checkpoint latency,
full-water fit, accepted-solve speedup nor an advantage over a reliable pure
auxiliary competing baseline.

Reference source reviewed read-only: `continuation_research_20260910/native192_compensated_v1/source/benchmarks/spmv-hypersparse/src/{layout.csl,kernel.csl,hypersparse_spmv/pe.csl,hypersparse_spmv/layout.csl}`, plus
`continuation_research_20260911/linear_q_v1/candidate/{core.py,kahan_model.py}` and
`continuation_research_20260911/native_reduction_packing_v1/FEASIBILITY.md`.
