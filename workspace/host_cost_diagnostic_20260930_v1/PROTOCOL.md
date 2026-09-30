# Retrospective host cost diagnostic

This is a source-bound analysis of the existing E1/E2 timing records, not a
preregistered new experiment. Published totals and some component values were
already inspected before this plan. No candidate, reference or timing campaign
is rerun. The original populations, numerical acceptances and performance
gates remain authoritative and unchanged.

Question: where, in the recorded disjoint accounting, is the solve-time saving
offset when fixed-cubic FSAI is compared with the strong Jacobi-cubic control?
This addresses a remaining interpretation gap in the technical case study;
it is not a new solver or publication-quality contribution by itself.

## Source and coverage

Use all 360 water records and all 288 CHO records, bound to the pinned terminal
and recent full-host-replay source hashes. Reconcile original audit acceptance,
all ten disjoint components, complete-sequence ledgers and the original gates.
Check saved execution order against the intent and candidate source. The
primary comparison is the previously selected fixed-cubic / Jacobi-cubic pair,
all frames with setup included, for every repetition separately. Other arms
remain in the full population/chronology ledger; no record or repeat is dropped.

## Accounting

Group the disjoint components without changing their sum:

- Input and ordering: input_load, permutation, jacobi_inverse_setup.
- Factor construction: factor_conversion, pattern, factor_build.
- Operator setup: operator_setup, including any internally paid setup-w work.
- History: history_predict, history_commit.
- Solve: solve, including its nested measured work and instrumentation.

Let S be baseline solve time minus candidate solve time. Let O be candidate
non-solve time minus baseline non-solve time. The observed total difference is
O minus S; O/S reports how much solve saving is consumed only where S is
positive. Report signed component contributions, not percentages summing over
overlapping nested timers. Nested H, SUM, preconditioner and checkpoint timers
are not added. Evidence serialization and orchestration remain outside the
original method metric and are shown separately at campaign level.

For an explicitly hypothetical accounting sensitivity, subtract only a positive
candidate-minus-baseline operator-setup gap from each candidate total. This is
not a measured caching implementation, a guaranteed attainable reduction or a
replacement performance gate. It tests whether that isolated recorded charge
is even sufficient to change the original complete-cost gate in these data.
Do not replace total-method results with solve-only timings.

## Variation and uncertainty

Preserve every sequence block in execution order. Report repeated costs for
identical arm/frame work and common preprocessing, but do not infer CPU
frequency, thermal throttling, competing load, cache state or causal order
effects without their missing telemetry. Three serial repetitions are not
independent trajectories and do not justify confidence intervals or a novelty
claim. No native cycles, future runtime bounds or unseen predictions follow.

## Verification and bound

Use a stdlib analysis and a separate Decimal-based arithmetic reconciliation.
Timing reconstruction tolerances are 1e-12 seconds per frame and 1e-10 seconds
for grouped sums, only to accommodate serialized binary64 summation; numerical
acceptance thresholds are not touched. Run each helper under the existing
180-second one-child supervisor. Write new namespaces only, preserve all
source records and output failures, and fit analysis, documentation and
publication before 2026-09-30 05:00 UTC. No VM action is needed.
