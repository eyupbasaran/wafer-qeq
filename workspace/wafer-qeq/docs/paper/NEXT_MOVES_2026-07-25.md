# WaferQEq next moves

Date: 2026-07-25

Status: executable acceptance-driven plan. The project is not yet a
compile-legal WSE compiler or a conference-ready result.

## 2026-07-26 A1.1 closure

The acceptance-driving plan has moved to
`CONFERENCE_EXECUTION_PLAN_2026-07-26.md`.

A1.1 now closes both known A1 quality counterexamples and beats the M4 driver
target. Its bounded five-horizon, two-policy portfolio selects a verifier-
accepted fixed-tree schedule with 19 abstract epochs, 962 batches, and 33 used
steps. This is 1,122 fewer batches than A1, 1,055 fewer than the legacy
grouping, and 444 fewer than the prior 1,406-batch epoch-optimal witness. The
safe frozen-tree batch lower bound is 590, so no batch-optimality or near-
optimality claim is made.

Experiment 013 v2 seals this result under SHA-256
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.
It independently replays schedule semantics and the precedence certificate,
binds epoch and batch bounds to the workload/profile/tree inputs, and matches
all 50 exact development-corpus epoch optima. The repository checkpoint is
477 passed tests and three expected Windows symlink skips.

The remaining A1.1 blocker is complexity, not schedule quality: repeated
packing, matching, and long-chain scans can be quadratic. A1.2 scaling repair,
the lexicographic epoch-then-batch oracle, and generic compiler-generated CSL
conformance are the immediate parallel tasks. The existing hand-written
CHO105 Fabric Simulator evidence remains a golden control; it does not
validate A1.1 lowering.

## Paper we are trying to earn

The primary target is an ICS-style systems/compiler paper centered on:

> Certifying joint multicast-tree selection, variable-payload co-packing, and
> causal epoch scheduling for a wafer-scale mesh, with persistent sparse QEq
> as the flagship stressor.

The paper is not about inventing WSE chemistry, sparse routing, multicast
scheduling, or precedence-aware batching separately. The contribution exists
only if their CMPS-specific coupling produces a verified algorithmic advantage
and survives real CSL resource accounting.

## Venue decision clock

- **Primary: ICS 2027.** Its official scope directly covers HPC compilers,
  schedulers, performance evaluation, scientific applications, and theory.
  ICS 2027 is confirmed for Atlanta, but the CFP dates are not yet posted.
- **Conditional early target: IPDPS 2027.** The official abstract and paper
  deadlines are 2026-10-01 and 2026-10-08. Submit only if K2, K3, the complete
  baseline matrix, and credible device validation are ready by 2026-09-07.
- **Stretch follow-on: SC27.** Pursue only with substantial physical WSE-3
  evidence and chemically meaningful scaling; SC27 dates are not yet posted.
- PPoPP 2027 (2026-08-03), HPCA 2027 (registration already closed), and the
  remaining ASPLOS 2027 cycle are too early for a sound paper from the current
  state. Do not trade away the central evidence for a rushed submission.

Official sources: <https://www.ics-conference.org/>,
<https://www.ipdps.org/>, and
<https://ppopp27.sigplan.org/track/PPoPP-2027-papers>.

## Current checkpoint

- CMPS is formally defined and strongly NP-complete in a fixed-tree special
  case.
- Batch-count-first packing has a proved unbounded epoch ratio within CMPS.
- The exact 65-case corpus contains 50 feasible oracle/MILP agreements, 11
  completed infeasible cases, four explicit cap-aborts, and zero mismatches.
- Frozen M4 fixed trees have optimum 19 abstract epochs. One repacking reduces
  batches from 2,017 to 1,406 and reaches the 19-epoch lower bound. The model
  minimizes epochs, so 1,406 is an epoch-optimal witness, not a batch optimum.
- The first IR-v2 structural slice and tests exist; the complete repository
  now passes 388 tests with three expected Windows symlink skips.
- The A1 fixed-tree causal-frontier compiler now returns independently
  verified schedules on all 50 frozen optimal corpus cases and matches all 50
  exact epoch optima. On frozen M4 it reaches the independent 19-epoch lower
  bound while scheduling all 6,288 operations in about 0.36 seconds of local
  diagnostic host time.
- A1 is not yet device-cost competitive on M4: it uses 2,084 batches versus
  2,017 in the legacy grouping and 1,406 in an epoch-optimal repacking. This
  is the immediate optimization target, not a favorable result.
- Independent A1 review found no invalid emitted schedule, but exposed one
  4-versus-3 epoch greedy matching gap, one 3-versus-2 heterogeneous packing
  gap, quadratic worst-case construction behavior, and audit/failure-trace
  hardening work. See `docs/compiler/FRONTIER_A1_RED_TEAM_2026-07-25.md`.
- Experiment 012 now seals the 50-case, M4, and two counterexample records.
  Canonical evidence SHA-256:
  `60f2fdedf1afad32d639323e39a0a942fd3543c29da0ea4a1b2ee953b315414b`
  (version 2 semantic correction; numerical results unchanged).
- Independent IR-v2 review found soundness blockers. It is scaffolding, not an
  image-binding or simulator-launch gate. See
  `docs/compiler/IR_V2_RED_TEAM_2026-07-25.md`.

## Critical path

Two technical tracks proceed in parallel. Neither may borrow claims from the
other.

### Track A: K3-alpha scalable CMPS compiler

#### A1. Fixed-tree causal-frontier scheduler

Status: first implementation, independent review, fail-closed audit
remediation, and Experiment 012 evidence seal complete. Algorithmic gap repair
is A1.1, not part of the sealed A1 result.

Implement:

- `frontier.py`: value-edge operation DAG, earliest/tail/latest epochs,
  epoch-start readiness, capacity-feasible packs, and slot resource conflicts;
- `scalable.py`: deterministic horizon descent and bounded failure traces;
- `search_audit.py`: verifier/lower-bound/precedence hashes and stop reason;
  and
- `test_frontier_scheduler.py`: line, branch, opposing-flow,
  receiver-bottleneck, packing-trap, and separation-family regressions.

The scheduler may pack only operations ready at the start of the epoch. It
never treats a failed bounded attempt as an infeasibility proof.

First-pass results:

1. every returned schedule independently verifies;
2. schedule and audit hashes are deterministic across Python hash seeds;
3. no MILP code is imported or invoked;
4. all 50 frozen optimal exact cases run and match the exact epoch count; and
5. frozen M4 fixed trees reach 19 epochs. Because the independent lower bound
   is 19, this is an abstract fixed-tree epoch-optimum certificate for M4.

Before A2, add an epoch-preserving secondary-objective refinement. It must
hold M4 at 19 epochs while reducing activations below the prior 1,406-batch
epoch-optimal witness, report word-hop and peak per-step load, and retain
deterministic verifier/audit replay. The research target is at most 1,000
batches; 1,406 is not treated as a proven minimum batch count.

#### A2. Joint critical-cut search

Add a lazy route portfolio with pruned XY, YX, shortest-path-union, and
congestion-priced terminal-attachment trees. Use failed-horizon blockers, the
active analytical bound, and the fixed-batch critical path to select values
for neighborhoods of size 1, 2, 4, and 8.

Move classes are reroute, repack, reschedule, and joint route-pack-epoch
reopening. Initially rebuild the complete schedule after each tree move; add
incremental repair only after correctness and determinism are stable.

Every incumbent is ordered by epochs first, then device surrogate when
calibrated, batches, word-hops, memory, and canonical hash.

#### A3. Strong controls before unblinding

Implement all controls behind one verifier-facing interface:

- unbatched simultaneous multicast with congestion/dilation priorities;
- Zhuang-style broadcast/load-balance/task ordering;
- Sun-style precedence-safe candidate batches with Lagrangian pricing and
  contracted-DAG repair;
- SFC plus analytical communication model;
- route-then-pack and pack-then-schedule decoupled variants;
- maximum-compatible packing, no packing, exact unicast, and square-region
  controls.

Freeze cores, wall time, deterministic work units, restarts, seeds, failure
policy, and cohort groups before held-out results are opened.

K3 advances only if median exact gap is at most 10%, p95 at most 20%, the
paired geometric-mean epoch ratio is at most 0.95 on chemistry-derived cases
and 0.90 on adversarial cases with improvement room, and at least one third of
the decoupled optimality gap is recovered at the median.

### Track B: K2 executable backend

#### B1. Harden IR-v2 before writing CSL

In this order:

1. disable self-authenticating compiler success;
2. bind logical mesh, rank-to-compile coordinates, profile, compile parameters,
   and image dimensions;
3. bind exact deposited/forwarded storage ranges, profile-owned physical
   address spaces, stable lifetime coordinates, and unique semantic keys;
4. replace global route bindings with exact PE/edge local route templates;
5. represent imported resources with owner, kind, and schedule-allocatable
   status;
6. define real descriptor records, symbol/address ledgers, stage barriers, and
   status transitions; and
7. add a trusted artifact-root auditor that hashes and parses actual compiler
   output. Serialized fields alone never authorize launch.

Every red-team mutation must become a permanent negative regression.

#### B2. Generic descriptor lowering

Add:

- `device_lowering.py` for v1-to-v2 storage, lane, operation, and descriptor
  generation;
- `device_artifacts.py` for symlink-safe compiled-tree and route/memory audits;
- `device_execution.py` for canonical simulator execution receipts; and
- `experiments/011_ir_v2_terminal_deposition/` containing one shared layout,
  PE state machine, host runner, references, and evidence tooling.

Reuse M4's accepted send/receive/stage task pattern, disjoint send/receive
DSRs, dynamic DSD lengths, completion audit, and bitwise readback machinery.
Do not reuse its fixed `15 x 7` restriction or replicated `2*N` vector.

#### B3. Conformance order

Run the same source/receipt path on:

1. two-hop line: strict no-same-epoch forwarding;
2. two-direction branch: endpoint colors, queues, and independent sends; and
3. congested mesh: packed lanes, multiple terminal slots, pending receives,
   and barriers.

K2 passes only when all three compile and run functionally, output/reference
and status audits pass, every mutation is rejected before launch, and every PE
retains at least 30% compiler-reported memory margin. Simulator cycles are not
physical performance.

## Parallel external work

- Submit bounded custom-CSL validation requests to PSC/ACCESS, ALCF, and
  Cerebras contacts. Record owner, request ID, custom-SDK path, and expected
  booking window.
- When the existing SDK host is reachable, close frozen M4 with the packaged
  compile, timer-free qualification, and P,S,S,P sequence. Do not tune after
  observing the result.
- Do not generate large chemistry campaigns yet. Prepare provenance-reviewed
  parent traces and group splits, but expand only after K2 and K3 pass.

## Four decision points

| Decision | Advance | Stop or pivot |
| --- | --- | --- |
| Formal | Exact methods agree, bounds remain safe, certificates replay | Repair soundness before performance work |
| Compiler | Exact-gap and strongest-control thresholds pass | Redesign causal-frontier packing/search |
| Backend | Generic fixtures compile/run with 30% margin | Fix the resource/state-machine model; no WSE claim |
| Access | Credible custom-CSL WSE-3 window exists | Freeze simulator-only scope and remove hardware claims |

## Frozen decision scorecard

Use three primary outcomes. Do not promote a diagnostic metric into a success
claim after results are visible.

| Outcome | Definition | Advance threshold | Guardrails |
| --- | --- | --- | --- |
| Exact compiler quality | `(epochs_compiler - epochs_opt) / max(1, epochs_opt)` on the frozen exact cohort | median at most 10%, p95 at most 20% | 100% independent verification; caps and failures remain in the denominator and ledger |
| Joint-mechanism advantage | paired `epochs_joint / epochs_strongest_equal_budget_control`, clustered by workload group | geometric mean at most 0.95 on chemistry-derived cases and 0.90 on adversarial cases with improvement room; upper 95% cluster-bootstrap bound below 1.0; recover at least one third of the decoupled optimality gap at the median | fixed placement for the mechanism comparison; identical time/work budgets; no post-unblinding baseline retuning |
| Executable value | `cycles_joint / cycles_strongest_compile_legal_control` in Fabric Simulator, then physical WSE-3 if available | at most 0.80 in at least two real regimes; physical complete-QEq target is at least 1.25x on 80% of larger preregistered pairs | exact functional output/status, at least 30% compiler-reported memory margin, all build/upload/reuse costs included; simulator cycles never labeled physical performance |

Driver metrics diagnose these outcomes but cannot substitute for them:
activations/batches, word-hops, critical-path epochs, peak link and PE load,
compiler time, descriptor bytes, memory margin, schedule build/upload time, and
fallback rate. The immediate A1.1 driver gate is 19 M4 epochs with at most
1,406 batches, matching the batch count of the prior epoch-optimal witness;
the research target is at most 1,000 batches.

## Work explicitly deferred

Complete PCG/QEq integration, trajectory reuse, selector learning, broad
chemistry scaling, energy/power, and MD speedup are deferred. They become
worthwhile only after the compiler mechanism and executable backend pass their
own gates. This prevents a large chemistry implementation from masking a weak
systems contribution.
