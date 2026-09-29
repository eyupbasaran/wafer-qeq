# WaferQEq A1.2 measurement specification addendum v1

Date: 2026-07-26

Status: freeze candidate; not externally timestamped

Machine-readable specification:
`docs/paper/a12-measurement-spec-addendum-v1.json`

Candidate JSON SHA-256:
`e87bd2f6e1a940cb1af2809fa851cd121fbd8e5453508b0efeb2be616372752a`

Parent protocol SHA-256:
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`

The JSON is authoritative if this summary and the JSON differ.

## Why this addendum exists

The frozen Experiment 014 protocol names 17 work counters and eight
structural peaks, but deliberately leaves several gate-material choices open:

- whether preparation work is repeated for every attempt;
- which reads of a dependency arc count;
- how initialization and deletion affect deadline accounting;
- whether a matching edge means one forward relation or two residual records;
- whether one blocking-flow phase or each applied path is an augmentation;
- which feasible schedules enter verifier work; and
- when records from packing, frontier construction, matching, and teardown are
  simultaneously live.

A final pre-freeze red-team audit found a separate coverage hole: successful
`matching_edge_relaxations` can stay small while an implementation repeatedly
scans a superlinear number of rejected, saturated, or already-seen residual
edges. Node/edge materialization counts graph construction only once. The same
class of hiding is possible when a logical index insertion masks a linear
search or array shift.

Those choices can change the primary growth ratios without changing scheduler
semantics. They therefore must be fixed before authoritative instrumentation
and before any registered matrix is run. The existing diagnostic probe is
still nonconforming development evidence and is not rescued or relabeled by
this addendum.

This addendum retains every parent-required counter and prospectively adds
`index_record_visits`, `matching_node_scans`, and `matching_edge_scans` to the
primary sum. The parent explicitly permits a newly discovered counter when it
is applied to every size in both numerator and denominator. This is being done
while the addendum is unfrozen and before a conforming registered result. The
registered generators, sizes, policies, horizons, M4 anchor, growth gates, and
claim boundary do not change.

## Freeze rule

The current file is only a freeze candidate. It becomes effective only when
the byte-exact JSON digest above is:

1. bound to a repository commit; and
2. independently externally timestamped before a conforming Experiment 014
   result is generated or inspected.

The timestamp receipt is a separate artifact. Do not edit the JSON merely to
change its status after timestamping, because that would create a different
digest.

## Two measurement layers

Work and structural measurements have different meanings.

**Work counters are logical algorithm events.** Where the specification
declares a conceptual convention, the event count does not depend on a storage
optimization. For example, materializing one conceptual residual capacity
connection contributes two logical directed records to
`matching_edges_materialized`, even if an implementation stores its reverse
relation implicitly.

**Structural counters are concrete simultaneously live stored records.**
Before source closure, the implementation must publish a registry mapping
every counted concrete record class and occupied container-entry class to one
of the eight structural types. A separately stored duplicate, snapshot entry,
tombstone, dense bucket cell, or residual edge counts while live. A semantic
relation that is never stored does not count. Raw bytes and allocator spare
capacity remain outside this metric; RSS and `tracemalloc` remain diagnostic.

Consequently:

- `matching_edges_materialized` counts forward plus conceptual reverse
  residual work records;
- `peak_matching_edges` counts only edge records actually stored and live;
- an implicit reverse edge affects the first but not the second; and
- no work total may be reused as a structural count.

## Canonical compile scope

The measurement unit is one registered case, one `PYTHONHASHSEED`, and one
complete invocation of the frozen A1.2 portfolio.

Preparation occurs exactly once:

- prepare and validate workload, trees, profile, operation table, and
  dependency CSR;
- retain immutable operation records across all attempts and verifications;
  and
- never copy preparation totals into attempt ledgers.

Before execution, materialize and hash one canonical ordered attempt plan that
covers both frozen policies and all frozen secondary-slack horizons. Attempts
run serially. Every entered attempt receives its own ledger, including a
bounded failure. All mutable records must be released before the next attempt.

For work counter `i`, the compile total is:

`C_i = P_i + sum_a A_(a,i) + sum_v V_(v,i)`

where `P_i` is the one preparation total, `A_(a,i)` is each entered attempt,
and `V_(v,i)` is every required verifier presentation. Primary aggregate work
is the checked sum of all 20 `C_i` values: the original 17 plus all three
prospective extensions. Each extension appears at every registered size and
therefore symmetrically in every adjacent numerator and denominator.

Seeds `0`, `1`, and `777` are deterministic replicates. They must yield the
same canonical record; their work is not added together. Warmups and five host
diagnostic repetitions are also outside the primary aggregate.

## Exact work events

The following table is a readable summary. The machine-readable specification
contains the full inclusions and exclusions.

| Counter | Increment event |
| --- | --- |
| `tree_operation_records_built` | `+1` when one validated canonical operation record is created during the single preparation |
| `dependency_arcs_visited` | `+1` for each finalized CSR entry read during preparation child-count initialization/validation, and `+1` when a scheduled child reads its parent entry at epoch commit |
| `ready_queue_pushes` | `+1` for a successful absent-to-present logical ready membership, initially or when a parent becomes ready |
| `ready_queue_pops` | `+1` when scheduling removes one present logical ready membership |
| `frontier_record_visits` | `+1` per active-link frontier record passed to one slot evaluation, including a cache hit or rejected link |
| `frontier_rebuilds` | `+1` for the initial complete frontier of each initialized attempt and for any later complete reconstruction; incremental link updates do not count |
| `deadline_bucket_updates` | `+1` for each entry insertion, entry deletion, bucket nonempty/empty transition, and integer coordinate crossed by the monotone query cursor |
| `index_record_visits` | `+1` for each otherwise-unrepresented scheduler-index record/cell read or comparison and `+1` for each existing entry shifted, copied, relinked, rotated, or rewritten |
| `packing_item_inspections` | `+1` whenever bounded-view construction reads or yields one ready-index entry; repeated visits count repeatedly |
| `packing_dp_transitions` | `+1` before considering each exact-DP item and committed-state pair, including a transition rejected for excess capacity |
| `packing_candidates_materialized` | `+1` for every concrete candidate record constructed, including one later truncated or discarded |
| `packing_sort_proxy_units` | add `n*ceil(log2(max(2,n)))` for each explicit scheduler-side comparison sort or full ordered materialization of `n` records |
| `matching_nodes_materialized` | `+1` for every logical node created in the declared matching-query graph |
| `matching_node_scans` | `+1` for every matching node/label inspection, including initialization/reset sweeps, queue/stack processing, potentials, components, feasibility fixing, assignment, and predecessor replay |
| `matching_edges_materialized` | `+2` per conceptual residual capacity connection: one forward and one reverse directed logical record |
| `matching_edge_scans` | `+1` every time any matching subroutine reads or yields one directed conceptual adjacency relation, including rejected, capacity-zero, repeated, implicit, and path-replay inspections |
| `matching_edge_relaxations` | `+1` whenever a scanned admissible edge causes an accepted distance, predecessor, or canonical tie-label replacement |
| `matching_augmentations` | `+1` per applied canonical alternating path or cycle; blocking flow is decomposed into paths and a path pushing multiple units still counts once |
| `greedy_admission_candidate_visits` | `+1` per candidate tested against greedy sender, receiver, and named-resource capacity, accepted or rejected |
| `verifier_batch_value_checks` | at counted adapter entry, add `sum(len(batch.value_ids))` for every emitted schedule candidate |

The legacy name `packing_sort_proxy_units` does not limit it to packing.
It covers explicit sorts in measured compiler preparation, attempt control,
ready/frontier handling, packing, matching, failure-trace construction, and
canonical schedule construction. Independent-verifier internals and evidence
serialization are excluded. An already ordered index traversal is not a sort.

Deadline membership count changes are not double counted: inserting an entry
and incrementing its bucket count is one entry-insertion event; deletion and
the associated count decrement are one deletion event. A separate zero-to-
positive or positive-to-zero bucket transition is counted. Each cursor step
across an integer deadline coordinate is also counted, including an empty
coordinate.

`dependency_arcs_visited` must expose preparation and attempt-commit
subtotals. `deadline_bucket_updates` must expose entry-insertion,
entry-deletion, nonempty-transition, and query-cursor subtotals.

### Dominant-loop coverage

The three prospective counters close loops that the parent names could not
measure:

- `matching_edge_scans` counts every repeated edge inspection in BFS, DFS,
  Dijkstra, blocking-flow construction, SCC/component analysis, alternating
  reachability, lexicographic feasibility fixing, predecessor replay, and
  residual update. A failed relaxation still counts. For every query,
  attempt, and compile,
  `matching_edge_relaxations <= matching_edge_scans` is mandatory.
- `matching_node_scans` counts full label resets and repeated node sweeps that
  edge scans alone may miss, as well as node processing in all matching
  searches and canonicalization steps.
- `index_record_visits` counts internal ready, active-link, payload, deadline,
  cache, matching priority-queue/ordered-worklist, and auxiliary-index probes
  and movements not represented by a more specific parent counter. A logical
  push cannot stand in for an unobserved linear insertion shift, heap
  comparison, or heap move.

An opaque matching or index library is nonconforming unless it exposes exact,
deterministic node-scan, edge-scan, and index-record events. Average-case
complexity and elapsed time are not substitutes.

All registered matching scalars—costs, distances, potentials, priorities,
ranks, capacities, and tie labels—must fit checked signed or unsigned 128-bit
storage with operation cost independent of candidate count. Exponentially
weighted costs, candidate-count-width big integers, and variable-width bitsets
are prohibited. Supporting one would require a new pre-result limb-operation
counter and numbered addendum.

The analogous packing loops are covered because the registered capacity and
priority arity are fixed: item reads, item/state transitions, index probes, and
explicit sorts each have a counter. A future variable-capacity claim needs a
new bit/component-work audit. Deadline cursor motion, greedy candidates,
verifier presentations, dependency commits, frontier admission, and canonical
index maintenance likewise have explicit size-dependent units.

If any later audit finds a loop whose trip count can grow with operation count,
horizon, active links, candidates, matching nodes, or matching edges and whose
iterations are not injectively charged to a counter, the pre-authoritative-run
gate fails. A new numbered addendum is required before running results.

### Verifier scope

Every attempt that emits a `ScheduleIR` candidate presents it exactly once to
the counted independent-verifier adapter before portfolio selection. This
includes a candidate that is later rejected or loses the portfolio comparison.
A failure that emits no schedule has no verifier event. The selected schedule
is not counted a second time unless the frozen algorithm emits a genuinely
distinct schedule candidate.

The adapter increments by the complete number of `(batch, value_id)` pairs at
entry. That full presentation count remains even if the verifier rejects
later. Repeated internal verifier reads do not increment it again.

## Concrete structural lifetimes

Every concrete counted type must be present in the frozen structural-record
registry. The eight required types mean:

| Peak | Stored records counted while live |
| --- | --- |
| `peak_live_operation_records` | Immutable operation records; separately stored operation-record copies also count |
| `peak_ready_queue_entries` | Every occupied entry in every concrete ready index; duplicates and tombstones count until reclaimed |
| `peak_frontier_records` | Stored active-link summaries in the current slot frontier through admission |
| `peak_deadline_bucket_entries` | Stored deadline memberships and bucket cells/headers; all addressable cells of a dense allocated array count, including zero cells |
| `peak_packing_dp_states` | Stored committed, pending, snapshot, or update DP entries registered to this type, including the base state |
| `peak_packing_candidates` | Concrete candidate records from construction through release, including temporarily live truncated candidates |
| `peak_matching_nodes` | Actually stored matching-node records |
| `peak_matching_edges` | Actually stored directed matching/residual edge records; an implicit reverse relation is absent here |

An operation referenced by immutable, ready, and deadline structures can
therefore contribute one operation record plus the concrete ready entries plus
the concrete deadline entries. This is intentional.

### Reproducible mutation snapshots

One globally ordered structural ledger is mandatory. For every stored-record
birth or death, record:

- the event ordinal, scope, phase, registered concrete type, structural type,
  event kind, and signed delta;
- the complete eight-component vector and checked sum immediately before the
  mutation; and
- the complete eight-component vector and checked sum immediately after it.

For event `k`, `pre[k]` must equal `post[k-1]`, and `post[k]` must equal
`pre[k]` plus the typed delta. Both pre- and post-mutation vectors are peak
candidates.

If an implementation allocates a replacement before releasing the old record,
the intermediate overlap must appear as two events. A genuinely in-place
replacement with no stored duplicate may be one registered zero-net event.
Mutations cannot be reordered merely to lower the peak.

A bulk birth or death is allowed only when all constituent records share one
registered concrete type, structural type, scope, phase, and lifetime
endpoint. Mixed birth/death replacements cannot be hidden in a bulk event.

The aggregate structural peak is:

`max_event_boundary sum(all eight simultaneously live counts)`

It is not the sum of eight independent maxima. Record the earliest attaining
event, its phase/scope, and its entire live vector. After each attempt, all
seven mutable categories must be zero; immutable operation records remain.
After compile teardown, all eight must be zero.

## Exact numeric and overflow rules

Counters, structural live counts, event ordinals, work deltas, aggregates, and
peaks use checked unsigned 128-bit values from `0` through
`340282366920938463463374607431768211455`. Canonical evidence serializes exact
quantities as base-10 strings, avoiding JSON/IEEE-754 precision loss.

A structural mutation delta is signed magnitude with an unsigned-128 absolute
value: births use an unsigned decimal, deaths use `-` plus a nonzero unsigned
decimal, and a registered in-place zero-net replacement is exactly `0`. A plus
sign and negative zero are prohibited. Every post-mutation live component is
still checked unsigned 128-bit.

An overflow never wraps or saturates. The case stops at the first overflow,
retains the exact ledger prefix and last valid summary, emits
`counter-overflow`, sets `canonical_measurement_complete=false`, fails its
gate, and supplies no metric to an adjacent growth ratio.

## Failure accounting

All negative outcomes remain in evidence.

- A bounded scheduler failure retains all events through detection. Explicit
  scheduler sorts needed for its canonical failure trace contribute sort
  proxy units; failure enumeration is not a slot frontier visit.
- A fallback or truncation continues to count the path actually executed and
  then faces the parent's zero-unexpected-event gate.
- A verifier rejection retains the complete presentation count and cannot
  enter portfolio selection.
- A graceful exception or overflow finalizes an exact prefix and marks the
  canonical measurement incomplete.
- An external timeout or memory kill gets a supervisor record binding inputs,
  attempt plan, source closure, resource cap, exit reason, and any durable
  prefix. Partial counters are diagnostic only. The case and every incident
  ratio fail.

The first externally timestamped authoritative run remains the registered
run. A retry after its corresponding result is inspected is diagnostic unless
a separate predeclared infrastructure-retry rule applies.

## Evidence binding

Every canonical summary binds at least:

- this measurement-spec digest and the parent protocol digest;
- repository commit and external timestamp receipt;
- source closure, counter-implementation closure, and structural-registry
  digest;
- prepared problem, workload, tree set, abstract profile, compile
  configuration, attempt plan, and matching identity;
- all counter totals and phase reconciliation;
- all individual structural peaks and the simultaneous peak witness;
- hash seed, complete/failure status, fallbacks, truncations, attempts, and
  verifier outcomes; and
- the full canonical event-stream SHA-256, byte count, and event count.

The event stream is canonical JSON Lines: UTF-8, NFC strings, sorted object
keys, declared array order, no insignificant whitespace, no floats, and LF
termination. Retain the full stream, not only its digest.

After excluding only the parent's canonical evidence exclusions and the
literal hash-seed field, summaries and ledgers must be byte-identical under
seeds `0`, `1`, and `777`.

## Amendment boundary

This addendum freezes measurement interpretations and the three prospective
primary-counter extensions. It does not authorize
a changed scheduler policy or tie break, generator, size, horizon, M4 input,
quality gate, family-specific tuning, counter removal/weight, result
replacement, or performance claim.

Before any conforming registered result exists, a necessary measurement change
requires a new numbered addendum freeze candidate. After a corresponding
result is generated or inspected, the change requires a new numbered
protocol/addendum and invalidates that result for confirmatory use.

The three extensions in this version are prospectively applied to every size
in numerator and denominator. A further newly discovered primary primitive
cannot be hidden inside these definitions afterward. It requires a new
numbered pre-result addendum and the same symmetric measurement rule.

## Remaining actions before an authoritative run

1. Commit and externally timestamp the byte-exact JSON.
2. Implement the complete 20-counter event ledger and concrete structural
   registry.
3. Add hand-audited traces for success, bounded failure, fallback, truncation,
   verifier rejection, overflow, empty input, both matching stages, rejected
   and capacity-zero edge scans, predecessor replay, and greedy admission.
4. Freeze source closure, matching identity, attempt plan, and canonical
   manifest.
5. Pass focused tests, the full suite, Ruff, sealed-evidence replay, and all
   three hash seeds.

No registered Experiment 014 matrix should run before those actions complete.
