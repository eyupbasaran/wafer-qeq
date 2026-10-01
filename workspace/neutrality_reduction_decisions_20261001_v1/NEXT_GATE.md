# Certified neutrality predicate prototype

Next test a fixed conservative predicate, not a selected best rounded sum. Keep
all historical gates immutable. Use a separate namespace and predeclare its
arithmetic, domain, branch costs and acceptance contract before any new outcomes.

One candidate is an outward-rounded FP64 pairwise interval reduction of signed
charge and L1, followed by comparison against the exact power-of-two threshold.
If the intervals separate, certify acceptance or rejection. If they overlap,
compute the exact integer predicate. Every finite nonempty FP32 vector with at
most 3000 entries is the proposed domain. Reject nonfinite inputs explicitly.
Do not use an accurately rounded sum as though it were a certified interval.

Independent checks must verify every interval enclosure against exact rationals,
the fast-path implication, exact fallback, zero behavior, exponent extremes,
overflow avoidance and boundary witnesses. Enumerate deliberately ambiguous
inputs and count the fallback rate separately from error counts. Preserve source
and fixture hashes before a deterministic unseen synthetic test population.

Evaluate all 420 saved real endpoints as exposed regression data, not a new
holdout. Do not make solver speedup claims from Python microbenchmarks. If the
predicate qualifies, a separate prospective solver comparison must pay all
checking costs and use new unexposed cases before any generalized research claim.
The approach is established filtered-predicate methodology, with QEq-specific
value still to be demonstrated. Complete runtime, audit and preservation bounds
must fit before 09:00 UTC; no later work window is inferred.
