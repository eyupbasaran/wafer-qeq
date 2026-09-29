# Source-only numerical review: 50x30 ordinary H and scalar collective

No solver, matrix product, compiler, simulator, remote operation, or capture
audit was run for this review. The bound is conditional on the stated arithmetic
and structural assumptions; it is not an observed numerical result.

## Exact source identities

All paths below are relative to `full-candidate-50x30-v1/source/`.

| Source | SHA-256 |
| --- | --- |
| `kernel.csl` | `d84b5c6adedb8d72224b0d17ed47aa0271d0497ed44cc2e42c0e65f42dcc9657` |
| `hypersparse_spmv/pe.csl` | `fa885f0298b14d43f4750db7f59a30bd7f87c72a222f185b3f30150d52a06d1d` |
| `third_party/cerebras_allreduce/pe.csl` | `9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3` |
| `third_party/cerebras_allreduce/layout.csl` | `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3` |

Both collective source hashes also exactly match the earlier 40x25 ordinary
full-grid source. The collective module is dimension-parameterized; its source
has not changed. Geometry is 50 columns, 30 rows, two vector entries per owner.

## Supported ordinary-H bound: gamma112

For one represented product H_ij*p_j, a conservative maximum rounding depth is:

| Stage | Depth | Native source evidence |
| --- | ---: | --- |
| Product | 1 | `compute_north_fn` line 637; `compute_south_fn` line 670 |
| Local directional accumulation | 60 | Lines 624-675; one unique entry per matrix column in each row, at most 60 columns per block |
| North/south partial merge | 1 | `start_reduce`, line 815 |
| Output-owner accumulation | 50 | Local partial at line 832; incoming partials at lines 925 and 961; horizontal receive counts at lines 1845-1850 |
| Total | 112 | Conservative per-term dependency depth |

The local compute guard at lines 1593-1622 inserts the owner's two-entry vector
chunk once into one directional accumulator. The directional column cursors
advance monotonically over disjoint chunks. Initial accumulator zeros are
explicit at lines 1799-1806. Counting all 60 local additions and all 50 owner
additions conservatively includes additions to initial zero.

After the north/south merge, a block contributes at most one value to a given
output row. A transit PE consumes only rows it owns and forwards the remaining
values without accumulating them. The offset/remaining-length updates appear
at lines 928-936 and 963-970; the horizontal value sends are `mov32` operations
at lines 1431-1462 and 1539-1570. A value can traverse many links without gaining
additional arithmetic depth. The output owner receives at most one partial from
each of 50 matrix column blocks, including its own block. Legal interleavings
between east/west arrivals can change rounding, but remain within this bound.

The native module fixes `h_mode=0` at line 22, rejects other modes at line 2355,
and sets one native iteration at line 1935. Retained HQ/Kahan add/multiply
functions are not ordinary-H arithmetic sites. A source or protocol departure
from this normal path is not covered by the bound.

For unit roundoff u=2^-24, use an exact rational test, row by row:

    abs(Hp_returned - sum_j exact(H32_ij * p32_j))
      <= 112 / (16777216 - 112) * sum_j abs(exact(H32_ij * p32_j))

The denominator is **16777104**. This is an absolute forward-error bound scaled
by the exact sum of absolute products, not relative error against a possibly
cancelled dot product. Separate multiply/add or a correctly rounded fused
operation with fewer roundings is covered; arbitrary compiler transformations
are not justified by this derivation.

Required assumptions/checks:

- Exact canonical matrix coordinates and coefficient bits; no duplicate column
  within a row; each source contribution processed once; no indexing error.
- FP32 round-to-nearest arithmetic with represented normal inputs or zero.
- Check a common input/product dyadic quantum at least 2^-126 for each actual
  captured p vector, so a nonzero cancellation result cannot be subnormal.
- Check the error-enlarged absolute-product sum is below maximum finite FP32,
  ruling out overflow of intermediate partial sums under the bound.
- Reject invalid fixtures rather than silently modifying gamma or denormal
  policy. Rounded FP64 references are not the exact rational acceptance test.

Audit the captured raw H output against that H call's captured p. The kernel
stores `y_local_buf` and `output_bits` in the H trace at lines 763-765 before
copying into `pilot_v` at line 787 and projecting it in later callbacks. The
gamma112 rule does not cover projections, the full recurrence, or collectives.

## Exact scalar allreduce association

Let a[y,x] be the already-rounded local scalar. For ADD, the source implements:

    row[y] = fold_fp32_add(seed=a[y,49], values=a[y,0], ..., a[y,48])
    total  = fold_fp32_add(seed=row[29], values=row[0], ..., row[28])

This is **49 row additions followed by 29 column additions** on the longest
dependency path. There is no initial addition to zero in these collective
stages. Local two-lane sum and dot arithmetic is separate: kernel lines 680-687
use one two-term add, and the dot uses two products followed by that add.

Evidence in the collective PE source:

- Lines 265-281 select ROW_REDUCE, COL_REDUCE, BCAST, DONE in that order.
- Lines 366-403 retain the last PE's existing buffer and document ordered
  incoming packets. The comment's endpoint notation is loose; implementation
  counts are decisive: width-1 at line 459 and height-1 at line 473.
- Lines 539-558 bind the existing x buffer without zeroing it.
- Lines 634-650 add each received vector using `fadds`; only the last PE does
  arithmetic. Other PEs send with `mov32` at lines 653-674.
- Lines 837-884 and 888-936 reset switch position and serialize senders from
  west-to-east and north-to-south. Thus the incoming row sequence stops at x=48
  and the incoming column sequence at y=28. The owning endpoint is the seed.
- Lines 562-590 broadcast with `mov32`, adding no arithmetic rounding.

The global value is the rightmost column's bottom result. Reductions elsewhere
in the grid do not replace that root result. This source association can be
used for exact FP32 replay of recorded local sums under the same arithmetic
assumptions; it is not an empirical proof of runtime ordering or placement.

## Root callback bypass preserves scalar totals

The collective invokes `f_before_root_broadcast()` only at the right-bottom PE
(lines 482-490), after reduction and before the copy-only broadcast. The kernel
hook at lines 413-415 immediately returns when `pilot_before_root_broadcast()`
is true. That function returns `pilot_armed` at line 791. `pilot_reduce` sets the
flag before allreduce at lines 716-718; it is cleared in `pilot_barrier_done`
after completion at lines 792-797. The pilot root hook therefore does not modify
the reduced data or add an extra arithmetic step. Its callback dispatch also
bypasses the single-H wrapper's inactive-state error handling at line 435.

Normal wrapper H barriers are separate from pilot scalar reductions. Their
root hook records timestamps without modifying the reduced scalar channels.
Protocol receipts must still establish the correct active path and callback
sequence in an eventual bounded runtime.
