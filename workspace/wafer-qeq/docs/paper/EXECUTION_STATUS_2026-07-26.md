# WaferQEq execution status and next gates

Date: 2026-07-26

Status: planning companion, not a preregistration or experimental result. It
does not modify the frozen A1.2/E1 protocol or the conference-plan artifact.
The authoritative managerial sequence and kill gates are in the
[acceptance execution plan](ACCEPTANCE_EXECUTION_PLAN_2026-07-26.md).

## Decision

The paper to earn is a **certifying WSE communication compiler**, with QEq as
the flagship stressor:

> WaferQEq jointly synthesizes source-specific multicast trees, causal
> co-packing of heterogeneous few-word fields, and recurring epoch schedules
> under WSE route, color, queue, link, and memory constraints; it emits CSL
> plus a compact certificate independently checked for delivery, causality,
> resource legality, and nonconflict.

This is a candidate novelty claim until the strongest adapted prior work is
implemented as an equal-budget control and the joint A2 algorithm wins on
held-out workloads. Do not claim the first WSE compiler, multicast primitive,
collective synthesizer, chemistry kernel, QEq algorithm, or all-tree/joint
optimal schedule.

Closest forcing functions include SpaDA, PCCL, TACCL/SCCL, WSE stencil MLIR
lowering, near-optimal WSE Reduce, and physical WSE molecular dynamics. The
paper must differentiate itself through arbitrary overlapping multi-hop
terminal sets, heterogeneous causal micro-payloads, persistent recurrence,
WSE-native router legality, and a separate lightweight checker.

## Current checkpoint

- The sealed A1.1 result remains Experiment 013 v2, SHA-256
  `12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.
- The fixed-tree development corpus has 65 cases: 50 optimal, 11 infeasible,
  four capped, and zero oracle/MILP mismatches on the 50 shared optimal cases.
- Frozen M4 has 6,288 operations. A1.1 emits 19 epochs and 962 batches; 19
  epochs is exact, but 962 is not known batch-optimal and remains 63.1 percent
  above the safe 590-batch lower bound.
- The new three-stage truth oracle minimizes epochs, then batches at the
  optimal epoch count, then obtains a deterministic canonical witness without
  mega-integer objective weights. Exact row and independent schedule replay
  verify feasible witnesses.
- The formal CMPS model now includes a tractable exact anchor for an aligned
  common tree with common source/readiness, independent per-edge service, and
  strict epoch barriers. Its nondegenerate optimum is
  `ceil(P*/K) + D - 1`; empty and zero-depth instances cost zero. This theorem
  intentionally does not cover different trees or cross-edge coupling and is
  not a general CMPS optimizer.
- HiGHS optimality and infeasibility are numerical solver conclusions. Exact
  replay does not independently prove the absence of a better solution.
  Describe these as numerical zero-gap results unless exhaustive enumeration,
  a combinatorial bound, or a separately checkable proof establishes
  optimality.
- The A1.2 diagnostic exposes repeated work with adjacent doubling ratios near
  4.0 in same-link packing and chain scans. It is development evidence and
  prohibits a current scalability claim.
- Exact-preserving deadline buckets, persistent per-link indexes, and
  capacity-bounded packing are implemented in an isolated A1.2 engine and
  pass exhaustive and randomized differential tests. The packing-prefix
  lemma is valid only for the frozen A1.1 ordering and assumptions.
- Scalable exact-equivalent lexicographic matching is a documented M1 no-go:
  the known coefficient-free constructions retain candidate-by-candidate
  residual or feasibility work without a subquadratic bound. A prospective
  matching-v2 protocol now specifies deterministic stagewise exact-cardinality
  admission, a different canonical witness, all 20 counters, and a connected
  one-component stress family. It is not externally activated or implemented.
- A prospective E1-v2 amendment now uses independent feasible/infeasible
  strata with 4+4 validation groups and 8+8 blind groups and requires all 80
  intended-feasible blind cases to complete exact reference/replay gates. Its
  strict JSON, path, and content-address validators fail closed, but the
  operational limits, two independent beacon verifiers, timestamp, and
  authority index remain absent. No beacon was queried and no cohort exists.
- Generic schedule-to-device-IR lowering covers rank-coordinate maps,
  PE-scoped routes/resources, descriptor encoding, and barrier state.
  Experiment016 now adds a line-only descriptor-driven CSL source candidate,
  frozen semantic authority, pinned full device-program SHA-256, deterministic
  source/image emitter, disabled run plan, and development compile wrapper v2.
  The wrapper's independent focused hardening slice passes 18 tests with one
  expected Windows symlink-capability skip, and Ruff passes. It bounds stream
  capture and tree traversal, checks the compiler executable before and after
  both invocations, and always emits a compiler-untrusted,
  execution-ineligible receipt. No `cslc` invocation has been made for this
  experiment; authenticated compiler facts, a trusted compile-tree audit,
  Fabric Simulator launch, and physical WSE-3 evidence remain absent. Windows
  has no Job Object containment in this wrapper, so an uncontained descendant
  can outlive the parent and retain reader pipes; qualifying compilation is
  Ubuntu/POSIX-only under external containment.
- A strict novelty-capability matrix now records eleven capability dimensions,
  eight closest prior-work rows, four bounded claims, and a refutation gate
  for each claim. Every prior-work control adapter remains missing, so only
  the fixed-tree separation and aligned-tree tractable-anchor claims are
  currently supported.
- The A2 CMPS protocol v1 freeze candidate now fixes one coherent control per
  whole group, all eight tree/packing/scheduling factorial cells, eight
  charged budget dimensions, failure-without-imputation semantics, and a
  deterministic 100,000-replicate whole-group bootstrap. Its cohort counts,
  method/adapter closure, optimizer and price/repair sources, numeric budgets,
  host/seed manifests, executable harnesses, baseline, review, and external
  activation receipt remain blocking. It authorizes no held-out A2 run.
- The A2 activation, exact scope/method closure, full eight-cell gates,
  attempt-record ledger, budget core, and cgroup-v2 runner contract now have
  synthetic structural implementations. The earlier focused
  activation/budget/runner slice passed 65 tests and Ruff. Raw activation
  closures, existing-PID attachment, manual polling, caller-asserted discrete
  caps, memory-limit success, and the weaker pre-exec bootstrap label are
  rejected. Every current runner receipt remains evidence-ineligible.
  Authoritative execution is still NO-GO: there is no external trust root or
  receipt, byte-derived numeric-profile selection, opaque attempt execution
  specification, real clone3/pidfd adapter, kernel accounting proof, or frozen
  filesystem/IPC/exec confinement.
- The development-only A2 kernel now requires an opaque scope bound to the
  exact workload, device profile, protocol digest, and exact development
  provenance. Its exhaustive tiny fixed-tree oracle minimizes the five
  integer criteria `(E,B,L,H,R)` followed by canonical state bytes; `H` and
  `R` are fixed-tree invariants. The joint driver searches only its declared
  deterministic candidate portfolio. Its certifier independently reruns each
  first unique fixed-tree solve and replays the exact candidate sequence,
  cache chronology, strict descent, and terminal reason. The only stopping
  claim is `candidate-portfolio-local-optimum`; it makes neither an all-tree
  nor a joint optimality claim. The focused joint slice passes 28 tests, the
  oracle passes 24 focused and 39 broader tests, the broader A2/fixed-tree
  family passes 214 tests, and a selected adversarial replay passes 16 tests
  with 27 deselected. None of this scope, oracle, or certificate can authorize
  confirmatory evidence.
- Phase-0 engineering closure now includes a strict, source-resident artifact
  index and standalone verifier/installer/retriever; a fail-closed third-party
  inventory; hash-locked Linux Python dependencies; and Linux CI with every
  third-party Action pinned to a full commit SHA. The protected CI design has
  source-only, symlink-contract, malformed-presence, and manually
  environment-gated exact-artifact lanes.
- The older Phase-0 snapshot passed 651 exact-artifact tests with six expected
  Windows symlink-capability skips and 502 source-only tests with 155 skips.
  Those counts predate the current A2 and Experiment016 additions and are
  historical, not the current-tree verification matrix. The exact
  `artifact_required` contract remains 29 passes in the acquired state and 8
  passes plus 21 skips in genuine source-only absence.
- The current full local-tree rerun passed 939 tests with seven explicit
  Windows symlink-capability skips and zero failures in 236.17 seconds. The
  fresh 534-file, 9,102,614-byte disposable source-only snapshot has inventory
  SHA-256
  `6d52d51f2cb8fdb27e80116d840de61f61aed89422231a0cce127c826d91a0a1`;
  it passed 790 tests with 156 explicit absence/capability skips and zero
  failures in 74.03 seconds. Its source-only `artifact_required` slice passed
  8 and skipped the exact 21 registered artifact-dependent tests; the freshly
  reverified acquired slice passed all 29 with zero skips. All three JUnit
  contracts passed. The older 722-pass/155-skip snapshot remains historical.
  Repository Ruff and the protected file/tree hash assertions pass. These
  remain local software/source-contract checks, not Linux, compiler,
  simulator, A2 scientific, chemistry, or WSE execution evidence.
- These are local engineering-verification results, not Linux-runner or
  scientific-experiment results. The Ubuntu 24.04 workflow has not executed.
  Release/source closure therefore remains **NO-GO** pending the user's real
  Git identity, project-license and redistribution decisions, the initial
  commit and annotated tag, an external timestamp receipt, and successful
  execution of every required Linux lane. The detailed record is
  [`PHASE0_ENGINEERING_VERIFICATION_2026-07-26.md`](../reproducibility/PHASE0_ENGINEERING_VERIFICATION_2026-07-26.md).

## Hard blockers before authoritative new runs

### B0: immutable baseline

The repository has no commit, tag, configured author identity, or remote; all
files are currently untracked. A file self-hash is useful integrity metadata
but does not prove that a protocol predates a result.

Before Experiment 014, Experiment 015, beacon-derived cohort generation, or
any other confirmatory run:

1. review ignored and large files and resolve the fail-closed third-party and
   redistribution decisions;
2. select and record the project license;
3. create the initial commit with the user's real author identity;
4. tag the sealed baseline;
5. push or otherwise obtain an external immutable timestamp;
6. execute all required Ubuntu 24.04 CI lanes, including the no-skip symlink
   contract and the protected exact-artifact lane; and
7. record the commit, tag, receipt, and Linux evidence in every subsequent
   evidence manifest.

### B1: measurement and cohort freeze

Externally timestamp and activate the 20-counter content-addressed addendum,
the per-subaggregate/structural growth gates, and matching-v2 before its
implementation. Freeze the E1-v2 operational exact-solver CPU, memory, query,
restart, and completion limits; two independent fail-closed beacon verifiers;
 authority index; analysis denominators; and failure rules by 2026-08-09. Every
 generator, split, verifier, and limit hash must precede the future
public-randomness beacon. Separately resolve and activate every blocker in the
A2 CMPS protocol before any held-out A2 execution or control-envelope
inspection.

### B2: matching decision

Retain the exact-equivalent M1 path only as a reference/control. Its
scalability gate is a no-go. The prospective matching-v2 candidate and
connected stress family exist; obtain external activation before implementing
or evaluating deterministic exact-cardinality admission with its different
canonical witness.

### B3: real backend boundary

Do not spend a large simulator campaign on hand-written or structurally
synthetic code. Host-static rank mapping, PE ownership, descriptors, barrier
replay, a line CSL candidate, and development compile wrapper v2 now exist.
First run the wrapper on Ubuntu/POSIX under external containment, then qualify
the line with a separate trusted SDK compile-tree audit, compiler-origin
fact/symbol binding, and exact untimed readback. Only then extend the same
engine to branch and congestion. Compact allocation and runtime custody remain
blocking.

## Execution order

### Track 0: freeze and truth, Week 0-1 after baseline inputs

- Create the baseline commit/tag and external timestamp.
- Finish the counter/lifetime addendum.
- Convert the exact-oracle result vocabulary from unqualified “proof” to
  “numerical zero-gap plus exact witness replay” wherever appropriate.
- Add an optional independently checkable PB/SAT proof path for small
  no-better-solution queries; otherwise retain exhaustive enumeration as the
  formal tiny-case truth source.
- Freeze the blind generator and analysis denominators before August 9.

Advance only when the baseline is immutable and protocol/generator hashes are
recorded.

### Track 1: A1.2 complexity repair, Week 1-3

- Implement immutable one-time preparation and monotone deadline buckets.
- Implement persistent per-link payload/deadline indexes and the exact
  `floor(C / w)` bounded packing view.
- Instrument exactly the prospectively amended 20 work counters and eight simultaneous
  structural peaks.
- Add exhaustive small-capacity differential tests for full-frontier versus
  bounded-prefix packing.
- Externally activate matching-v2 and the per-loop growth gates, then implement
  its deterministic batched maximum flow and canonical witness rules.
- Run the frozen same-link, grid, chain, hash-seed, and M4 matrix only after
  the code and measurement specification are frozen.

Advance only with 100 percent verification, byte-identical records across
hash seeds, no unexpected fallback/truncation, M4 at 19 epochs and at most
1,010 batches, and registered adjacent growth ratios at most 2.5 after
warm-up. Two ratios above 3.0 remove the scalability claim.

### Track 2: compiler-generated CSL, in parallel with Track 1

- Qualify and audit the existing line candidate; bind real compiler facts and
  symbols; execute exact untimed poison-line readback.
- Extend the same descriptor-driven CSL engine to branch and congested
  fixtures; do not write one algorithm per fixture.
- Compile, audit, and replay line, branch, and congestion in that order.
- Differentially replay frozen CHO105 against the hand-written SDK 2.10
  golden kernel.

Advance only when outputs, status transitions, event traces, compiler
artifacts, and resource ledgers agree; every compiler-reported resource class
on every active PE passes its prospectively frozen minimum headroom; illegal
mutations fail before launch; and equivalent generated CSL is within 10
percent of hand-written cycles.

### Track 3: A2 joint compiler, target after Track 1 passes

The implemented development kernel is only a deterministic fixed candidate
portfolio with exact small fixed-tree solves and a replayed portfolio
certificate. It is not the registered algorithm below and does not establish
all-tree or joint optimality. Replace or extend it with a critical-cut
price-and-repair search:

1. maintain deterministic link/epoch, queue, memory, and causal-slack prices;
2. generate pruned XY, YX, shortest-path-union, and congestion-priced
   terminal trees per value;
3. construct a complete verifier-safe schedule;
4. identify the active critical cut or causal path;
5. solve bounded neighborhoods of 1, 2, 4, and 8 values jointly over tree,
   pack, and epoch choices;
6. accept only strict lexicographic improvements whose complete schedule
   passes the independent verifier; and
7. retain an auditable decision trace and deterministic stop budget.

Finite termination under strict lexicographic descent and verifier-preserved
feasibility are proof obligations. Global approximation quality is an
empirical hypothesis unless a theorem is actually established.

Required equal-budget controls include fixed-tree A1.1, XY/YX,
shortest-path/SFC tree-then-schedule, forward/backward scheduling,
exact/greedy packing, matching/greedy admission, unbatched
congestion-dilation, a precedence-safe Sun-style batching control, a
Zhuang-style multicast/load-balance/order control, Luczynski-style mapping and
communication model, and the strongest expressible PCCL/TACCL/SCCL-like
synthesis control.

Advance only if both co-primary whole-group bootstrap upper 95 percent bounds
are below 1.0: A2 versus the validation-selected equal-budget control and A2
versus the per-group envelope of all predeclared equal-budget controls. The
equal-weighted group geometric-mean point targets are at most 0.95 for
chemistry-derived groups and 0.90 for adversarial groups. Missing verified
incumbents fail the central gate; no ratio is imputed. Improvement-room-only
analysis is secondary. A tie kills the central joint-compiler claim.

### Track 4: blind persistent chemistry

After A1.2, A2, and generic CSL pass, run complete dual-RHS QEq across stable,
moderate-churn, and reactive regimes at several sizes and whole-trajectory
splits. Prespecify residual, total-charge, charge-vector, KKT, energy, force,
and dynamics guardrails. Measure schedule reuse, patching, rebuild, upload,
and switching without future-frame information.

Add repeated sparse SpMV and unstructured node-to-element exchange. Each
non-QEq family must improve simulated cycles by at least 10 percent or the
generality claim is narrowed.

The primary end-to-end simulator target is
`cycles_A2 / cycles_strongest_compile_legal_control <= 0.80` in at least two
chemistry regimes, with schedule management below 5 percent amortized
overhead. These remain Fabric Simulator results, not hardware throughput.

### Track 5: physical WSE-3

Submit bounded custom-CSL requests through ALCF and, when eligible,
PSC/ACCESS. Use only a small calibration set to freeze the physical protocol,
then run blinded, counterbalanced sessions with frozen binaries.

The physical target is at least 1.25x complete-QEq speedup on at least 80
percent of larger preregistered workload/size pairs, with a cluster-bootstrap
lower 95 percent bound above 1.0 and median simulator-to-device cycle error at
most 10 percent. No direct energy measurement means no energy claim.

## Venue decision

- **ICS 2027 is primary.** The required shape is a general certifying
  compiler, credible generated-CSL evidence, strong controls, a defensible
  algorithmic insight, and chemistry plus non-QEq stressors.
- **IPDPS 2027 is default no-go and only conditionally recoverable.** Go on
  2026-09-07 only if A2, generic CSL,
  frozen controls, and credible simulator evidence are already complete.
  Official dates are abstract 2026-10-01 and paper 2026-10-08.
- **SPAA 2027 Cycle 2 is the algorithmic fallback.** It requires the formal
  joint problem, real bounds or theorems, and strong algorithmic separation;
  its official abstract and paper dates are 2027-01-22 and 2027-01-29.
- **SC27 is a stretch** only with broad physical WSE-3 results.

## Immediate user inputs

Four inputs unblock actions that should not be guessed:

1. the real Git author name and email for the initial scientific baseline;
2. the remote repository or other immutable timestamp destination;
3. the project-code license and redistribution decision for the external
   chemistry and Gate E-A artifact closures; and
4. the PI/institution/country and an eligible institutional contact for the
   WSE-3 access requests.

Until B0-B3 pass, do not call the work publishable, scalable, optimal, or a
WSE-3 performance result.
