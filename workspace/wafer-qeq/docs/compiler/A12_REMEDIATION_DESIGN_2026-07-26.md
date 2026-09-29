# A1.2 incremental scheduler remediation design

Date: 2026-07-26

Status: design only. No A1.2 scheduler implementation, frozen-matrix result,
or scalability claim exists from this document.

Frozen protocol:
`docs/paper/a12-e1-preregistration-v1.json`, SHA-256
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`.

Sealed A1.1 evidence:
Experiment 013 v2, SHA-256
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.

## Decision and honest feasibility boundary

The proposed A1.2 engine has three separable changes:

1. replace per-epoch scans of every unscheduled operation with an incremental
   deadline index;
2. replace repeated full per-link packing inputs with persistent
   payload/deadline indexes and a capacity-bounded exact view; and
3. replace or redesign the lexicographic capacity-matching primitive.

The first two changes have semantics-preserving designs and tractable proof
obligations. The third is not resolved by merely substituting a standard
maximum-matching implementation. A1.1 chooses the lexicographically preferred
maximum-cardinality candidate set, not just any maximum-cardinality set.
Hopcroft--Karp-style batching can improve the cardinality phase but does not
by itself reproduce that tie-break. A deterministic greedy or bounded
augmenting-path method can address the measured work path, but it is a new
admission policy and conflicts with frozen protocol v1.

Therefore:

- deadline and packing remediation may be implemented behind a new A1.2 API
  while retaining exact A1.1 decisions;
- an exact-equivalent matching replacement may remain under protocol v1 only
  after equivalence and work bounds are demonstrated;
- a changed matching objective, bounded heuristic, hybrid threshold, added
  policy, or removed policy requires a numbered protocol amendment before any
  corresponding registered result is run or inspected; and
- until one of those matching paths clears the frozen work, correctness, and
  quality gates, the complete engine must not be called scalable.

This design concerns deterministic host-side construction under the abstract
profile. It makes no CSL-image, Fabric Simulator, physical WSE-3, cycle,
energy, or global schedule-optimality claim.

## A1.1 behavior that A1.2 must not silently change

The sealed A1.1 backward attempt has the following decision semantics:

- operations and their parent/child relations come from the fixed workload
  and fixed multicast trees;
- construction proceeds from requested epoch `horizon - 1` down to zero;
- `earliest_epoch` is a backward-placement deadline: an unscheduled operation
  with `earliest_epoch > epoch` is already expired, and an unscheduled
  operation with `earliest_epoch == epoch` must be selected during that
  epoch;
- `reverse_ready` contains operations whose children have all been placed;
- the ready set is snapshotted at the start of an epoch; scheduling a child
  may make its parent ready only for the next epoch, never a later slot in the
  same epoch;
- every slot forms at most one packing candidate per active directed link;
- exact packing retains one canonical representative for each reachable
  payload, subject to the declared limits and truncation rules;
- admission is either due-first stagewise exact capacity matching or the
  reverse-urgency greedy policy;
- selected operations are removed in canonical order, then parent child
  counts are updated after the epoch;
- a failed construction is a bounded heuristic failure, never an
  infeasibility proof; and
- every successful attempt is independently verified before it can enter the
  portfolio.

An optimization is semantics-preserving only if, for the same workload,
trees, profile, horizon, packing limits, and policy, it produces the same
attempt status, the same batch decisions, and the same failure facts. A new
algorithm/provenance identity may change the serialized schedule digest even
when the batch tuple is identical; differential tests must therefore compare
both the decision trace and the expected identity-only serialization change.

## Diagnosed implementation paths

Experiment 014's current diagnostic-only probe is not the frozen
preregistered run. It nevertheless isolates three real code paths:

| Path | A1.1 mechanism | Diagnostic symptom |
| --- | --- | --- |
| Remaining-operation work | Sort and traverse `remaining` before and after every epoch | Strict-chain remaining-sort inputs grow exactly 4x when operation count doubles |
| Per-link packing | Rebuild and solve a DP over every ready item on a link at every selected slot | Same-link DP transitions grow exactly 4x when operation count doubles |
| Exact admission | One shortest-path augmentation per selected candidate, with an exponentially weighted lexicographic cost | Grid residual-edge scans grow about 4x while candidate count roughly doubles |

The design must remove the implementation work, not hide it by timing a
faster host, omitting counters, lowering registered sizes, or dropping a
policy.

## Notation and target accounting

Let:

- `N` be the number of fixed-tree operations;
- `D` be the number of parent-to-child dependency arcs;
- `H` be the requested horizon;
- `S` be slots per epoch;
- `C` be `max_batch_words`;
- `L_t` be active directed links at slot event `t`;
- `Q = sum_t L_t` be aggregate frontier-link visits;
- `M_t`, `V_t`, `E_t`, and `K_t` be matching candidates, residual nodes,
  residual edge records, and selected cardinality at matching event `t`; and
- `A` be the number of policy/horizon attempts evaluated by the portfolio.

Define

`P(C) = sum(w=1..C, floor(C / w))`.

`P(C)` is `Theta(C log C)` and bounds the number of packing items that need to
be exposed to exact DP at one link and epoch under the dominance lemma below.
For the frozen synthetic capacity `C = 30`, this bound is independent of the
number of ready operations on the link. This is a parameterized statement,
not a constant-time claim for arbitrary unbounded `C`.

## Proposed architecture

The new implementation must live in new A1.2 modules. Suggested ownership is:

```text
prepared_a12.py            immutable fixed-tree problem and CSR dependency DAG
deadline_a12.py            unscheduled-deadline counts and failure enumeration
ready_index_a12.py         persistent per-link payload/deadline indexes
packing_a12.py             bounded exact view and exact DP
matching_a12.py            selected matching track, with an explicit identity
frontier_a12.py            one incremental backward attempt
portfolio_a12.py           bounded policy/horizon evaluation and selection
work_a12.py                the frozen 17 counters and eight structural peaks
verify_a12.py              counted adapter around the sealed independent verifier
```

Names are illustrative, but the ownership boundaries are not. In particular,
the sealed A1.1 modules and Experiment 013 evidence must remain byte-identical.

### One immutable preparation per compile

`PreparedFixedTreeProblem` should be created once before evaluating any
horizon or policy. It contains:

- the canonical operation tuple indexed by contiguous `operation_id`;
- arrays for link, payload, deadline, parent ID, value ID, and canonical
  operation key;
- a CSR child adjacency representation:
  `child_offsets[N + 1]` plus `child_ids[D]`;
- the initial unscheduled-child count for each operation;
- the canonical initial leaf list;
- a compressed, sorted deadline domain and initial count per deadline;
- immutable membership metadata for each `(link, payload, deadline)` class;
- preflight facts independent of horizon, including tree validity, payload
  limits, persistent residency, and named-resource availability; and
- content digests for workload, tree set, and abstract profile.

The preparation object is immutable and may be shared by every attempt. A
mutable attempt never owns a second `TreeOperation` tuple or rebuilds the DAG.
This directly satisfies the frozen
`prepare_workload_trees_profile_and_dag_once_per_compile` requirement.

Preparation may still require a canonical sort. Its sort-proxy units and
records built belong to aggregate compile work exactly once, not once per
attempt.

### Mutable state for one attempt

`IncrementalAttemptState` contains:

- `live[N]`, a dense unscheduled bitset;
- `live_count`;
- `unscheduled_children[N]`, initialized from the prepared counts;
- a mutable global deadline-count index and a pointer to the greatest
  nonempty deadline;
- a deterministic ordered map of active links;
- one `LinkReadyIndex` for each currently active link;
- a list of selected operations for the current epoch;
- a canonical pending-parent list committed only after the epoch; and
- the complete frozen work and structural-peak ledger.

Dense arrays are indexed only by canonical integer IDs. Hash maps may be used
for lookup, but their iteration order must never affect a decision or emitted
record.

## Remediation 1: deadline buckets instead of full remaining scans

### Data structure

The global unscheduled-deadline index is a compressed array over the sorted
deadlines present in the prepared problem:

```text
deadline_values[j]       canonical deadline at compressed index j
deadline_live_count[j]   number of unscheduled operations at that deadline
max_live_deadline_index  greatest j with nonzero count, or -1
```

Initialization copies the prepared count array once per attempt. Scheduling
operation `i` decrements exactly one bucket. If that bucket was the current
maximum and becomes empty, the maximum pointer walks downward until it reaches
the next nonempty bucket. Because the pointer is monotone, all pointer movement
over one attempt is `O(number of distinct deadlines)`, not `O(HN)`.

An optional Fenwick tree over `deadline_live_count > 0` may replace the
pointer if later attempt operations require predecessor queries in both
directions. The current backward attempt needs only a decreasing maximum, so
the array and monotone pointer are simpler and have a tighter deterministic
counter contract.

### Exact normal-path checks

At the start of epoch `e`:

```text
if greatest_live_deadline > e:
    fail with earliest-window-missed
```

After the slots of epoch `e`:

```text
if greatest_live_deadline >= e:
    fail with earliest-window-missed
```

Those two scalar queries replace the two full sorted `remaining` traversals on
successful epochs. `live_count` replaces `len(remaining)`.

### Exact failure traces

Avoiding normal-path scans must not weaken deterministic failures:

- for an expired or missed deadline, enumerate only live entries in the
  relevant deadline suffix and sort their already stored operation keys;
- for `reverse-frontier-stalled` or `horizon-exhausted`, enumerate the live
  bitset once in operation-ID order;
- derive links and sender/receiver PE sets from the enumerated operation IDs;
- preserve the A1.1 distinction between the epoch-start reverse-ready count
  and the post-slot epoch-ready count; and
- terminate after materializing the failure. A terminating `O(N)` trace is
  acceptable; repeating it on every successful epoch is not.

The same failure kind, horizon, epoch, remaining count, missed keys, links,
PEs, and memory facts are differential-test obligations.

### Work and space

For one attempt, deadline maintenance is:

- `O(N)` initial count copy;
- `O(N)` bucket decrements, because every scheduled operation is removed
  once; and
- `O(min(H, number of distinct deadlines))` total maximum-pointer movement.

It uses `O(number of distinct deadlines)` mutable counts plus the `N`-bit live
set. On a strict chain, the previous `Theta(N^2)` remaining-sort input becomes
`Theta(N)` deadline updates plus `Theta(N)` epoch queries. This does not assert
that every other scheduler component is linear.

## Remediation 2: persistent bounded per-link packing

### Persistent ready index

Each active directed link owns a `LinkReadyIndex`. For every payload
`w in [1, C]`, it stores ready operations by deadline and canonical key:

```text
LinkReadyIndex
  payload_count[w]
  PayloadDeadlineIndex[w]
    compressed sorted deadline values
    nonempty-deadline predecessor index
    DeadlineBucket[d]
      deterministic ordered set keyed by (operation_key, operation_id)
  generation
  optional cache keyed by (epoch, generation)
```

A deterministic AVL or red-black tree is suitable for a deadline bucket. A
randomized treap is not. For a sparse deadline domain, each
`PayloadDeadlineIndex` can use a Fenwick tree over its precomputed compressed
deadlines to find the previous nonempty bucket. Every ready operation is
stored once. The DP-facing view is bounded; the complete ready population is
not discarded.

An operation is inserted when it becomes reverse-ready and deleted when it is
scheduled. A link enters the global ordered active-link map on its first
insertion and leaves it when its last ready operation is deleted. The active
map is iterated by canonical directed-link order, reproducing A1.1 candidate
IDs.

Parents unlocked during an epoch are accumulated separately. They are inserted
only after all slots and deadline checks for that epoch, preserving strict
no-same-epoch forwarding.

### Fixed-epoch ordering within one payload

At backward epoch `e`, all live operations must have deadline at most `e`.
For two ready operations `a` and `b` on the same link with the same payload
`w`, define `a` to dominate `b` at `e` when this tuple is smaller:

```text
(
  -int(deadline == e),
  -deadline,
  operation_key,
  operation_id,
)
```

The epoch's due bucket is visited first. Lower deadline buckets are then
visited in descending deadline order, and each bucket emits canonical keys in
ascending order. No item has to be moved merely because the epoch decreases:
the previous due bucket must be empty before a successful transition to the
next epoch.

### Dominance lemma

**Lemma.** Fix a link, epoch `e`, payload `w`, and batch capacity `C`. Let
`k_w = floor(C / w)`. For every reachable total payload, the canonical A1.1
packing representative can be formed using only the first `k_w` ready items
of payload `w` under the order above.

**Proof.** A feasible pack contains at most `k_w` items of payload `w`.
Suppose a candidate contains an item `b` ranked below the first `k_w` items.
At least one higher-ranked item `a` is absent, because the candidate contains
at most `k_w` items of that payload. Replacing `b` by `a` preserves total
payload and item count.

- If `a` is due and `b` is not, due-operation count and due payload improve.
- If both have the same due status and `a` has a larger deadline, aggregate
  earliest-epoch priority improves.
- If their due status and deadline agree, the canonical operation key and ID
  improve.

No component used by the exact DP representative order or the scheduler's
pack-selection order becomes worse. Repeating the exchange removes every
below-prefix item. Therefore a canonical representative exists entirely in
the bounded prefix. Because the tie-break is total, the representative chosen
from the prefix is the same canonical representative chosen from the full
set. QED.

The proof relies on:

- positive integral payloads no greater than `C`;
- one fixed link and one fixed epoch;
- the exact A1.1 priority and tie-break stated above; and
- reverse-ready operations being independently eligible within that slot.

Any change to packing priority, due semantics, or indivisibility requires a
new proof. The lemma is not a global bin-packing or schedule-optimality result.

### Bounded exact view

For payload `w`, expose at most `k_w` items by querying its deadline index.
Across all payloads, the DP input has at most:

`P(C) = sum(w=1..C, floor(C / w)) = Theta(C log C)`

items. Exact DP then keeps at most `C + 1` payload states. One link query has
the parameterized work:

- `O(P(C) log N)` ordered-index navigation in a simple implementation;
- `O(C * P(C))` DP transitions in the unscaled worst case;
- at most `C` nonempty payload representatives; and
- `O(C log C)` candidate ordering or its frozen sort proxy.

With frozen `C = 30`, repeated DP work is bounded independently of the number
of ready same-link operations. The total same-link work is then proportional
to the number of selected batches, plus index updates, rather than the sum of
all shrinking full-frontier sizes.

### Logical limits and fallback compatibility

The bounded view must not silently change A1.1 mode selection. Maintain, per
link:

- logical ready-item count;
- payload histogram;
- total scaled payload; and
- payload GCD.

Use those full logical quantities for the existing capacity, item-count, and
exact-transition-upper-bound limit checks. If the logical A1.1 call would
enter fallback, A1.2 must either reproduce the sealed fallback decision or
return an explicitly versioned unsupported result. It may not call the
bounded exact result an A1.1-equivalent fallback.

The frozen Experiment 014 gate requires zero unexpected fallback and zero
truncation, so no registered case may rely on a faster fallback to pass.
General fallback optimization can be a later, separately proved change.

Candidate truncation must also use the same logical reachable-payload
frontier and canonical ordering. The dominance lemma preserves every
reachable total payload, not only the first selected pack, so exact
candidate-set and truncation differential tests are possible.

### Cache rule

Cache a link's selected pack by `(epoch, generation, packing-limits digest)`.
Deleting or inserting a ready operation increments `generation`. A
nonselected link can reuse its pack in later slots of the same epoch. Every
link cache is invalid at a new epoch because due status changes, even if its
membership did not.

The cache is an optimization, not part of correctness. Tests must pass with
it disabled and enabled.

## Incremental backward attempt

The core control flow becomes:

```text
initialize live/deadline state and initial leaf indexes

for epoch from horizon - 1 down to 0:
    reject if greatest live deadline > epoch
    start_reverse_ready_count = ready_entry_count
    selected_this_epoch = []

    for slot in 0 .. slots_per_epoch - 1:
        if active_links is empty:
            break

        for link in canonical active-link order:
            obtain the bounded exact pack for (link, epoch)
            emit one frontier candidate

        apply the declared admission policy
        if no candidate is selected:
            break

        delete selected operations from ready and deadline indexes
        append selected IDs in canonical order

    reject if greatest live deadline >= epoch
    reject a nonempty, no-progress epoch as reverse-frontier-stalled

    visit each selected operation's parent arc
    decrement unscheduled child counts
    collect newly ready parents
    insert newly ready parents only after all decrements are complete

    stop when live_count is zero

reject nonempty live state as horizon-exhausted
canonicalize epoch origin, independently verify, and return
```

Important details:

- no parent insertion is visible to another slot in the same epoch;
- active-link iteration, pack operation order, candidate IDs, matches, and
  selected operation IDs are canonical;
- the exact failure-count field uses `live_count`, not an opportunistically
  materialized collection;
- resource assignment remains canonical and local to the matching result;
- schedule verification is not inferred from data-structure invariants; and
- every counter update occurs at a named event boundary.

## Remediation 3: matching choices and their consequences

### What the current objective actually is

For one stage, A1.1:

1. maximizes selected candidate cardinality under sender and receiver
   capacities;
2. among maximum-cardinality sets, lexicographically prefers inclusion in
   ascending `(priority, candidate_id)` order; and
3. canonically assigns fungible named resources afterward.

It implements the second objective with exponentially separated integer
costs and successive shortest augmenting paths. With `K` selected candidates,
the flow loop performs `K` augmentations plus a final failed shortest-path
round. On grid-like inputs with `K`, edges, and nodes growing together, this
creates the diagnosed near-quadratic edge-relaxation/scan path. The
exponentially wide costs also have nonconstant bit complexity that the frozen
edge-relaxation counter does not fully express.

Replacing those costs with linear ranks is not equivalent: minimizing a sum
of ranks can prefer a set whose first selected rank is worse. Likewise,
sorted adjacency in an arbitrary maximum-matching algorithm gives a
deterministic witness but does not prove the same lexicographic incidence
vector.

### Exact preprocessing that is safe now

Two reductions preserve the exact objective:

1. **Fungible-resource capacity reduction.** For selection at one PE, named
   resources impose only their summed local capacity, intersected with the
   base PE capacity. Canonical names can be assigned after selection. This
   reduction needs a proof and differential tests for absent, zero, and
   multiple named resources.
2. **Connected-component decomposition.** Decompose the bipartite
   sender/receiver candidate graph. Every global maximum uses a maximum
   matching in each independent component. Taking the lexicographically
   preferred maximum set in each component and unioning them gives the global
   lexicographically preferred maximum set: the first differing global
   candidate belongs to one component, where the component-wise choice is
   already preferred.

These reductions can greatly help disconnected frontiers. They do not solve
the worst case because the registered grid or an M4 frontier may contain one
large component.

### Track M1: exact-equivalent lexicographic matching

This is the only matching track that can retain the frozen
`due-first-stagewise-capacity-bmatching-v1` identity without an amendment.

A sound reference construction is:

1. compute maximum cardinality `K`;
2. process candidates in frozen priority order;
3. include a candidate exactly when the remaining constrained graph still
   admits cardinality `K`; otherwise forbid it; and
4. return the resulting unique incidence vector.

This feasibility-fixing construction is exact and avoids exponentially large
integer coefficients, but a fresh matching solve per candidate is itself
quadratic or worse. It is suitable as a differential oracle, not as the
remediation.

The research target is to reuse one maximum flow and answer those forcing
queries through its alternating residual graph:

- lock already decided candidate edges;
- for an undecided candidate, test whether an admissible alternating
  cycle/path can force it while preserving cardinality and all locked
  decisions;
- when possible, apply the canonical alternating exchange and lock the edge;
  otherwise forbid it; and
- maintain reachability or strongly connected structure incrementally rather
  than rebuilding it for every candidate.

Before this can be selected, it needs:

- a proof for parallel candidates and vertex capacities, not just a simple
  unit matching;
- a proof that locked-edge exchanges reproduce the exact A1.1 incidence
  vector;
- a deterministic worst-case work bound stated in the same primitive units as
  the preregistration;
- exhaustive comparison with the current primitive on all small candidate
  graphs and resource maps;
- permutation and hash-seed invariance; and
- registered-family measurements that pass the frozen aggregate-work gate.

No such proof or implementation exists in this design. Standard
Hopcroft--Karp gives an `O(E sqrt(V))` cardinality phase for unit bipartite
matching, but does not complete the lexicographic phase, and its worst-case
exponent alone does not guarantee the frozen implied-doubling threshold of
2.5. A weighted scaling algorithm also does not automatically solve the
problem: exponential lexicographic weights make the logarithm of the weight
range linear in candidate count.

If Track M1 cannot be proved and measured within the project budget, protocol
v1 must retain a negative result. It is not acceptable to relabel a different
matching as equivalent.

### Track M2: exact cardinality with a new deterministic tie-break

A practical new policy can:

1. reduce fungible capacities and decompose components;
2. compute exact maximum cardinality with deterministic layered augmenting
   paths or another capacity-aware exact method;
3. use canonical vertex, edge, BFS-layer, and DFS traversal order to select
   one reproducible maximum matching; and
4. canonically assign named resources.

This preserves the primary per-stage cardinality objective and verifier
soundness, and it removes the `K` sequential shortest-path rounds and huge
costs. It does **not** preserve the A1.1 lexicographic tie-break. It therefore
needs a new policy identity such as
`due-first-stagewise-canonical-maxcardinality-v2`.

Tradeoffs:

- likely much lower matching work, especially on regular frontiers;
- still no guarantee that worst-case or empirical growth meets the frozen
  2.5 gate;
- schedule batches may differ even when cardinality per stage agrees;
- changed choices can affect future parent readiness, epochs, and total
  batches; and
- the frozen exact-corpus and M4 quality gates become essential rather than
  expected byte-equivalence checks.

Adding this policy, substituting it for the frozen v1 policy, or dropping the
v1 policy requires a numbered protocol amendment before running its
registered matrix.

### Track M3: bounded deterministic heuristic

The lowest-work option is a new bounded policy:

- visit candidates once in canonical due/priority order;
- accept a candidate when endpoint and named-resource capacity remains;
- optionally run augmenting paths only up to one globally frozen length or
  work budget; and
- stop deterministically at that bound.

For a fixed augmenting-path bound, work can be `O(E)` or `O(E * bound)` plus
ordered-index costs. This is a heuristic:

- it may return lower cardinality than the exact stage;
- it may increase epochs or batches;
- a failed schedule is not an infeasibility proof;
- the bound cannot be tuned by family; and
- calling the bounded exit a fallback conflicts with the v1 zero-unexpected-
  fallback gate.

The existing reverse-urgency greedy arm already demonstrates that a linear
admission arm can retain good M4 quality, but it does not authorize removal of
the frozen exact arm. A new bounded or hybrid policy, its global threshold,
and its expected-exit accounting require a protocol amendment before
registered use.

### Recommended matching decision point

Proceed in this order:

1. implement exact component/resource reductions and the slow exact
   feasibility-fixing oracle;
2. prototype Track M1 only on development graphs and prove or reject its
   incremental alternating-graph bound;
3. if Track M1 is not defensible, publish protocol v2 before implementing or
   evaluating Track M2/M3 on the registered matrix; and
4. never combine M1 results and amended M2/M3 results as one confirmatory
   experiment.

## Asymptotic work summary

The following bounds are per attempt unless stated otherwise:

| Component | A1.1 path | A1.2 target |
| --- | --- | --- |
| Preparation | Operation/DAG work can be repeated by attempts | `O(N + D)` records plus canonical-sort work once per compile |
| Deadline checks | Up to `Theta(NH)` remaining traversal inputs | `O(N + H)` bucket initialization, removals, and monotone pointer movement |
| Ready maintenance | Re-sort complete ready sets at slot boundaries | `O(N log N)` deterministic insert/delete total, plus `Q` active-link visits |
| Exact packing | DP over full per-link ready population at each visit | `O(P(C) log N + C P(C))` per recomputed link pack; fixed-`C` input is bounded |
| Greedy admission | Canonical candidate scan | `O(M_t)` visits, unchanged semantically |
| Exact matching M1 | `O(K_t E_t log V_t)` shortest-path structure plus large-integer cost work | unresolved until an equivalent incremental lexicographic algorithm is proved |
| New matching M2 | not A1.1-equivalent | target cardinality phase around layered-augmentation bounds; empirical gate still required |
| New matching M3 | not A1.1-equivalent | `O(E_t)` or `O(E_t * fixed_bound)` by amended policy |
| Verification | independent replay | unchanged verifier, with counted batch-value adapter |

Across a portfolio, attempt work is summed over all frozen policy/horizon
attempts. Preparation is counted once. `Q` can itself be superlinear on an
adversarial instance with many active links and little progress; the design
does not claim a universal linear scheduler. The preregistered families and
structural/work gates decide whether the implemented behavior supports the
narrow A1.2 claim.

## Determinism contract

The A1.2 implementation must be independent of `PYTHONHASHSEED`:

- integer operation IDs and canonical tuples are authoritative;
- deadline domains, links, payloads, candidates, matches, selected IDs, and
  parent commits are explicitly ordered;
- ordered trees use deterministic rotations and comparisons, not random
  priorities;
- heaps include a complete canonical tie key;
- no set or mapping is serialized or traversed without sorting;
- matching adjacency is stored in canonical candidate order;
- component IDs derive from the smallest canonical member;
- work counters increment on logical events, not allocator behavior; and
- evidence excludes absolute paths, hostnames, PIDs, elapsed time, incidental
  timestamps, and unordered iteration.

Canonical records must be byte-identical under frozen seeds `0`, `1`, and
`777`, including failures and counter ledgers.

## Verifier and quality gates

No internal invariant substitutes for the independent schedule verifier.
Every feasible attempt must be verified before portfolio selection. The
selected result must also replay its fixed-batch precedence certificate.

Implementation gates before the frozen matrix:

1. **Deadline differential gate**
   - exhaustive small DAGs and every relevant horizon;
   - identical success/failure status and failure facts versus A1.1;
   - explicit no-same-epoch-parent regressions.
2. **Packing differential gate**
   - exhaustive capacities and small multisets;
   - full candidate-set equality, not only best-pack equality;
   - exact mode, limit boundary, fallback, truncation, permutation, and
     hash-seed cases;
   - an independent brute-force check of the dominance lemma.
3. **Matching gate**
   - for M1, exact selected-ID, cost/objective, resource-assignment, and
     permutation equality against A1.1;
   - for M2/M3, a new identity and amended objective, plus maximum-cardinality
     or bounded-heuristic truth tests as applicable.
4. **Attempt differential gate**
   - all 50 development exact-corpus cases;
   - the existing packing and matching adversaries;
   - cross-horizon regression;
   - both frozen policies and every evaluated horizon.
5. **Seal gate**
   - Experiment 013 default byte replay still yields
     `12433d9c...70f`;
   - every source in its closure remains byte-identical.

The authoritative Experiment 014 run then still has to pass every frozen
gate:

- independent verifier success rate `1.0`;
- canonical equality under three hash seeds;
- zero unexpected fallback and truncation;
- `50/50` development exact epoch matches;
- M4 at no more than 19 epochs and 1,010 batches, with no packing fallback or
  truncation;
- work and structural implied-doubling growth at most 2.5 for every adjacent
  pair after the first; and
- no omitted timeout or memory failure.

Passing unit tests or preserving M4 alone does not establish scalability.

## Frozen counter implementation

The v1 protocol requires exactly these 17 work counters in the primary sum:

| Counter | Proposed logical increment |
| --- | --- |
| `tree_operation_records_built` | One per canonical operation constructed during the single compile preparation |
| `dependency_arcs_visited` | One per CSR dependency entry read during preparation or an attempt update; the phase must also be recorded |
| `ready_queue_pushes` | One per operation inserted into a ready index |
| `ready_queue_pops` | One per operation removed from a ready index for scheduling |
| `frontier_record_visits` | One per active-link frontier record inspected for one slot admission |
| `frontier_rebuilds` | One per complete frontier construction; attempt initialization counts once, incremental link updates do not |
| `deadline_bucket_updates` | One per logical deadline-entry initialization, insertion, decrement, deletion, or nonempty-state transition, as fixed by the measurement spec |
| `packing_item_inspections` | One per ready item exposed or read while forming a bounded pack view, excluding DP state transitions |
| `packing_dp_transitions` | One per `(item, existing-state)` transition considered by exact DP |
| `packing_candidates_materialized` | One per concrete pack-candidate record created |
| `packing_sort_proxy_units` | For every explicit sort of `n` records, add `n * ceil(log2(max(2,n)))` |
| `matching_nodes_materialized` | One per logical matching graph node created |
| `matching_edges_materialized` | One per logical directed residual edge record created; forward/reverse convention must be frozen |
| `matching_edge_relaxations` | One per successful distance/predecessor improvement, matching the v1 name literally |
| `matching_augmentations` | One per applied augmenting path or blocking-flow unit, with batching semantics frozen before results |
| `greedy_admission_candidate_visits` | One per candidate tested by the greedy admission loop |
| `verifier_batch_value_checks` | One per `(batch, value_id)` pair presented to the counted independent-verifier adapter |

Several proposed increments above expose ambiguities in protocol v1:

- whether initial deadline population is one update per entry or a separate
  construction counter;
- whether matching edges count forward arcs or both residual records;
- whether a blocking-flow phase is one augmentation or each path/flow unit;
- whether a dependency arc read in preparation and again in an attempt counts
  once or twice; and
- the precise scope of verifier checks across all feasible attempts versus
  only the selected schedule.

Those choices materially affect the primary aggregate. They must be resolved
in a content-addressed measurement-spec amendment or addendum before counter
code is frozen and certainly before any registered result is run. This design
does not silently choose an authoritative interpretation.

No required counter may be removed. An additional primary-work counter
requires the protocol rule to be followed for every size in numerator and
denominator; adding it after inspecting results requires a new protocol
version.

## Structural-peak implementation

At every named event boundary, record the simultaneous live counts for:

- immutable live operation records;
- ready-index entries;
- active-link frontier records;
- deadline-index entries;
- exact DP states;
- materialized packing candidates;
- matching nodes; and
- matching residual edge records.

The aggregate structural peak is the maximum event-wise sum of all eight, not
the sum of eight independent maxima.

Proposed event boundaries are:

1. completion of immutable preparation;
2. completion of attempt initialization;
3. after every ready insert/delete transaction;
4. after a bounded packing view is materialized;
5. after DP states and candidates are materialized;
6. after the slot frontier is complete;
7. after the matching graph is complete;
8. after matching is released and before selected operations are committed;
9. after the epoch parent-commit transaction; and
10. during counted verifier batch traversal.

Record lifetime needs the same pre-result amendment as work-counter
ambiguities. In particular, the specification must say whether an operation
referenced by both the immutable table and a deadline entry counts as one
operation record plus one deadline record (the natural actual-structure
interpretation), and whether forward and reverse residual edges are separate
records. RSS and `tracemalloc` remain diagnostics and cannot replace this
metric.

## Migration while preserving sealed A1.1

### API separation

Keep:

```text
compile_fixed_trees_a11(...)
attempt_fixed_tree_horizon_backward(...)
```

unchanged. Add:

```text
prepare_fixed_tree_problem_a12(...)
attempt_prepared_fixed_tree_horizon_a12(...)
compile_fixed_trees_a12(...)
```

with new result and algorithm identities. Do not redirect the A1.1 entry
point, change its defaults, or reuse an A1.2 result under an A1.1 class.

The schedule IR and independent verifier remain shared. A1.2 provenance binds:

- prepared-problem digest;
- A1.2 source closure;
- exact matching policy identity;
- counter/structural measurement-spec digest;
- workload, trees, profile, and search configuration; and
- any amended protocol digest.

### Staged integration

1. Freeze the counter/structural measurement specification.
2. Add immutable preparation and deadline indexes; run A1.1 differential
   tests without changing packing or matching.
3. Add bounded exact packing; prove candidate-set equality and rerun the
   differential suite.
4. Add exact component/resource reductions to matching and the slow
   feasibility-fixing oracle.
5. Decide M1 versus an amended M2/M3 before running any registered scale or
   M4 result.
6. Integrate the chosen matching implementation and rerun all differential,
   verifier, corpus, seal, hash-seed, and quality tests.
7. Freeze source closure and canonical manifest.
8. Run the complete registered matrix once per frozen canonical seed policy,
   retaining all failures.
9. Apply claim language only after automatic gate evaluation.

The existing diagnostic-only Experiment 014 probe may remain a development
tool, but its results cannot be merged into the preregistered record.

### Rollback

A1.2 is additive. If any differential, verifier, quality, or work gate fails:

- A1.1 remains runnable and its evidence remains valid;
- the A1.2 result is retained as a negative result;
- no sealed A1.1 file is rewritten or resealed;
- no failed registered case is omitted; and
- a redesign uses a new protocol version when required.

## Exhaustive frozen-protocol conflict audit

| Proposed or tempting action | Conflict with v1 | Amendment required? |
| --- | --- | --- |
| Add new A1.2 modules while leaving all sealed A1.1 files and evidence unchanged | None; v1 anticipates an A1.2 implementation | No |
| Edit `scalable_v2.py`, another Experiment 013 source-closure file, or its evidence | Breaks the content-addressed baseline, not merely an implementation detail | Do not do this; a new baseline and numbered protocol would be required |
| Prepare operation records, trees, profile verification, and DAG once per compile | Required by v1 | No |
| Use incremental deadline buckets with exact failure-trace equivalence | Internal exact implementation change | No |
| Use the bounded packing view with the proved exact dominance lemma and logical A1.1 limit checks | Internal exact implementation change | No |
| Change packing objective, priority, limit routing, fallback, or truncation semantics | Changes a frozen policy and zero-fallback/truncation interpretation | Yes, before registered implementation/results |
| Apply exact resource reduction or component decomposition with proved selected-set equivalence | Internal exact matching optimization | No |
| Replace SSAP with an implementation proved to return the identical lexicographic matching | Internal exact implementation change | No, but equivalence must be frozen and tested before results |
| Return any deterministic maximum-cardinality matching with a different tie-break | Changes `due-first-stagewise-capacity-bmatching-v1` | Yes, new policy/protocol before registered evaluation |
| Add a bounded augmenting-path, greedy, approximate, or hybrid admission arm | Frozen policy list changes | Yes |
| Drop the exact policy and evaluate only reverse-urgency greedy | Frozen policy list shrinks | Yes |
| Introduce a candidate/component threshold for exact versus heuristic matching | New policy semantics; may create hidden fallback | Yes; threshold must be global and frozen |
| Tune thresholds, policies, payload indexes, or caps separately by family | Explicitly violates `family_specific_tuning: false` | Yes, and it weakens the intended claim |
| Change synthetic sizes, generators, payloads, capacity, resources, M4 input, or secondary slack | Changes frozen matrix/configuration | Yes before generating replacement results |
| Omit M4, one policy, a horizon, a hash seed, a timeout, or a failed size | Incomplete confirmatory run | No amendment makes an omission a v1 pass; run the missing case or report failure |
| Use the current diagnostic-only probe as the v1 result | It lacks the exact matrix, 17-counter aggregate, structural peaks, M4, and full hash-seed matrix | No; it is development evidence only |
| Operationalize ambiguous work-counter increments or structural record lifetimes | Can change primary gates despite retaining names | Yes: publish a content-addressed measurement-spec addendum/amendment before counter freeze/results |
| Remove a required counter or change the aggregate formula | Direct v1 conflict | Yes; previous viewed results lose confirmatory status |
| Add a newly discovered primary counter | v1 permits addition only across every size and ratio | Freeze it before results; after viewing results, a new numbered protocol is required |
| Count host time/RSS as primary work or WSE performance | Direct claim-boundary conflict | Not an acceptable v1 interpretation |
| Run diagnostic timing while another user experiment shares the host | Violates frozen diagnostic execution | Repeat only under the frozen isolated diagnostic rule; canonical deterministic counters remain separate |
| Change M4 quality gates or call a different M4 workload equivalent | Direct baseline conflict | Yes before results; the content-addressed M4 anchor cannot be regenerated |
| Treat a bounded attempt failure as infeasibility | Direct semantic and claim conflict | Not permitted |
| Access or tune against the future Experiment 015 blind cohort during A1.2 development | Violates the separate blinding protocol | Not permitted; follow the beacon and split protocol |
| Call the scheduler scalable after only deadline/packing gates pass | v1 requires every Experiment 014 gate | Not permitted |

The amendment requirement applies before running or inspecting the
corresponding registered results. Exploratory implementation work may be
discarded without a claim, but once a changed policy is selected for
registered evaluation its protocol identity and thresholds must already be
frozen.

### Amendment timing, stated explicitly

- Exact deadline, packing, resource-reduction, component-decomposition, and
  matching-equivalent implementations need no amendment before implementation
  or v1 results, provided their equivalence gates pass.
- The counter-event and structural-lifetime ambiguities need a content-
  addressed measurement-spec amendment before authoritative instrumentation
  is implemented. They cannot be resolved after a registered counter record
  is viewed.
- A private M2/M3 toy prototype may be written as discarded exploratory code,
  but it must not consume the registered generators, frozen M4, or v1 runner.
  A numbered policy/protocol amendment is required before integrating that
  code as A1.2 and before producing any corresponding registered result.
- A generator, size, compiler-configuration, quality-gate, or aggregate-
  formula change requires an amendment before implementing the replacement
  registered runner and before generating results.
- A sealed-baseline change is stronger than an ordinary amendment: a new
  content-addressed baseline and numbered protocol must exist before any new
  implementation treats the changed source or evidence as its comparator.

## Algorithm references for the matching decision

- [Hopcroft and Karp, *An n^(5/2) Algorithm for Maximum Matchings in
  Bipartite Graphs*](https://epubs.siam.org/doi/10.1137/0202019) establishes
  the layered-augmentation cardinality bound discussed above; it does not
  establish A1.1's lexicographic incidence-vector tie-break.
- [Duan and Su, *A Scaling Algorithm for Maximum Weight Matching in Bipartite
  Graphs*](https://epubs.siam.org/doi/10.1137/1.9781611973099.111) makes the
  dependence on the logarithm of the integer weight range explicit. With
  exponentially separated lexicographic weights, that logarithm is linear in
  the candidate count, so the result is not a free elimination of the A1.1
  path.

## Go/no-go criteria

Implementation may begin on preparation, deadline, and packing only after the
counter/structural measurement ambiguity is resolved. Matching proceeds
through M1 research first.

The v1 path is a **go** only if:

- M1 has a complete equivalence proof;
- its deterministic work accounting has no omitted bit-complexity or rebuild
  path material to the registered question;
- all differential and seal gates pass; and
- the full registered work, structural, correctness, hash-seed, exact-corpus,
  and M4 gates pass.

The v1 path is a **no-go** if the exact lexicographic phase remains quadratic
on two registered adjacent pairs, times out, exceeds memory, changes selected
sets, or requires an unregistered threshold.

At that point the scientifically sound choices are:

1. report the negative v1 result and stop;
2. publish protocol v2 for deterministic exact-cardinality matching with a
   changed canonical tie-break; or
3. publish protocol v2 for a bounded heuristic/hybrid, with explicit quality
   and fallback language.

None of those alternatives guarantees acceptance, quality, or scalability.
They create falsifiable implementations whose correctness remains protected
by the independent verifier and whose claims remain bounded by the frozen
evidence.
