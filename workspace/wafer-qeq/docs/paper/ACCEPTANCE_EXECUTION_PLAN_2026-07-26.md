# WaferQEq acceptance execution plan

Date: 2026-07-26

Status: prospective execution plan, revised after hostile review. It is not a
preregistration, an authorization to inspect a confirmatory result, or a claim
that acceptance is guaranteed.

## Target paper

The strongest defensible paper is not "QEq implemented on Cerebras." It is:

> A certifying communication compiler for recurring irregular micro-multicast
> workloads on a wafer-scale mesh, evaluated with complete persistent QEq as
> the flagship application.

The compiler jointly chooses source-specific multicast trees, causal packing
of heterogeneous few-word values, and recurring epoch schedules subject to
WSE route, color, queue, link, task, and memory constraints. It emits one
generic descriptor-driven CSL engine plus a compact certificate. A separate
checker replays delivery, causality, resource ownership, nonconflict, and
completion.

Chemistry supplies the important workload structure: two sparse right-hand
sides, many small overlapping terminal sets, repeated solves, and slowly or
abruptly changing neighbor graphs. It cannot substitute for a weak compiler
result.

The novelty boundary is narrower than a generic WSE compiler. SpaDA, WSE MLIR
lowering, Luczynski-style unstructured mapping, PCCL, TACCL/SCCL, HeteCCL, and
prior translation-validation systems already cover substantial parts of that
capability space. WaferQEq must be positioned as a specialized optimization
and legality-translation layer. The candidate delta is the joint treatment of
indivisible heterogeneous micro-payloads, overlapping source-specific
terminal sets, arrival-induced co-packing precedence, recurring graph reuse,
and WSE-specific resource legality. A frozen capability matrix must include an
executable translation of every expressible control, plus an explicit record
of constraints a control cannot represent.

## Three-part paper spine and its evidence gates

The main paper has three contributions: the formal CMPS coupling and checker,
one scalable joint algorithm, and one generic generated-CSL backend evaluated
on persistent QEq plus one non-QEq family. The chemistry protocol below is an
evaluation package, not a fourth coequal novelty claim. Physical WSE-3 is a
high-value extension rather than a dependency that may sink the core paper.

### C1: a precise compiler problem and independently checkable contract

Required:

- a formal joint tree, packing, and epoch-scheduling problem;
- exact WSE-facing legality assumptions, clearly separated from abstract
  host scheduling;
- a separately frozen certificate-checker trusted-computing-base that imports
  no optimizer, scheduler, or optimizer-owned legality helpers, reconstructs
  delivery and resource facts independently from compiler receipts and
  simulator readback, and passes a prospectively frozen mutation suite;
- a complexity statement for checker work and memory;
- formal proofs of verifier soundness, A1.2 packing equivalence under its
  stated assumptions, and finite termination of strict A2 improvement; and
- either a useful hardness/reduction result or an explicit systems-paper
  positioning that does not imply an unproved approximation theorem.

Failure condition: if the accepted language cannot be bound to actual
compiler facts and simulator readback, describe it only as a host-side
schedule verifier.

### C2: a generic WSE implementation

Required:

- one descriptor-driven CSL layout/PE engine for line, branch, congested, and
  chemistry-derived schedules;
- compiler-origin rank, route, resource, symbol, and memory receipts;
- a trusted compiled-tree audit that serialized input cannot forge;
- runtime completion/status readback bound to the static certificate;
- exact differential results against the hand-written CHO105 golden kernel;
  and
- prospectively frozen minimum headroom for every compiler-reported resource
  class on every active PE.

Performance gate: generated CSL must be within 10 percent of an equivalent
hand-written kernel on the identical frozen schedule, rectangle, payloads,
compiler flags, and completion semantics before its more general workloads
are used as performance evidence. Perform this parity check on line, branch,
congested, and CHO105 fixtures. Separately gate the worst active PE for local
bytes, instructions, routes, colors, queues, tasks, descriptors, and
stack/heap; a single aggregate 30 percent memory margin is insufficient.

Failure condition: a different hand-written program per fixture is a set of
kernels, not a compiler backend.

### C3: a joint algorithm that beats serious controls

Required:

- A1.2 removes the registered repeated-work paths without sacrificing the
  frozen M4 quality anchor;
- A2 searches tree, packing, and epoch decisions jointly;
- every accepted A2 move is a strict lexicographic improvement and passes the
  independent checker;
- adapted prior approaches and simple baselines receive the same compile
  budget and input information; and
- all workloads are held out by whole generator or trajectory group.

Freeze the complete well-founded A2 objective tuple, finite candidate domain,
neighborhood order, visited-state rule, canonical tie rule, verifier-rejection
trace, and stop budget. Run a full factorial mechanism ablation: tree only,
packing only, scheduling only, every pairwise combination, and full A2. The
central mechanism survives only if full A2 beats both the strongest adapted
control and its own best pairwise ablation.

The two co-primary intention-to-treat algorithmic comparisons are A2 versus
the validation-selected primary control and A2 versus the per-group oracle
envelope of every predeclared equal-budget control. For both:

`upper_95%_cluster_bootstrap(epochs_A2 / epochs_control) < 1`

Freeze a paired-log-ratio, whole-group percentile cluster bootstrap with
100,000 replicates, seed `20260809`, equal group weights, resampling within
the chemistry-derived and adversarial families, and a two-sided 95 percent
interval. Require at least eight independent groups in each reported family;
fewer groups make that family descriptive only. The point targets apply to
the equal-weighted group geometric mean: at most 0.95 for chemistry-derived
groups and at most 0.90 for adversarial groups. Any analysis restricted to
cases with prospectively defined improvement room is secondary. If A2 or
either required comparator has no verified incumbent for an eligible group,
the central gate fails; no epoch ratio is imputed.

Failure condition: a statistical tie with the strongest control removes the
central joint-compiler claim. The remaining work may still support an
artifact, characterization, or narrower compiler paper.

### Evaluation gate: an end-to-end persistent chemistry result

Required:

- stable, moderate-churn, and reactive regimes;
- several system sizes, with CHO105 retained only as the golden differential;
- complete dual-RHS QEq rather than an isolated communication trace, where
  device cycles include both S and T solves, convergence/status checks, charge
  construction and constraint correction, plus device-side schedule
  selection, device-visible descriptor transfer/ingress, switching, and
  synchronization inside the frozen timed boundary;
- independently recomputed residual, charge, KKT, charge-vector, energy, and
  the preregistered regime-specific force and trajectory checks;
- online schedule reuse, verification, patch, rebuild, upload, and switch
  costs, with no future-frame information; and
- group-level inference over independent source-system, condition,
  replication, and trajectory-seed groups.

Require 100 percent paired numerical acceptance for the primary performance
estimand. Otherwise the primary performance claim fails; a frozen
intention-to-treat sensitivity assigns the failed arm an unfavorable outcome.
Use at least eight independent trajectory groups per regime unless a
development-only power simulation requires more. Fewer groups make a regime
descriptive only.

Primary simulator gate:

`cycles_A2 / cycles_best_compile_legal_control <= 0.80`

in at least two chemistry regimes, with an upper 95 percent group-bootstrap
bound below 1.0 for the pooled estimand. Device-side descriptor switching and
synchronization are included directly in Fabric Simulator cycles. Host
compile, verification, and upload-API wall time is reported separately in
seconds and is never added to simulated cycles. Freeze cold-start and online
amortization windows,
arithmetic and accumulation precision, initial S/T vectors, convergence and
breakdown rules, then report cold, break-even, warm, and steady-state results.

Failure condition: fewer than two improved regimes narrows the chemistry
claim; numerical disagreement stops the performance claim.

## Critical path and dates

### Phase 0: scientific immutability, 2026-07-26 through 2026-07-29

Deliverables:

1. audit ignored, generated, large, and redistribution-sensitive files;
2. repair the source-only test boundary: default clean-copy CI must have zero
   failures and zero errors, with one explicit external-artifact skip reason;
3. run artifact-acquired CI against the exact three-file CHO105 closure and
   require the full suite plus Experiment 012/013 replay to pass;
4. retain content-addressed public manifests and acquisition recipes while
   keeping unreviewed chemistry payloads out of the repository;
5. create a tracked artifact index for every omitted claim input, including
   availability, license-review status, bytes, SHA-256, member root or pinned
   generation recipe, and retrieval policy;
6. run the complete test suite, Ruff, sealed-input hash checks, and a
   clean-source-closure test;
7. create the initial commit using the real author identity;
8. tag the exact baseline and obtain an external immutable timestamp; and
9. record commit, tag, tag-object/signature, source-closure digest, dependency
   lock, license inventory, and timestamp receipt in every later evidence
   manifest.

Hard gate: no Experiment 014, Experiment 015, future-beacon cohort generation,
or other confirmatory execution before this phase is complete.

### Phase 1: prospective protocol closure, 2026-07-26 through 2026-08-09

Deliverables:

- by 2026-07-31, review and externally activate the 20-counter A1.2
  measurement addendum and matching protocol v2, before any v2 matching
  implementation begins;
- use deterministic exact stagewise
  maximum-cardinality admission, without claiming A1.1 selected-ID
  equivalence;
- add a growing connected matching stress family;
- supersede the unstratified E1 split with a visible prospective v2:
  four feasible plus four infeasible validation groups and eight feasible plus
  eight infeasible blind groups;
- require all 80 intended-feasible blind cases to complete the exact reference
  and replay gates;
- calibrate and freeze exact-solver CPU, memory, query, restart, and completion
  semantics using development-only cases; and
- freeze two independent fail-closed NIST pulse, signature, chain, and
  firstness verifiers.

Hard gates: matching implementation begins only after matching-v2 activation.
All E1 generator, split, execution-limit, and verifier hashes precede the
2026-08-10 target pulse. No pulse or outcome may inform these choices.

### Phase 2: A1.2 implementation and truth, 2026-07-31 through 2026-08-17

Already implemented in isolation:

- immutable preparation and CSR records;
- monotone deadline buckets;
- persistent per-link indexes; and
- exact capacity-bounded packing under the frozen order.

Remaining:

1. implement deterministic batched maximum flow and canonical witness rules
   behind the injected admission boundary;
2. account for every one of the 20 registered work events;
3. differentially test capacity/resource semantics and maximum cardinality;
4. exercise unique-completion ladders, alternating cycles, full connected
   mesh frontiers, parallel bundles, and due/non-due resource carry;
5. freeze the full source closure; and
6. run Experiment 014 as its first authoritative execution. After the E1
   operational freeze and target pulse, generate and retain the blind cohort;
   run Experiment 015 in a fixed solver-compute lane that cannot delay the
   backend or equal-budget harness.

Experiment 014 passes only with:

- 100 percent independent verification;
- byte-identical canonical records under hash seeds 0, 1, and 777;
- no unexpected fallback or truncation;
- 50/50 development exact-case epoch matches;
- frozen M4 at no more than 19 epochs and 1,010 batches; and
- every registered post-warm-up work and structural implied-doubling ratio at
  most 2.5.

The frozen 20-counter aggregate remains for protocol continuity, but it cannot
hide one bad loop. Before any result, add mandatory gates for reviewed
subaggregates covering preparation, ready/index, deadline, packing, matching,
and verifier work, plus every structural record class. Every such work
subaggregate and structural class separately must have every registered
post-warm-up adjacent or structurally implied doubling ratio at most 2.5.
Publish raw vectors, per-operation normalized counts, connected-component
sizes, and all adjacent exponents. The only permitted conclusion is that the
implementation passed a finite preregistered growth matrix; no asymptotic
Dinic or whole-compiler bound is inferred.

Two adjacent ratios above 3.0 kill the scalability claim.

Experiment 015 reports numerical zero-gap solver results plus exact witness
replay unless a separately checkable no-better-solution proof exists. Capped
cases never become optimality claims.

### Phase 3: generic CSL backend, parallel through 2026-08-24

Implement, in order:

1. generic CSL source emission;
2. SDK compiler-fact import;
3. trusted compile-tree and symbol/address binding;
4. runtime aggregate-barrier and completion readback;
5. compact lifetime-based buffer/table allocation;
6. untimed exact line replay;
7. exact branch replay;
8. packed/congested replay and negative mutations; and
9. CHO105 differential and cycle comparison.

The first backend kill spike is due 2026-08-02: real `cslc` emission,
authenticated compiler facts, exact line readback, and one negative receipt
mutation through the generic path. If that fails, pause broad A2 and chemistry
performance work and fix backend feasibility. By 2026-08-17 the same path
must cover line, branch, congestion, and CHO105.

Do not start a broad simulator campaign until the same engine and audit path
passes all four fixture classes.

### Phase 4: A2 and strongest controls, 2026-08-17 through 2026-09-06

Before A1.2 passes, this track is limited to formal design, control adapters,
and development-only harnesses. Do not integrate the joint search or inspect
held-out A2 outcomes.

A2 uses deterministic critical-cut price and repair:

1. build a verifier-safe complete schedule;
2. identify the active critical cut or causal path;
3. generate pruned XY, YX, shortest-path-union, and
   congestion-priced terminal-tree candidates;
4. solve bounded neighborhoods of 1, 2, 4, and 8 values jointly;
5. accept only strict verified lexicographic improvements; and
6. retain an auditable decision trace under a frozen equal-budget stop rule.

Required controls:

- A1.1 fixed-tree and A1.2 v2;
- XY, YX, shortest-path-union, and SFC tree-then-schedule;
- exact and greedy packing;
- exact-cardinality and greedy admission;
- forward and backward scheduling;
- unbatched congestion/dilation;
- dense or row/column collectives only where semantically legal;
- an adapted precedence-safe batching control;
- adapted multicast/load-balance/order controls;
- the strongest expressible PCCL/TACCL/SCCL/HeteCCL-like synthesis control;
  and
- a Luczynski-style SFC plus analytical communication-model pipeline.

Control selection, budgets, seeds, stopping rules, and failure handling are
frozen using development workloads. For every group, freeze the budget vector
`core_seconds`, `wall_seconds`, `peak_RSS_bytes`, `verifier_calls`,
`tree_candidates`, `complete_schedule_candidates`, `solver_queries`, and
`persistent_state_bytes`. Common content-addressed preprocessing is free to
all arms; every method-specific transform, cache, warm start, failed
candidate, and verifier call is charged. Primary fairness is equal wall time
and memory on one isolated host with fixed threads and no concurrent user
experiment. Secondary mechanism comparisons equalize verifier calls or
complete-schedule candidates.

Choose one primary control on validation groups, but also compare A2 with the
per-group oracle envelope of every predeclared equal-budget control. These are
the two co-primary comparisons defined in C3, and both must pass. A timeout
retains its best verified incumbent. If A2 or either required comparator has
no verified incumbent on an eligible group, the central gate fails and no
ratio is imputed. Blind groups tune neither A2 nor controls.

### Parallel chemistry preparation, 2026-07-29 through 2026-08-31

In parallel with backend and algorithm development, pin public LAMMPS sources,
force-field provenance, extraction code, independent host S/T operator-action
references, candidate system/condition metadata, and chemistry-review
materials. This track may use development systems to validate extraction and
numerics, but it may not inspect held-out performance or tune from future
trajectory frames. Its source closure and multi-regime protocol must be ready
before any chemistry performance execution.

### Phase 5: IPDPS go/no-go, 2026-09-07

IPDPS is a default no-go that flips to go only if all of the following are
already true:

- generic CSL passes line, branch, congestion, and CHO105;
- A1.2 passes its registered growth and quality gates;
- A2 beats the strongest equal-budget control on held-out workloads;
- the claim matrix is supported by content-addressed evidence; and
- at least a credible two-regime chemistry simulator result exists.

If any item is absent, do not rush an underpowered IPDPS paper. Continue toward
ICS 2027 and retain SPAA 2027 Cycle 2 only if the formal/algorithmic result is
independently strong.

Because the nominal A2 phase ends on 2026-09-06, the 2026-09-07 IPDPS gate is
an automatic no-go unless all dependencies, including the two-regime chemistry
result, finish early under their frozen protocols.

IPDPS 2027's official deadlines are 2026-10-01 for abstracts and 2026-10-08
for papers. ICS 2027 is the primary topical fit, but its paper deadline is not
yet posted on the official conference page. SPAA 2027 Cycle 2 deadlines are
2027-01-22 for abstracts and 2027-01-29 for papers.

### Phase 6: chemistry, generality, and physical WSE-3

After the compiler/backend gates:

1. freeze immutable public LAMMPS sources and a multi-regime trajectory
   protocol;
2. restrict the LAMMPS differential cohort to net-neutral QEq groups unless a
   separately validated nonzero-charge formulation is frozen;
3. reject any periodic system whose cell dimension is not strictly larger
   than the frozen QEq/ReaxFF nonbonded cutoff;
4. pin the LAMMPS release/commit, QEq style, matrix-free mode, neighbor/image
   convention, tolerance, iteration cap, units, force field, and source
   README, and require independent S/T operator-action reconstruction;
5. obtain chemistry-domain review of the system/force-field/condition matrix
   and predeclare which regimes require force and trajectory checks;
6. run complete QEq across stable, moderate, and reactive churn;
7. measure reuse, patch, rebuild, upload, switching, and device cycles;
8. use repeated sparse SpMV as the primary non-QEq generality gate; retain
   node-to-element exchange only as a secondary extension if it uses the same
   engine with negligible new engineering; and
9. request physical WSE-3 access early, using only a small calibration set
   before blinded, counterbalanced hardware sessions.

Freeze the exact requested size ladder and a capacity-only substitution rule
before results. Every failed requested size remains in the ledger. Report the
equal-regime, equal-group mean of paired log ratios. Use a frozen stratified
whole-group bootstrap with fixed seed, replicate count, and interval method;
apply Holm correction to the three regime-specific claims. Frames are never
independent replicates, and all eligible groups enter the intention-to-treat
primary analysis.

Physical target:

- complete-QEq speedup of at least 1.25x on at least 80 percent of larger
  preregistered workload/size pairs;
- cluster-bootstrap lower 95 percent bound above 1.0; and
- median simulator-to-device cycle error at most 10 percent.

Without physical access, report Fabric Simulator results explicitly and omit
hardware-throughput and energy claims. Hardware calibration and blind
validation use disjoint workload groups; any simulator-to-device correction
is frozen after calibration, then both raw and corrected error are reported on
blind hardware groups.

## Paper-building sequence

Start the paper before the final numbers, but keep every quantitative sentence
backed by the claim/evidence matrix.

1. Write the problem, assumptions, certificate, checker, and related-work
   distinction first.
2. Write algorithm pseudocode, invariants, and proof obligations from reviewed
   source rather than reconstructing them after experiments.
3. Freeze figure scripts and table schemas before confirmatory results.
4. Populate results automatically from canonical evidence only.
5. Include negative results: the exact-lexicographic matching no-go, capped
   exact cases, any failed growth family, and any regime where persistence is
   not useful.
6. Run an internal hostile review against five questions:
   novelty versus collective synthesis, WSE legality, control strength,
   simulator-only limitations, and chemistry validity.
7. Release the checker, generators, protocols, manifests, and legal public
   artifacts needed to reproduce every surviving claim.

Maintain one claim ledger with the claim owner, source closure, protocol
digest, expected figure/table, primary estimand, gate, status, and kill
decision. Freeze table schemas and failure rows before confirmatory data, but
never freeze favorable axis limits or omit negative panels after inspection.

## Immediate next actions

Repository work:

1. accept or amend the completed matching-v2 and E1-v2 prospective
   specifications after independent review;
2. finish source-only and artifact-acquired clean-copy CI, then create the
   external-artifact index and resolve license/EULA disposition;
3. add a prospective dominant-loop scaling addendum and an operational
   equal-budget/control-envelope protocol;
4. run the full verification matrix and sealed-hash checks;
5. create and timestamp the baseline after receiving author identity;
6. run the August 2 real-CSL line kill spike; and
7. only after activation, implement matching v2 while completing the generic
   CSL backend in parallel.

External actions:

1. provide the real Git author name and email;
2. select a private or public remote/timestamp destination;
3. provide PI, institution, country, and eligible contact information for
   WSE-3 access requests; and
4. review the project license and chemistry-data redistribution boundary
   before public release.

## Claim discipline

Until the corresponding gates pass, do not call WaferQEq publishable,
scalable, globally optimal, generic CSL, WSE-3 performance, or a chemistry
speedup. The current repository contains a credible paper-shaped hypothesis,
strong frozen controls, and several verified implementation slices. The
acceptance-grade result still has to be earned by the backend, equal-budget
comparisons, blind evaluation, and preferably physical hardware.
