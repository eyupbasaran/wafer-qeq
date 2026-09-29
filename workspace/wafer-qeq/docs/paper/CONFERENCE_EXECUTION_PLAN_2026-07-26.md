# WaferQEq conference execution plan

Date: 2026-07-26

Status: acceptance-driven research plan. The current evidence is a strong
host-side compiler milestone, not yet a conference-ready WSE-3 result.

## Executive decision

The paper to earn is:

> **WaferQEq: a certifying compiler for persistent, causal, irregular
> small-payload multicast on wafer-scale spatial meshes.** It combines exact
> oracles and independently replayable certificates with scalable joint
> multicast-tree, payload-packing, and epoch scheduling, then lowers those
> schedules through a generic CSL backend. QEq is the flagship stressor;
> repeated sparse SpMV and unstructured node-to-element exchange establish
> that the mechanism is not QEq-specific.

The novelty is the joint compiler problem and its causal persistent use. It is
not QEq, PCG, dual right-hand sides, warm starts, subset-sum packing,
b-matching, multicast routing, or WSE chemistry separately.

The primary target is **ICS 2027**. **IPDPS 2027** is a conditional early
target only if A2, generic CSL lowering, the baseline matrix, and credible
compiler-generated Fabric Simulator results are frozen by 2026-09-07. **SPAA
2027 Cycle 2** is the algorithmic fallback. **SC27** is a physical-hardware
stretch. PPoPP 2027 and SPAA Cycle 1 are too early.

## What is actually established

| Evidence level | Established result | Exact scope | What it does not establish |
| --- | --- | --- | --- |
| Formal CMPS layer | Strong NP-completeness in a fixed-tree special case; safe lower bounds; exact oracle/MILP differential machinery | Explicit abstract link-slot profile | Novelty or quality of the scalable joint algorithm |
| Exact development corpus | 65 cases: 50 optimal, 11 infeasible, 4 capped; 50/50 exact oracle/MILP agreements; zero mismatches | Mostly 1-3 values on 2x1, 2x2, or 3x1 meshes; development data | Held-out generalization or large-instance quality |
| A1.1 fixed-tree scheduler | All 50 optimal cases match exact epochs; frozen M4 selects 19 epochs, 962 batches, and 33 used steps from 10 verified attempts | One fixed workload, placement, tree set, abstract profile, and bounded evaluated portfolio | Batch optimality, scalable complexity, variable-tree quality, CSL legality, or WSE performance |
| Frozen M4 lower bounds | Exact fixed-tree epoch optimum is 19; safe batch lower bounds are 420 globally and 590 after summing per-directed-link bounds | Frozen M4 fixed trees and capacity 30 | A proof that 962 batches are optimal; 962 remains 372 batches, or 63.1%, above 590 |
| Existing hand-written CSL chemistry kernel | Source-exact CHO105 Fabric Simulator correctness, a deterministic 16-frame replay, and finite split-versus-batched transfer experiments | Hand-written SDK 2.10 kernels on one 105-atom CHO system | Validation of A1.1/A2 lowering, physical WSE-3 speedup, chemistry-family or size generalization |
| Chemistry source data | 105 atoms, 16 consecutive LAMMPS/ReaxFF CHO frames, exact provenance and numerical validation | One small dense-end trajectory; current M4 uses frame zero | Representative sparse/reactive regimes; redistribution remains local-only pending review |

The authoritative A1.1 evidence is
`experiments/013_frontier_scheduler_a11/evidence/a11-evidence.json`, SHA-256
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.
It binds Experiment 012 v3 SHA-256
`20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7`
and the Experiment 010 v2 corpus manifest, content, case-set, and summary
digests. The repository checkpoint is 477 tests passed and three expected
Windows symlink skips. Focused Ruff checks pass; a repository-wide Ruff run
also exposes three unrelated legacy unused imports in Experiment 006.

## Four evidence levels must stay separate

1. **Host abstract scheduler:** feasibility, certificates, abstract epochs,
   batches, and bounds only.
2. **Existing hand-written CHO105 Fabric Simulator:** correctness and
   simulated cycles for one manually implemented kernel; use it as a golden
   differential control.
3. **Compiler-generated Fabric Simulator:** validates generic lowering and
   simulated-cycle value; it is not physical throughput or energy.
4. **Physical WSE-3:** supports actual device timing, throughput, scaling, and
   directly measured energy only.

Host wall time is diagnostic and must not be used as WSE performance. Other
experiments sharing the remote host can perturb wall time and cause resource
timeouts, but they do not change deterministic schedule counts or retained
simulator cycle counters when runs complete and their manifests match.

## Dependency order

The six decisive experiments form this graph:

`E1 truth freeze -> {E2 A1.2 scaling, E4 generic backend}`

`E2 -> E3 A2 joint compiler`

`{E3, E4} -> E5 persistent end-to-end evaluation -> E6 physical validation`

E1, E2, and E4 should start in parallel where their source boundaries do not
overlap. E3 must not be built on a known quadratic scheduler. E5 must not
start until both the mechanism and generic backend pass.

## E1. Freeze truth: lexicographic oracle and blinded cohorts

Build an exact objective that first minimizes occupied epochs, fixes the
optimal epoch count `E*`, and then minimizes batch count. The existing 1,406
batch schedule minimizes epochs only and remains a witness, not a batch
optimum.

Freeze before further tuning:

- 200-300 held-out small cases stratified by mesh, fanout, congestion,
  dilation, payload distribution, resource asymmetry, and feasibility;
- development, validation, and blind groups at workload-generator or
  trajectory-system granularity;
- no adjacent trajectory frames split across cohorts;
- exact caps, solver limits, seeds, failure policy, and all metric definitions;
- a bounded M4 run at fixed `E=19` that either improves the batch lower bound,
  proves the optimum, or records an honest bound/time limit.

Pass gates:

- 100% independent verification of every feasible witness;
- zero false feasibility, infeasibility, or optimality declarations;
- brute force, exhaustive oracle, and MILP agree on every shared uncapped
  instance;
- byte- and hash-seed-stable records;
- median scalable-scheduler exact gap at most 10% and p95 at most 20% on the
  held-out exact cohort.

Unless 962 is proved optimal or a certified bound reaches at least 866, do not
use “near-optimal” or “within 10%” for M4 batches.

## E2. A1.2 deterministic complexity repair

The current implementation has quadratic failure modes in repeated packing,
exact b-matching, and long-chain frontier scans. Fix those before A2:

- capacity-bucket/count packing for the common small-capacity case;
- bounded matching frontiers with a deterministic verifier-safe fallback;
- no huge-integer lexicographic tie encoding;
- deadline buckets and incremental remaining-operation counts;
- prepare and verify the tree problem once across all policies and horizons;
- deterministic work counters for every primitive, fallback, and truncation.

Frozen scale matrix:

- same directed link: `N = 120, 240, 480, 960`;
- directed grids: side `6, 8, 12, 16`;
- causal chains: `128, 256, 512, 1024`;
- frozen M4 as the quality anchor.

Pass gates:

- every emitted schedule verifies and remains hash-seed stable;
- no unexpected fallback or truncation;
- every 2x input increase grows deterministic work and peak memory by at most
  2.5x after warm-up; any family consistently above 3x forces redesign and
  removes the scalability claim;
- M4 remains at 19 epochs and at most 1,010 batches;
- compiler diagnostic time and memory are reported, but never as device
  performance.

## E3. A2 joint tree-packing-causal scheduling

Implement critical-cut-aware joint search rather than adding another isolated
fixed-tree heuristic. Candidate trees include pruned XY, YX, shortest-path
unions, and congestion-priced terminal attachment. Neighborhoods reroute,
repack, and reschedule values on the active causal path or cut, with sizes
1, 2, 4, and 8. Rebuild the whole schedule first; incremental repair is an
optimization only after correctness is stable.

Equal-budget controls must share one verifier-facing interface:

- A1.1 fixed trees;
- XY/YX and shortest-path tree-then-pack pipelines;
- forward versus backward scheduling;
- exact/capped packing versus greedy packing;
- stagewise b-matching versus greedy admission;
- slack horizons 0 versus 4;
- SFC plus an analytical communication model;
- unbatched congestion/dilation scheduling;
- a precedence-safe candidate-batch/Lagrangian control;
- exact unicast, no packing, and dense or square-neighborhood controls where
  legal.

Pass gates on frozen held-out groups:

- 100% verifier success;
- paired geometric-mean `epochs_A2 / epochs_strongest_equal_budget_control`
  at most 0.95 on chemistry-derived cases and 0.90 on adversarial cases with
  improvement room;
- upper 95% workload-cluster bootstrap bound below 1.0;
- recover at least one third of the strongest control-to-bound gap at the
  median;
- no scaling regression relative to E2.

If A2 fails, the central joint-compiler claim fails. A1.1 alone is not enough
for the intended systems paper.

## E4. Generic CSL lowering and conformance

Turn schedules into an actual compiler result. Harden IR v2, then lower the
same descriptor/state-machine path to:

1. a two-hop line with strict no-same-epoch forwarding;
2. a two-direction branch with independent sends and endpoint deposition; and
3. a congested mesh with packed lanes, multiple terminal slots, pending
   receives, and barriers.

After those pass, lower the frozen M4/A1.1 schedule and replay the existing six
CHO105 rectangles. The hand-written SDK 2.10 kernel is the golden control, not
the proposed compiler.

Pass gates:

- all three fixtures compile and complete in Fabric Simulator without
  deadlock;
- integer transfers, status records, and event traces exactly match
  independent host replay;
- compiler artifacts, descriptor counts, and IR resource ledgers agree;
- every PE retains at least 30% compiler-reported memory, instruction, and
  routing margin;
- illegal mutations fail before launch;
- for an equivalent fixed schedule, generated CSL cycles are within 10% of
  the hand-written kernel.

This gate converts the project from an abstract optimizer into a WSE compiler.

## E5. Persistent end-to-end evaluation

Run complete dual-RHS QEq, not only multicast replay, in at least three causal
regimes:

- stable water or aqueous ions;
- moderate-churn CHO/liquid/interface behavior; and
- a reactive, high-temperature RDX/HNS-style regime.

Use useful sizes such as roughly 2k, 8k, 32k, and 100k+ atoms where the
simulator and eventual device permit, at least three seeds, and whole-group
blind splits. Include repeated sparse SpMV and unstructured node-to-element
exchange as two non-QEq persistent families.

Compare A2, A1.1, strongest XY/SFC/precedence-safe controls, the existing
hand-written kernel, dense collective where legal, exact unicast, and schedule
reuse/patch/rebuild arms. Numerical context includes contemporary warm starts,
iEL-SCF behavior, and particle-mesh QEq; these are not novelty claims.

Pass gates:

- preregistered residual, total charge, charge vector, KKT, energy, force
  where available, and dynamics guardrails;
- compiler-generated `cycles_A2 / cycles_strongest_compile_legal_control` at
  most 0.80 in at least two real chemistry regimes;
- schedule build, upload, patch, and switching below 5% amortized overhead;
- reuse hit rate reported against topology churn without future-frame
  information;
- the batch reduction translates into simulated-cycle improvement;
- each non-QEq family improves by at least 10%, or the generality claim is
  narrowed.

These are Fabric Simulator cycles only.

## E6. Physical WSE-3 validation

Submit bounded custom-CSL requests now through PSC/ACCESS, ALCF, and Cerebras.
Use 24 calibration points only to freeze the measurement protocol. Then freeze
binaries and configurations and run blind, counterbalanced sessions against
the strongest compile-legal control.

Pass gates:

- the same numerical and status checks as E5;
- at least 1.25x complete-QEq speedup on at least 80% of larger preregistered
  workload/size pairs;
- workload-cluster bootstrap lower 95% confidence bound above 1.0;
- schedule-management overhead below 5%;
- simulator-versus-device cycle error at most 10% median and 20% p95;
- no energy claim without direct measurement.

Without E6, the paper can claim an algorithm/compiler evaluated in Fabric
Simulator, not measured WSE-3 acceleration.

## Immediate 72-hour board

The confirmatory E1/E2 definitions are frozen in
`docs/paper/A12_E1_PREREGISTRATION_2026-07-26.md`; its machine-readable v1
protocol has SHA-256
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`.
Changes after viewing a corresponding result require a new protocol version.

1. Treat the Experiment 010 -> 012 -> 013 evidence chain as frozen. Do not
   retune on M4 or the 65-case development corpus.
2. Add deterministic work counters and implement the first A1.2 capacity-
   bucket/deadline-bucket remediation. Run the frozen scale matrix.
3. Extend the exact solver to lexicographic epoch-then-batch optimization and
   launch the bounded `E=19` M4 proof/bound run.
4. Freeze the held-out generator manifest and factorial A1.1 ablation before
   viewing results.
5. Start the generic CSL backend with line, branch, and congested fixtures on
   the existing Fabric Simulator host.
6. Submit PSC/ACCESS and ALCF custom-CSL access requests with a two-page
   technical brief and named owner.

## Twelve-week execution calendar

| Window | Deliverable | Advance gate |
| --- | --- | --- |
| Jul 27-Aug 9 | E1 oracle/corpus freeze; E2 work counters and scaling repair; E4 line/branch skeleton; access requests | exact consistency, deterministic scale evidence, two fixtures functional |
| Aug 10-Aug 23 | E2 completion; E4 congested fixture; A2 critical-cut search alpha | scale gates and all three generic fixtures pass |
| Aug 24-Sep 6 | A2 baseline/ablation matrix; compiler-generated M4 and first real chemistry regime | mechanism ratios pass; generated CSL is functional and competitive |
| Sep 7 | IPDPS go/no-go | go only if A2, backend, frozen controls, and credible simulator evidence are complete |
| Sep 7-Oct 4 | If IPDPS go: E5 focused campaign and paper; otherwise continue ICS-quality breadth | complete submission-quality artifact, not a demo |
| Oct-Nov | Broader regimes, non-QEq families, persistent reuse, physical calibration if access exists | end-to-end and generality gates pass |
| Nov-Jan | Blind physical runs if available; ICS/SPAA Cycle 2 manuscript and artifact | claims match the strongest evidence level actually completed |

## Venue decision ladder

| Venue | Decision | Current official timing | Required paper shape |
| --- | --- | --- | --- |
| ICS 2027 | Primary | Atlanta/FCRC confirmed; submission dates not yet posted | General certifying compiler, strong controls, simulator evidence, theory and scientific stressors |
| IPDPS 2027 | Conditional | Abstract 2026-10-01; paper 2026-10-08 | Same core story, but only if frozen by 2026-09-07 |
| SPAA 2027 Cycle 2 | Algorithmic fallback | Abstract 2027-01-22; paper 2027-01-29 | Formal joint problem, bounds, and scheduling algorithms dominate |
| SC27 | Stretch | No official paper deadline posted yet | Broad physical WSE-3 scale and end-to-end chemistry impact |
| PPoPP 2027 | Skip | Paper 2026-08-03 | Missing evidence cannot be repaired safely in eight days |

Official sources:

- ICS: <https://www.ics-conference.org/>
- IPDPS: <https://www.ipdps.org/>
- SPAA: <https://spaa.acm.org/spaa-2027-call-for-papers/>
- PPoPP: <https://ppopp27.sigplan.org/track/PPoPP-2027-papers>

## Reviewer kill shots and preemption

| Likely rejection | Required preemption |
| --- | --- |
| “Subset-sum plus matching is not novel.” | A2 joint formulation/algorithm must materially outperform strong decoupled controls; prove exact local scope and label global heuristics. |
| “There is no WSE implementation.” | Pass generic compiler-generated CSL conformance and show resource-ledger agreement. |
| “This is one cherry-picked molecule.” | Freeze multi-system, multi-size, multi-seed held-out cohorts with whole-trajectory splits. |
| “962 is not meaningful against 590.” | Improve the certified bound, solve the lexicographic subproblem, or drop optimality language. |
| “The compiler is quadratic.” | Pass deterministic work/memory scaling before claiming wafer-scale applicability. |
| “Batch count is not performance.” | Make compiler-generated Fabric Simulator cycles, then physical timing, the outcome metrics. |
| “Baselines are weak or unfair.” | Equal budgets, strongest compile-legal control, SFC/model, precedence-safe batching, exact oracle, and hand-written CSL golden control. |
| “This is not chemistry.” | Complete dual-RHS QEq with chemistry/dynamics correctness across real regimes. |
| “This is QEq-specific.” | Generic IR plus two non-QEq persistent sparse families. |
| “Simulator data is presented as hardware.” | Preserve the four evidence levels in every figure, table, abstract, and claim. |
| “The test set was tuned on.” | Preregister generators, splits, budgets, metrics, and stop rules before unblinding. |

## Stop list

- Stop tuning scheduler arms on M4 and the development corpus.
- Stop optimizing batch count without checking generated CSL cycles.
- Stop using host wall time as WSE performance.
- Stop calling 962 optimal, near-optimal, or evidence of scalability.
- Stop making chemistry-wide claims from CHO105 or frame zero.
- Stop adding isolated local primitives unless they improve A2's joint result.
- Stop pursuing PPoPP 2027 or a rushed SPAA Cycle 1/IPDPS submission.
- Stop planning physical throughput, energy, or WSE-3 speedup claims without
  an actual device allocation.

The decisive next move is therefore not another fixed-tree heuristic. It is a
parallel push on truth freezing, A1.2 complexity repair, and compiler-generated
CSL conformance, followed by A2 and blind persistent chemistry evaluation.
