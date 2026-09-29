# WaferQEq acceptance-oriented execution plan

Date: 2026-07-25

Status: active research plan. No acceptance, WSE-3 speedup, or physical
performance result is claimed.

## 2026-07-26 execution update

The current execution authority is
`CONFERENCE_EXECUTION_PLAN_2026-07-26.md`. A1.1 has reached 19 abstract epochs
and 962 batches on frozen M4, with independently replayed schedule and causal
precedence evidence. Its authoritative Experiment 013 v2 SHA-256 is
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.

This changes the next bottleneck but not the paper claim boundary. The result
is fixed-workload, fixed-placement, fixed-tree, host-abstract evidence from a
bounded evaluated portfolio. The safe batch lower bound is 590; 962 is not a
batch optimum. The implementation still has quadratic scaling paths, and no
generic CSL backend has yet lowered this schedule into the Fabric Simulator.
Accordingly, A1.2 complexity repair, compiler-generated line/branch/congested
conformance, a held-out exact cohort, and A2 joint tree-pack-epoch search now
precede broader chemistry evaluation.

## Executive decision

The realistic primary target is **ICS 2027**. The project must be one deep
compiler/systems paper, not a compiler, runtime, selector, numerical-method,
and chemistry paper combined.

The venue ladder is now date-gated. ICS 2027 remains primary; its official
site confirms Atlanta and the relevant HPC compiler/scheduler/application
scope, but has not published submission dates. IPDPS 2027 is an earlier
conditional target with confirmed abstract and full-paper deadlines of
2026-10-01 and 2026-10-08. We submit there only if the executable backend,
strong controls, and device-validation package are complete by 2026-09-07.
SC27 is a stretch follow-on requiring physical WSE-3 and chemistry-scale
evidence. PPoPP 2027 is topically plausible but its 2026-08-03 deadline is too
close for a sound submission. Official sources:
<https://www.ics-conference.org/>, <https://www.ipdps.org/>, and
<https://ppopp27.sigplan.org/track/PPoPP-2027-papers>.

The paper center is:

> A certifying compiler that jointly chooses irregular multicast trees,
> co-traveling small-payload packing, and causal epoch schedules on a
> wafer-scale mesh, with persistent sparse QEq as the flagship workload.

The central technical problem is provisionally named **Causal Multicast
Packing and Scheduling (CMPS)**. Placement is an outer optimization layer.
Persistent schedule reuse and a safe dense fallback support CMPS; they are not
coequal novelty claims. A learned selector, complete MD integration, energy,
and broad hardware claims are deferred until physical evidence makes them both
necessary and supportable.

This scope is designed around the nearest prior work. SpaDA is already a
WSE-targeting language, IR, and compiler; sparse WSE kernels already exist;
Santos et al. already demonstrated one-atom-per-core WSE molecular dynamics;
and prior NoC traffic compilers already combine placement, fanout routing, and
synchronization. WaferQEq must therefore win on the specific missing problem:
arbitrary irregular multi-hop shared multicast whose packing choices alter
causal critical paths, with independently replayable feasibility and
optimality evidence.

A 2026-07-21 LULESH paper now also establishes joint code/data decomposition,
space-filling-curve neighbor mapping, a communication model and library,
generated CSL, and physical CS-2 evaluation for unstructured hydrodynamics.
Its SFC/model pipeline is therefore a mandatory control, and WaferQEq must not
claim the first unstructured WSE mapping. See
`RELATED_WORK_RED_TEAM_2026-07-25.md`.

A June 2026 FPGA scheduling paper also establishes precedence-safe compatible
batch selection through weighted clique partitioning, contracted-DAG
acyclicity, and Lagrangian candidate pricing. WaferQEq therefore does not
claim precedence-aware batching as a generic idea. The delta that must survive
comparison is joint multicast-tree, variable-payload link-pack, and concurrent
mesh-epoch optimization under WSE resource constraints. The strongest adapted
version of that method is now a mandatory K3 control.

## Claim hierarchy

The paper gets at most three claims.

1. **Formal problem and certificates.** Define CMPS under an explicit abstract
   profile, prove hardness, derive safe lower bounds, and provide exhaustive
   and independently encoded exact solvers. Every witness replays through a
   separate verifier.
2. **Scalable compiler and executable backend.** Produce low-gap schedules
   that materially beat the strongest decoupled and prior-style controls, then
   lower them to a compact generic CSL terminal-deposition engine whose
   resource use agrees with IR v2.
3. **Persistent sparse evidence.** Demonstrate the same mechanism on causal
   QEq trajectories and at least two non-QEq persistent small-k sparse
   families. With physical WSE-3 access, add complete-QEq performance; without
   it, make no hardware-speedup claim.

The title, abstract, introduction, algorithm, and evaluation must use this
same hierarchy.

## Current evidence checkpoint

The host foundation already includes canonical workload, schedule, and
external-profile schemas; strict codecs; an independent semantic/profile
verifier; M4 byte-exact compatibility; and safe initial bounds.

The formal layer now includes:

- exhaustive fixed-placement synthesis for completed instances with at most
  eight PEs and eight values;
- exhaustive enumeration of every injective logical placement;
- deterministic content-addressed schedules and search summaries;
- an independent SciPy/HiGHS fixed-tree MILP with exact integer-row replay,
  zero-gap checks, and independent schedule verification;
- a formal CMPS decision problem, strong NP-completeness for the fixed-tree
  variant, and an unbounded separation for batch-count-first packing;
- a frozen 65-case random/adversarial corpus with 50 exact feasible
  differential checks, 11 completed exhaustive infeasibility results, four
  explicit cap-aborts, and zero mismatches;
- content-addressed implementation/runtime provenance and fail-closed corpus
  replay; and
- a digest-bound fixed-batch precedence certificate.

The complete repository suite now passes `388` tests with `3` expected Windows
symlink-privilege skips in 140.91 seconds on 2026-07-25. This is a regression
checkpoint, not a physical-performance datum.

The first isolated IR-v2 schema/codec/static-verifier slice now passes 38
focused v1/v2 tests. Independent adversarial review found that it is not yet a
sound image-binding layer. The initial slice allowed serialized compiler
receipts to self-authenticate, lacked PE/parity-scoped routes and explicit
logical-to-device coordinates, and left storage/descriptor/barrier invariants
incomplete. The self-authentication and several structural holes are now
closed, while the remaining items are explicit K2 blockers in
`docs/compiler/IR_V2_RED_TEAM_2026-07-25.md`. No compile or simulator
eligibility is inferred from the current slice.

The first remediation pass now rejects self-authenticating compiler receipts,
mesh-shape rebinding, mismatched forwarded subranges, invented or aliased
address spaces, unstable lifetime coordinates, and duplicate semantic keys.
PE-specific route/image binding, explicit compile-coordinate mapping,
descriptors, barriers, imported resources, and trusted artifact auditing
remain open.

The first scalable fixed-tree compiler slice now matches the epoch optimum on
all 50 frozen feasible exact-corpus cases. It also schedules all 6,288 frozen
M4 tree-edge operations in the independently bounded optimum of 19 abstract
epochs. This is scalable epoch-scheduling evidence, not yet a competitive
device-cost result: its 2,084 M4 batches exceed the legacy 2,017 and the
1,406-batch epoch-optimal witness. The next refinement must preserve 19 epochs
while recovering packing efficiency before joint tree search begins.

Independent review found no invalid emitted schedule, but found two exact
quality gaps outside the original corpus: greedy cross-link admission gives
four epochs where the exact optimum is three, and bounded greedy packing gives
three batches where heterogeneous payloads admit two. It also found quadratic
worst-case construction behavior. Lower-bound contradictions now fail closed,
search-audit invariants are stronger, failure fields are accurately named, and
both gaps are permanent fixtures. Experiment 012 seals these results under
evidence SHA-256
`60f2fdedf1afad32d639323e39a0a942fd3543c29da0ea4a1b2ee953b315414b`
(version 2; the numerical results are unchanged, and the 1,406 count is now
correctly labeled as an epoch-optimal witness rather than a batch optimum).

The most informative M4 mechanism result is:

```text
fixed-tree dilation                         19 epochs
current fixed-batch causal critical path    20 epochs
repacked fixed-tree epoch optimum           19 epochs
frozen / epoch-optimal-witness batches  2,017 / 1,406
epoch-optimal-witness schedule SHA-256
3a65dc903ec2aad0ee812753bf85d8033fdc3512d5c68af614ed65892f01ca2d
```

The frozen 2,017-batch grouping is exactly 20 epochs, while joint repacking of
the same fixed tree-edge events reaches the independent 19-epoch dilation
lower bound with a 1,406-batch witness. The exact objective minimizes epochs,
not batches, so 1,406 is not a proven minimum batch count. This turns the
earlier ambiguity into direct
mechanism evidence: packing is not merely a bandwidth optimization; grouping
choices create cross-value precedence and can lengthen the critical path. It
does not establish CSL legality or a cycle improvement.

No generic CSL backend, IR-v2 WSE legality proof, Fabric Simulator M4 result,
or physical WSE-3 result exists yet.

## The four front-loaded kill tests

The next fourteen days are not for broad feature development. They answer four
questions that determine whether a flagship paper is worth building.

### K1. Is the formal result independent and informative?

Deliver:

- exhaustive-versus-MILP agreement on a frozen random and adversarial corpus;
- no analytical lower bound above any exact optimum;
- a CMPS decision formulation and a strong-NP-hardness proof, using
  one-link packing as the minimal special case if the proof remains clean;
- fixed-tree 19-versus-20 resolution for M4, or a retained timeout with bound;
- exact rational checking for any LP-derived lower-bound certificate; and
- archived witnesses, infeasible instances, caps, timeouts, and solver logs.

Pass:

- 100% agreement on every shared completed exact case;
- every returned schedule independently verifies;
- every cap or solver limit yields no false optimality claim; and
- at least one nontrivial bound, decomposition, or counterexample that teaches
  more than “we wrote an ILP.”

### K2. Does the model correspond to executable CSL?

Deliver a deliberately narrow IR v2 and backend for one generic
terminal-deposition primitive. IR v2 must model every resource that can reject
that primitive: colors/routes, tasks, queues or DSRs, pack/unpack lanes,
receive/deposition slots, descriptor bytes, resident/transit buffers, and
storage lifetime.

Pass:

- every generated development schedule compiles and runs functionally in the
  Fabric Simulator;
- verifier, lowered descriptor stream, and compiler artifacts agree on
  counts and memory;
- adversarial illegal schedules are rejected before CSL compilation; and
- the backend works for at least a line, a branch, and a congested mesh case,
  not only frozen CHO105.

Until this gate passes, use “abstract multicast optimizer,” not “WSE compiler.”

### K3. Does joint optimization beat strong decoupled controls?

Implement equal-budget controls:

- row-major/geometry/space-filling/graph placements;
- XY/YX and shortest-path-union trees;
- pack-after-route and schedule-after-pack pipelines;
- unbatched simultaneous-multicast congestion/dilation scheduling;
- Zhuang-style broadcast/load-balance/task-order scheduling;
- Sun-style precedence-safe candidate batching with Lagrangian pricing and
  contracted-DAG repair, adapted to the same fixed trees and verifier;
- exact unicast/ghost exchange;
- Santos-style square neighborhoods;
- streamed sparse transport; and
- a Luczynski-style SFC plus analytical communication-model pipeline; and
- SDK dense collective where legal.

Run at least 50 chemistry-derived and 50 adversarial small cases with exact
optima, keeping placement fixed for mechanism-only comparisons.

Pass:

- scalable compiler median exact gap at most 10% and p95 at most 20%;
- a material, repeatable improvement over the strongest decoupled control,
  including cases where joint packing/precedence decisions are responsible;
- no conclusion depends only on word-hop reduction; and
- negative and fallback cases remain in the dataset.

If the joint method does not materially outperform decoupled controls, redesign
the core algorithm before writing device code.

### K4. Is physical WSE-3 validation attainable?

Pursue all three routes immediately:

1. PSC Neocortex CS through ACCESS/NAIRR. The resource is listed as an active
   CS-3/WSE-3 production resource accepting requests, and its description says
   the Cerebras SDK supports new HPC applications:
   <https://operations.access-ci.org/node/946>.
2. Argonne ALCF AI Testbed. Its public guide lists four CS-3 engines and CSL
   documentation; confirm custom-SDK execution and pursue a Director's
   Discretionary or NAIRR allocation:
   <https://docs.alcf.anl.gov/ai-testbed/cerebras/>.
3. Send a two-page technical access brief directly to Cerebras SDK/HPC
   contacts, asking for a bounded validation allocation rather than open-ended
   development time.

Pass: a named owner, submitted request, confirmed custom-CSL path, and a
credible booking window by the end of Week 2. If access remains uncertain by
Week 6, freeze the simulator-only fallback scope and remove physical claims.

## Day-14 decision

Proceed to the scalable backend only if all are true:

- K1 exactness and certificate checks pass;
- K2 produces compile-legal generic simulator schedules;
- K3 shows a real joint-optimization advantage;
- compact descriptors and buffers retain at least 30% resource margin; and
- K4 has a credible physical-access path.

The chemistry expansion also requires two real regimes at two useful sizes to
show roughly 25% simulator/model critical-path headroom over the strongest
legal baseline cross-product. Failure of this host-region gate stops the
faster-QEq track; it does not automatically kill a formal compiler paper.

## Narrow twelve-week sequence

### Weeks 1-2: resolve paper risk

- Finish K1-K4.
- Freeze one repository manifest and immutable formal-corpus hashes.
- Close M4 exactly as preregistered when the SDK host is reachable; permit one
  compile/ABI repair only and never turn M4 into the production kernel.
- Freeze baseline tuning budgets, failure policy, and train/development/blind
  group rules before performance inspection.

### Weeks 3-5: build the one compiler contribution

- Implement critical-cut-aware route portfolios, packing that includes
  precedence cost, and conflict-aware epoch scheduling.
- Add one large-neighborhood improvement pass over the current critical cut,
  receiver, and batch-DAG path.
- Emit a compact certificate and runtime descriptor stream.
- Evaluate exact gaps, compiler time, memory, descriptor size, and failures on
  chemistry-derived, adversarial, and two non-QEq persistent sparse families.

Continue only if heuristic gaps and decoupled-baseline gates pass.

### Weeks 6-7: simulator backend and mechanism evidence

- Build the generic terminal-deposition CSL engine with runtime descriptors;
  do not compile one image per chemistry graph.
- Qualify k in {1,2,4,8}, multiple locality/fanout/congestion patterns, and
  selective, unicast, square-neighborhood, streamed-sparse, and dense arms.
- Measure cycles, activations, link load, memory, descriptor upload, and
  deposition cost in Fabric Simulator.

Continue to QEq integration only if the proposed kernel is at least 20% faster
than the strongest compile-legal WSE control in multiple real regimes after at
most two mechanism-driven implementation rounds.

### Weeks 8-9: persistent QEq boundary

- Integrate one sparse matrix-vector update, then the dual QEq solve only if
  the kernel gate passed.
- Include reductions, convergence, preconditioning, charge reconstruction,
  graph build, descriptor build/upload, reuse, rebuild, fallback, and
  position/charge transfer in the timed boundary.
- Use causal cutoff-plus-skin reuse only; future-frame information is an
  unattainable diagnostic, never the policy.
- Match LAMMPS OpenMP/Kokkos precision, tolerances, initialization, and
  numerical guards.

The performance-track target is at least 1.25x geometric-mean complete-QEq
speedup on at least 80% of larger preregistered pairs, with schedule management
below 5% amortized. If this fails while the compiler result remains strong,
submit only the compiler story.

### Weeks 10-11: physical and blind evaluation

- Calibrate at least 24 physical primitive cases spanning k, locality,
  congestion, packing, and activation intensity.
- Freeze coefficients and then run blind chemistry/family/scale groups.
- Require physical correctness plus preserved direction and arm ranking.
- Use paired, counterbalanced runs across multiple sessions; treat the
  workload group/seed, not individual frames, as the statistical unit.

No physical reproduction means no flagship speedup claim.

### Week 12: paper and artifact red team

- Regenerate every result from sealed hashes.
- Produce a nearest-work capability matrix and the strongest-baseline tuning
  appendix.
- Run independent novelty, formal-soundness, backend-legality, statistics, and
  artifact reviews.
- Select the venue from achieved evidence, not from the original aspiration.

## Frozen evaluation questions

The evaluation should answer only these questions:

1. Are schedules correct and are formal claims independently reproducible?
2. How close is the scalable compiler to exact optima, and what component
   creates the improvement over decoupled methods?
3. Do abstract critical paths and backend resource counts survive compilation
   and simulator execution?
4. When does persistent irregular multicast beat unicast, square-neighborhood,
   streamed-sparse, and dense communication?
5. If hardware is available, does the mechanism accelerate complete QEq after
   every management and transfer cost?

Minimum data contract:

- stable HNS, moderate-churn water, and event-verified reactive RDX regimes;
- approximate 2K, 8K, 32K, and 100K+ bands, expanded only after K1-K3;
- three independently equilibrated seeds per family/size;
- complete macro-groups kept within train, development, or blind cohorts;
- the largest scale and one full family held blind; and
- two non-QEq persistent small-k sparse families for an ICS claim.

Do not split adjacent trajectory frames across cohorts. Report all compiler
failures, memory overflows, dense fallbacks, right-censored stable trajectories,
and negative speedups.

## Venue decisions

- **ICS 2027 is primary.** Its official series page confirms Atlanta/FCRC and
  compiler/runtime/application scope, but no 2027 submission deadline is
  posted yet: <https://www.ics-conference.org/>.
- **IPDPS 2027 is only an early readiness gate.** Abstracts are due October 1
  and papers October 8, 2026: <https://www.ipdps.org/>. Submit only if the
  scalable compiler, IR-v2 backend, broad exact evaluation, and strong draft
  already exist by mid-September.
- **PPoPP 2027 is too early.** The August 3, 2026 deadline leaves nine days and
  must not distort the research: <https://ppopp27.sigplan.org/track/PPoPP-2027-papers>.
- **PASC 2027** becomes preferable only if complete chemistry and application
  evidence dominate.
- **SC27** remains a stretch target requiring large physical scale and
  end-to-end impact.

## Explicit fallback if physical access is delayed

The smallest plausible simulator-only paper is:

> A certifying compiler for persistent irregular multicast on wafer-scale
> spatial meshes, with exact small-instance optimality and compile-legal
> Fabric Simulator evaluation.

It must still include IR-v2 backend fidelity, generic CSL emission, exhaustive
plus independent exact evidence, strong decoupled/prior-style baselines, QEq
plus two independent workload families, and a public replayable artifact.

It must drop WSE-3 speedup, power, energy, hardware-calibrated selector,
complete-QEq acceleration, and MD acceleration claims. Even then it is a
high-risk ICS submission. Without backend fidelity, strong exact-gap evidence,
and compile-legal generic evaluation, the honest result is a workshop or
technical report rather than a stretched flagship paper.

## Immediate ordered actions

1. Seal A1 only after the independent lower-bound, audit, failure-trace, and
   exact-counterexample regressions pass. Preserve its 50/50 frozen-corpus and
   19-epoch M4 results together with the 2,084-batch limitation.
2. Build A1.1: cached incremental frontiers, deadline-aware bipartite
   b-matching or augmenting repair, bounded knapsack packs, and a backward/ALAP
   secondary-objective pass. Hold M4 at 19 epochs and reduce batches to at most
   the prior 1,406-batch epoch-optimal witness, targeting at most 1,000.
3. In parallel, finish the IR-v2 logical-to-device mapping, PE-local routes,
   imported-resource ownership, image/symbol binding, descriptors, barriers,
   and trusted compiler-artifact auditor.
4. Lower line, branch, and congested-mesh terminal-deposition fixtures to one
   generic CSL engine and compile/run them in Fabric Simulator with at least
   30% compiler-reported memory margin.
5. Add A2 route portfolios and critical-cut neighborhoods, then implement the
   simultaneous-multicast, Zhuang-style, Sun-style, SFC/model, and decoupled
   controls behind the same verifier-facing interface.
6. Freeze generator hashes, exact/large cohorts, tuning budgets, group splits,
   and failure policy before the first 50 chemistry-derived plus 50 adversarial
   comparison. Advance only if the frozen decision scorecard passes.
7. Submit PSC/ACCESS, ALCF, and direct-Cerebras access requests now. When the
   SDK host is reachable, execute the packaged M4 compile, timer-free
   qualification, and frozen P,S,S,P closeout without tuning.
8. Expand to persistent QEq and two non-QEq workloads only after the formal,
   compiler-advantage, and executable-backend gates pass.
