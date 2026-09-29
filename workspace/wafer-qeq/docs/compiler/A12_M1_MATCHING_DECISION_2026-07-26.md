# A1.2 M1 exact-matching design and decision

Date: 2026-07-26

Status: pre-result design and go/no-go decision only. This document does not
modify or amend a frozen protocol, implement an A1.2 admission policy, run
Experiment 014 or 015, inspect a confirmatory result, or authorize a
scalability claim.

## Audited boundary

This decision was made against these byte-exact inputs:

| Input | SHA-256 |
| --- | --- |
| `src/waferqeq_compiler/bmatching.py` | `fb229283a391bafb19d10432c1c9deaafbb17f9caa45c52ba43a9e3d3e8f8d97` |
| `src/waferqeq_compiler/frontier_v2.py` | `d791d553ed9eb1934a4bdadec8fb66ef2208c1eaab4152525174493280d18d1e` |
| `docs/paper/a12-e1-preregistration-v1.json` | `67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf` |
| `docs/paper/a12-measurement-spec-addendum-v1.json` | `e87bd2f6e1a940cb1af2809fa851cd121fbd8e5453508b0efeb2be616372752a` |

The measurement addendum identifies itself as a freeze candidate that is not
yet externally timestamped. This memo treats its definitions as the intended
measurement contract but does not make it effective.

The additive A1.2 boundary in
`src/waferqeq_compiler/incremental_a12.py` is appropriate: it passes one
canonical `AdmissionRequestA12` to an injected selector and explicitly states
that matching is unresolved. Nothing in this memo changes that boundary.

## Decision

**No-go, at present, for calling an exact-equivalent M1 matcher a completed
scalable remediation.**

There is a rigorous exact implementation path that avoids powers-of-two
integer costs:

1. reduce fungible named resources to effective endpoint capacities;
2. decompose the candidate graph into independent connected components;
3. compute maximum cardinality in each component with a batched max-flow
   algorithm; and
4. recover the A1.1 incidence vector by ordered feasibility fixing or
   equivalent alternating-residual exchanges.

That path is suitable as an exact reference and may be fast when every
component is small. It does **not** currently have a proof that its
lexicographic phase avoids candidate-by-candidate graph work on a growing
connected component. A straightforward implementation performs up to one
full feasibility or residual-reachability query per candidate. That restores
quadratic work on sparse connected graphs even though it removes both the
exponential-in-value objective and the current `K` Dijkstra rounds.

The frozen synthetic matrix may nevertheless be passed by component
decomposition:

- same-link scheduling exposes one matching candidate;
- a strict causal chain exposes one reverse-ready link;
- the row/column scheduler exposes only `O(side)` candidates at a slot and
  may split them into small conflict components; and
- M4 is a single quality point, not a matching-growth series.

Such a pass would establish scalability only for the frozen compiler
workloads and their observed component structure. It would not establish a
scalable exact lexicographic matching primitive. Presenting the latter would
be an overclaim.

For an acceptance-oriented result, the recommended route is:

- keep exact A1.1 lexicographic matching as a reference/control;
- use exact resource reduction and component decomposition wherever they
  apply;
- prospectively freeze a protocol v2 policy that computes exact per-stage
  cardinality with a deterministic batched-flow witness but does not claim
  A1.1 tie-break equivalence; and
- add a growing connected matching stress family and complete matching-work
  accounting before any corresponding result is generated.

M1 can be reopened only if the hard go criteria near the end of this memo are
met before authoritative execution.

## Exact A1.1 objective

### One primitive call

Let the candidates, sorted by ascending `(priority, candidate_id)`, be

`c_1, c_2, ..., c_m`.

Candidate `c_i` has sender `s_i`, receiver `r_i`, and binary selection
variable `x_i`. Let sender and receiver capacities be `a_u` and `b_v`.
Ignoring named-resource syntax for the moment, the feasible set is

```text
x_i in {0,1}
sum(i: s_i = u) x_i <= a_u       for every sender u
sum(i: r_i = v) x_i <= b_v       for every receiver v
```

A1.1 uniquely maximizes the vector

`(sum_i x_i, x_1, x_2, ..., x_m)`

in lexicographic order.

This is stronger than:

- returning any maximum-cardinality b-matching;
- minimizing the sum of candidate ranks;
- choosing the output of a deterministic maximum-flow traversal; or
- choosing lexicographically ordered resource names.

The selected candidate-ID set is part of scheduler semantics because a local
tie changes which operations leave the frontier, which parents become ready,
and potentially later epochs and batches.

### Why the current encoding is exact

The current implementation assigns rank `i` the cost

`2^(m-1) - 2^(m-i)`.

For a fixed cardinality `K`, the first term contributes the same
`K * 2^(m-1)` to every solution. Minimizing total cost therefore maximizes

`sum_i x_i * 2^(m-i)`,

which is exactly the binary number with incidence bits
`x_1, ..., x_m`. This proves the tie-break, but every cost, distance, and
potential can require `Theta(m)` bits.

Every candidate arc has unit capacity, so every current source-to-sink
augmentation has bottleneck one. A result of cardinality `K` therefore causes
exactly `K` successful shortest-path rounds plus a final unsuccessful round.
On a sparse connected graph where `K`, nodes, and residual edges all grow
linearly, the current control path can perform quadratic graph work, with
additional nonconstant integer arithmetic per accepted label.

### Due-first stage composition

A1.1 does not invoke the primitive just once. At each used slot it:

1. partitions candidates into due and non-due packs;
2. solves the exact lexicographic maximum-cardinality problem on due packs;
3. subtracts endpoint and concrete named-resource uses; and
4. solves the same exact objective on non-due packs using residual
   capacities.

An M1 replacement must reproduce both selected-ID tuples and both stages'
resource assignments. Proving equality for a single unioned matching is not
enough.

## Exact reductions that are safe

### Fungible named-resource reduction

For one PE `u`, let `R_u` be the named-resource entries actually present for
that PE.

The effective capacity is:

```text
a'_u = a_u                              if R_u is empty
a'_u = min(a_u, sum(q in R_u) cap(q))   otherwise
```

and analogously for receivers.

This is exact because every candidate at one PE can consume every local named
resource: candidate selection has no candidate-to-name compatibility edge.
The current resource nodes therefore impose only total local capacity before
the base PE capacity. Once a candidate set is fixed, the existing canonical
assignment is recovered by expanding resource names in ascending order,
repeated by capacity, and zipping those slots with selected candidates sorted
by `(priority, candidate_id)`.

The reconstruction must occur separately for the due and non-due stages, or
must prove that an equivalent unioned reconstruction consumes precisely the
same names. Tests must cover:

- no resource map;
- a resource map present globally but absent at one active PE;
- zero-capacity names;
- base capacity below, equal to, and above the named total;
- multiple names and capacities;
- parallel candidates; and
- residual names after a due-stage selection.

### Connected-component decomposition

Construct a bipartite multigraph with one sender-side vertex per active
sender, one receiver-side vertex per active receiver, and one edge per
candidate. Remove only edges proved unusable by zero effective capacity.

For connected components `G_1, ..., G_q`, the feasible decisions and
capacities are independent. Consequently:

1. the global maximum cardinality is the sum of component maximum
   cardinalities;
2. every global maximum must attain the maximum in every component; and
3. the union of each component's lexicographically preferred local maximum
   is the globally preferred maximum.

For point 3, suppose another global maximum first differs at global candidate
`c_i`. Candidate `c_i` belongs to one component. All earlier global bits,
including the earlier bits of that component, agree. A globally preferred
value for `c_i` would therefore contradict local lexicographic optimality in
that component.

Parallel edges stay in the same component and retain their global priority
order. Component output is merged by candidate ID only after each local
objective is solved.

This reduction is mandatory for a credible M1 prototype. It may transform
many scheduler frontiers into singleton or small components. It is not a
worst-case solution: a bounded-degree mesh, ladder, or alternating cycle can
still contain one growing component.

## Exact coefficient-free reference

The following construction exactly defines the target without a large
integer objective.

Let `K` be maximum cardinality. Maintain forced candidates `F` and forbidden
candidates `X`, initially empty. Process `c_1, ..., c_m` in priority order.
For candidate `c_i`:

1. if `F union {c_i}` violates an endpoint capacity, put `c_i` in `X`;
2. otherwise ask whether the remaining graph has a feasible completion of
   cardinality `K` containing `F union {c_i}`;
3. if yes, put `c_i` in `F`; otherwise put it in `X`.

At the end, `F` is the unique A1.1 incidence vector.

Proof is by induction on candidate rank. Before rank `i`, `F` and `X` equal
the common prefix of all lexicographically optimal maximum solutions. If a
maximum completion including `c_i` exists, bit one is lexicographically
mandatory. If none exists, every maximum completion has bit zero. The
invariant therefore extends by one bit.

This is the correct independent oracle for M1 differential testing. Rebuilding
a max-flow problem at every step costs up to `m + 1` maximum-flow solves and
is not the production remediation.

## Residual-exchange formulation

Ordered feasibility fixing can reuse one maximum flow.

Represent the current maximum b-matching as an integral flow. For an
unselected candidate arc `e = (p,q)`, increasing its flow by one while
preserving flow value and all node balances is possible exactly when the
residual network contains a path from `q` back to `p` that respects locked
decisions. The candidate arc plus that path is a residual cycle. Applying the
cycle produces another maximum flow containing `e`.

An exact residual-fixing algorithm can therefore:

1. compute one maximum flow;
2. process candidates in priority order;
3. lock a selected candidate;
4. for an unselected candidate, find and apply a canonical residual cycle if
   one exists, then lock it; or
5. forbid the candidate if no such cycle exists.

This replaces exponential coefficients with reachability and alternating
updates. It does not by itself produce a scalable bound:

- a fresh BFS/DFS per candidate is `O(m(V+E))`;
- recomputing strongly connected components after every lock is also
  `O(m(V+E))`;
- a successful exchange reverses residual orientations, so the graph does
  not undergo deletions only;
- locking an already selected edge changes capacities and the remaining
  feasible-flow face;
- vertex capacities and parallel candidates require the full split-node
  residual proof, not a unit simple-matching shortcut; and
- the canonical path chosen for one exchange must be proved not to corrupt
  the already fixed prefix.

A dynamic reachability/SCC data structure would need to support these
nonmonotone residual changes and provide a deterministic total-work bound.
No such design or proof exists in this repository.

## Candidate algorithm assessment

| Candidate | Exact A1.1 IDs? | Avoids `Theta(m)`-bit powers? | Avoids `K` SSAP rounds? | Acceptance-critical status |
| --- | --- | --- | --- | --- |
| Current powers-of-two SSAP | Yes | No | No | Sealed reference only |
| Linear rank cost | No | Yes | Not necessarily | Reject |
| Sorted adjacency in Hopcroft--Karp/Dinic | No proof; generally no | Yes | Yes | Protocol-v2 candidate |
| Persistent bit-vector/vector costs in min-cost flow | Yes in principle | Avoids one big integer but retains `Theta(m)` information | Usually no useful bound | Reject as an unproved relabeling of the same cost |
| Fresh feasibility solve per candidate | Yes | Yes | Yes | Exact differential oracle only |
| One max flow plus per-candidate residual reachability | Yes with the missing proof obligations | Yes | Yes | M1 research prototype; no scalable bound |
| Component decomposition plus any exact local solver | Yes | Depends on local solver | Depends on local solver | Required preprocessing; only component-sensitive |
| Deterministic batched maximum cardinality | Cardinality yes; IDs no | Yes | Yes | Recommended prospective v2 |
| Bounded alternating search or greedy | No | Yes | Yes | Heuristic/new policy only |

Hopcroft and Karp establish a batched `O((E+V)sqrt(V))` maximum-cardinality
bound; they do not establish the A1.1 incidence-vector tie-break:
<https://epubs.siam.org/doi/10.1137/0202019>.

Almost-linear exact flow/min-cost-flow algorithms exist in the theoretical
literature for polynomially bounded integral data, but they rely on
sophisticated continuous and dynamic-graph machinery and do not make the
exponential lexicographic range disappear:
<https://arxiv.org/abs/2203.00671>.

Neither result is an implementable proof for M1 in this codebase.

## Concrete non-equivalence witness for linear ranks

Use unit capacities at `u_0, u_1, v_0, v_1`. Order six candidates as:

```text
c_1 = (u_0, v_0)
c_2 = (u_0, v_1)
c_3 = (u_1, v_0)
c_4 = an edge incident to a zero-capacity endpoint
c_5 = an edge incident to a zero-capacity endpoint
c_6 = (u_1, v_1)
```

The relevant maximum matchings are:

```text
{c_1, c_6}
{c_2, c_3}
```

A1.1 chooses `{c_1, c_6}` because its first incidence bit is one. Minimizing
the sum of one-based ranks chooses `{c_2, c_3}` because `2 + 3 < 1 + 6`.
Thus small scalar ranks are not an equivalent replacement.

## Adversarial cases required before M1 can be reopened

These are development tests, not replacements for a preregistered matrix.

### Unique-completion ladder

For `i = 1..n`, include diagonal edge `(u_i,v_i)`. For `i = 1..n-1`, include
shift edge `(u_i,v_(i+1))`, and order the shifts before the diagonals.

The perfect completion is forced by the last endpoint and propagates
backward. Candidate-by-candidate rebuilding rejects a linear number of early
edges while repeatedly solving a linear-size connected instance. This is a
quadratic witness for the rebuild design, not a lower bound on every possible
algorithm.

### Flexible alternating ladder/cycle

Use a connected ladder with many cardinality-preserving alternating cycles,
and order rungs and rails so early decisions repeatedly change residual
orientation. This catches an invalid decremental-SCC assumption and exercises
long canonical exchange paths.

### Full directed mesh frontier

Use every directed nearest-neighbor edge of growing rectangular meshes as one
matching query, with unit endpoint capacities. This bounded-degree graph has
growing connected components and prevents singleton scheduler frontiers from
hiding the lexicographic phase. The existing diagnostic probe contains a
related non-authoritative generator, but it is not the frozen Experiment 014
row/column scheduler family.

### Capacitated parallel bundle

Use parallel candidate bundles, endpoint capacities above one, multiple named
resources, zero-capacity names, and interleaved global priorities. This
catches proofs that silently assume a simple unit matching.

### Two-stage resource carry

Create due and non-due candidates sharing endpoints with multiple ordered
resource names. Verify due selected IDs, resource names consumed, residual
capacities, non-due selected IDs, and final canonical match tuples.

## What the registered growth gate can and cannot establish

The work-growth threshold is

`p_gate = log2(2.5) = 1.321928...`.

An aggregate behaving as `Theta(N^p)` passes asymptotically only when
`p <= p_gate`.

For a row/column square of side `s`:

- fixed-tree operations are `N = Theta(s^2)`;
- causal depth is `H = Theta(s)`;
- at most `Theta(s)` line-frontier candidates are exposed at one slot.

Ignoring component decomposition:

- sequential per-candidate work of `Theta(s^2)` per epoch gives
  `Theta(s^3) = Theta(N^1.5)`, whose implied doubling is `2.828...` and should
  fail;
- a batched sparse cardinality phase of roughly
  `Theta(s * sqrt(s))` per epoch gives
  `Theta(s^2.5) = Theta(N^1.25)`, whose implied doubling is `2.378...` and can
  pass; and
- linear work per epoch gives `Theta(s^2) = Theta(N)`.

If exact component decomposition yields maximum component size `g(s)` and a
local reference solver costs `O(component_edges * g(s))`, total matching work
can be approximately `O(N * g(s))`. Constant `g(s)` looks linear; growing
`g(s) = Theta(s)` restores `Theta(N^1.5)`.

Therefore the canonical evidence should report, at minimum, the maximum and
aggregate component candidate/node/edge counts per matching stage. These are
diagnostic structure facts unless prospectively added to a protocol, but
without them an apparent M1 improvement cannot be interpreted.

The same-link and strict-chain families do not stress matching because their
slot frontiers are singleton. M4 has no adjacent size. The current matrix can
validly answer its narrow compiler question, but it cannot alone support a
general statement that exact lexicographic b-matching scales.

## Counter contract now closes the identified accounting gap

The revised, still-unfrozen measurement addendum prospectively retains all 17
parent-required counters and adds three mandatory primary counters at every
registered size:

- `index_record_visits`;
- `matching_node_scans`; and
- `matching_edge_scans`.

The resulting primary aggregate is the checked sum of 20 counters. The three
extensions are applied symmetrically to every adjacent numerator and
denominator; they are not diagnostics.

`matching_edge_scans` counts every inspection of a directed conceptual
matching or residual adjacency relation. Its scope includes BFS, DFS,
Dijkstra, blocking-flow construction, component/SCC analysis, alternating
reachability, lexicographic feasibility fixing, predecessor replay, residual
updates, capacity-zero or rejected edges, repeated inspections, and
implicitly generated relations. The invariant

`matching_edge_relaxations <= matching_edge_scans`

is mandatory for every query, attempt, and compile total.

`matching_node_scans` separately counts matching node or label inspections,
including full initialization/reset sweeps, queue or stack processing,
potential updates, component traversal, feasibility fixing, canonical
assignment, and predecessor replay. A bulk node sweep adds the exact node
count.

`index_record_visits` covers otherwise-unrepresented scheduler-index record
reads, comparisons, probes, and movements. In particular, a logical push,
pop, or lookup cannot hide a linear search, collision chain, array shift,
heap comparison/move, tree relink/rotation, or repeated ordered-index
traversal.

The revised numeric contract also closes the variable-width arithmetic gap.
Every registered matching cost, distance, potential, priority, rank,
capacity, and tie-label scalar must fit a checked signed or unsigned 128-bit
representation whose operation cost is independent of candidate count.
Exponentially weighted costs, candidate-count-width big integers, and
variable-width bitsets are prohibited. Supporting any of them would require
a new pre-result numbered addendum and a limb-operation counter.

An opaque matching or index library is nonconforming unless it exposes the
exact deterministic node-scan, edge-scan, and index-record event stream.
Elapsed time and average-case complexity cannot substitute for those events.
Any future size-dependent loop not injectively charged to a declared counter
fails the pre-authoritative-run gate.

This resolves the measurement objection raised by the earlier version of this
memo. It does **not** resolve the M1 algorithmic objection. A
candidate-by-candidate residual-fixing implementation now exposes its
quadratic reachability/SCC work directly through mandatory node and edge scan
events and must pass the same `2.5` growth gate. Likewise, the current
powers-of-two implementation is directly excluded by the fixed-width
matching gate rather than merely being undercounted.

The addendum remains a freeze candidate. It must still be bound to a
repository commit and independently verifiable external timestamp before a
conforming authoritative run; this memo does not make it effective.

## Proof obligations for an exact M1 implementation

All of the following are mandatory.

### Objective and reductions

1. Prove the formal incidence-vector objective.
2. Prove effective-capacity resource reduction for absent, zero, multiple,
   and residual named resources.
3. Prove component decomposition with globally interleaved priorities.
4. Preserve parallel candidates and capacities above one.

### Lexicographic engine

5. Prove maximum-cardinality correctness.
6. Prove every include/exclude decision equals ordered feasibility fixing.
7. Prove a residual path/cycle criterion with locked candidates.
8. Prove canonical exchange choice cannot alter the locked prefix.
9. Prove termination and uniqueness.
10. Reconstruct exactly the current encoded cost for audit, or replace that
    public field under a new additive result type without pretending the
    numeric value is unchanged.

### Stage composition

11. Prove due partition equality.
12. Prove due selected IDs and resource assignments.
13. Prove endpoint and per-name residual capacity equality.
14. Prove non-due selected IDs and resource assignments.
15. Prove final match ordering.

### Determinism

16. Specify complete ordering for components, vertices, edges, queues,
    residual paths, SCCs, blocking paths, and resource slots.
17. Show byte equality under `PYTHONHASHSEED=0,1,777` and candidate input
    permutations.

### Differential evidence

18. Exhaustively enumerate all small bipartite multigraphs within a declared
    size, all small capacities, and resource-map modes.
19. Compare selected IDs and every match field with A1.1, not cardinality
    alone.
20. Include random larger differential cases with a fixed generator digest.
21. Exercise both due-first stages through the A1.2 injection boundary.
22. Preserve the sealed A1.1 source and evidence hashes.

### Complexity and measurement

23. State deterministic worst-case work in materializations, node scans, edge
    scans, label changes, alternating updates, index-record visits, fixed-width
    scalar operations, and explicit sorts; prove that no candidate-width
    arithmetic or bitset is used.
24. State simultaneous concrete record lifetimes.
25. Prove there is no unreported threshold, fallback, or family-specific
    tuning.
26. Pass connected ladder, alternating-cycle, full-mesh, parallel-capacity,
    and resource-carry development tests.

## Hard M1 go/no-go

M1 is a **go** only if, before any authoritative M1 matrix result is generated
or inspected:

1. production source contains no powers-of-two candidate objective and does
   not delegate an unbounded component to the current SSAP engine;
2. the exact-equivalence and stage-composition proof obligations above are
   reviewed and frozen;
3. the implementation has no candidate-by-candidate full graph rebuild,
   no `K` whole-component shortest-path sequence, and no unbounded
   `Theta(m)`-bit arithmetic hidden behind one counter event;
4. a deterministic total-work bound maps every material primitive to the
   measurement contract;
5. the revised measurement addendum is committed and externally timestamped,
   and exact instrumentation emits its mandatory `index_record_visits`,
   `matching_node_scans`, and `matching_edge_scans` events while satisfying
   the fixed-width matching gate;
6. exhaustive and randomized differential tests return identical selected
   candidate IDs and resource assignments;
7. connected development stress families show no second or later adjacent
   implied-doubling ratio above `2.5`;
8. no exact path relies on a size threshold, heuristic exit, family switch,
   unexpected fallback, or truncation; and
9. the complete A1.2 source closure is committed and externally timestamped.

M1 is an immediate **no-go** if any one of items 1 through 8 is absent. A
promising empirical component-size distribution is not a substitute for
these gates.

Under that rule, M1 is no-go today.

## Recommended prospective v2

If the project chooses the practical route, freeze a numbered protocol before
implementation is connected to a registered runner or any corresponding
result is viewed.

The policy should have a new identity, for example:

`due-first-stagewise-canonical-maxcardinality-v2`.

Its contract should be:

1. preserve the due then residual stage order;
2. maximize cardinality exactly in each stage;
3. use effective capacities and exact component decomposition;
4. compute cardinality with deterministic layered/blocking flow;
5. choose one witness by a completely frozen traversal and path-decomposition
   rule, without claiming A1.1 selected-ID equivalence;
6. assign named resources canonically and stagewise;
7. retain independent schedule verification and the existing epoch/M4 quality
   gates; and
8. add a growing connected matching stress family and apply the revised
   mandatory index-record, matching-node-scan, and matching-edge-scan
   accounting with fixed-width matching scalars.

Changing the local tie-break can change later scheduler decisions. Therefore
v2 must retain the 50-case epoch gate, M4 limits, blind E1 truth comparison,
and all failures. The exact A1.1 arm should remain available as a small-case
control rather than being silently renamed.

## Immediate next steps

1. Accept this M1 no-go as a pre-result engineering decision, or explicitly
   fund the dynamic residual research needed to reopen it.
2. Add only the safe effective-capacity and component-decomposition proof/test
   slice to an isolated module; do not wire it into the registered runner.
3. Build an independent ordered-feasibility matching oracle for exhaustive
   differentials, without presenting it as scalable.
4. Commit and externally timestamp the revised measurement addendum with its
   three prospective counters and fixed-width gate; separately draft and
   freeze protocol v2 before connecting a changed policy to a registered
   runner.
5. Implement the deterministic exact-cardinality v2 selector behind
   `InjectedAdmissionPolicyA12`.
6. Run exhaustive cardinality/resource tests and the connected development
   stress suite.
7. Only after the baseline commit, external timestamp, source closure, full
   tests, Ruff, and seal checks should any authoritative matrix run begin.

## Permitted claim language

If only exact decomposition/reference M1 exists:

> WaferQEq preserves the sealed lexicographic admission decision through
> exact capacity reduction and component-local solving; measured scalability
> is limited to the preregistered frontier structures and does not establish
> a general near-linear lexicographic b-matching algorithm.

If prospective v2 passes:

> WaferQEq uses deterministic, exact maximum-cardinality stage admission with
> a frozen canonical witness rule. It does not reproduce the earlier
> exponential-weight lexicographic tie-break; end-to-end schedule quality is
> evaluated independently against frozen exact and M4 gates.

Prohibited without a new algorithmic result:

- “near-linear exact lexicographic matching”;
- “same matching objective” for canonical max-cardinality v2;
- “scalable b-matching” based only on singleton/small components;
- “matching work” when any mandatory scan/index event is missing or the
  fixed-width matching gate is violated; and
- any implication that a host scheduler work gate is WSE-3 performance.
