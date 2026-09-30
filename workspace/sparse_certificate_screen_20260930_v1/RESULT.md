# The fixed sparse certificate condition fails on water3000

The frozen FSAI factor passes the proposed inverse-free sufficient condition
on CHO105, but fails it on water3000. Therefore the primary requirement that
both systems pass is not met. No damping, factor rebuilding, power series or
parameter sweep was performed. This consumes this condition, not every
possible sparse certificate and not FSAI as a solver preconditioner.

| System | Enclosure of infinity norm of I minus G H G transpose | Decision |
| --- | --- | --- |
| CHO105 | [0.25119498613984426, 0.2511949861547816] | Sufficient condition passes |
| Water3000 | [3.1422926571745657, 3.142292657655941] | Sufficient condition fails |

Displayed intervals are rounded; exact rational endpoints are authoritative.
A separate integer implementation recomputes the entire selected maximal
row for each system. Water row 1108 has exact defect row norm
4277067132094191820376287906479769216083 /
1361129467683753853853498429727072845824, approximately 3.142292657415253.
That one row alone proves the norm condition cannot pass; this negative result
does not depend on small floating-point rounding uncertainty. For CHO row 68,
the exact norm is approximately 0.25119498614731267. Both rows lie inside their
rounding enclosures. This audit does not independently recompute the full B.

## Small system certificates and work

Under the explicit arithmetic model and exact symmetry/triangular checks,
CHO obtains C<=2.666225720342795 and z<=6.952708409822923. These are much more
conservative than the dense inverse constants. All six preserved CHO endpoints
are nevertheless certified by step two using the saved correction states.
Selective passes at step one in both methods; ordinary passes at stationary
step one or CG step two; accurate passes at step two in both methods. None of
the four CHO stress vectors is accepted at any checked step. One hundred saved
state bounds were evaluated; the fifty water states were not evaluated because
their sufficient condition failed. This is not new system coverage.

The screen child terminated successfully in 11.3223138 seconds. Water work was
10.7613725 seconds, of which 0.1795818 was the two sparse-dense products and
10.2398089 was exact norm accounting. The two products use 278,382,000 scalar
coefficient products and the four named dense arrays use 288,000,000 bytes,
excluding temporaries and libraries. These are single diagnostic observations,
not a matched speed comparison or measured peak memory. Existing factor
construction costs remain relevant and are not silently amortized away.
CHO work was 0.0555748 seconds. Five screen unit tests pass.

The independent row audit terminates in 5.3792226 seconds, passes three unit
tests including a nonidentity permutation, reconstructs two rows with 54,539
integer coefficient products, and rechecks the 100 saved bound classifications.
Full row summaries and product digests are preserved, but transient full dense
products are not saved; this is an explicit evidence limit. The input matrices,
factor, permutation, scripts and witness rows suffice to reproduce the screen.

## Research decision

This screen does not provide the required cheap full-size certificate. It
does not justify another native run or a claim of publication readiness. The
dense represented-system certificates remain valid under their stated
assumptions; the sparse replacement remains unresolved. The next informative
control is a direct validated reference for fixed H and chi: compute it once,
enclose its own error, then check each candidate charge vector by componentwise
distance. Its costs must be compared to correction checking with the common
offline certificate costs and factor setup made explicit.

The arithmetic enclosure uses standard dot-product analysis, not a new
theorem: [Rump 2010, Theorem 2.1](https://www.tuhh.de/ti3/rump/intlab/ActaNumerica2010.pdf).
The exact row audit gives especially strong support to the negative water
decision. No native process, physical WSE, charge threshold or preserved source
was changed. Share as a bounded negative result with these caveats.
