# Experiment 017 v3 design prefreeze protocol

Date: 2026-07-27  
Status: prospective design protocol; no workload or outcome is authorized

## Decision

`A2-CP-DEV-v2` is rejected before workload construction. It remains immutable
historical metadata and is not filtered into the scientific corpus. Its
complete outcome-free disposition is reconstructed by `v2_disposition.py`.

The v2 disposition binds all 672 plans and has canonical SHA-256
`caaa32e6df01e9cc1a9958ddc2384be3234d823949c3c59c2c234b5f46156303`.
All plans are rejected because the design lacks construction semantics.
There are also plan-local defects:

| Defect | Cases |
| --- | ---: |
| multicast-trunk motif with fewer than two remote terminals | 12 bases |
| two vertex-disjoint focal regions require more PEs than exist | 6 bases |
| disjoint motif lacks two cycle-bearing regions | 27 bases |
| crossing-swap motif lacks a 3-by-3 domain | 18 bases |
| minimum transfer-event count exceeds the validated exact-oracle cap | 19 bases |
| unique bases carrying at least one plan-local defect | 73 bases |
| child inherits at least one base defect | 54 children |
| rectangular transpose requires a mesh different from frozen axes | 50 children |
| unique cases carrying at least one plan-local defect | 163 |

Dropping or replacing those plans after construction would destroy the
frozen balance structure. V3 therefore uses a new design ID, new namespaces,
and new literal tables selected only after structural feasibility is known.
No v2 identifier or row is relabeled as v3.

## Prospective v3 identity

- design ID: `A2-CP-DEV-v3`;
- calibration namespace: `dev-cal-v3`;
- exact-oracle namespace: `dev-oracle-v3`;
- scale namespace: `dev-scale-v3`; and
- status before activation:
  `development-candidate-unactivated`, `planned-unexecuted`,
  `evidence_eligible=false`.

The v2 base counts of 96 calibration, 192 oracle, and 192 scale plans are
targets, not constraints. They may be retained only if an outcome-free
feasibility catalog contains a balanced all-success design at those counts.
Otherwise the counts or axis domains change prospectively and the reason is
frozen.

## Motif-core red-team status

The outcome-free focal-core source now contains eight legal I/A graph
templates, but independent review rejects treating them as eight independent
mechanisms or as Stage-F-ready workloads. The source remains
`evidence_eligible=false`.

The primary mechanism candidate is `packing-shared-detour`. Its exact
3-by-3, distinct-source, common-consumer core is now the `m=1` member of the
square strict-pair family proved for every positive integer `m` in the
restricted four-state abstract model. Canonical source-only members are
registered for exact production checks at `m=1,2,3`. The current production
portfolio contains the intended `pruned-yx` incumbents and `pruned-xy`
alternatives at all three registered scales, but also contains
`congestion-priced-terminal-attachment` candidates at `m=2,3`. Candidate
closure and optimizer endpoints are therefore scale-specific production
facts, not consequences of the all-`m` theorem. The dated development
calculation and regressions remain development evidence, not runtime,
simulator, chemistry, or hardware outcomes. `causal-path-release` is a
secondary joint-release mechanism. Cut, hotspot, and crossing are exchange
controls; trunk remains exploratory until an exact endpoint-capacity
essential-pair witness exists; disjoint and symmetric are
topology/equivariance controls. The eight labels are not eight independent
replications.

Before Stage F, an executable structural-fingerprint registry must freeze the
mechanism hierarchy, overlap matrix, nuisance vector, and control roles.
Between-motif core performance comparisons are forbidden.

## Primary matched packing study

The confirmatory primary study is not an eight-motif omnibus. It targets at
least 32 distinct feasible parent scaffolds that were not selected from an
outcome-bearing search. Every primary parent supplies one capacity pair:

1. strict-pair main with `max_batch_words=2p`; and
2. the byte-identical main construction with `max_batch_words=p`.

Across this intervention only `max_batch_words` changes. Workload, incumbent
and candidate bytes, family IDs/order, payload, slots, endpoint capacities,
named resources, resident capacity, compiler/runtime closure, and run-order
rules are identical. Partial pairs, post-selection replacement, and nuisance
adjustment are forbidden.

The landed square-family evidence does not establish an executable
overlap-broken matched sham or null control. The square family is the main
mechanistic construction and cannot serve as its own control. Before any
simulator-mechanism claim, a production-bound matched control and
endpoint-native equivalence margin must be prospectively frozen, or that
control claim must be removed in a new protocol version. No source-only
structural sketch can be counted as a successful confirmatory parent.

For lower-is-better exact lexicographic objective `O`, define essential pair
indicator `E=1` exactly when `O(AA)<O(II)`, `O(AI)>=O(II)`, `O(IA)>=O(II)`,
and the exact A<=2 optimum strictly improves on the exact A<=1 optimum. The
preregistered construction-to-simulator-readiness gate requires:

- zero construction, verification, or exact-solver exclusions;
- main/`2p`: `E=1` in at least 28 of 32 parents;
- main/`p`: `E=0` in at least 28 of the same parents;
- at least 24 `2p -> p` losses of `E`, with at most two reverse switches;
- on successful main/`2p` cases, launched batches are the first gain
  component in at least 90 percent while word-hops and transit are exactly
  matched; and
- producer and independent exact solvers agree on every objective and mapped
  optimal-pair set.

Transforms are verification children, never additional independent samples.
The dated development witness is design input only and cannot enter these
counts. If fewer than 32 complete capacity pairs exist, revise the generator
or parent domain and issue a new protocol version before any confirmatory
execution.

## Objective-to-simulator transduction and claim levels

The authoritative packing-specific pre-outcome contract is
`docs/paper/a2-packing-capacity-transduction-protocol-v1-prefreeze.json`.
The older generic epoch-direction candidate remains historical context but
its unconditional epoch/cycle sign rule is inapplicable to this construction:
the exact primary difference is in launched batches while occupied epochs
tie.

The all-positive-`m` restricted-model proof is
`docs/paper/EXPERIMENT017_SQUARE_STRICT_PAIR_THEOREM_V1_2026-07-27.md`.
The bounded source and verification paths are:

```text
experiments/017_a2_critical_pair_development/strict_pair_family_contract_v1.py
tools/verify_experiment017_strict_pair_family.py
tests/test_experiment017_v3_strict_pair_family.py
```

The independent verifier reconstructs the family without importing the
producer, compiler, scheduler, `MulticastTree`, or optimizer. The canonical
member hashes are:

```text
m=1  68420d78bf760146fc49ba015c8fe4e1335a93318b7c3a90df53942743897f7a
m=2  8de649df248c58d1a3c29a4ef230fc0948b0001b22ae6602cdf79e4cc8534bb9
m=3  782e2db057432d9f53ad585241ada5762624b5e0e1a36d9b268ae0b1fd739cb8
```

The canonical family-registry SHA-256 is
`1935961345c774ae462740f37f0bf16defc207327a1f9b7a30f8af073fb43207`.
The registry verification replays 48 independent fixed-path cells:
three registered `m` values, payloads `p=1,2`, capacities `2p,p`, and states
`II,AI,IA,AA`. Production fixed-path, candidate-portfolio, and A1/A2 checks
cover the same `m=1,2,3` and `p=1,2` boundary.

For every positive integer `m`, use a `(2m+1)`-by-`(2m+1)` mesh, consumer
`t=(0,0)`, and sources `s0=(m,m)`, `s1=(2m,m)`. The registered YX incumbents
and XY alternatives are:

```text
I0 (m,m)->(m,0)->(0,0)       A0 (m,m)->(0,m)->(0,0)
I1 (2m,m)->(2m,0)->(0,0)     A1 (2m,m)->(0,m)->(0,0)
```

Every displayed segment expands into unit directed mesh edges. The `m=1`
member is the original 3-by-3 development core; with row-major `rank=3y+x`,
consumer `PE0`, and sources `PE4,PE5`, its paths are:

```text
I0 4->1->0       A0 4->3->0
I1 5->2->1->0    A1 5->4->3->0
```

In state order `II,AI,IA,AA`, the all-`m` directed-overlap signature is
`m,0,0,2m`. The exact objective field order is occupied epochs, launched
batches, maximum directed-link batches, payload word-hops, and
transit-resident words. The restricted four-state theorem gives:

```text
capacity 2p: II=(3m,4m,1,5mp,(5m-2)p)
             AI=IA=(3m,5m,1,5mp,(5m-2)p)
             AA=(3m,3m,1,5mp,(5m-2)p)
capacity p:  II=AA=(3m,5m,2,5mp,(5m-2)p)
             AI=IA=(3m,5m,1,5mp,(5m-2)p)
```

Thus `O_2p(AA)<O_2p(II)<O_2p(AI)=O_2p(IA)`: A1 remains at `II` and A2 reaches
`AA` in the restricted neighborhood. Production checks reproduce that result
for every registered `(m,p)` pair. At capacity `p`, A1 and A2 must still
select byte-identical paths and objectives within each registered pair, but
the production endpoint is scale-specific:

| `m` | production endpoint at capacity `p` | role-0/role-1 families |
| ---: | --- | --- |
| 1 | `IA` | `incumbent`, `pruned-xy` |
| 2 | `A0+C1` | `pruned-xy`, `congestion-priced-terminal-attachment` |
| 3 | `I0+C1` | `incumbent`, `congestion-priced-terminal-attachment` |

These endpoints hold for checked payloads `p=1,2`. The abstract equality
`O_p(AI)=O_p(IA)` neither closes the production candidate portfolio nor
selects a canonical full-portfolio endpoint at other scales.

The all-`m` theorem assumes retention and merging at ordinary transit PEs and
local-plus-transit merging at `s0`, with resident capacity of at least `2p`.
The bounded abstract profile supplies `4p`, but no landed artifact proves
that emitted runtime packetization performs either merge. Runtime merge
legality, Fabric Simulator packet/flit/activity behavior and cycle or
throughput effects, occurrence under chemistry-derived QEq traffic, and
physical WSE-3 execution all remain unverified.

An exact epoch tie is `non-informative`, never concordant or discordant.
Before outcome visibility, select one homologous activity endpoint from
routed-batch events, packets, flits, or directed-link activity; cycles cannot
substitute for it. With `Delta_M(C)=M(A2,C)-M(A1,C)`, the primary mechanism
alternative is `I_M=Delta_M(2p)-Delta_M(p)<0`. Separately, the
simulator-performance hypothesis is
`I_C=[cycles(A2)-cycles(A1)]_2p-[cycles(A2)-cycles(A1)]_p<0`.
A cycle tie preserves only lower claim levels; a regression rejects the
performance claim.

Claims advance independently through: abstract strict-pair theorem, exact
bounded producer/verifier/oracle and optimizer implementation, runtime merge
mechanism, simulator mechanism, simulator cycle/throughput performance,
chemistry occurrence/end-to-end QEq relevance, and physical WSE-3 hardware.
Passing one level never activates the next.
## Required two-stage freeze

### Stage F: feasibility catalog

Enumerate the registered motif-by-axis candidate universe using only
construction predicates. For every candidate record exactly one of:

1. `feasible`, with canonical workload, profile, incumbent-recipe, motif
   witness, and transformability hashes; or
2. `structural-failure`, with one registered failure code and an independent
   witness.

The catalog may not contain schedules, objectives, optimizer traces, oracle
labels, cycle counts, wall times, or simulator/device observations. Search
order, failure precedence, and candidate bytes must be deterministic. There
is no retry or random resampling.

### Stage T: feasible table selection

Select literal v3 tables only from Stage-F `feasible` records. The table
selector optimizes registered marginal and pairwise-balance criteria using
only axes, motif, and feasibility. It may not read a schedule or outcome.
The selector, objective tuple, tie rule, selected rows, all balance audits,
and the complete feasible-pool hash are frozen together.

Every selected v3 base must construct. A construction failure after the table
freeze invalidates the design version; the row is not dropped or replaced.

For the generic factorial catalog, one structural-skeleton ID excludes exactly
`incumbent_family` and `resource_pressure`; all 12 arms must be feasible before
the skeleton enters Stage T, and Stage T selects at most one arm per skeleton.
The primary packing quartet is a separately declared matched cluster and must
retain all four cells; its parent, not its cells, is the independent unit.

## Exact case-plan contract

Each case must contain:

- schema, version, design ID, case ID, namespace, and cluster ID;
- variant, parent ID, and parent plan SHA-256;
- immutable `design_axes` used for base-cluster treatment allocation;
- actual `realized_axes`, including the child's realized mesh;
- semantic value roles and their numeric-ID mapping;
- complete transform record;
- feasibility expectation and construction-contract hashes; and
- explicit development, activation, execution, and evidence boundaries.

For every case, `value_count >= 2` and
`1 <= remote_terminals_per_value <= width*height-1`. Each demand has one
source and exactly the registered number of distinct non-source remote
terminals. PE reuse between different demands is permitted and recorded.
Every demand uses the registered payload. Construction and candidate order
use semantic roles, never accidental current numeric value IDs.

## Coordinates and transformations

Use integer coordinates with origin `(0,0)`, `+x` east, and `+y` north.
Row-major PE IDs are serialization only and must not break geometric
equivalence.

- `mirror-x`: `(x,y) -> (width-1-x,y)`;
- `transpose-main`: `(x,y) -> (y,x)`, with
  `(width,height) -> (height,width)`; and
- `reverse-values`: `value_id -> value_count-1-value_id`.

The spatial generators close the rectangular-grid dihedral action. Value
reversal is an involution and commutes with every spatial map. The checker
must prove PE bijection, adjacency preservation, inverse and composition
laws, dimension mapping, and parent-to-child-to-inverse byte equality.

Transforms apply to sources, terminals, semantic roles, directed edges,
motif witnesses, background sets, profile bindings, incumbent recipe, and
candidate identities. A child is materialized by transforming its parent; it
is never re-seeded or independently placed. `design_axes` remain the parent
allocation for cluster accounting, while `realized_axes` describe the child.
Raw row-major bytes are compared only after inverse recanonicalization.

## Equivariant candidate construction

Every PE carries a transported semantic coordinate label. Candidate
decisions use semantic role order, family ordinal, semantic coordinates, and
semantic edge/path bytes. PE rank may be used only for final IR
serialization.

Version the families so changed semantics cannot be silent:

- `frame-pruned-xy-v1`;
- `frame-pruned-yx-v1`;
- `frame-shortest-path-union-v1`; and
- `frame-static-priced-terminal-attachment-v1`.

The required equation is
`C(g*workload, g*frame) = g*C(workload, frame)`, including family identity,
deduplication, and order. Under transpose, XY and YX family identities swap.
Adversarial tests must include geometries where row-major and
transformed-row-major tie winners differ. An explicit mapped-parent
candidate set for children is the minimum acceptable fallback.

Every focal `I_k` and `A_k` must be present byte-for-byte in the complete
registered candidate portfolio before the motif predicate is evaluated.
Stage-F receipts bind the family-registry closure, complete ordered
candidate-set hash, and family ordinal, candidate ordinal, canonical semantic
tree bytes, and tree hash for each I/A tree. `I_k` must equal the frozen
noncircular incumbent-recipe candidate. `A_k` is the minimum
`(family_ordinal,candidate_ordinal,canonical_semantic_tree_bytes)` satisfying
the frozen predicate; content hashes are integrity bindings only.

## Noncircular incumbent

The constructor outputs trees and an incumbent recipe, never a schedule.
For each value `v`, construct workload-only reference trees `X_u` and `Y_u`
for every other value `u`. For directed semantic edge `e`, define:

```text
L_minus_v(e) =
  sum over u != v of payload(u) *
  (1[e in X_u] + 1[e in Y_u])

cost_v(e) = 1 + L_minus_v(e)
```

The static-priced attachment family uses this positive integer cost. It may
not accept a schedule, inspect batches, or use optimizer state. The selected
incumbent family constructs one tree per value from the same workload and
semantic frame. Later treatments must receive the identical independently
verified initial schedule bytes, or identical construction work must be
charged to every arm.

## Resource-pressure formulas

For payload words `p`, freeze:

| Tier | slots/epoch | batch words | outgoing/incoming | resident words | resources |
| --- | ---: | ---: | ---: | ---: | --- |
| tight | 1 | `p` | 1/1 | `p` | `send0`, `recv0` |
| knee | 2 | `2p` | 1/1 | `2p` | `send0`, `recv0` |
| loose | 4 | `4p` | 2/2 | `4p` | `send0..1`, `recv0..1` |

These bundled tiers are exploratory axes, not the causal intervention for the
primary packing claim. The primary quartet holds every field fixed and changes
only `max_batch_words` from `p` to `2p`.

Every named resource has capacity one. The feasibility witness must record
the formula ID and every derived field. Tests must prove nesting,
payload-safety, and existence of a fully serialized legal execution for
every selected tree set. If these tiers do not expose distinct active
constraints in the outcome-free feasibility catalog, revise the formulas
before the table freeze, not after execution.

## Span and background placement

Let `D=width+height-2`, `L=max(1,floor(D/3))`, and
`G=ceil(2D/3)`. The predicate receives exactly two focal groups, each
containing exactly `remote_terminals_per_value` source-to-remote Manhattan
distances:

- `local`: every focal distance is at most `L`;
- `global`: every focal distance is at least `G`; and
- `mixed`: at least one focal distance is at most `L` and at least one is at
  least `G`.

The workload-level mixed predicate remains feasible when there is only one
remote terminal per focal value.

For `N=value_count-2` nonfocal roles, the active-background count is:

```text
zero        0
one-third   ceil(N/3)
two-thirds  ceil(2N/3)
```

Hash-rank semantic nonfocal roles once from a structural-skeleton seed bound
to the parent base and excluding exactly the `incumbent_family` and
`resource_pressure` arm axes. Every child inherits that seed and partition;
its distinct case-plan hash must never re-seed roles. When `value_count=2`,
`background_load` must be `zero`.

Every motif declares a nonempty ordered directed semantic set `H`. The
interim source field is named `pressure_edges`; before Stage F it must become
an exact designated-edge binding reconstructible from the motif witness.
`H` is a synthetic construction stratum, not proof of pressure, a hotspot, or
an active constraint. Those names are reserved for later algebraic or
schedule certificates.

Under the frozen incumbent recipe, every active-background tree intersects
`H`, every passive-nonfocal tree avoids `H`, and focal trees obey the motif
predicate. The receipt records every intersection and
`fixed_background_words(e)` for each ordered `e in H`. Children transform
the parent `H` and background bytes without reselection. If no placement
satisfies all conditions, that candidate is structurally infeasible.

Core coordinates are lifted by a finite rectilinear-subdivision contract:
apply one registered spatial action, then strictly increasing target x/y
coordinate maps. A unit template edge maps to the unique directed row or
column chain between mapped endpoints. Require injective vertices, in-bounds
chains, and no unintended intersections; enumerate and deduplicate mapped
bytes canonically. Source/remote distances are derived from the final
coordinates, never supplied independently.

The template remote count is a core arity, not a promise that larger R works.
For larger R, a deterministic I/A-common extension forest must attach once
per component, avoid H and motif-sensitive edges, preserve every predicate
and candidate identity, and re-pass full-tree validation. Otherwise the cell
fails `motif-domain-infeasible`.

## Nonnegotiable planted-motif predicates

Write every predicate over sources, terminals, directed edges, cuts, branch
points, and explicit PE/link regions. A planted motif never promises an
objective improvement.

Let `I0,I1` be focal incumbent trees and `A0,A1` be designated registered
alternatives.

1. `packing-shared-detour`: this is the `m=1` base member of the separately
   recorded square strict-pair family. The roles have distinct sources `(1,1)` and
   `(2,1)` and common remote `(0,0)` on a 3-by-3 mesh. The role-0 paths are
   `(1,1)->(1,0)->(0,0)` and `(1,1)->(0,1)->(0,0)`; the role-1 paths are
   `(2,1)->(2,0)->(1,0)->(0,0)` and
   `(2,1)->(1,1)->(0,1)->(0,0)`. Each role preserves edge count and terminal
   depth under I-to-A. The alternatives share the declared two-edge path;
   the incumbents share exactly `(1,0)->(0,0)`; mixed states share no directed
   edge. In state order II,AI,IA,AA, the designated alternative-path
   role-load signature is `0,1,1,2`, directed shared-edge counts are
   `1,0,0,2`, and total focal edge counts are `5,5,5,5`.
2. `cut-exchange`: a declared canonical cut has two distinct forward crossing
   edges; every focal tree crosses exactly once and the alternatives exchange
   those crossings. The ordered crossing-load signature is
   `(1,1),(0,2),(2,0),(1,1)`.
3. `causal-path-release`: two declared consecutive incumbent path edges are
   shared. Each alternative removes exactly one different declared edge and
   retains the other, producing `(2,2),(1,2),(2,1),(1,1)`.
4. `hotspot-transfer`: in state order II,AI,IA,AA, the two ordered directed
   edges have focal loads `(1,1),(0,2),(2,0),(1,1)` and peak loads
   `1,2,2,1`. Total words obey
   `fixed_background_words(e)+payload_words*focal_count(e,state)`.
   Equal payload, resource class, capacity, and either equal bound baselines
   or an exact preregistered four-state bottleneck vector are required.
5. `multicast-trunk-attachment`: both roles share the complete directed trunk
   `s->a->b->f`, and `f` is a remote for both. Attachments are
   `I0@a,I1@b,A0@b,A1@a`, giving `(1,1),(0,2),(2,0),(1,1)`. Every movable
   branch meets the trunk only at its declared point; co-located unilateral
   branches have distinct first off-trunk edges.
6. `crossing-swap`: focal paths meet at internal `c` with four incident
   directions. Two internally vertex-disjoint complete `c->d` paths share
   only endpoints, `d` is the remote of both roles, incumbents share no
   directed edge, and alternatives exchange the complete paths while
   preserving terminals.
7. `disjoint-additive` is a vertex-disjoint topology control: two regions
   each contain a 2-by-2 cycle and every focal I/A tree remains wholly in its
   region. The final background/profile construction must also be resource
   separable before any additivity interpretation is permitted.
8. `symmetric-decoy` is an interim legacy name for a role-symmetry
   equivariance control. The exact order-two map swaps roles and maps
   `I0<->I1`, `A0<->A1`. It cannot support a decoy claim until the actual
   executable selector extractor/rank is frozen and the symmetry extends over
   the complete lifted workload, profile, background, and candidate set.

Each final workload records all realized structural predicate bits and an
overlap hierarchy. A declared primitive need not be unique, and eight
motif-stratified rates must not be interpreted as independent mechanistic
replications. Later certificate-derived realized labels remain separate and
every mismatch is retained.

## Feasibility and exact-oracle boundary

A candidate is admissible exactly when a separately coded finite embedding
enumerator finds a witness satisfying:

```text
general cardinality and motif-domain gates
and nonempty rectilinear-lift domain
and coordinate-derived source/terminal span
and exact role/background/H partition
and motif predicate and structural fingerprint
and profile serial-feasibility
and (oracle namespace => V*R minimum-event bound <= validated cap)
and exact I/A candidate-family presence
and (oracle namespace =>
     maximum fully bound candidate-state transfer events <= validated cap)
and transform closure
and independent reconstruction
```

Selection uses a frozen semantic counter key and canonical semantic bytes over
the complete finite domain. Template/workload/contract hashes are never seed
material, rank input, candidate entropy, replicate identity, arm selection,
or Stage-T tie-breakers. An independent set-based enumerator proves
membership and minimality. There is no retry, replacement seed, or
outcome-based resampling.

The current exact fixed-tree oracle is validated only through 16 transfer
events. A workload with `V` values and `R` distinct remote terminals per
value needs at least `V*R` tree edges. V3 oracle rows must respect the
currently validated bound, or a separately reviewed oracle extension must
be completed before the v3 table is frozen.

Literal axis rows are motif-specific. Balance is evaluated over admissible
support, and structurally impossible cells are not treated as missing
observations. Calibration remains forbidden for axis-effect inference. If a
24-row per-motif target cannot meet support gates, change row counts or the
axis domain before freeze.

## Deterministic failure contract

One candidate gets one construction attempt. Failure precedence is:

1. `schema-invalid`;
2. `parent-binding-invalid`;
3. `transform-invalid`;
4. `general-cardinality-infeasible`;
5. `motif-domain-infeasible`;
6. `embedding-domain-empty`;
7. `span-unsatisfied`;
8. `background-placement-unsatisfied`;
9. `profile-serial-feasibility-failed`;
10. `oracle-minimum-event-bound-exceeded`;
11. `candidate-family-presence-failed`;
12. `oracle-candidate-state-event-cap-exceeded`;
13. `candidate-equivariance-failed`; and
14. `independent-reconstruction-mismatch`.

A base failure forces child status `parent-construction-failed`. Failures
contain plan and contract hashes, stage, exact counters, and no fabricated
workload digest. They are never removed or replaced. V3 selected rows all
have `expected_feasible=true`; any later construction failure is retained and
blocks activation.

Before candidate enumeration, a source-closure verifier hashes the actual
bytes of the protocol, motif/taxonomy/scalar/transform contracts, family
registry and generators, schemas/codecs, producer, and independent verifier.
Drift aborts the entire catalog; it is not emitted as a per-candidate failure.
Any drift requires a new contract/design/catalog version.

## Canonical Stage-F outputs

Each candidate produces one receipt containing:

- candidate ID, parent-cluster seed, and complete axis record;
- distinct case-plan binding without child re-seeding;
- v2-history exclusion binding;
- planned and realized mesh;
- semantic roles and value partitions;
- canonical `WorkloadIR`, `AbstractProfile`, nonexecuted incumbent-recipe,
  and motif-witness bytes and SHA-256 values, or nulls on failure;
- parent/child transform and inverse witnesses when applicable;
- success or exactly one registered structural-failure code;
- producer, schema, and contract hashes;
- independent-reconstruction receipt; and
- explicit false fields for workload execution, scheduling, optimization,
  oracle labeling, compiler use, simulator use, and device use.

The producer and independent reconstructor may share only versioned IR codecs
and primitive canonical JSON/hash rules. They must not share placement,
motif, transformation, feasibility, profile, incumbent, failure-selection,
or minimality helpers.

## Required artifact set

```text
experiments/017_a2_critical_pair_development/
  V3_DESIGN_AMENDMENT.md
  design_v3.py
  design_v3_tables.py
  motif_contract_v1.py
  motif_taxonomy_contract_v1.py
  packing_matched_control_contract_v1.py
  strict_pair_family_contract_v1.py
  transform_contract_v1.py
  construction_contract_v1.py
  DEVELOPMENT_PACKING_CAPACITY_WITNESS_2026-07-27.md
  schemas/
    case-plan-v3.schema.json
    design-manifest-v3.schema.json
    construction-witness-v1.schema.json
    construction-receipt-v1.schema.json

  # Only after review and freeze:
  construct_v3.py

tools/
  verify_experiment017_v3_construction.py
  verify_experiment017_strict_pair_family.py

tests/
  test_experiment017_v3_strict_pair_family.py

docs/paper/
  EXPERIMENT017_SQUARE_STRICT_PAIR_THEOREM_V1_2026-07-27.md
```

Schemas use `additionalProperties: false`, bounded exact integers,
lowercase-SHA patterns, and conditional branches for base, transformed,
successful, and failed records.

## V3 preconstruction gates

V3 cannot freeze until all of the following pass:

1. all semantics above are exact and schema-bound;
2. two implementations agree byte-for-byte over the complete feasibility
   catalog;
3. registered mutations of every axis, coordinate, role, partition, witness,
   profile field, transform, family map, and failure code are rejected;
4. every selected base is feasible and every selected child is an exact,
   invertible parent transform;
5. candidate sets and order are equivariant on adversarial tie geometries;
6. no selected motif is structurally degenerate;
7. every oracle candidate state respects the validated event cap;
8. all registered balance floors pass on selected bases, without counting
   metamorphic children as independent rows;
9. generation and table selection are invariant to call order,
   `PYTHONHASHSEED`, and input enumeration order;
10. no outcome-bearing module, compiler, simulator, remote host, validation
    cohort, or held-out cohort is imported or opened; and
11. an external review signs the manifest before activation.

The transform, scalar, focal motif-core, taxonomy, structural-control,
square-family producer and independent verifier, exact strict-pair optimizer
replay, and packing-transduction source contracts now have executable tests,
but remain prefreeze candidates. The square theorem is all-`m` only inside
the restricted four-state abstract model. Production verification is bounded
to `m=1,2,3` and `p=1,2`, including the scale-specific capacity-`p`
full-portfolio endpoints above. These artifacts do not construct the full
parent catalog, establish an executable matched control, freeze
lift/background contracts, prove runtime local-plus-transit merging, produce
Fabric Simulator counters or performance, prove chemistry occurrence, or
provide physical WSE-3 evidence. The next slice is the finite scalable
parent/lift enumerator, independent reconstruction, complete feasibility
catalog, executable control decision, runtime merge gate, and remaining
schemas. Workload execution remains prohibited until those contracts, the
selected homologous endpoint, the complete feasibility catalog, and the
feasible v3 table freeze pass.
