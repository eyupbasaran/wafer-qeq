# Simple neutrality controls: a fixed-gate compatibility result, not greater accuracy

## Outcome

All 420 prescribed saved endpoints and all 2,100 rule classifications were
completed and independently audited. No new library recurrence, QEq solve,
native simulation or VM science was launched. The eight checkpoint workers
completed in 15.218 seconds of driver wall time and the eight separate audits
in 31.563 seconds. There were 520 original Kahan H checks: 420 baseline replays
and 100 proposal checks. Those are diagnostic operations, not solve time.

The population contains 400 already-accepted uncorrected returns and 20
neutrality-only rejected returns. The latter are five methods on AuO frames
6, 11, 12 and 13: only four geometry frames and nine distinct baseline vectors
(2, 2, 3 and 2 per frame). They are not twenty independent chemistry samples.

| Fixed rule | Joint acceptance across all 420 | Joint acceptance among 20 eligible | Independent quality among 20 eligible |
|---|---:|---:|---:|
| Qualified adjacent-FP32 prefix | 420/420 | 20/20 | 20/20 |
| Accurate mean subtraction, then FP32 cast | 405/420 | 5/20 | 20/20 |
| First-coordinate compensation | 400/420 | 0/20 | 0/20 |
| Last-coordinate compensation | 400/420 | 0/20 | 0/20 |
| First maximum-absolute-coordinate compensation | 400/420 | 0/20 | 0/20 |

Joint acceptance means both the unchanged original online gate and separate
represented-equation residual, charge-error and neutrality gates pass. The 400
already-accepted baselines remain unchanged in every rule and receive no
artificial correction work. No rule or coordinate was selected after its result.

## The important qualification: the baseline was already accurate enough

All twenty rejected uncorrected vectors already pass the independent
represented-equation quality check. Accurate mean subtraction also passes
that independent check in all twenty cases, but the preserved FP32 neutrality
reduction rejects fifteen of them. Those fifteen belong to frames 6, 11 and 12;
the five frame-13 returns pass both gates after mean subtraction.

The prefix result therefore establishes compatibility with a particular frozen
finite-precision acceptance path. It does **not** show that these twenty
baseline vectors needed correction to satisfy the separately evaluated
accuracy requirements, or that prefix outputs are intrinsically more accurate
than mean-subtracted outputs. This distinction is essential to any publication
claim. The original online rejections are not retroactively changed.

For example, the projected-Jacobi frame-6 baseline has online neutrality
7.208134178426917e-8 (above 2^-24), but independently evaluated neutrality
4.068653733844465e-8 and maximum charge error 4.468796405143749e-8.
Mean subtraction reduces its independently evaluated neutrality to
1.407838718915398e-10 and maximum charge error to 2.972212653773454e-8, yet
the online reduction still returns 7.208134178426917e-8 and rejects it.
Prefix passes the online gate with a zero computed charge sum, but its actual
rational sum is -249/16777216, not zero, and its charge error is
8.92433025256878e-8. All these latter accuracy values remain within the gates.

## Mechanism and cost, from saved evidence

The three scalar compensations concentrate about 1.70e-5 to 2.30e-5 change in
one coordinate. All twenty proposals in each rule fail the residual gate and
independent accuracy checks; last-coordinate compensation also fails online
neutrality in five cases. Prefix changes each modified coordinate by no more
than 5.960464477539063e-8 in these cases. Mean subtraction changes coordinates
by no more than 2.980232238769531e-8. The resulting nine-vector witness is a
finite comparison, not a theorem or evidence against all distributed controls.

Across the twenty eligible records, proposal wall costs were 0.403092 seconds
for prefix, 0.004742 for mean subtraction, 0.005260 for first-coordinate,
0.0048439 for last-coordinate and 0.0047959 for maximum-absolute-coordinate.
Original H-check costs were respectively 0.0687786, 0.0645047, 0.0645388,
0.0639032 and 0.0647919 seconds. Prefix includes per-coordinate resource-guard
calls and repeated accurate summation. The other rules have fewer guard calls;
these instrumented single-pass costs do not isolate algorithmic cost. They
are not whole-solver speedups, native cycles or a fair uninstrumented timing
competition. CPU increments are quantized on this host; zero small CPU totals
do not mean zero work. All raw integer times remain available.

## Audits, failures and reproducibility

Freeze identity:
`b62a84fa26d3098189f2243ad8a7f48dae3da4ea1584b7df215512c56271cc26`.
The freeze pins 1,062 source/input/baseline files and 89 separate reference files.
Each recomputed baseline H product, raw gradient, projected residual and scalar
gate exactly matches the preserved uncorrected checkpoint. The prefix proposal
and output exactly match the qualified parent. Independent proposal replay uses
rational sums with explicit binary64 decision rounding. Every jointly accepted
classification also passes exact-rational neutrality (2,025 classifications,
including unchanged baselines repeated across rules).

The initial synthetic qualifier exposed an overgeneral assumption in the
previous prefix auditor: unrounded rational sum comparisons can differ from
binary64 `math.fsum` decisions on extreme-dynamic-range FP32 vectors. The
separate v2 auditor models that rounding; forty synthetic comparisons and four
cast tie checks pass, including seven nonfinite refusals and twelve no-proposal
outcomes. The original candidate was not changed. A static exception-class
repair and five injected failure-path tests are also preserved. See
`PREFLIGHT_REPAIR.md`; no real-case worker was retried.

The independent checks reconstruct proposal decisions, original scalar gate
arithmetic, provenance, complete census and represented-equation quality.
New proposal H products are not independently bitwise recomputed, and full
library recurrences are not replayed. `POSTHOC_DIAGNOSIS.json` explicitly marks
the later mechanism/unique-vector inspection as post-hoc with no new proposals
or H products. All finite numerical failures remain in the denominators.

## Publication decision

The experiment distinguishes prefix from four fixed simple correction rules
under the original gate, but does not establish a new fast or more accurate QEq
solver. The more defensible candidate research direction is reliable
finite-precision acceptance: an already acceptable represented solution can be
rejected by a low-precision charge sum, and modifying the solution to satisfy
that sum need not improve its independent accuracy.

This phenomenon alone is not claimed novel. Accurate summation, conservation
projection and reduction-order sensitivity have prior literature. Publication
still requires a precise distinction from that work, a useful validated
algorithm/theorem/system result, and genuinely prospective cases. The old
five-case FSAI superiority failure, faster accurate native SDK two-H control,
accepted native cold solve and case-specific CHO105 finding remain unchanged.
`NEXT_GATE.md` proposes a separate unchanged-vector reduction-policy comparison;
it is not executed or frozen by this report. Publication readiness remains false.
