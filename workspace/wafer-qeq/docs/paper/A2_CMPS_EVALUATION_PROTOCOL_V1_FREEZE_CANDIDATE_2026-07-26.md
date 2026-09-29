# A2 CMPS evaluation protocol v1 freeze candidate

Status: **not externally activated; no A2 result is authorized**

The authoritative structured candidate is
`a2-cmps-evaluation-protocol-v1-freeze-candidate.json`. Its schema is
`schemas/a2-cmps-evaluation-protocol-v1.schema.json`.

## What this candidate fixes

The central comparison is full A2 (`TPS`) against both:

1. one global primary control selected on validation groups; and
2. a conservative held-out envelope that chooses one coherent control for an
   entire parent group.

Per-case oracle selection, schedule splicing, outcome-based eligibility, and
dropping failed cases are forbidden. Missing verified A2 or comparator
incumbents fail the corresponding central gate; no penalty is imputed.

Every scalable arm receives equal wall time and memory on one isolated host.
The protocol also records CPU, verifier calls, tree candidates, complete
schedules, solver queries, and persistent state. Shared preprocessing is free
only when the exact same content-addressed bytes are supplied to every arm.

The prospective meter uses integer nanoseconds internally, admits discrete
work only through the exact cap, treats persistent state as a high-water mark,
charges verifier calls before invocation, and hash-chains every event. Central
Linux execution requires the dedicated cgroup-v2 `memory.peak` value. A frozen
priority resolves simultaneous caps without discarding the other exceeded
dimensions. A2-specific construction of its A1.2 incumbent is charged.

## Frozen analysis

The sampling unit is a whole parent group. Cases are averaged within a group
on the natural-log epoch ratio, groups receive equal weight within family,
and chemistry/adversarial families receive equal pooled weight. The
two-sided 95 percent interval uses 100,000 whole-group bootstrap replicates,
seed `20260809`, a specified SHA-256 rejection sampler, and sorted indices
2,499 and 97,499.

The canonical estimator uses `decimal.Decimal` at 50 digits with
`ROUND_HALF_EVEN`; binary floating point is forbidden. Families, groups, and
cases have a frozen ASCII order. Logarithms, exponentials, ordered means,
decimal serialization, exact decimal thresholds, and the length-prefixed
bootstrap-stream digest are specified in the structured protocol.

Both co-primary comparisons must have an upper log-ratio endpoint strictly
below zero. The chemistry and adversarial point ratios must be at most `0.95`
and `0.90`, respectively. Full `TPS` must also beat the best of `TP`, `TS`,
and `PS` under the same upper-bound rule.

The remaining gates are prospective and deliberately conservative. Exact
quality uses `(candidate - optimum) / max(1, optimum)`, the ordinary even/odd
median, and the nearest-rank p95 at index `ceil(0.95*n)-1`; all 50 cases in
each family are required and each family must independently pass both the
`0.10` median and `0.20` p95 limits. The factorial comparator is one coherent
best arm from `TP`, `TS`, and `PS` per whole parent group, selected by the
group mean log epochs with registered-method-ID ties; per-case selection is
forbidden.

Gap recovery reuses that same whole-group control-envelope choice. For a case
with control epochs `C`, certified bound `B`, and TPS epochs `T`, its score is
`(C-T)/(C-B)` only when `C>B`. Scores are not clamped: regressions stay
negative, bound attainment is one, and `T<B` is a verifier-soundness failure.
Zero-room cases are counted but not scored, and an empty eligible set fails.
The pooled case median must reach the exact rational `1/3`. Adversarial
robustness requires at least two prospectively registered grammars and a
strictly negative mean log ratio after removing every grammar in turn.

## Search boundary

A2 begins from the verified A1.2 incumbent and may use pruned XY, pruned YX,
shortest-path-union, and congestion-priced terminal trees in neighborhoods of
1, 2, 4, and 8 values. It accepts only a strict improvement in the frozen
integer/byte objective tuple after independent verification. The device
surrogate is disabled because no prospective calibration artifact exists.

The objective is computed only after the independent abstract verifier
accepts the complete schedule. Its components are occupied epochs, launched
batches, the largest complete-schedule batch count on any ordered link,
payload words summed once per verified tree hop, and payload words resident at
nonterminal transit PEs. The final tie-break is exact canonical ASCII JSON of
the trees and batches, including packs, epochs, slots, endpoints, and resource
names. Algorithm names, labels, provenance, and digests are excluded; retained
bytes, not their hash, decide equality and lexicographic order.

## Why it is not active

The candidate intentionally retains blocking nulls for cohort counts and
manifests, method/adapter closure, A2 and price/repair source, numeric budget
profiles, host isolation, seeds/restarts, and the executable statistics and
budget harness. The repository also lacks its immutable baseline and external
timestamp. Every item must be content-addressed and independently reviewed
before activation.

Held-out activation additionally requires a passing, content-addressed receipt
from the separate objective-transduction protocol on a disjoint validation
audit partition. Changing the A2 status string or supplying an otherwise
self-consistent closure cannot bypass that receipt.

Running or inspecting held-out A2 outcomes before that activation makes those
outcomes ineligible for confirmatory use. Passing this future protocol would
support an abstract CMPS algorithmic result only; CSL, simulator, chemistry,
and physical WSE claims have separate gates.
