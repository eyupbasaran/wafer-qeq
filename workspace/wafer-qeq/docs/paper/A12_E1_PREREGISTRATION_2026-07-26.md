# WaferQEq A1.2 scaling and E1 truth preregistration

Date frozen: 2026-07-26

Status: frozen before any new A1.2 scale result or new held-out exact result
was inspected.

Machine-readable protocol:
`docs/paper/a12-e1-preregistration-v1.json`

Protocol SHA-256:
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`

## Decision this protocol protects

Two results must be true before WaferQEq can make a credible compiler-quality
claim:

1. A1.2 must remove the observed superlinear implementation paths without
   losing verifier soundness or the frozen M4 quality anchor.
2. The exact layer must optimize batches *after* proving the minimum epoch
   count, so scheduler quality can be measured against the correct
   lexicographic objective rather than an epoch-optimal but batch-arbitrary
   witness.

The protocol freezes workloads, counters, ratios, caps, failure handling, and
claim language in advance. Host elapsed time is diagnostic only. Abstract
epochs and batches are not device cycles.

## Frozen baseline

The following evidence is read-only input:

| Item | SHA-256 |
| --- | --- |
| Experiment 010 manifest | `74cb9795ceb3d80327b5176780dfef69e9ba25f6e07540095cb5b6ab87a846c1` |
| Experiment 010 content | `115a16b0711b1212f78c21fd287fcf864c7baa97deaf9aba88c31c095ff8af3d` |
| Experiment 010 case set | `9306710f435025939d9061094a34f6b1d5069b655845c3a83f5813d7ff6be9f1` |
| Experiment 010 summary | `077c3f9b4583ff203913a2f645e79c5ff8f9e2a5d300dec6d0499ca135c810c1` |
| Experiment 012 v3 | `20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7` |
| Experiment 013 v2 | `12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f` |
| Sealed `scalable_v2.py` | `b8e99a953566a8d6b8a36f8d090f1d56a5b5842999b33de6b1bb391cf793bae8` |

The frozen M4 anchor has:

- workload SHA-256
  `ea3da5aa6eeb30799174f02e2a4343d7d76db987d3edff9d967a6c188074d15f`;
- fixed-tree-set SHA-256
  `b3e0150bf03d6ff40ce510f3603094583600183512b182ec0543ffdb6d1499e7`;
- abstract-profile SHA-256
  `fc3536b1a8105d633fbbaf8f40020e6294fc45cc781fbfd4c25afceeda386964`;
- 6,288 fixed-tree operations;
- a sealed 19-epoch, 962-batch, 33-step A1.1 schedule with SHA-256
  `84003bbc426b75d4ee6acac5bb843153cb069527f54c20b652e15218c51eae9b`;
- zero packing fallback calls and zero candidate truncations in the selected
  A1.1 arm.

The A1.2 implementation may produce a different canonical schedule. It may
not mutate or reseal the A1.1 evidence to make the comparison easier.

## Experiment 014: deterministic A1.2 scaling

### Question

Does A1.2 remove the repeated packing, matching, and frontier-scan growth
without degrading correctness or the M4 anchor?

### Frozen scale families

#### Same directed link

Use `N = 120, 240, 480, 960` one-hop values on a 2x1 mesh. Every tree is
`0 -> 1`. Payloads repeat `(1, 2, 3, 5, 8, 11)` words, batch capacity is 30,
and each endpoint has one named send or receive resource. This family exposes
repeated capacity-packing work.

#### Directed row-column grid

Use square meshes with side `6, 8, 12, 16`. Create one line multicast per row
and one per column. Even rows run left-to-right, odd rows right-to-left; even
columns run top-to-bottom, odd columns bottom-to-top. Every other PE on the
line is a terminal. Payload is `1 + value_id mod 3`, capacity is 30, and each
PE has one named send and receive resource. This family creates causal chains
and sender/receiver conflicts at intersections.

#### Strict causal chain

Use paths with exactly `N = 128, 256, 512, 1024` directed edges, one unit-word
value, capacity 30, one slot, and one named resource per endpoint. Strict
no-same-epoch forwarding makes the causal depth exactly `N`.

#### Frozen M4

Load the content-addressed 6,288-operation M4 instance above. Do not regenerate
or retune it.

### Frozen compiler configuration

- Evaluate the existing due-first stagewise b-matching policy and
  reverse-urgency greedy policy.
- Retain four secondary slack horizons.
- Prepare and verify workload, trees, profile, and operation DAG once per
  compile.
- Use no family-specific policy, cap, or tie-break tuning.
- A failed bounded attempt is never an infeasibility proof.

### Primary work metric

Instrumentation must record all of these deterministic units:

- operation records built and dependency arcs visited;
- ready-queue pushes and pops;
- frontier visits and rebuilds;
- deadline-bucket updates;
- packing item inspections, DP transitions, candidate materializations, and
  sort-proxy units;
- matching nodes, edges, edge relaxations, and augmentations;
- greedy-admission candidate visits; and
- verifier batch-value checks.

For a sort of `n` records, the frozen proxy is
`n * ceil(log2(max(2, n)))`. Primary aggregate work is the sum of every
required counter. A counter cannot be removed after results are seen. If a
new missing primitive is discovered, it must be added to every size in both
the numerator and denominator.

The structural-memory metric is the maximum simultaneous sum of live
operation, ready-queue, frontier, deadline-bucket, packing-DP, packing-
candidate, matching-node, and matching-edge records. Process RSS,
`tracemalloc`, and host seconds remain diagnostics.

### Growth calculation

For adjacent sizes, calculate

`alpha = log(metric_large / metric_small) / log(size_large / size_small)`

and report implied doubling growth `2**alpha`. This handles the non-doubling
grid sequence without changing the gate.

Advance only if:

- work and structural-peak implied doubling growth are at most 2.5 for every
  adjacent pair after the first pair;
- no synthetic or M4 case has an unexpected fallback or truncation;
- every emitted schedule passes the independent verifier;
- canonical records are byte-identical under `PYTHONHASHSEED=0,1,777`;
- all 50 previously optimal development cases retain the exact epoch count;
  and
- M4 remains at 19 epochs, at most 1,010 batches, and zero packing fallback
  or truncation.

Two or more adjacent ratios above 3.0 in any family force redesign and
prohibit a scalability claim. A timeout or memory failure is a failed gate,
not a case that may be dropped.

Run one warm-up and five isolated repetitions only for host-time/RSS
diagnostics. No other user experiment may share the host during those
diagnostic repetitions. Report median and interquartile range, never host time
as WSE performance.

## Experiment 015: lexicographic exact truth

### Frozen objective

The exact fixed-tree problem is solved in three stages:

1. minimize occupied contiguous epochs and prove `E*`;
2. constrain `E = E*`, minimize active directed-link/slot batches, and prove
   `B*`; and
3. fix `E*` and `B*`, then choose a canonical witness without an
   exponentially weighted integer objective.

Canonicalization must use ordered feasibility fixing or an independently
equivalent exact enumeration. It may not use huge objective coefficients that
exceed exact IEEE-754 integer representation.

Every optimal certificate binds the workload, tree set, profile, both model
hashes, `E*`, `B*`, solver primal and dual bounds, exact integer-row replay,
independent schedule replay, and the canonical schedule digest. Incomplete or
fractional solver output fails closed.

### Shared-case gates

On every uncapped shared small case:

- brute force, exhaustive oracle, and MILP agree on epochs and on batches at
  `E*`;
- false feasible, infeasible, and optimal declarations are all zero;
- capped cases make no completion or optimality claim; and
- canonical records are hash-seed stable.

### Future blind cohort

The generator and split code must be frozen by
`2026-08-09T23:59:59Z`. The root seed is derived from:

`SHA256("WaferQEq-E1-blind-v1|" || beacon_output)`

where `beacon_output` is the first chain-valid NIST Randomness Beacon pulse at
or after `2026-08-10T00:00:00Z`. If no valid pulse can be retrieved within 24
hours, an amendment must be published before any case is generated or
inspected.

Generate 24 groups of ten cases. The beacon-derived Fisher-Yates permutation
assigns the first eight whole groups to validation and the remaining sixteen
to final blind evaluation. Stratify mesh, fanout, congestion, payload,
resource asymmetry, and intended feasibility. All cases in a group stay
together. Any chemistry-derived group is a whole system/trajectory; adjacent
frames never cross cohorts.

On exact-feasible blind cases, A1.2 must:

- verify in 100% of cases;
- match `E*` in at least 95% of cases;
- never exceed `E* + 1`; and
- among cases matching `E*`, have median batch gap
  `B_scheduler / B* - 1 <= 10%` and p95 gap `<= 20%`.

A heuristic failure is not an infeasibility proof.

### Bounded M4 `E=19` solve

Run one batch-minimization solve with frozen M4 and `E=19`, capped at 12 hours
and 80 GiB. If it does not close, record the incumbent, certified lower bound,
solver gap, and cap reason. Do not call 962 optimal.

“Near-optimal” or “within 10%” language is prohibited unless either 962 is
proved optimal or a certified M4 batch lower bound reaches at least 866.

## Evidence and amendment policy

Canonical evidence excludes absolute paths, hostnames, elapsed time, process
IDs, incidental timestamps, and unordered-map iteration. It includes every
failure, fallback, truncation, timeout, and capped solve.

Any protocol change made after viewing the corresponding validation or blind
result requires a new numbered protocol and invalidates that result for
confirmatory use. Negative outcomes remain publishable evidence and must not
be silently rerun under a changed generator or gate.

Before the first authoritative run:

1. create a baseline repository commit and tag for the sealed A1.1 state;
2. commit this protocol plus generator code before the public beacon pulse;
3. record source closure and tool versions;
4. run focused tests, full tests, and Ruff; and
5. emit a canonical manifest before any result summary.
