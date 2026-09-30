# Residual and charge error diagnostic

This prospective local diagnostic asks whether the existing relative projected
residual and scaled-neutrality gates alone imply the existing componentwise
charge-error gate on the two preserved represented QEq problems. It does not
change acceptance of any historical run, replace the three-part gate, launch
a solver, or claim a new numerical method.

## Fixed inputs and scope

The sole input is `endpoint_reader_20260930_v1/bundle-v3`, anchored by manifest
SHA256 `31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a`.
Use both represented FP32 matrices, saved FP64 KKT references and all seven
raw terminal charge vectors. Both problems are exposed development cases,
not holdouts. A reference check is not external replication.

The original gates remain eta <= 1e-6, maximum absolute charge error <= 1e-6,
and abs(sum(q))/sum(abs(q)) <= 2^-24. The online eta threshold is 5e-7.
No threshold optimization or selective-accumulation policy is admitted here.

## Mathematical diagnostic

For K = [[H,1],[1^T,0]], compute a binary64 approximate inverse with leading
block L and last column z. With r = P(Hq+chi), s = sum(q), and exact neutral
KKT solution qstar, the exact-arithmetic identity is
q-qstar = L r + z s. Therefore
max(abs(q-qstar)) <= C norm2(r) + max(abs(z)) abs(s),
where C is the largest Euclidean norm of a row of L. Since L1=0, this is
the sharp residual-only 2-to-infinity constant for neutral errors. This is
standard linear algebra, not a novelty claim.

Record the full inverse residual infinity norm, symmetry error, L1 defect,
reference KKT residual, and identity discrepancy at each actual endpoint.
The computed C and bound are diagnostics, NOT interval-certified bounds.
Dense inverse construction, application time, and resident array sizes must
be reported; this is not a cheap native stopping rule.

## Fixed stress construction

Choose the first index with maximal row norm of L. Normalize the projected
row to obtain a unit neutral residual direction v. For each problem, form
qtrial = qref + L v * norm2(P chi) * target, with target exactly 9e-7 and
4.5e-7 (90 percent of the offline and online residual thresholds). Preserve
both the binary64 qtrial and its one-shot FP32 rounding. There are exactly
eight constructed vectors: two problems times two targets times two formats.
Do not tune amplitudes, select another row, repair neutrality after rounding,
or retry a failed counterexample. These are adversarial algebraic vectors,
NOT observed solver iterates or estimates of failure frequency.

A counterexample requires the recomputed original offline residual and
neutrality gates to pass while maximum charge error exceeds 1e-6. Also record
whether the stricter online residual threshold passes. A negative result
means this fixed construction found none, not that no counterexample exists.
All historical endpoints must continue passing all three original gates.

## Execution and independent check

One single-thread local diagnostic child has a 180-second wall and CPU bound.
It may import the frozen reader for pinned loading and recomputation; that
shared helper is not independent verification. A separate bounded audit will
read the matrices and raw vectors directly and recompute residuals using
binary64 products and math.fsum, without importing the reader or diagnostic.
Preserve every generated vector, result, script identity and failure. Both
audits use ordinary floating point, not arbitrary precision certification.
No automatic numerical retry is permitted. Engineering errors may be corrected
only in a fresh version with the original attempt retained and explained.

## Decision boundaries

Useful evidence would be a robust, independently recomputed FP32 counterexample
with margins well above roundoff, or a clear difference in residual-to-charge
sensitivity between these represented cases. Such evidence supports retaining
separate charge verification and a follow-up question, not publication readiness.
There is no cycle-speedup claim, force-accuracy claim, molecular-dynamics
stability claim, general chemical coverage, or inferred benefit of compensation.

The overnight authority ends 2026-09-30 05:00 UTC. This diagnostic is local;
it neither extends that window nor authorizes another native experiment.

## Prior work boundary

[Kocer et al. 2025](https://arxiv.org/html/2502.07907v1), sections II.2 and III.2,
already investigate how iterative QEq tolerances affect charge and force error.
Their different 4G-HDNNP operator, systems and units do not validate our numeric
thresholds. No novelty claim can follow from observing tolerance sensitivity
alone. The present question is a narrow stress test of our represented problems
and frozen gates, not a replacement of that prior research.
