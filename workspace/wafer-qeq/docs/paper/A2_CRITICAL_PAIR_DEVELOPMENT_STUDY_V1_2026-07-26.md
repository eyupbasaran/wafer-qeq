# A2-CP-DEV-v1 critical-pair development study

Status: executable development design; not activated.

## Purpose

Measure whether joint value reroutes expose reproducible packing, congestion,
or causal-scheduling gains that registered single-value reroutes miss, and
test whether a scalable incumbent-only critical-frontier selector can recover
the exact tiny pair oracle under controlled proposal budgets.

The registered A2 neighborhood sizes `1, 2, 4, 8` mean move arity: the number
of distinct values changed by one candidate.  Selector shortlist width is a
separate field, `critical_frontier_width`.  This study executes arities one
and two only; arities four and eight remain future work.

## Development cohorts

All generated cases have exact provenance `cohort=development`.

- `dev-cal-v1`: 48 cases used only to freeze generator-pressure formulas and
  common resource budgets.
- `dev-oracle-v1`: 192 base cases plus one linked metamorphic transform per
  base, for 384 cases total.
- `dev-scale-v1`: 192 larger cases for capped selector cost and memory only;
  it receives no exhaustive-pair accuracy claim.

No validation, held-out, chemistry-production, simulator-validation, or
device case is generated or opened.  After `dev-oracle-v1` is content-frozen,
no case may be removed based on an outcome.  A generator or method change
requires a new version and digest.

Use counter-mode SHA-256 over namespace, literal axis row, planted motif, and
replicate.  Do not depend on a language-library random-number generator.

Oracle axes:

- mesh: `2x3`, `3x2`, `3x3`, `4x3`;
- value count: `2`, `4`, `8`;
- remote terminals per value: `1`, `2`, `3`;
- payload words: `1`, `2`, `4`;
- source-terminal span: local, mixed, global;
- nonfocal/background load: zero, one-third, two-thirds;
- resource pressure: loose, knee, tight; and
- incumbent family: each of the four registered tree families.

Scale axes:

- mesh: `8x8`, `16x8`, `16x16`, `32x16`;
- value count: `16`, `32`, `64`, `128`;
- remote terminals per value: `2`, `4`, `8`.

Planted motifs:

1. `packing-shared-detour`
2. `cut-exchange`
3. `causal-path-release`
4. `hotspot-transfer`
5. `multicast-trunk-attachment`
6. `crossing-swap`
7. `disjoint-additive`
8. `symmetric-decoy`

The planted motif and the certificate-derived realized motif are separate
fields.  Mismatches remain in the corpus.

## Exact oracle labels

For incumbent objective `O0`, exhaustively evaluate every unique registered
single and two-value candidate after exact tree deduplication:

- `O1_best`: best incumbent-or-single objective;
- `O2_exact_best`: best exact-two objective;
- `O_le_2_best = min(O1_best, O2_exact_best)`;
- every optimal pair identity, its canonical winner, tie count, and sorted-set
  hash;
- `strict_pair_advantage = O2_exact_best < O1_best`;
- `essential_pair = O2_exact_best < O0` and neither corresponding constituent
  single improves `O0`;
- `accelerative_pair = O2_exact_best < O1_best` and at least one constituent
  single improves `O0`;
- first differing objective component versus both `O0` and `O1_best`;
- relieved active constraint IDs, constituent contributions, and exact
  selector rank.

Never scalarize regret.  Record whether the objective matched exactly, then
the first differing component and its raw integer gap.

Realized mechanism tags are deterministic certificate predicates:
`batch-packing`, `same-active-cut`, `same-causal-path`, `hotspot-transfer`,
`hop/transit-only`, `single-sufficient`, `non-improving`, and `mixed-tie`.

## Differential treatments

From the identical incumbent and profile:

- `A1`: maximum move arity one;
- `A2`: maximum move arity two, retaining the identical single-move prefix;
- ordering controls: canonical constraint-ID order and SHA-256 hash order;
- critical-frontier widths: `1`, `2`, `4`, `8`.

Record proposal identity budget and exact candidate arity separately.

Primary fairness uses a common enforced wall deadline and peak-RSS cap.  Derive
short and long wall caps plus the RSS cap only from `dev-cal-v1`, using the
maximum required by either arm, and freeze the resulting manifest.

Secondary traces compare identical pairs of:

- verifier calls; and
- complete schedule candidates.

Offline oracle labeling is excluded from method budgets.  Candidate
generation, ranking, certification, rejected or failed trials, and full
process-tree resource use are included.  Only the last complete certified
incumbent before a cap counts.

Run fresh processes in deterministic AB/BA order.  If another experiment is
using the machine, wall/RSS measurements are contaminated and must be rerun;
deterministic work-count records may remain diagnostic.

## Metrics

- strict lexicographic A2 win, tie, and loss rates against A1;
- exact-oracle objective hit rate;
- optimal endpoint-pair recall at each critical-frontier width;
- optimal full move-identity recall at each proposal budget;
- mean reciprocal rank and first oracle-optimal rank;
- essential- and accelerative-pair capture;
- first-regret-component distribution;
- calls, candidates, and wall time to first improvement and best objective;
- non-improving proposal fraction;
- selector-only time and peak RSS versus value count; and
- strata by planted motif, realized motif, first-gain component, and pressure.

Metamorphic transforms remain one statistical cluster with their parent.
Use paired, motif-stratified cluster-bootstrap intervals; do not count
transforms as independent samples.

## Gates

Validity gates:

- 100% independently reconstructed exhaustive certificates on
  `dev-oracle-v1`, with no timeout-based exclusions;
- 100% deterministic replay and content hashes;
- equality of the first five objective components and mapped optimal sets
  under the registered metamorphic transforms;
- consistent canonical-byte tie behavior after recanonicalization;
- nested critical frontiers and exact budget accounting;
- independently reconstructed candidate families; and
- streaming pair enumeration before any scale result.

Development GO gates:

- strict pair advantage in at least 10% of oracle cases and essential pairs in
  at least 5%;
- optimal endpoint recall at width eight at least 80% on strict-pair cases and
  70% on essential-pair cases;
- full-identity recall at budget eight at least 10 percentage points above the
  better ordering control;
- positive matched-work A2 net win at two or more frozen counter tiers;
- at the long primary budget, overall A2 loss rate at most 5% and positive
  paired improvement on strict-pair strata; and
- from 64 to 128 values at fixed selector/proposal budget, median selector
  time ratio at most 2.5 and peak-RSS ratio at most 2.2.

A validity failure invalidates the run.  A scientific-gate failure is retained
as a negative development result and blocks activation.

## Experiment 017 artifacts

Proposed directory:

```text
experiments/017_a2_critical_pair_development/
```

Minimal artifacts:

- `manifest.json`: versions, namespaces, literal design-table hash, frozen
  budgets, environment, method and evaluator contracts;
- `cases.jsonl`: case and parent IDs, axes, seed counter, motif, and exact
  workload/profile/incumbent hashes;
- `oracle.jsonl`: exact objectives, optimal identities/tie hash, labels,
  active constraints, certificate hash, and completeness;
- `runs.jsonl`: treatment, arity, frontier width, budgets, terminal reason,
  objective, certificate, and totals;
- `trace.jsonl`: every proposal, tree/family identity, budget charge, verifier
  response, objective, acceptance reason, and incumbent transition; and
- `registry-evidence.json`: content hashes, gate outcomes, and exact status
  `development-candidate-unactivated`.

Execution order:

1. freeze and run `dev-cal-v1`;
2. freeze generator, design table, and common budgets;
3. generate `dev-oracle-v1` and exact labels;
4. run paired A1/A2 and ordering controls;
5. run the capped `dev-scale-v1` shell; and
6. attach content-addressed development evidence to the A2 registry without
   activating it.
