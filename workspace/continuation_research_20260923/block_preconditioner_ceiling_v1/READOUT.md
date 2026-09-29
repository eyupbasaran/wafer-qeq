# Small-block preconditioning is a modest lead

The fixed seven-case FP64 screen completed in1.922seconds. This is a local
feasibility check, not device performance. All cases use the same complete
frame997 H32/chi32 problem, promoted to FP64, and the same true-residual stop.

| Preconditioner | Updates | Independent endpoint accepted |
|---|---:|---|
| Constrained Jacobi |45|yes|
| Block3, original order |39|yes|
| Block3, fixed random order |49|no: charge gate|
| Block12, original order |38|yes|
| Block12, fixed random order |51|no: charge gate|
| Block48, original order |38|yes|
| Block48, fixed random order |53|yes|

Three-row original-order blocks save13.3% of updates in this optimistic control.
Larger blocks reach only15.6%, while increasing stored dense coefficients from
3000 to36000 or143424. Their extra communication, factor construction and native
FP32 behavior are unpriced. Randomly grouped blocks increase work. Original
index blocks have not been authenticated as spatial or molecular groupings.

The two charge-gate misses occur despite correct residual stopping; they do not
show an incorrect residual calculation or a chemistry-level failure. The1e-6
charge requirement remains an engineering gate. All other endpoints pass it.

Decision: do not prioritize a larger-block native implementation today. Its best
idealized update reduction falls below the prospective25% threshold. The3-row
case remains a modest possible comparator, not a remarkable result. More useful
next measurements are full-solver native progress and same-geometry reductions.
Independent review is requested before using these findings beyond this screen.

This idealized CG has no FP32 recurrence, periodic restarts or native collective
rounding. Its45-update Jacobi result must not be substituted for the strict
P2 host or native trajectory. No speedup or new preconditioning algorithm is
claimed. PLAN.md fixed all seven cases before execution; screen.py and
result-v1/result.json contain exact inputs, source identities and outputs.
