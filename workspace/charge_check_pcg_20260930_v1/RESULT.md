# Projected CG correction control result

FSAI-preconditioned projected CG provisionally validates all seven saved native
endpoints within the prespecified five-H budget. Jacobi-preconditioned projected
CG validates none, even by four updates and nine H products. Neither accepts
any of the eight constructed stress vectors. These are reference-free
correction diagnostics using uncertified scalar constants, not certified
charge tests or newly solved physical systems.

## Observed result

| Saved input | FSAI-CG first passing step | Bound at that step | Jacobi-CG bound at step 2 | Jacobi-CG bound at step 4 |
| --- | ---: | ---: | ---: | ---: |
| CHO ordinary ABI32 | 1 | 6.400266e-7 | 2.677169e-6 | 1.877896e-6 |
| CHO selective ABI30, two records | 1 | 4.041619e-7 | 1.500215e-6 | 1.571113e-6 |
| CHO accurate ABI30 twice and ABI29 once | 1 | 8.074143e-7 | 3.176010e-6 | 2.736701e-6 |
| Water 3000 ABI27 | 2 | 7.610943e-7 | 6.149395e-6 | 4.868257e-6 |

All original charge errors remain below 1e-6: a Jacobi diagnostic rejection
does not mean the input endpoint is inaccurate. It means this bound and
correction budget did not establish acceptance. All five checkpoints, both
arms, fifteen inputs and unsuccessful bounds are retained in `check-v1` and
`audit-v1`; no endpoint or failed checkpoint was dropped.

The primary five-H checkpoint is CG step 2, compared with stationary step 4
from the predecessor. FSAI passes both versions. CG reduces the first passing
water update count from three to two, but increases H work from four to five,
because its direction product and independently recomputed true residual are
both charged. Fewer CG updates do not establish lower cost.

## Cost comparison at the first provisional pass

These are logical operation counts, not measured early-exit execution times.
Both experiments actually ran all four updates for every vector.

| Problem and method | H products | G plus transpose G products | SUM or dot reductions | MAX | Divisions | Square roots |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CHO stationary FSAI | 2 | 2 | 7 | 2 | 3 | 2 |
| CHO FSAI-CG | 3 | 2 | 11 | 2 | 6 | 2 |
| Water stationary FSAI | 4 | 6 | 15 | 4 | 7 | 4 |
| Water FSAI-CG | 5 | 4 | 18 | 3 | 11 | 3 |

Stationary rows additionally need a shared setup of two factor products and
one SUM per matrix to form M1. CG needs no M1 but the table already charges
uniform-neutrality initialization. Each G/transpose G pair includes two
permutation gathers. The same historical factor construction, ordering,
storage and inverse-derived constants remain necessary for both FSAI methods.
They are not free or newly benchmarked. No method dominates every component,
and no native-cycle or host-time advantage follows from this table.

The single capped candidate child used 1.0528508 seconds wall time. The
independently implemented audit used 48.3788568 seconds. Both are terminal,
return code zero, and below the 180-second caps. These different tasks and
single observations are not a performance comparison.

## Verification and remaining gaps

The checker loads only the pinned whitelisted inputs; it cannot access
reference-charge arrays through those inputs. The post-run auditor uses its
own scalar fsum matrix and factor products, imports neither checker nor prior
audit, and verifies all 150 states, CG recurrences, curvature, step scalars,
operation counts, classifications and reference-relative errors. It reports
zero false provisional accepts. This same-author separate implementation is
not external replication or a floating-point correctness proof.

The matrices and vector set are already exposed. The constants are still
uncertified binary64 estimates and the checks have no rounding enclosures.
CG is established numerical methodology, not a novelty claim. More capable
controls, holdout systems, factor/setup amortization, hardware integration and
total costs remain open. The negative native-memory and robust host-benefit
results in the repository are not superseded by this diagnostic.

The next material question is whether the inverse-derived constants and
remaining residual arithmetic can be bounded rigorously at acceptable cost.
Until then, describe this as a promising charge-verification feasibility
study only. Scope: share with caveats, not publication ready.
