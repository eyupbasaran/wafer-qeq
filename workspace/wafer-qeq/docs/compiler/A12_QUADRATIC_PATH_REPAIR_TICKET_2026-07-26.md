# A1.2 quadratic-path repair ticket

Date: 2026-07-26

Status: pre-result code-review finding. This ticket does not activate A1.2,
change a protocol, implement a repair, or authorize an Experiment014 run.

Audited source:

- `src/waferqeq_compiler/incremental_a12.py`
- SHA-256:
  `e02af0d55cbee9d8dc79723d4dac6255c05b7fc955957d86c001d136e2002830`

## Finding

The development A1.2 slice still contains two uncounted growing paths that can
be quadratic on the frozen chain and grid stress families.

### Q1: full-operation reconstruction per link

At audited lines 1541--1550, `attempt_prepared_fixed_tree_horizon_a12`
constructs one `LinkReadyIndexA12` for every distinct link and passes the full
`prepared.operations` tuple to every constructor.

At lines 811--818, each constructor:

1. rebuilds `_operation_by_id` over every operation; and
2. filters every operation to recover the current link's members.

For `N` operations and `L` distinct links, preparation performs
`Theta(N * L)` operation visits and retains redundant whole-problem
dictionaries. A strict `N`-edge chain has `L=N`, yielding `Theta(N^2)` work
and potentially `Theta(N^2)` duplicated dictionary entries.

### Q2: full-link active reconstruction per slot

At audited lines 1585--1596, every slot reconstructs `active_links` by
scanning all `L` links and querying each ready count.

If the attempt uses `S` slots, this is `Theta(S * L)` link inspections. On a
strict chain with one newly ready link per causal step, both `S` and `L` can
scale with `N`, yielding `Theta(N^2)` work.

The current diagnostic counters do not charge these visits. Instrumenting
only packing or matching would therefore permit a false scalability
conclusion.

## Required repair

The repair must occur only in unsealed A1.2 source. Do not modify the
Experiment013/A1.1 source closure.

1. Extend immutable preparation with one canonical
   `operation_ids_by_link`/offset representation and direct operation arrays.
2. Construct each link index from its prepartitioned members, never from the
   whole operation tuple.
3. Share immutable operation facts rather than duplicating an
   all-operation dictionary per link.
4. Prebind operation-to-deadline, payload, and ready-class indices.
5. Maintain a deterministic ordered active-link structure updated exactly on
   ready-count zero/nonzero transitions.
6. Charge every lookup, comparison, insertion, removal, movement, and
   traversal to the prospective `index_record_visits` contract.
7. Represent every concrete live record class in the structural registry and
   require zero live attempt-local records at teardown.
8. Fail closed on overflow, duplicate membership, missing membership,
   inconsistent zero/nonzero transitions, or noncanonical active-link order.

The selected data structure and event model must be frozen before registered
execution. Host wall time is not a substitute for deterministic work events.

## Mandatory development tests

### Semantic equivalence

- exhaustive small fixed-tree attempts against sealed A1.1 where the v1
  policy is injected;
- randomized differential cases;
- identical schedule/failure bytes under input permutation after
  recanonicalization; and
- unchanged fallback routing and independent verification.

### Construction accounting

- chain, same-link, and directed-grid cases with exact expected
  per-operation and per-link preparation events;
- proof by counter reconciliation that no link constructor visits a member of
  another link;
- concrete peak records proportional to stored canonical memberships, not
  `N * L`; and
- malformed duplicate, missing, and transplanted link memberships rejected.

### Active-link accounting

- singleton-ready chain, many-active same-link/grid, zero-to-one, one-to-zero,
  remove/reinsert, and simultaneous transition cases;
- exact canonical active-link order;
- no full-link sweep when the active set is a strict subset;
- every active-index operation represented in the event ledger; and
- all active-index state empty at attempt teardown.

### Growth

For prospective development sizes, report raw preparation, index, and
active-link event vectors and every adjacent implied-doubling ratio. Do not
run the registered matrix until the complete 20-counter and structural
contracts are externally activated and bound to the repair source.

## Exit gate

This ticket closes only when:

- Q1 and Q2 no longer exist in source or equivalent runtime paths;
- no other uncharged size-dependent scan is found by independent review;
- event and structural ledgers reconcile on success and every failure path;
- exhaustive/random semantic differentials pass;
- hash-seed and input-permutation bytes agree; and
- the repaired source, counters, registry, tests, and generators are committed
  and externally timestamped before authoritative Experiment014 execution.

