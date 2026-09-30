# Matched local incremental direct reference control

This prospective bounded experiment compares reference-free stationary FSAI
checking with a direct validated reference on exactly the same fixed H, chi
and fifteen input charge vectors. The question is incremental cost after the
existing expensive inverse certificate is available. It is not a full native
solver benchmark, a new system generalization test or a new mathematical method.

## Fixed arms and cost boundary

Three arms: general dense LU of the represented KKT system with one RHS;
sparse SuperLU with COLAMD/default numerical pivoting and one RHS; stationary
FSAI correction with the frozen factor, at most four updates. Use three repeats
per matrix in a fixed Latin order: dense, sparse, correction; sparse,
correction, dense; correction, dense, sparse. Report every observation, not
only the best solver or repetition. One numerical thread, no warmup or tuning.

Both reference arms solve [H,1;1T,0]*[q,lambda]=[-chi,0]. Their returned binary64
q is merely a candidate. Certify its radius rho with the previously verified
C and z constants and a new exact represented residual/neutrality calculation.
For each supplied qinput, calculate componentwise distance to q exactly as
dyadic rationals; error lies between max(0,distance-rho) and distance+rho.
Use the unchanged exact threshold 1/1000000. No saved reference charge is read.

The correction arm starts t=0 for every input and applies the preserved
stationary update and factor permutation. At each checkpoint, first evaluate
the exact residual certificate; stop on certified acceptance or violation.
If undecided and below step four, compute the ordinary binary64 H product
needed for the correction update. Thus k updates cost k+1 exact H products
and k binary64 H products, plus factor products and reductions. This differs
from the earlier provisional check's H-only ledger and must be stated.

Primary classification gate: all seven actual inputs accepted, all eight
constructed stress inputs certified to violate, for every arm/repetition.
Timing comparison is conditional on that gate. Report setup, solve, exact
reference validation, per-vector comparison or correction, input loading,
serialization, H products, factor products and stored factor bytes separately.

The expensive dense inverse certificate and its independent audit are COMMON
OFFLINE requirements for all three arms and are excluded from incremental
timings, not treated as free total cost. State their previously observed
18.74-second water setup and memory burden without blending them into a new
matched end-to-end measurement. FSAI factor construction is also excluded
from timed correction setup, favoring that candidate; retain historical costs.
No total pipeline speedup or native cycle ratio is admitted. For fixed H and
chi the validated reference is reusable; if H or chi changes this reuse does
not automatically apply.

## Preservation and verification

Use pinned input manifest d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589
and certificate manifest 6aa943c6674ba8df41119ed4993eb51223c9cacd27debe1646f68e4b3e57ec8a.
Read constants and the already separately audited exact residual helper, never
the saved dense inverse or old reference solution. Save each computed direct
reference and each terminal correction state, exact decision bounds, complete
timing and operation ledgers, and all failures. Separate audit independently
reconstructs each distinct new direct reference residual with Fraction sparse
dot products, rechecks every distance bound, and matches terminal correction
states/bounds to the independently audited frozen stationary traces.

Candidate and audit are separately capped local children of at most 180 wall
and CPU seconds each, no retries. Root solo, no remote actions. Entire work,
audit and evidence preservation fit the existing deadline 2026-09-30 05:00 UTC.
No new authority or publication quality is inferred from a passing result.
