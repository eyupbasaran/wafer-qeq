# WaferQEq next moves toward an acceptance-grade paper

Date: 2026-07-26

Status: prospective operational board. This document does not activate a
protocol, authorize a held-out run, or guarantee acceptance. The
`ACCEPTANCE_EXECUTION_PLAN_2026-07-26.md` and
`EXECUTION_STATUS_2026-07-26.md` remain the managerial and status
authorities.

## Decision

Do not build the paper around "QEq on Cerebras." Build it around:

> A certifying compiler and joint optimizer for recurring, source-specific,
> heterogeneous micro-multicast on a wafer-scale mesh, demonstrated through
> persistent QEq and a second irregular sparse workload.

The contribution must survive as a systems result even if the chemistry
application is removed. Chemistry then supplies a real workload structure,
numerical contract, and end-to-end impact rather than the novelty claim.

The minimum strong paper has three inseparable pillars:

1. a precise CMPS problem, independently checkable certificate, and one real
   algorithmic insight;
2. one generic, descriptor-driven CSL backend bound to compiler facts and
   simulator readback; and
3. held-out wins over serious equal-budget controls on both abstract
   scheduling and complete application execution.

Physical WSE-3 data raises the ceiling but does not replace any pillar.

## Current decision point

The present-tense formal contribution is deliberately narrower than the
intended paper: the CMPS formulation, the fixed-tree batch-first separation
result, and an exact aligned common-tree/edge-uncoupled anchor. Under its
explicit common-source/readiness, exact-common-tree, per-edge service, and
strict-barrier assumptions, the nondegenerate optimum is
`ceil(P*/K) + D - 1`; empty and zero-depth cases cost zero. The result does not
cover different trees, cross-edge coupling, or general CMPS.

The development tree now also contains (i) a full tiny fixed-tree A2 oracle
for `(E,B,L,H,R,canonical_state_bytes)` and (ii) a scope-bound deterministic
candidate-portfolio optimizer and certifier. The certifier independently
reruns every first unique fixed-tree solve and replays the exact candidate,
cache, descent, and termination trace. Its stopping claim is only
`candidate-portfolio-local-optimum`: it does not claim all-tree or joint
optimality. The focused joint slice passes 28 tests, the fixed-tree oracle
passes 24 focused and 39 broader tests, the broader A2/fixed-tree family
passes 214 tests, and a selected adversarial replay passes 16 tests with 27
deselected.

Experiment016 remains a frozen **source candidate** for one three-PE line. A
hardened development compile wrapper v2 passes 18 focused tests with one
expected Windows symlink-capability skip and Ruff, but no `cslc`, Fabric
Simulator, or WSE process has run. The wrapper bounds captured output and
compile-tree traversal and checks compiler custody; it remains
compiler-untrusted and execution-ineligible. On Windows, lack of Job Objects
leaves descendant thread/pipe lifetime unbounded, so a qualifying compile must
run on Ubuntu/POSIX under external containment. The A2 gate and runner paths
also remain synthetic and evidence-ineligible. The immutable repository
baseline and external activation authority are still pending.

None of these source-contract or development-optimizer results is execution
evidence. The next paper-changing milestone is therefore an Ubuntu/POSIX SDK
compile through wrapper v2 under external containment, followed by a separate
trusted compile-tree audit and exact untimed poison-line readback, not a broad
chemistry campaign.

## Claim to earn

If every gate below passes, the intended claim is:

> Jointly optimizing multicast trees, heterogeneous co-packs, and causal
> epochs reduces verified communication cost relative to the strongest
> expressible equal-budget controls; a certifying compiler lowers those
> schedules to one generic CSL engine and delivers end-to-end gains for
> persistent QEq and repeated sparse SpMV.

Until then, this sentence is a hypothesis.

## Critical path

| Gate | Work | Advance only if | Kill or pivot if |
| --- | --- | --- | --- |
| G0: immutable truth | Close license and artifact scope; create the initial commit and annotated tag; obtain an external timestamp; pass every Ubuntu 24.04 CI lane; implement externally verified stage-specific activation against a pinned trust root. | Repository, protocol, cohort, dependency, environment, and activation-receipt bytes are externally bound before any confirmatory outcome exists; local closures or self-asserted digests have no authority. | Any outcome is inspected before activation: exclude it from confirmatory evidence and rerun on a new untouched cohort after a prospective amendment. |
| G1: real backend spike | On Ubuntu/POSIX under external containment, compile the frozen Experiment016 line source candidate through wrapper v2, independently audit its tree, import compiler-origin facts, perform exact untimed upload/readback, and reject mutated compile and runtime receipts. | One content-addressed source/compile/image/runtime chain passes, the terminal poison changes only through the two-hop relay, exact status/trace readback agrees, and every mutation fails closed. | Pause broad A2 and chemistry work. If compiler facts cannot be bound independently, narrow the claim to a host CMPS scheduler. |
| G2: A1.2 repair | Activate matching-v2, implement deterministic batched admission, and run the frozen finite-growth matrix. | Every record verifies; M4 remains at 19 epochs and at most 1,010 batches; every registered post-warm-up ratio is at most 2.5; records are byte-identical across hash seeds. | Two ratios above 3.0 kill the scalability claim. Keep A1.2 as a quality control, not a scalable contribution. |
| G3: generic CSL | Extend the same engine and audit path to line, branch, congestion, and CHO105. | Exact readback and event traces agree; illegal mutations fail before launch; every resource class meets frozen headroom; generated CSL is within 10% of equivalent hand-written cycles. | A separate program per fixture removes the compiler-backend claim. Parity failure prevents generated code from supporting performance claims. |
| G4a: objective transduction | On the disjoint validation-audit partition, replay frozen A2 and control schedules through the same compiled generic engine and compare abstract ordering with complete simulated cycles. | Three cold repeats are byte-identical; point sign concordance is at least 0.80 in each family; the whole-group bootstrap lower 95% concordance endpoint is at least 0.60 in each family; and each family geometric-mean cycle ratio is below one. | If epoch improvements reverse or do not reliably translate to cycles, do not inspect held-out A2. Re-freeze a device-aware objective on a new untouched cohort or narrow the paper to abstract CMPS. |
| G4b: joint A2 result | Implement all control adapters, the full eight-cell T/P/S factorial, equal-budget harness, independent verifier, and frozen held-out analysis. | Both co-primary upper 95% log-ratio bounds are below zero; chemistry-derived point ratio is at most 0.95; adversarial point ratio is at most 0.90; TPS beats the best pairwise arm with the same strict interval rule; all required incumbents exist. | A tie or failure against either co-primary comparator kills the joint-compiler claim. A verifier error kills the affected central comparison. |
| G5: end-to-end value | Run complete dual-RHS QEq with online reuse, patch, rebuild, upload, switching, and numerical checks; run repeated sparse SpMV through the same engine. | QEq cycle ratio is at most 0.80 in at least two regimes; pooled upper 95% bound is below one; management overhead is below 5%; all numerical checks pass; non-QEq gain is at least 10%. | Numerical disagreement kills performance claims. Fewer than two QEq regimes narrows chemistry; no non-QEq gain removes generality. |
| G6: physical WSE-3 | Run a small calibration set, freeze the device protocol, then execute blinded counterbalanced hardware sessions. | At least 1.25x complete-QEq speedup on 80% of larger pairs; lower 95% bound exceeds one; median simulator-to-device cycle error is at most 10%. | Report simulator results explicitly and omit hardware-throughput and energy claims. |

## Four parallel workstreams

### A. Algorithm and controls

1. Resolve and externally activate matching-v2.
2. Finish A1.2 without changing its registered outcome gates.
3. Implement semantic-preserving adapters for fixed-tree, XY/YX,
   shortest-path, SFC/model, unbatched congestion-dilation,
   precedence-safe batching, multicast/load-balance/order, sparse-graph
   mapping, and the strongest expressible collective-synthesis control.
4. Replace or extend the current development-only fixed candidate portfolio
   with the registered A2 critical-cut price-and-repair algorithm, preserving
   exact state identity, verifier-accepted strict descent, deterministic
   neighborhoods, and a full decision trace. The current portfolio
   certificate is a correctness scaffold, not the registered full algorithm.
5. Run the full T/P/S factorial, not hand-selected ablations.

### B. WSE backend

1. Qualify and then generalize the existing line-only descriptor engine;
   source emission must never be treated as compiler acceptance.
2. Bind serialized schedules to compiler-origin ranks, routes, colors,
   queues, tasks, symbols, addresses, and memory facts.
3. Keep the checker independent of optimizer-owned legality helpers.
4. Add a frozen adversarial mutation suite.
5. Validate line, branch, congestion, and CHO105 in that order before any
   broad campaign.

### C. Chemistry and generality

1. Pin public LAMMPS source, force-field, QEq formulation, units, cutoff,
   neighbor/image convention, tolerances, and extraction code.
2. Obtain chemistry review of stable, moderate-churn, and reactive system
   choices.
3. Split by whole source-system/condition/seed group, never by frame.
4. Freeze residual, KKT, charge, energy, force, and trajectory guardrails.
5. Use CHO105 only as the golden differential fixture; add several sizes and
   independent trajectories.
6. Add repeated sparse SpMV as the primary non-QEq generality test.

### D. Paper, artifact, and access

1. Draft the formal problem, checker, algorithm invariants, and related-work
   distinction before results.
2. Freeze table schemas, failure rows, and figure-generation code before
   confirmatory data.
3. Maintain one claim-to-evidence ledger generated from canonical records.
4. Request custom-CSL WSE-3 access from ALCF now; its rolling Director's
   Discretionary program explicitly lists Cerebras CS-3 and is open to
   university, industry, and government researchers without DOE sponsorship.
   Also pursue PSC/ACCESS only through an eligible US academic or nonprofit
   PI; PSC states that restriction explicitly. Access lead time runs in
   parallel with development.
5. Prepare a clean artifact that reproduces every surviving table and
   explicitly labels simulator-only conclusions.

## Immediate sequence

The next ten moves, in dependency order, are:

1. Receive the real Git author name and email, project-license decision,
   immutable remote or timestamp destination, and hardware-access contact.
   In parallel, prepare a 1-page ALCF Director's Discretionary request naming
   the certifying compiler, CSL readiness spike, requested 3-6 month window,
   and a small calibration-first CS-3 budget.
2. Resolve or explicitly exclude each third-party and redistribution blocker.
3. Review the complete source candidate; create and tag the immutable
   baseline; obtain the external timestamp.
4. Run all Ubuntu 24.04 source-only, malformed-presence, symlink, and
   exact-artifact CI lanes and retain their records.
5. Independently review and resolve every null in the A1.2 and A2 freeze
   candidates; activate them only after content-addressed closure.
6. Execute the next Experiment016 gate on Ubuntu/POSIX under external
   containment: a fresh SDK 2.10 compile through wrapper v2, then a separate
   trusted compile-tree audit, compiler-fact import, and exact untimed line
   readback. Keep `launch_line` disabled until the audit authority exists.
7. Implement matching-v2 and the A1.2 frozen growth campaign.
8. In parallel, harden the existing synthetic budget/runner scaffold toward
   an authority-bound Linux design while implementing control adapters,
   analysis code, and remaining generic-CSL fixtures on development data
   only. Do not run held-out A2.
9. If G2 and G3 pass, freeze and run the validation-only objective-transduction
   gate; only then execute held-out A2. Do not inspect held-out outcomes
   earlier.
10. If G4a and G4b pass, execute multi-regime complete QEq and sparse SpMV,
    then run the frozen physical campaign when access is available.

## Twelve-week critical path from an immutable baseline

This is a dependency schedule, not permission to skip a gate.

| Relative window | Required deliverable | Exit condition |
| --- | --- | --- |
| Week 0-1 | Immutable repository, license and redistribution decisions, external timestamp, Ubuntu 24.04 CI, pinned activation-authority design, canonical numeric-profile bytes, and one opaque attempt specification. | G0 passes; no local object can self-authorize evidence. |
| Week 1-2 | Ubuntu/POSIX Experiment016 compile through wrapper v2 under external containment, trusted compile-tree auditor, compiler-fact/symbol receipt, exact upload/readback, and adversarial receipt mutations. | G1 passes on the frozen line without timing claims. |
| Week 2-4 | Matching-v2/A1.2 campaign plus the same compiled descriptor engine on branch, congestion, and differential CHO105. | G2 and G3 pass with all records verified and at least 30% compiler-reported memory headroom. |
| Week 3-6 | Implement A2 price-and-repair, every registered control adapter, all eight T/P/S cells, independent checker, opaque execution spec, and strict evidence-bundle verifier using development cases only. | Exact small-case agreement, deterministic traces, complete applicability, and equal-budget dry runs pass. |
| Week 6-7 | Freeze the validation-audit partition, table/figure schemas, simulator image and environment, and objective-transduction receipt design. | Independent review signs the bytes before any registered simulator outcome is opened. |
| Week 7-8 | Run validation-only objective transduction. | G4a passes; otherwise stop before held-out A2 and re-freeze a device-aware objective on a new cohort. |
| Week 8-9 | Run held-out A2 exactly once through the trusted runner and frozen analysis. | G4b passes both co-primary comparisons and the full factorial gate. |
| Week 9-12 | Complete QEq in stable, moderate-churn, and reactive regimes plus repeated sparse/operator traffic, with reuse/rebuild/upload costs and numerical guardrails. | G5 passes in at least two QEq regimes and one non-QEq family. |
| In parallel | Submit a bounded ALCF CS-3 request and prepare a calibration-first hardware protocol. | Hardware access exists without delaying simulator and algorithm gates. |

If a window slips, the later windows slip. Do not borrow time by opening a
held-out cohort, weakening a control, or replacing the generic engine with a
fixture-specific program.

## Venue strategy

Calendar checked against official venue pages on 2026-07-26.

- **ICS 2027 is the primary systems target.** It matches the desired compiler,
  scheduler, performance, and scientific-application combination. The
  [official ICS series page](https://ics-conference.org/index.html) has not yet
  posted a 2027 deadline, so no date is assumed.
- **IPDPS 2027 is an aggressive conditional target.** Make a hard go/no-go
  decision on 2026-09-07. The [official IPDPS 2027 page](https://www.ipdps.org/)
  lists abstract and paper dates of 2026-10-01 and 2026-10-08. Submit only if
  G1-G5 have already passed and the paper is complete enough for hostile
  internal review; do not turn development outcomes into confirmatory data to
  meet this date. Given the current G0/G1 state, the default decision is
  **no-go** unless those conditions are actually met.
- **SPAA 2027 Cycle 2 is the algorithmic route.** Use it only if CMPS gains a
  substantive theorem, approximation result, or independently strong parallel
  algorithm. The [official call](https://spaa.acm.org/spaa-2027-call-for-papers/)
  lists abstract and paper dates of 2027-01-22 and 2027-01-29.
- **PPoPP 2027 is not a responsible target.** Its
  [official page](https://ppopp27.sigplan.org/) lists a 2026-08-03 deadline,
  leaving no time to earn the missing evidence.
- **ASPLOS 2027 September is also too early and is a poor fit unless the core
  contribution advances architecture, PL, or OS research.** Its
  [official call](https://www.asplos-conference.org/asplos2027/cfp/) lists
  2026-09-09.
- **SC27 is the longer-run hardware-rich route.** Choose it only if broad
  physical WSE-3 evidence and a compelling end-to-end application story are
  obtained. Its official paper dates are not posted, so no deadline is assumed.
- **PASC27 is a conditional application route once its call is official.** It
  is appropriate only if complete chemistry validity and application impact
  dominate the story. No PASC27 submission date is currently assumed.

The 2026 CS-3 SpMM/SDDMM study means WaferQEq must not claim the first CS-3
sparse kernel. The non-QEq experiment must compare against the strongest
available sparse implementation or isolate a different recurring causal
micro-multicast property; citation-only differentiation is insufficient.

The venue is selected by the strongest surviving claim: SPAA for an
algorithmic result, ICS/IPDPS for a compiler plus simulator result, and ICS/SC
for a complete physical WSE-3 systems result.

## Submission rule

Do not submit a paper that has only two of the three core pillars. A narrow,
honest result that survives every frozen gate is stronger than a broad paper
whose WSE backend, baselines, or chemistry are decorative.
