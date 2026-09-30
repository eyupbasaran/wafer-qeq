# Direct validated reference beats correction in this incremental comparison

For the same fixed represented H and chi, a dense one-RHS direct reference
followed by certified distance checks is faster than stationary FSAI correction
checking in every observed repeat on both problems. All arms make the same
correct decisions: seven actual endpoints accepted and eight constructed
stress vectors certified to violate the unchanged charge gate. This rejects
an incremental-cost advantage for the implemented correction checker in this
fixed-problem setting. It does not establish a general solver or native speedup.

## Matched observations

Times cover assembly, factorization, one-RHS solution and exact reference
validation plus all candidate comparisons for the direct arms, or M1 setup
plus all exact checkpoint checks and updates for correction. They exclude
common input loading and output serialization, which are separately recorded.
Three repeats use the prospective rotated arm order, with one numerical thread.

| Matrix and checked set | Method | Median seconds | Observed range seconds |
| --- | --- | ---: | --- |
| CHO105, ten vectors | Dense reference | 0.004106600 | 0.004056200 to 0.007485400 |
| CHO105, ten vectors | Sparse reference | 0.004836500 | 0.004713600 to 0.021235300 |
| CHO105, ten vectors | Stationary FSAI checker | 0.011704700 | 0.011554400 to 0.012353000 |
| Water3000, five vectors | Dense reference | 0.580865300 | 0.571070900 to 0.590149400 |
| Water3000, five vectors | Sparse reference | 1.506554200 | 1.496348000 to 1.521079500 |
| Water3000, five vectors | Stationary FSAI checker | 1.510149300 | 1.508149300 to 1.588262600 |

All dense-reference observations are below all correction observations for
the corresponding problem. Sparse and correction water ranges overlap; do not
claim a robust advantage from their close medians. The first small-system
calls have visible startup overhead, retained in full. Three repeats on two
exposed matrices are descriptive observations, not a population confidence
interval, broad generalization or independent chemistry coverage.

## Certification and cost boundaries

Every arm REUSES the same already verified C and z inverse constants. Their
expensive offline construction and audit are excluded from the incremental
times, not eliminated: the earlier water certificate construction took
18.7398969 seconds and named 360,192,032 persistent dense bytes, excluding
temporaries. Those are historical observations, not a newly matched total.
The correction arm also receives its frozen G without timed construction;
this favors correction. Factor construction, deployment, memory and native
cycles cannot be inferred from these numbers.

Dense and sparse direct references solve one KKT right-hand side, not the
3,001 right-hand sides used by the common inverse certificate. Their water
reference error radii are respectively 6.787434431396276e-14 and
1.2919277538505963e-13. CHO radii are 7.984293240679715e-15 and
7.085415722571942e-15. These enclose error against the exact represented
neutral KKT solution under the inherited arithmetic assumptions, not the
physical model or absent runtime matrix readback. No old reference charges
or saved dense inverse are loaded. If H or chi changes, reference reuse does
not follow automatically.

Each direct arm uses one exact H product per matrix/repetition to certify its
reference, then only componentwise dyadic distances for all input vectors.
CHO correction uses 20 exact H products, 10 binary64 H products and 11 each
G and G-transpose actions, including M1 setup. Water correction uses 12 exact
H products, 7 binary64 H products and 8 each factor action. This implementation
charges exact checkpoint verification separately from the approximate H work
needed for updates; it is not the older provisional H-count comparison.
The auditor supplies additional source-derived reduction/component ledgers;
they are operation categories, not native instruction counts.

Water dense LU stores 72,060,012 factor-array bytes; sparse LU stores
97,301,976 factor-array bytes with 4,052,248 entries in each of L and U.
These are factor storage only, not measured peak process memory. Dense input,
library workspace, preloaded arrays and common certificate memory still matter.

## Independent checks and preservation

All 18 arm runs pass their classification gate, producing 135 input decisions.
A separate implementation reconstructs each of the four distinct new direct
reference residuals using Fraction sparse dot products, verifies their exact
square-norm certificates, and rechecks all 90 reference-distance decisions.
It verifies all 45 correction decisions by matching terminal t bytes and every
visited bound to previously independently audited frozen stationary evidence.
Those 45 raw residuals were not newly independently recomputed in this audit.
These are same-author checks, not external replication.

The benchmark child terminates successfully in 12.1933682 seconds and passes
15 helper/boundary tests. The audit terminates in 9.1190740 seconds and passes
two standalone arithmetic tests. All sources, three repeated reference arrays,
terminal correction arrays, timings, operation counts and rational bounds are
preserved. No unsuccessful observations, setup categories or first-call effects
were removed.

## Research decision

Do not promote reference-free checking as the economical route for this fixed
problem. The sparse replacement sufficient condition also fails on water3000
in the sibling screen. The dense certificate remains useful as an audit
artifact, but correctness evidence and cheaper checking are different claims.
There is still no custom full-size speedup, generalization evidence, native
fit or demonstrated methodological novelty. Publication readiness remains false.

A further contribution needs a clearly different practical regime or an
independent scientific question, not weaker controls or another after-the-fact
threshold. Preserve these negative controls when reviewing any next proposal.
No new native campaign is admitted by this local result. Share with caveats.
