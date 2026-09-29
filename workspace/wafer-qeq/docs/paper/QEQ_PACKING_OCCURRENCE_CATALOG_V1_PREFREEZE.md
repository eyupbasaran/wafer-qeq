# WaferQEq QEq packing occurrence catalog v1 prefreeze

Date: 2026-07-27

Status: **prefreeze; not activated; evidence-ineligible**

The machine-readable candidate is
[`qeq-packing-occurrence-catalog-v1-prefreeze.json`](qeq-packing-occurrence-catalog-v1-prefreeze.json).
This document explains that candidate. Neither artifact opens or names a
protected chemistry parent, frame, graph, occurrence result, compiler result,
Fabric Simulator result, or device result.

The purpose is narrow: make the source-exact
distinct-source/common-terminal occurrence analysis executable after C0 and G0
clear without allowing the later data to change parent selection, placement,
witness selection, null construction, or failure handling.

The candidate does not activate
[`QEQ_PACKING_BRIDGE_SUCCESSOR_V1_2026-07-27.md`](QEQ_PACKING_BRIDGE_SUCCESSOR_V1_2026-07-27.md),
[`C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md`](C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md),
or
[`CHEMISTRY_COHORT_DESIGN_2026-07-26.md`](CHEMISTRY_COHORT_DESIGN_2026-07-26.md).
The exact null counts, periodic-distance bins, graph-switch budget, mixing
diagnostic and floor, public domain-separated seeds, and practical-effect
floors remain null. They must be qualified in development and externally
frozen before any protected graph or occurrence metric is opened.

## 1. Two immutable phases

The design separates an outcome-blind plan from its later source-bound
results.

### Phase 1: parent/lift plan

The phase-1 record is an identity-only
`waferqeq.qeq-packing-parent-lift-plan` v1. It is built from an externally
sealed acquisition and whole-parent partition manifest without opening a
graph-bearing frame payload.

For each parent, it fixes:

- the parent and partition IDs;
- regime, source system, condition, replication, and trajectory-seed
  identities;
- upstream and acquisition-protocol hashes;
- every ordered frame slot and raw-frame binding;
- the atom-set contract;
- the primary rank-grid lift;
- all D4 verification-child IDs; and
- every graph-null and placement-null replicate ID.

The plan contains no adjacency, logical demand, occurrence metric, candidate
tree, schedule, objective, cycle, or timing field. Once externally hashed, it
is immutable. Opening a later payload cannot add, drop, reorder, replace, or
transfer a parent, frame, lift, or null replicate.

The present prefreeze artifact contains no phase-1 parent rows because no
sealed parent manifest is bound.

### Phase 2: occurrence receipt

The phase-2
`waferqeq.qeq-packing-occurrence-receipt` v1 binds each planned frame slot to:

- the canonical C0 manifest and payload hashes;
- the independent raw-source reconstruction receipt;
- the exact current-frame logical-demand graph;
- the primary placement;
- the selected witness record;
- both null-family receipts; and
- integer occurrence metrics.

It also binds the unchanged phase-1 plan and the external activation receipt.
A phase-2 row with no planned slot, a missing planned row, or a substituted
replicate fails closed. A record never embeds its own digest; a separate
receipt hashes its canonical bytes.

## 2. Source admission and the whole-parent unit

Real chemistry admission requires all of the following:

1. C0 image authority `exporter-explicit-integer-v2`;
2. source format `WAFERQEQ_QEQ_SYSTEM` version 2 and QEq style `qeq/reaxff`;
3. a caller-digest-bound C0 envelope pass;
4. an authority-independent raw-source reconstruction pass; and
5. a sealed acquisition, parent, partition, and frame-slot manifest.

Synthetic explicit-integer-v2 frames qualify software only. Diagnostic-v1
frames are permanently inadmissible for source-exact occurrence.

The independent unit is the complete
`source-system x condition x replication x trajectory-seed` parent. All
frames, placements, verification children, and null replicates from a parent
remain together. Inference resamples parents, never frames.

Parents are admitted in canonical parent-ID order solely from the sealed
manifest. Every planned frame is retained in
`(frame_index, source_timestep, frame_id)` order. A cadence or stride is legal
only if it was already frozen from identity metadata. There is no
graph-dependent frame selection, post-selection replacement, partition
transfer, or denominator repair.

The first planned frame has index zero and no predecessor. Every later frame
must agree with both the planned predecessor and C0's backward manifest chain.
Ascending immutable atom IDs and their atomic numbers must remain identical
through the parent. Atom-set drift is a retained parent failure.

## 3. Exact C0 graph

The complete explicit-image operator is validated before communication
adjacency is derived. Only then are multiple periodic images collapsed to
sorted unique, nonself undirected endpoint pairs. Every pair is expanded into
both source-to-consumer directions for the current frame only.

The total atom set comes from the C0 atom array, not only from sources present
in the logical-demand record. An atom absent from that record has an empty
neighbor set and remains in the atom count and pair denominator. No future
frame, trajectory union, or placement information enters C0 graph
construction.

## 4. Graph-blind rank-grid lift

Let `N` be the complete C0 atom count. Sort immutable atom IDs increasingly.
Define:

```text
w = least positive integer with w*w >= N
h = least positive integer with w*h >= N
```

The zero-based atom rank `i` maps to:

```text
x = i mod w
y = floor(i / w)
```

The active PE set is exactly the first `N` row-major coordinates of the
`w`-by-`h` rectangle. Each atom occupies one active PE, there is no colocation,
and unused tail coordinates are not terminals. With a stable atom set, one
parent uses byte-identical placement in every frame.

This construction reads neither the graph nor any compiler or simulator
outcome. It defines structural coordinates only and makes no device-footprint
claim. It prospectively supersedes, and does not reuse, the inspected
development-only CHO105 15-by-7 diagnostic placement.

## 5. D4 verification children

The primary placement has eight registered rectangle-grid actions:

| Action | Coordinate map | Output dimensions |
| --- | --- | --- |
| identity | `(x,y)` | `(w,h)` |
| mirror-x | `(w-1-x,y)` | `(w,h)` |
| mirror-y | `(x,h-1-y)` | `(w,h)` |
| rotate-180 | `(w-1-x,h-1-y)` | `(w,h)` |
| transpose-main | `(y,x)` | `(h,w)` |
| rotate-90-clockwise | `(h-1-y,x)` | `(h,w)` |
| rotate-90-counterclockwise | `(y,w-1-x)` | `(h,w)` |
| transpose-anti | `(h-1-y,w-1-x)` | `(h,w)` |

Children transform the already constructed parent placement and every
coordinate-bearing witness. They are never independently placed, re-seeded,
selected by a result, counted as null replicates, or counted as independent
samples. Identical transformed mapping bytes are deduplicated in action
order.

The verifier checks coordinate bijection, mesh adjacency, inverse and
composition closure, parent-to-child-to-inverse byte equality, metric
invariance, and inverse witness mapping.

## 6. Exact common-suffix witness

For a frame, let `N(u)` be the sorted exact current-frame neighbor set. Enumerate
source pairs `u<v` in atom-ID order and terminals `w` in sorted
`N(u) intersection N(v)`.

A vertical triple passes exactly when:

```text
x_u = x_v
and min(y_u,y_v) < y_w < max(y_u,y_v)
and abs(x_w-x_u) >= 2
```

Its two YX paths have the common directed suffix from bend `(x_u,y_w)` to
`(x_w,y_w)`.

A horizontal triple passes exactly when:

```text
y_u = y_v
and min(x_u,x_v) < x_w < max(x_u,x_v)
and abs(y_w-y_u) >= 2
```

Its two XY paths have the common directed suffix from bend `(x_w,y_u)` to
`(x_w,y_w)`.

The directed-path bytes are compact canonical ASCII JSON for the complete
ordered `[x,y]` vertex list, including bend and terminal. The link count is
one less than the vertex count. Orientation is one of the eight exact values
in the JSON contract, determined by source-ID order and compass direction.

For every passing source pair, choose the lexicographic minimum:

```text
(source_atom_lo,
 source_atom_hi,
 terminal_atom_id,
 normalized_orientation,
 directed_path_bytes)
```

This rule reads no candidate portfolio, schedule, congestion price, objective,
optimizer state, cycle count, or timing. Complete-tree matching is not
required and cannot filter a row.

## 7. Integer metrics

Every primitive metric is a nonnegative integer:

```text
possible_source_pairs       = N*(N-1)/2
common_source_pairs         = count{u<v : N(u) intersection N(v) nonempty}
common_neighbor_triples     = sum_{u<v} |N(u) intersection N(v)|
suffix_source_pairs         = count{u<v with a selected passing witness}
suffix_edge_sum             = sum of selected suffix link counts
fused_suffix_word_edge_sum  = 2 * suffix_edge_sum
```

The three reported fractions are exact numerator/denominator pairs:

```text
common_pair_fraction = common_source_pairs / possible_source_pairs
suffix_pair_fraction = suffix_source_pairs / possible_source_pairs
suffix_edge_mass      = suffix_edge_sum / possible_source_pairs
```

JSON floating-point ratios are forbidden. The common-neighbor triple count is
a checksum and descriptive load measure, not an enrichment statistic under a
degree-preserving null.

Frame records are computed first. A parent summary is the equal-frame,
exact-rational mean over every planned frame. A failed planned frame fails the
parent rather than changing its denominator. Likewise, a null center is the
exact arithmetic mean over every required valid replicate; a missing or failed
replicate fails that parent's null instead of changing the replicate
denominator.

Candidate-level occurrence is disabled in v1. Enabling it requires a new
freeze with a workload-only, isometry-equivariant family registry that cannot
read schedules, congestion prices, objectives, optimizer state, or outcomes.

## 8. Conditional graph null

The graph null is
`degree-element-distance-label-switch-v1`. It is explicitly a nonphysical
conditional network null, not a synthetic chemistry trajectory.

Each simple logical edge has:

- a sorted endpoint atomic-number pair; and
- a sorted multiset of periodic-distance-bin IDs, one for every explicit-image
  operator entry collapsed into that edge.

A proposal selects two distinct edges with the same endpoint-element role
signature, orients them by element role and canonical atom-ID rules, and
cross-switches aligned endpoints. Reject a repeated selected edge, self loop,
duplicate proposed edge, unchanged edge set, or endpoint-element mismatch.
Each removed edge token carries its original distance-label multiset to its
corresponding new edge.

This preserves exactly:

- the atom and edge sets' cardinalities;
- simple-graph status;
- every atom's degree;
- global element-pair counts; and
- the global periodic-distance-label multiset.

The proposed pair's molecular distance is deliberately not recomputed. In a
cutoff-complete QEq graph, requiring a new nonedge to reproduce an in-cutoff
physical-distance bin can make the switch support empty. Carrying the labels
defines the conditional null honestly, but it does not make the rewired graph
physically realizable.

The exact distance bins, replicate count, proposal budget, mixing diagnostic,
mixing floor, and seed registry are unresolved activation fields. Failed
chains and replicates are retained, with no replacement beyond the frozen
proposal budget.

## 9. Placement nulls

Both placement nulls keep the current-frame graph, mesh, and active PE set
fixed.

The primary null permutes all parent atom IDs over the active PE set. The
mandatory sensitivity null permutes only within atomic-number strata, thereby
preserving each element's baseline PE footprint.

Each permutation uses descending Fisher-Yates driven by a future frozen,
domain-separated counter digest. A bounded integer uses exact rejection
sampling; digest modulo without rejection is forbidden. Replicate `r` is
generated once from the parent identity and reused byte-for-byte over every
frame in that parent. D4 children transform that permutation and never create
another replicate.

The exact replicate count and seed registry are unresolved activation fields.
A combined graph-plus-placement null is disabled. A later separately frozen
secondary analysis may pair matching replicate IDs, but it cannot replace or
rescue either primary null.

## 10. Deterministic failures

Every planned unit receives one terminal disposition, selected by this
precedence:

1. `schema-invalid`;
2. `source-closure-drift`;
3. `parent-partition-invalid`;
4. `frame-chain-invalid`;
5. `source-authority-invalid`;
6. `raw-source-reconstruction-invalid`;
7. `c0-envelope-invalid`;
8. `demand-graph-mismatch`;
9. `atom-set-drift`;
10. `mesh-infeasible`;
11. `lift-mismatch`;
12. `d4-equivariance-invalid`;
13. `witness-reconstruction-mismatch`;
14. `graph-null-construction-failed`;
15. `placement-null-construction-failed`;
16. `independent-verifier-mismatch`; or
17. `feasible`.

A failure has an independent witness, remains in the catalog, and is never
replaced. An occurrence count or effect can never be a failure or exclusion
reason.

## 11. Activation remains blocked

Activation is forbidden until all of the following are non-null, reviewed,
hash-bound, and externally frozen:

- G0 repository, license, remote, and source custody;
- the real v2 exporter and independent raw-source verifier;
- the acquisition, parent, partition, and ordered frame-slot manifest;
- exact systems, conditions, replications, trajectory seeds, and cadence;
- both schemas, builders, and the independently implemented verifier;
- graph-null and placement-null replicate counts;
- the periodic-distance bin grid;
- the graph-switch proposal budget, mixing diagnostic, and mixing floor;
- the domain-separated seed registry;
- practical-effect floors for both suffix metrics;
- complete source closure; and
- an external activation receipt.

Any unresolved field, source drift, premature protected-data inspection, or
missing receipt fails closed. No result threshold may be weakened after a
protected graph or occurrence metric is opened.

## 12. Claim boundary

At present these artifacts establish only an inactive, deterministic
source-independent contract candidate. Synthetic explicit-integer-v2 fixtures
may verify software semantics.

After every gate clears prospectively, the two-phase execution may support a
source-exact statement about structural occurrence or enrichment relative to
the named conditional nulls over whole parents. It cannot establish chemistry
accuracy, a naturally occurring matched whole-tree strict pair, compiler
benefit, Fabric Simulator cycle improvement, or physical WSE-3 performance.
