# Reference free correction feasibility result

The fixed FSAI correction diagnostic provisionally passes all seven saved
native endpoints by step three and accepts none of the eight constructed
stress vectors. This is a useful feasibility result, not a certified charge
test or a speedup. The constants in its remainder bound are still binary64
estimates, and its Jacobi control is an undamped stationary iteration, not
the strongest available correction algorithm.

## Observed bounds

All values below are provisional estimates of maximum charge error. The
unchanged gate is 1e-6. Repeated native records are not independent systems.

| Input endpoint | Initial bound | FSAI step 1 | FSAI step 2 | FSAI step 3 | First passing step |
| --- | ---: | ---: | ---: | ---: | ---: |
| CHO ordinary ABI32 | 2.215575e-6 | 6.118574e-7 | 5.242154e-7 | 5.212128e-7 | 1 |
| CHO selective ABI30, each of two records | 2.494810e-6 | 4.035749e-7 | 3.532985e-7 | 3.496958e-7 | 1 |
| CHO accurate ABI30 twice and ABI29 once | 2.945327e-6 | 7.390258e-7 | 6.287049e-7 | 6.254880e-7 | 1 |
| Water 3000 ABI27 | 8.123235e-6 | 2.115881e-6 | 1.100287e-6 | 6.890487e-7 | 3 |

The undamped Jacobi arm passes none of the actual endpoints through step four;
its bounds grow. No stress vector passes at any of the five checkpoints in
either arm. This does not estimate a solver failure rate: the stress vectors
were constructed algebraically and are not solver iterates. Actual endpoint
acceptance and all historical native results remain unchanged.

## What the diagnostic actually checks

The checker receives H, chi, q, a frozen FP32 preconditioner, ordering, and two
uncertified inverse-derived scalars. It receives no reference charges or full
inverse. It forms a correction t and checks
`max(abs(t)) + C*norm2(P(H(q-t)+chi)) + zmax*abs(sum(q-t))`.
This would be an upper error bound with valid constants and controlled
arithmetic. Here it is a provisional diagnostic only.

The separate auditor imports neither the checker nor the old reader and uses
scalar `math.fsum` products. It verified all 150 saved states, recurrences,
matrix and factor identities, operation ledgers, and classifications against
the saved references. Its agreement tolerances are not relaxed charge gates.
It is a separate implementation by the same author, not external replication.

## Fully visible additional work

At the first passing FSAI checkpoint, per checked endpoint:

| Work excluding shared setup | CHO step 1 | Water step 3 |
| --- | ---: | ---: |
| H products including initial check | 2 | 4 |
| G and transpose G products combined | 2 | 6 |
| SUM reductions | 7 | 15 |
| MAX reductions | 2 | 4 |
| Scalar divisions | 3 | 7 |
| Square roots | 2 | 4 |

Each problem additionally needs one G product, one transpose G product, and
one SUM to form M1 and its denominator. Each pair of factor products includes
two permutation gathers. The factors contain 1,284 coefficients for CHO and
46,397 for water. These ledgers do not hide initial H work behind reuse of a
native residual. The actual experiment always executed all four steps for
every vector, even after a provisional pass; the table is not measured
early-exit timing. Full ledgers and traces are in `check-v1/result.json`.

The constants previously required a dense inverse: historical single-run
setup was 0.0036792 seconds for CHO and 21.6298271 seconds for water, with the
water inverse occupying 72,048,008 bytes. Historical factor pattern, build
and conversion times were respectively 0.0022743, 0.0134372, 0.0000497 seconds
for CHO and 0.2593365, 1.0647144, 0.0039550 seconds for water. These observations
come from different stages and are not a matched performance comparison.

Current capped child wall times were 1.2018567 seconds for preparation,
0.6877568 seconds for the candidate and 27.5895916 seconds for the separate
audit. All terminated with return code zero. They include different work and
must not be interpreted as native latency, benchmark repetitions or speedup.
Input conversion, setup, per-vector work and serialization timings remain
separate in the raw records.

## Publication limits and next decision

Staggered correction with a residual remainder bound is established numerical
verification methodology, not a new invention; see
[Minamihata et al. 2013, Theorem 4.2](https://www.reliable-computing.org/reliable-computing-19-pp-127-141.pdf).
The application here is limited to two exposed matrices. A publication claim
still needs defensible novelty, rigorous constants and arithmetic, stronger
matched correction controls, and full cost and system coverage. Native memory
fit and a cycles-to-accepted-solution advantage are not established.

A useful next local test is projected preconditioned CG correction using
both Jacobi and the same FSAI factor. It must use the same vectors and charge
threshold, report all costs, and preserve this stationary result. No native
campaign or new time window is authorized by this recommendation.

## Evidence

`PROTOCOL.md` fixes the candidate before execution. `inputs-v1/manifest.json`
pins the prior matrices, factor evidence and diagnostic constants.
`checker-capture-v1/result.json` and `audit-capture-v1/result.json` establish
bounded terminal execution. `audit-v1/result.json` contains independently
recomputed bounds and `PASS_SAVED_CORRECTION_AUDIT` with 150 states and zero
false provisional accepts. Scope: share with caveats, not publication ready.
