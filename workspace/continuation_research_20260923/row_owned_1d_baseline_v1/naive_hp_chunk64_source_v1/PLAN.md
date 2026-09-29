# Product-only chunk64 naive-H preview

Start from the frozen instrumented scalar-naive standalone q55 profile, not the
earlier compensated standalone source. Preserve every coefficient/vector
index, forward addition, checked-value policy, counter, gather, guard, profile
marker and export. Add one64-word scratch buffer and the previously reviewed
synchronous vector FMUL helper. Pack indirect q words; multiply in place by
the contiguous CSR coefficient slice; consume the rounded products in the
original forward order. Keep one running sum across all chunks and rows reset
exactly where the scalar parent resets them. No chunk sums, tree or FMA.

The helper reloads destination/src0/src1 DSR2 views on every chunk because
the intervening scalar fp_add overwrites them. It runs after both exact-gather
streams retire. Scalar additions retain their original DSR reloads and result
checks. Ragged chunks use their exact length. The only added numeric payload
is256B/PE; descriptors, alignment, emitted code and stack remain unqualified.

Tiny tests cover every length0..65, longer multi-chunk rows, noncontiguous
columns, nonexact products, both zero signs, cancellation spanning a boundary,
and original/new checked error counts for invalid products/additions. NaN,
infinity and nonzero-subnormal operands fail input validation in both models.
Underflow to exact zero remains admitted, as in the existing policy. The model
is a local IEEE-binary32 source check, not proof of compiler/native behavior.

Source milestone: GO for review if the edits reverse to every parent byte,
only the product materialization changes, all synthetic traces/outputs/error
counts match, and DSR ownership remains phase-exclusive. NO-GO for native
timing/fit/accuracy claims until separately qualified. No real3000-row product,
compile, simulator or remote action belongs to this preview.

The parent scalar profile must first show row arithmetic is material. A later
matched native trial would require unchanged full CSR/protocol checks and all
3000 output bits equal to the independent scalar-naive oracle and preserved
scalar output. Keep the same instrumented timing boundaries. A20% guarded-H
cycle improvement is the existing engineering expansion threshold; it is not
a confidence interval or a promised result. Established vectorization alone
is not a novel research contribution.
