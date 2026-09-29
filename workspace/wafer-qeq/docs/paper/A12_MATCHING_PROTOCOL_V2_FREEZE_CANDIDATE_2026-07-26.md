# A1.2 matching protocol v2 freeze candidate

Date: 2026-07-26

Status: **freeze candidate requiring review, commit, and an independent
external timestamp before implementation or evaluation**.

Normative artifact:
`docs/paper/a12-matching-protocol-v2-freeze-candidate.json`

Normative artifact SHA-256:
`a7d96b2ec59e3a51825ff050345ae4192899ac84b691c1b0e4eb50cc03511e5e`

This companion is explanatory. The byte-exact JSON is authoritative.

## What this candidate does

It prospectively defines a new A1.2 admission identity:

`due-first-stagewise-canonical-maxcardinality-v2`

The matching engine identity is:

`componentwise-capacitated-dinic-canonical-witness-v2`

The policy preserves due-first stage composition and exact maximum
cardinality, but replaces the A1.1 powers-of-two incidence-vector tie break
with one completely specified deterministic Dinic witness. It also adds a
growing connected matching microfamily that component decomposition cannot
turn into bounded independent queries.

This document does not implement the policy, authorize a pilot, run
Experiment 014 or 015, or report a result. Any implementation or
corresponding evaluation before review, commit, and external timestamp is
exploratory and cannot become confirmatory evidence under this version.

## Why a new policy identity is necessary

The sealed v1 static matcher exactly maximizes:

```text
(cardinality, x_1, x_2, ..., x_m)
```

where candidates are ordered by `(priority, candidate_id)`. Its
powers-of-two min-cost encoding is exact, but its scalar width grows with
candidate count and its successive-shortest-path loop can execute one
whole-graph search per accepted unit.

The M1 decision found no reviewed implementation that preserves that exact
incidence-vector objective while also avoiding candidate-by-candidate graph
work on a growing connected component. Relabeling a deterministic max-flow
witness as lexicographically equivalent would be scientifically wrong.

Protocol v2 therefore changes the tie break openly:

- exact maximum cardinality remains mandatory in each stage;
- the selected IDs may differ when multiple maximum-cardinality sets exist;
- the old exact matcher remains a bounded independent control; and
- end-to-end consequences face the unchanged epoch, batch, verifier, and M4
  gates.

## Exact stage semantics

For one epoch-slot frontier:

1. Normalize candidates by the six signed fixed-width priority components,
   then `candidate_id`.
2. Put a candidate in Stage D exactly when `due_operation_count > 0`.
3. Solve Stage D to exact maximum cardinality.
4. Assign concrete sender and receiver names canonically.
5. Subtract both endpoint uses and exact per-name uses.
6. Recompute residual effective capacities.
7. Solve Stage N, containing exactly the non-due candidates, to exact maximum
   cardinality.
8. Assign residual names and return the union sorted by `candidate_id`.

Solving the union of due and non-due candidates once is nonconforming.

At one endpoint, named resources are fungible. If name entries exist, its
effective capacity is the minimum of residual base capacity and the sum of
residual per-name capacities. If no entries exist, the generic primitive
uses residual base capacity. The A1.2 adapter requires concrete nonempty
resource names, so a missing positive inventory fails before matching.

Only candidates incident to a zero-effective-capacity endpoint may be
removed. Parallel candidate IDs remain distinct.

After a stage selection, resource names are expanded in ascending NFC
Unicode scalar order, repeated by capacity. Selected incident candidates are
sorted by the canonical candidate key and zipped to the required slots.
Sender and receiver assignment are independent.

## Coefficient-free deterministic flow

For each surviving connected component, build:

```text
S -> sender u -> one unit candidate edge -> receiver v -> T
```

`S -> u` and `v -> T` have the endpoint's effective capacity. Every
candidate has its own unit edge, including parallel candidates. Connections
are created in the frozen source-sender, candidate, receiver-sink order, with
canonical keys. Every forward connection has a reverse residual record.

The engine runs deterministic Dinic:

- complete FIFO BFS to exhaustion, scanning every residual adjacency record;
- a persistent-cursor depth-first blocking phase in frozen adjacency order;
- immediate application of each discovered source-to-sink path; and
- another complete BFS until the sink is unreachable.

Every source-to-sink path crosses one unit candidate edge, so each applied
path has bottleneck one. The final unit candidate flows define the witness.

There are no costs, potentials, Dijkstra rounds, weighted candidate labels,
variable-width tie bitsets, or candidate-by-candidate feasibility solves.

Component decomposition is exact for cardinality because components share
neither endpoint capacity nor candidates. It is not allowed to prune or
split a connected component by size, timing, family, or priority.

## Canonical is not lexicographic-v1

With unit capacities, order:

```text
c1 = (u1, v0)
c2 = (u0, v0)
c3 = (u1, v1)
c4 = (u0, v1)
```

The v1 incidence-vector objective chooses `{c1,c4}`. With senders traversed
as `u0,u1`, the frozen v2 flow chooses `{c2,c3}`. Both have exact cardinality
two.

This difference is intentional and must be visible in evidence. v2 is
selected-ID equivalent to v1 only when the maximum candidate set is unique.
If the selected IDs agree, canonical resource assignments must agree as
well.

## Fixed-width arithmetic

The protocol requires:

- checked unsigned 128-bit IDs, indices, capacities, flows, cardinalities,
  levels, counters, and structural counts;
- exactly six checked signed 128-bit priority fields;
- a reached bit plus unsigned level, not a `-1` sentinel;
- checked arithmetic with fail-closed overflow and underflow; and
- no floats or candidate-count-width values in matching semantics.

Powers-of-two objectives, variable-width bit labels, and opaque library
arithmetic are prohibited. Overflow retains the exact ledger prefix, marks
the measurement incomplete, and fails the case and incident ratios.

## Measurement contract

The candidate binds the red-teamed 20-counter addendum:

`e87bd2f6e1a940cb1af2809fa851cd121fbd8e5453508b0efeb2be616372752a`

The normative JSON maps all 20 counters. Matching-specific rules include:

- every component, BFS, DFS, replay, update, extraction, and assignment edge
  inspection counts as `matching_edge_scans`;
- zero-capacity, saturated, wrong-level, rejected, already-seen, repeated,
  and failed-search edges still count;
- each full reached/level or next-arc reset counts the exact component node
  count as `matching_node_scans`;
- a first BFS distance label counts as one
  `matching_edge_relaxations`;
- every applied unit path counts once as `matching_augmentations`;
- path replay scans each path edge again;
- actual queue, map, index, collision, rebalancing, move, and rewrite work is
  charged to `index_record_visits` when a more specific scan counter does not
  represent it; and
- explicit matching sorts use the unchanged
  `n*ceil(log2(max(2,n)))` sort proxy.

The invariant `matching_edge_relaxations <= matching_edge_scans` holds at
query, stage, attempt, and compile scope. An opaque max-flow library without
exact node-, edge-, and index-event instrumentation is nonconforming.

Parent Experiment 014 still uses the checked sum of all 20 counters and the
simultaneous eight-type structural peak. Counter definitions and weights do
not change by policy arm.

## Connected growing stress family

The additive microfamily is:

`connected-cyclic-three-lane-bmatching-v2`

For `n = 64, 128, 256, 512, 1024`, create unit-capacity senders `u_i`,
receivers `v_i`, and three candidates:

```text
lane 0: (u_i, v_i)
lane 1: (u_i, v_(i+1 mod n))
lane 2: (u_i, v_(i-1 mod n))
```

Use `candidate_id=3*i+lane` and
`priority=(lane,i,0,0,0,0)`. Every candidate is due. One sender resource and
one receiver resource of capacity one exist per endpoint.

The graph has:

- `n` senders;
- `n` receivers;
- `3n` candidates;
- exactly one connected component; and
- known maximum cardinality `n`.

Lane 1 connects the alternating endpoint ring and lane 0 supplies a
constructive perfect matching. Thus decomposition cannot hide matching
growth behind small components.

The direct matching-work metric includes materializations, node scans, edge
scans, relaxations, augmentations, matching-phase index visits, and
matching-phase sort proxy. Its adjacent implied-doubling gate is at most
`2.5` after the first pair. The simultaneous matching node-plus-edge
structural peak has the same gate. Two or more work ratios above `3.0`
prohibit a matching-scalability claim.

This direct microfamily supplements rather than replaces the parent
end-to-end scheduler families.

## Exact v1 control

The sealed source
`src/waferqeq_compiler/bmatching.py` at
`fb229283a391bafb19d10432c1c9deaafbb17f9caa45c52ba43a9e3d3e8f8d97`
remains the independent exact control.

The control covers:

- all 50 existing development exact cases at the stage boundary;
- exhaustive simple bipartite graphs through `3 x 3`, capacities zero
  through two, and frozen named-resource modes;
- parallel and two-stage residual-resource hand cases; and
- connected-family cases at `n=4,8,16,32`.

In the prospective parent matrix, v2 occupies the former b-matching arm and
the unchanged reverse-urgency greedy comparator remains second at each of the
four frozen horizons. Exact v1 controls execute outside that portfolio:
their schedules cannot replace failures or enter portfolio selection.

Required equality is stage cardinality, feasibility, unique-optimum IDs, and
resource assignments when IDs agree. Selected-ID divergence on a nonunique
maximum is recorded but is not a failure. v1 is never a runtime fallback,
and v2 never emits an approximated `encoded_priority_cost`.

## Gates retained and added

The parent gates remain:

- 100% independent schedule verification;
- zero unexpected fallback and truncation;
- 50/50 development exact-case epoch matches;
- M4 at no more than 19 epochs and 1010 batches;
- zero M4 packing fallback and truncation;
- work and simultaneous structural implied doubling at most 2.5 after the
  first adjacent pair; and
- byte equality under `PYTHONHASHSEED=0,1,777`.

v2 additionally requires:

- 100% stage-cardinality agreement with exact v1 controls;
- 100% independent endpoint and per-name replay;
- 100% selected-ID agreement when the maximum set is unique;
- one connected component and cardinality `n` at every connected-family
  size;
- byte equality for canonical, reverse, and SHA256-ranked candidate input
  permutations;
- zero matching fallback, truncation, family switch, size switch, or
  unbounded delegation to v1; and
- complete scan and structural ledgers.

## Stop and failure rules

A correctness, determinism, instrumentation, arithmetic, source-identity, or
component-structure failure stops the case and later authoritative cases.
The negative result and exact prefix remain evidence.

Timeout and memory kill have null metrics. Partial counters are diagnostic
only, and incident ratios fail. No failure may be omitted, converted to
infeasibility, or repaired by a silent retry after inspection.

The first externally timestamped authoritative result remains registered,
including when negative.

## Claim boundary

If every gate passes, the defensible statement is:

> WaferQEq v2 uses deterministic due-first, stagewise exact
> maximum-cardinality admission with a frozen coefficient-free Dinic witness,
> including on a growing connected matching family; end-to-end schedule
> quality is evaluated against independently frozen gates.

It is not permissible to call v2 exact lexicographic matching, the same
matching objective as v1, or selected-ID equivalent on nonunique maxima.
Host scheduler work is not Fabric Simulator or physical WSE-3 performance.

## Unresolved formal details

These are explicit review items, not hidden claims:

1. The standard integral max-flow correctness argument has not yet been tied
   to a reviewed implementation source closure.
2. No specialized subquadratic worst-case scan bound is claimed for arbitrary
   capacitated connected inputs. Use the conservative standard Dinic bound;
   a passed connected-family gate is family-specific empirical evidence.
3. Priority arity six is tied to the current injected admission record.
4. Concrete index visits and stored-record lifetimes await a frozen
   instrumented representation.
5. The new witness can change later frontier states; the retained quality
   gates measure rather than assume the end-to-end consequence.

## Activation sequence

Before implementation:

1. Independently review the normative JSON and reproduce its proofs and
   non-equivalence witness.
2. Commit the JSON, this companion, focused validators, reviewed inputs, and
   baseline source state.
3. Obtain an independently verifiable external timestamp over the commit and
   protocol digest.
4. Publish a separate activation manifest.

Before any evaluation, freeze implementation, counters, structural registry,
generators, controls, attempt plan, and evidence schema; then pass focused,
exhaustive, full-suite, Ruff, seal, hash-seed, and input-permutation checks.

No Experiment 014, Experiment 015, connected-family, pilot, or diagnostic
case corresponding to v2 may run before those steps.
