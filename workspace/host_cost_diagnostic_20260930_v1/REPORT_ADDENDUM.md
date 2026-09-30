# Host performance interpretation after recurrence verification

This supplements, without rewriting, the preserved technical report and its
full-host-replay addendum. The new accounting diagnostic explains the
previously unresolved distinction between reduced arithmetic work and failed
complete host benefit. See [RESULT.md](RESULT.md) for all repetitions and the
independently reconciled component table.

For water3000, additional non-solve costs consume 81.74–84.87% of the measured
solve saving; factor construction accounts for most of that offset. For CHO105,
two repetitions lose after those costs are included, while the single favorable
repetition also benefits from a substantial reduction in common preprocessing
time. Execution ordering is preserved, and causal attribution of temporal
variation remains unavailable. An explicitly hypothetical removal of only the
extra operator-setup charge leaves both original full performance gates failed.

The report may now state that this tradeoff is supported by complete disjoint
accounting, not just by H counts or aggregate totals. It must not state a
causal hardware explanation, an optimized CPU or native speedup, unseen
generalization or a new method. This adds explanation to the retrospective
case study; it does not close the scientific publication gap.
