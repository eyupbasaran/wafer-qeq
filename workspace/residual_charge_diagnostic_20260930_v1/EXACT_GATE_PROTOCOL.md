# Exact arithmetic check of the fixed diagnostic vectors

This follow-up was selected after the first diagnostic and separate audit
found counterexamples. It is confirmatory verification of the same fifteen
saved vectors, not another prospective discovery study or a threshold search.
No vector, input matrix, reference or acceptance threshold may change.

For every represented binary floating-point input, recover its exact dyadic
rational. Compute Hq + chi, projection, squared residual norm, sum of charges,
L1 norm, and maximum difference from the saved FP64 reference using Python
integers and Fraction. Compare squared quantities to the exact binary64
threshold values used in the frozen code; square roots are only for display.
Also report the exact-decimal 1e-6 and 5e-7 comparisons. No floating-point
matrix product participates in the exact gate decision.

This proves gate classification for the represented matrix and saved reference.
It does not prove that the saved reference is the exact physical QEq solution,
that the approximate inverse norm is a certified upper bound, that runtime
matrix memory equaled initialization, or that a native solver produces these
synthetic errors. The seven actual endpoints remain subject to their existing
broader replay and custody limits. This is same-author verification.

Use one 180-second, single-thread local child. Preserve exact squared residual
ratios and charge/neutrality fractions, input identities and checks of three
hand-constructed small dyadic systems. No new science is launched remotely.
