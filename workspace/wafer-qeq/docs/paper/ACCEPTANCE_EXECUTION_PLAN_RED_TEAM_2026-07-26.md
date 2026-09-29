# Hostile review of the WaferQEq acceptance execution plan

Date: 2026-07-26

Status: read-only pre-result review. This memo does not amend a protocol,
authorize implementation or evaluation, or report an experiment.

Primary artifact reviewed:
`docs/paper/ACCEPTANCE_EXECUTION_PLAN_2026-07-26.md`, SHA-256
`ae6812d989075c4c6d98380d3f089d05a03f7dba020d161054f66e9d0f263a69`.

Stable supporting artifacts reviewed:

- `docs/paper/RELATED_WORK_RED_TEAM_2026-07-25.md`,
  `76e9728d724b59da017d5874ab2e3b8c895894e159e7c49977753b5525345c1e`;
- `docs/paper/CHEMISTRY_COHORT_DESIGN_2026-07-26.md`,
  `466a18880fe1de1508d59635c3272e9108d2ed07be285dcc0721e805a90a4021`;
- `docs/paper/EXECUTION_STATUS_2026-07-26.md`,
  `816ba048769fed9abb7d5b570d9b48997ae693b8de8c548ff7586bd9b56fd6b1`;
  and
- `docs/compiler/GENERIC_CSL_BACKEND_SLICE_2026-07-26.md`,
  `17c4e8728892aa02f7e64fca26ea466c1bacaf0aa19257eda392647a99780b55`.

No file owned by another active task was inspected.

## Verdict

The project has a credible ICS-shaped research hypothesis, but the current
plan is not yet an acceptance-grade execution contract. A hostile reviewer
can presently reject it on four independent grounds:

1. the novelty delta is asserted more broadly than it is isolated;
2. equal-budget and strongest-control rules are not operational;
3. the primary scaling and chemistry gates remain gameable; and
4. the dates place A2 and chemistry before their actual dependencies can
   finish.

The minimum viable strong paper is narrower than C1-C4 as currently written:

1. a precise CMPS coupling result and independently replayable translation
   contract;
2. one scalable joint algorithm that beats strong, fairly budgeted controls;
   and
3. one generic compiler-generated CSL engine with functional Fabric
   Simulator evidence on persistent QEq plus one non-QEq family.

Physical WSE-3 results and broad three-regime chemistry are high-value
extensions, not dependencies that should be allowed to sink the core ICS
paper. Without physical access, every title, abstract, figure, and conclusion
must say WSE-targeting or Fabric Simulator rather than measured WSE-3
acceleration.

## P0: acceptance-threatening issues

### P0-1: the novelty center is still vulnerable to a capability-union review

SpaDA already supplies a WSE language, formal semantics, routing/resource
management, and multi-level CSL lowering. The WSE MLIR stencil pipeline
already reports generated CSL competitive with manual code on WSE-2/WSE-3.
Luczynski et al. already combine unstructured scientific mapping, code/data
decomposition, communication modeling, SFC placement, generated CSL, and
physical WSE execution. PCCL claims scalable synthesis of arbitrary
collective patterns and process groups. TACCL, SCCL, HeteCCL, and related
synthesizers already combine topology constraints and schedule synthesis.
A separate checker is translation validation, not by itself a new research
contribution.

The surviving novelty is narrower: indivisible heterogeneous micro-payloads,
source-specific overlapping terminal sets, arrival-induced co-packing
precedence, recurring graph reuse, and a WSE-specific legality translation.
PCCL's "arbitrary collective patterns" means arbitrary terminal sets alone
cannot carry the distinction.

Exact correction:

- Freeze a claim-by-capability matrix with executable instance translations,
  not prose alone.
- For SpaDA and the WSE MLIR pipeline, state whether WaferQEq is an
  optimization/translation layer above them; do not claim a general WSE
  compiler or first generated CSL.
- Add HeteCCL as a nearest synthesis control and add verified-routing /
  translation-validation work to related work.
- Encode every expressible static WaferQEq demand in PCCL/TACCL/HeteCCL-like
  form under the same topology and budget. Record unsupported WSE constraints
  rather than weakening the control.
- Require the full-vs-decoupled factorial ablation: tree only, packing only,
  scheduling only, all three pairwise combinations, and full A2.
- The central claim survives only if full A2 beats both the strongest adapted
  control and its own best pairwise ablation on held-out groups.

Primary sources:
[SpaDA](https://arxiv.org/abs/2511.09447),
[PCCL](https://arxiv.org/abs/2606.07019),
[HeteCCL](https://www.usenix.org/conference/nsdi26/presentation/hei),
[Luczynski et al.](https://arxiv.org/abs/2607.18650), and
[WSE MLIR lowering](https://arxiv.org/abs/2601.17754).

### P0-2: "equal budget" is currently undefined and therefore unauditable

"Same compile budget and input information" permits an arbitrary favorable
interpretation. A2 can receive more preprocessing, tree candidates, verifier
calls, warm state, cores, memory, or engineering effort while a control is
nominally given the same wall-clock limit. Selecting one development winner
also risks choosing a weak global control when different controls dominate
different groups.

Exact correction:

- Freeze a budget vector per group:
  `core_seconds`, `wall_seconds`, `peak_RSS_bytes`, `verifier_calls`,
  `tree_candidates`, `complete_schedule_candidates`, `solver_queries`, and
  `persistent_state_bytes`.
- Common content-addressed preprocessing is computed once and free to all
  arms; every algorithm-specific transform, cache, warm start, and failed
  candidate is charged.
- Use the same isolated host, thread count, compiler flags, numerical
  libraries, and memory cap. Run no concurrent user experiment.
- Primary fairness is equal wall time and memory. A secondary mechanism
  analysis uses equal verifier-call or complete-schedule-candidate budgets.
- Every timeout returns its best independently verified incumbent and remains
  a failure if none exists. A control timeout may not be removed from the
  denominator; an A2 timeout receives the symmetric rule.
- Freeze hyperparameter-tuning cases and tuning compute separately. No blind
  group may tune either A2 or a control.
- Choose one primary control on validation groups, but also require a
  conservative robustness comparison against the per-group oracle envelope
  of all predeclared equal-budget controls. A2 must not obtain its central
  claim merely because the validation-selected control is poor on a blind
  subgroup.

### P0-3: the primary A1.2 scaling gate can hide the very loop it is meant to test

The checked sum of 20 heterogeneous event counters is not a
representation-independent complexity measure. A large linear preparation
counter can mask a smaller quadratic matching or index counter over four
finite sizes. The same problem affects one simultaneous structural sum when a
single record class is the claimed bottleneck. Passing a `2.5` aggregate
doubling gate does not prove "scalable matching" or an asymptotic bound.

Exact correction, prospectively before any corresponding result:

- Preserve the frozen aggregate for protocol continuity, but add mandatory
  gates for every dominant-loop counter or reviewed subaggregate:
  preparation, ready/index, deadline, packing, matching, verifier, and each
  structural record class.
- Report raw counter vectors, per-operation normalized counts, component
  sizes, and all adjacent exponents. No counter may disappear into "other."
- The connected matching family must gate matching-only work and confirm one
  growing component at every size.
- A scalability sentence is allowed only as "passed the preregistered finite
  growth matrix." Do not infer an asymptotic Dinic, packing, or whole-compiler
  bound from four points.
- Any required new gate must be a numbered, timestamped pre-result addendum;
  never reinterpret the existing aggregate after inspection.

### P0-4: the algorithm-quality estimand has selectable denominators and exclusions

"Adversarial workloads with improvement room" is undefined and can remove
ties. "Best control selected once" can weaken the denominator. The plan does
not freeze group weights, bootstrap method, missing-result handling, or
multiplicity. An upper bootstrap bound is not credible with only three
trajectory seeds per regime.

Exact correction:

- Define the primary statistic as the equal-regime, equal-group mean of
  paired log ratios; frames never become independent replicates.
- Define "improvement room" before A2 execution using an exact lower bound and
  the frozen control schedule. Keep it secondary; the intention-to-treat
  primary includes every eligible group.
- Freeze the validation-selected primary control and additionally report the
  per-group control-envelope robustness result from P0-2.
- Use a stratified whole-group bootstrap with a fixed implementation, seed,
  replicate count, and percentile/BCa choice. Apply Holm control to the three
  regime-specific claims.
- Perform development-only power simulation before cohort freeze. Require at
  least eight independent trajectory groups per regime and more when the
  power calculation demands it; fewer groups make regime inference
  descriptive only.
- Freeze rules for timeout, no feasible incumbent, numerical failure, and
  missing artifact. No complete case can vanish from either arm.

### P0-5: the chemistry performance gate conditions on success and mixes units

The chemistry design defines performance over frames passing a common
numerical gate. If one arm fails more often, conditioning can make it appear
faster. "Schedule-management overhead below 5 percent of solve cycles" is
dimensionally invalid when host compile/verify seconds are combined with
simulated device cycles. A long, retrospectively selected reuse window can
also make any one-time cost disappear.

Exact correction:

- Require 100% paired numerical acceptance for the primary performance
  estimand. Otherwise the performance claim fails and a prespecified
  intention-to-treat sensitivity assigns failure an unfavorable outcome.
- Count the full converged solve: both S/T systems, charge construction,
  convergence checks, and all device-side communication/compute. Freeze
  precision, warm start, tolerance, iteration cap, and breakdown handling
  across arms.
- Include device-side descriptor switch and synchronization cycles directly
  in simulator totals.
- Report host compilation and verification in seconds separately. Do not add
  host seconds to simulated cycles. End-to-end cross-domain overhead requires
  physical elapsed time or a prospectively justified operational conversion.
- Freeze a cold-start horizon and an online amortization window from the MD
  use case before outcomes. Report cold, warm, break-even, and steady-state
  results; do not report only the favorable window.
- The "two of three regimes at 0.80" rule must identify all three estimates,
  use equal regime weights, and pair its pooled gate with multiplicity-adjusted
  regime intervals. A failed third regime cannot disappear.

### P0-6: the proposed chemistry sources need two correctness constraints in the plan

LAMMPS `fix qeq/reaxff` imposes zero total charge on the fix group and warns
when the initial charges do not satisfy it. It also documents that multiple
periodic images are handled incorrectly when a periodic cell dimension is
smaller than the nonbonded cutoff, typically 10 Angstrom. A generic
"water/ion" or replicated example can violate either condition.

Exact correction:

- Restrict the LAMMPS differential cohort to net-neutral QEq groups unless a
  separately validated nonzero-charge formulation is frozen.
- Fail acquisition when any periodic dimension is not strictly larger than
  the frozen QEq/ReaxFF nonbonded cutoff.
- Pin a LAMMPS release/commit, exact QEq style, matrix-free setting, neighbor
  convention, tolerance, maximum iterations, units, force field, and source
  README.
- Reconstruct S and T operator actions independently. The LAMMPS `dual`
  option changes parallel processing support, not the mathematical reference.
- Require a chemistry-domain reviewer to sign the system/force-field/condition
  matrix before validation. LAMMPS explicitly warns that force fields used
  outside their training domain may be unrealistic.
- Predeclare which regimes require force and trajectory checks. "Where
  possible" may not be decided after results.

Primary sources:
[LAMMPS QEq/ReaxFF documentation](https://docs.lammps.org/fix_qeq_reaxff.html)
and [LAMMPS ReaxFF example provenance](https://github.com/lammps/lammps/tree/develop/examples/reaxff).

### P0-7: Fabric Simulator and physical WSE-3 evidence remain different experiments

The plan mostly states this correctly, but its acceptance target and
simulator-to-device error gate still invite leakage. Twenty-four calibration
points can become a hidden tuning set, and a simulator-cycle result cannot
support WSE-3 throughput, energy, or speedup.

Exact correction:

- Compiler-generated evidence requires real CSL, a pinned SDK/compiler
  version, authenticated compile-tree/resource receipts, functional
  readback, and the same descriptor engine across line, branch, congestion,
  CHO105, chemistry, and non-QEq fixtures.
- Treat the within-10% manual-kernel result only as backend overhead on an
  identical frozen schedule. It is not evidence that the schedule is fast.
  Have an SDK-competent reviewer audit the manual control and resource parity.
- In every simulator table use "Fabric Simulator cycles"; omit hardware
  throughput, device speedup, and energy.
- Physical calibration and blind validation must use disjoint workload
  groups. Freeze any simulator-to-device correction after calibration and
  report both raw and corrected error on blind hardware groups.
- If no physical allocation exists by paper freeze, remove physical targets
  from required contributions and present them only as future validation.

Physical WSE chemistry already exists at substantial scale, so simulator-only
claims must be especially narrow:
[Santos et al., SC 2024](https://arxiv.org/abs/2405.07898).

### P0-8: the critical path is internally inconsistent

Phase 2 starts matching implementation on July 29, while Phase 1 allows the
matching protocol to remain unfrozen until August 9. The prospective v2 rule
requires review, commit, and timestamp before implementation. Phase 4 starts
A2 on August 10 although A1.2 may not finish until August 17. The September 7
IPDPS gate requires two chemistry regimes even though A2 ends September 6 and
chemistry starts only after A2/backend gates. This cannot be executed without
overlap that violates the plan's own dependencies.

Exact correction:

- Split Phase 1: matching-v2 review/activation must finish before its first
  implementation commit; E1 cohort freeze may continue to August 9.
- Before A1.2 passes, A2 work is limited to formal design, control adapters,
  and development-only harnesses. Do not integrate or evaluate the joint
  search.
- Chemistry provenance, extraction, and float64 reference tooling may run in
  parallel, but compiler-generated performance waits for A2 and backend
  gates.
- Treat IPDPS as default no-go. It flips to go only if the full September 7
  evidence gate is already met; do not weaken that gate to justify sunk work.

### P0-9: source closure is a scientific dependency, not repository housekeeping

The repository currently has no baseline commit and contains untracked
artifacts. A self-hash without a commit and external receipt cannot establish
pre-result timing. SDK outputs and chemistry force fields may have
redistribution restrictions, while local SSH keys and host metadata must
never enter an artifact.

Exact correction:

- Before any implementation or confirmatory action, freeze an inclusion and
  exclusion inventory covering ignored files, archives, large data, PEM/SSH
  material, SDK binaries, compiler trees, chemistry files, and generated
  evidence.
- Create the baseline with real author identity; tag it; obtain a verifiable
  external timestamp; and test receipt verification from a clean machine.
- Run clean-clone tests with dependency locks, environment manifest, SDK
  version, license inventory, source-closure digest, and no network fallback.
- Bind every result to repository commit, protocol, implementation closure,
  generator, counter closure, compiler version, and evidence script.
- Provide a public replay path for checker/evidence artifacts when CSL SDK or
  chemistry payload redistribution is restricted. State what artifact
  reviewers cannot independently rerun.

## P1: serious but survivable issues

### P1-1: four full contributions do not fit one conference paper

The current C1-C4 scope combines formal complexity, exact truth machinery, a
new heuristic, a compiler/backend, chemistry methodology, persistence, and
hardware validation. In a ten-page review this reads as breadth without one
deeply established center.

Correction: make the three-item minimum in the verdict the paper spine.
Move exact-cohort detail, hardware protocol, and broad chemistry provenance
to the artifact/appendix. A physical result may strengthen the evaluation but
must not force a second paper's worth of claims into the main narrative.

### P1-2: checker independence is asserted, not measured

Sharing IR parsers, legality helpers, or resource calculations with the
compiler can make the "independent" checker replicate the same bug.

Correction: freeze a checker TCB manifest, dependency graph, and prohibited
imports; quantify executable code size; use independently reconstructed
facts; and require mutation tests for routes, colors, queues, ownership,
descriptors, memory lifetimes, barriers, terminal writes, and completion.
Call this translation validation unless a stronger proof-carrying property is
actually established.

### P1-3: A2's strict lexicographic descent is underspecified

The objective tuple, finite domain, canonical tie rule, and handling of equal
epoch/batch schedules are not frozen. "Strict improvement" is not auditable
without them.

Correction: freeze the complete well-founded tuple, candidate generator,
neighborhood order, visited-state rule, acceptance proof, and stop budget.
Every attempted move and verifier rejection remains in the trace. Do not
claim an approximation ratio without a theorem.

### P1-4: compiler headroom and handwritten parity gates are too coarse

Thirty percent local-memory headroom can hide a PE with exhausted routes,
colors, queues, instructions, or descriptors. A single CHO105 cycle parity
point can be cherry-picked.

Correction: gate the minimum over active PEs separately for bytes,
instructions, routes, colors, queues, tasks, descriptors, and stack/heap
receipts. Report distributions and worst PE. Test manual parity on at least
line, branch, congested, and CHO105 schedules under identical rectangles,
payloads, compiler flags, and completion semantics.

### P1-5: workload-size substitutions are outcome-dependent

"100k+ where simulator and eventual device permit" allows sizes to be chosen
after resource failures.

Correction: freeze a deterministic preflight substitution ladder based only
on compiler-reported capacity and a fixed resource margin. Retain every
failed requested size. Approximate labels never replace exact atom, edge,
operation, and PE counts.

### P1-6: exact truth can consume the compiler critical path

The exact solver and 240-case blind cohort are valuable calibration, but they
cannot become the dominant engineering project if the central paper still
lacks A2 and CSL.

Correction: allocate a fixed solver compute envelope and staff lane. Use
exact results to validate small-case quality and bounds; do not delay the
backend kill test or equal-budget harness. Capped cases remain capped.

### P1-7: artifact reproducibility is at risk from proprietary dependencies

An SDK-licensed simulator artifact may not be runnable by reviewers.

Correction: release canonical inputs, generated source where permitted,
checker, manifests, compiler/resource receipts, event traces, and a replay
mode that verifies all claimed tables without the SDK. Clearly separate
reproducible evidence replay from unavailable simulator re-execution.

### P1-8: generality evidence should not become a second application campaign

Two non-QEq families are useful, but full scientific validation for all three
families will dilute the paper.

Correction: use one repeated sparse SpMV family as the preregistered
generality gate. Keep node-to-element exchange as secondary unless it uses
the same descriptor engine with negligible additional engineering. Narrow
the generality claim rather than delaying the core paper.

## P2: clarity and project-control improvements

1. Replace mojibake quotation marks and percentage ranges in planning
   artifacts before using text in a paper or external brief.
2. Maintain one claim ledger with owner, source closure, protocol digest,
   expected figure/table, gate, current status, and kill decision. Do not let
   multiple roadmaps diverge.
3. Add a weekly official-date monitor. As of this review, the official
   [ICS page](https://www.ics-conference.org/) confirms Atlanta/FCRC and the
   venue's compiler/application fit but does not post a paper deadline.
   [IPDPS](https://www.ipdps.org/) posts October 1 and October 8, 2026.
   [SPAA Cycle 2](https://spaa.acm.org/spaa-2027-call-for-papers/) posts
   January 22 and January 29, 2027.
4. Freeze figure/table schemas and failure rows before confirmatory data, but
   do not freeze axis limits or omit negative panels after seeing values.
5. Add named owners and estimated person-days to every critical deliverable.
   Dates without ownership and capacity are aspirations, not a schedule.

## Corrected critical path

| Internal date | Mandatory deliverable | Kill or advance rule |
| --- | --- | --- |
| Jul 29 | Clean baseline, author identity, inclusion/exclusion inventory, tag, external receipt, and clean-clone replay | No protocol activation, implementation, beacon generation, or confirmatory run without it |
| Jul 31 | Matching-v2 technical review and activation receipt; E1-v2 may continue separately | No matching-v2 source before activation |
| Aug 2 | Backend kill spike: real `cslc` emission, compiler receipt, line readback, and negative receipt mutation using the generic path | If this fails, pause broad A2/chemistry work and fix backend feasibility |
| Aug 9 | E1 generator/split/limits freeze; A1.2 code/counter/registry/source closure; chemistry source/operator protocol candidate | No beacon-dependent cohort or A1.2 matrix before all bound hashes exist |
| Aug 17 | A1.2 registered outcome plus generic line/branch/congestion/CHO105 conformance | A1.2 failure removes scalability language; backend failure removes WSE-compiler language |
| Aug 24 | Equal-budget control harness, A2 objective/trace/source freeze, factorial ablations on development only | No held-out A2 result until control fairness audit passes |
| Sep 7 | IPDPS go/no-go using already complete A2 held-out, generic CSL, and at least two credible chemistry-regime simulator records | Default no-go; never weaken the gate. Continue toward ICS |
| Oct 31 | SPAA theorem go/no-go | Without a new algorithmic theorem/bound beyond NP-hardness and an empirical heuristic, drop SPAA as a full-paper target |
| Six weeks before the eventual ICS deadline | Submission evidence and artifact freeze | No new primary experiments after freeze; corrections require disclosed versioning |

Chemistry acquisition, provenance, operator reconstruction, access requests,
and paper writing proceed in parallel. Compiler-generated chemistry
performance does not.

## Venue fit after correction

### ICS 2027: credible primary

ICS explicitly covers compilers, schedulers, performance evaluation,
scientific applications, and theoretical underpinnings. The corrected
three-part paper fits if generic CSL and A2 evidence are real. Physical
hardware is valuable but not logically required if simulator-only limitations
are unmistakable and the compiler contribution is strong.

### IPDPS 2027: opportunistic, not schedule-driving

The compiler/runtime, emerging-architecture, algorithms, and measurement
tracks fit. The October 1/8 deadlines are official, but the current dependency
graph makes the September 7 evidence gate aggressive. Submit only if the
complete evidence exists; do not trade source closure or blind evaluation for
calendar compliance.

### SPAA 2027 Cycle 2: not an automatic fallback

SPAA welcomes theory, systems, compilers, architectures, and experiments, but
a strong NP-hardness result plus a deterministic heuristic is unlikely to
carry a theory/algorithms paper by itself. Keep SPAA only if the project earns
a substantive algorithmic theorem, parameterized result, approximation/bound,
or rigorous new routing-scheduling insight by the October internal gate.

### SC27: hardware-dependent stretch

SC-level chemistry impact requires broad physical WSE-3 measurements against
serious HPC baselines. Fabric Simulator results alone should not drive an SC
submission plan.

## Final hostile-review decision

Do not begin a broad experiment campaign from the current plan. First close:

1. immutable baseline and protocol activation;
2. real generic CSL feasibility;
3. non-gameable dominant-loop gates;
4. an operational equal-budget/control-envelope contract; and
5. chemistry/statistical estimands with dimensionally valid overhead.

If those five corrections are made prospectively, the project has a coherent
ICS path. If A2 ties the control envelope, generic CSL remains synthetic, or
numerical success differs by arm, the central paper claim is refuted and must
be narrowed rather than rescued by chemistry breadth or selective regimes.
