# WaferQEq next-moves execution plan

Date: 2026-07-26  
Status: managerial plan; no experiment or evidence is activated

## Outcome to optimize

The target contribution is a translation-validated compiler/runtime candidate
for recurring irregular micro-multicast on a wafer-scale mesh.  It jointly
chooses terminal trees, heterogeneous co-packs, and causal epochs under the
actual WSE resource model.  Persistent QEq is the flagship workload and
repeated sparse SpMV is the generality workload.

The paper is not "QEq on Cerebras."  QEq, PCG, two right-hand sides, warm
starts, and Fabric Simulator use are not novelty claims.  The central
scientific question is whether joint tree/packing/scheduling and causal reuse
produce a robust advantage over the strongest coherent compile-legal controls,
and whether the abstract advantage transduces to simulator cycles.

## Current decision

Do not begin Experiment017 workload generation yet.

Experiment017 v2 has a frozen-in-content table of 672 development case
plans, but preconstruction review rejected it as the scientific corpus. Its
workload semantics, resource-pressure mapping, planted-motif realization,
background placement, and common incumbent are undefined. Fifty registered
`transpose` children need realized rectangular meshes different from their
frozen axes. Under the current v3 motif-domain and oracle-bound predicates,
73 bases carry at least one known plan-local defect; 163 total plans or
children carry a specific defect. These include trunk, disjoint, crossing,
event-cap, inherited-parent, and transpose failures. Candidate tie rules are
not isometry-equivariant, and the congestion-priced incumbent recipe is
circular. Filtering v2 would
invalidate its balance. The protocol must therefore preserve a complete v2
rejection ledger and issue new v3 identifiers, an outcome-free feasibility
catalog, and feasible balanced tables. No v2 row may be relabeled and no
constructor may guess.

The highest-value owner-independent implementation now is C0: a source-exact
sparse QEq operator interchange, an independently coded replay verifier, and
a canonical current-frame communication-demand graph.  It closes the missing
chemistry-to-compiler bridge and can use synthetic fixtures only.

## Critical sequence

```text
G0 immutable baseline
  |
  +-- C0 sparse operator interchange and independent replay
  |     \-- C1 disjoint chemistry/transduction partitions
  |
  +-- B0 generic backend conformance
  |     \-- B1 simulator timing parity
  |
  +-- S0/S1 counted scalable scheduler
        |
        +-- B0 + B1 + S1 + C1
                    |
                    v
          D0a full development and method freeze
                    |
                    v
          D0b validation-only control selection
                    |
                    v
          T0 abstract-to-simulator transduction
                    |
                    v
          A0 held-out compiler comparison
                    |
                    v
          P0 persistent QEq + repeated sparse SpMV
                    |
                    v
          artifact audit, manuscript, submission
```

G0, C0, B0 source preparation, S0 review preparation, and chemistry
acquisition planning can proceed in parallel.  Authoritative compiler,
simulator, validation, or held-out results cannot precede their activation
closures.

## Move 1: close G0 while C0 is implemented

Owner input is the only nonengineering dependency:

1. Git author name and email;
2. project license choice and the six redistribution decisions in the G0
   owner packet;
3. canonical private repository URLs, remote names, and baseline tag policy;
4. accountable owners and available person-days; and
5. a current remote public IPv4 only when the Ubuntu lane is ready to run.

G0 exits only after the initial reviewed commit/tag, an externally verifiable
timestamp, complete inclusion/exclusion inventories, a clean-clone offline
replay, and Ubuntu tests with no unexplained skips.

Development-only source work may continue while these decisions are pending.

## Move 2: preserve completed C0 sparse QEq operator interchange v2

Source checkpoint (2026-07-27): the synthetic-only implementation,
standalone verifier, schema, and red-team suite are complete. Historical Gate
C/D/E source seals remain unchanged. Promotion still depends on G0 and later
chemistry-bound C1 receipts.

Create:

- `docs/paper/C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md`;
- `docs/paper/schemas/qeq-operator-frame-v2.schema.json`;
- `src/waferqeq_interchange/__init__.py`;
- `src/waferqeq_interchange/qeq_operator_v2.py`;
- `tools/verify_qeq_operator_v2.py`;
- `tests/test_qeq_operator_v2.py`; and
- `tests/test_qeq_operator_v2_redteam.py`.

The first slice uses synthetic fixtures only.  It must not import the
GPL-separated exporter, the unresolved `reaxff_qeq.py`, CHO105 payloads,
compiler output, a simulator, a remote host, validation data, or held-out
data.

The interchange lives in a sibling package rather than the historical
`src/waferqeq` package tree. Gate C, Gate D, and Gate E bind that entire
historical tree, so this namespace isolation preserves their exact source
closures without weakening or relabeling prior evidence.

Required properties:

- exact source, force-field, group, frame, and artifact hash bindings;
- sorted unique atom identities and bit-exact finite numeric fields;
- positive-volume cell and a strict periodic-face-height versus cutoff gate;
- a canonical periodic-image edge representation that preserves distinct
  images and gives exact self-image accumulation semantics;
- exact source `H s = -chi`, `H t_raw = -1` and normalized WaferQEq
  `t = -t_raw`, `H t = +1` sign bindings;
- canonical sparse action, independently assembled dense action for bounded
  fixtures, both residuals, charge reconstruction, neutrality, KKT checks,
  and direct FP64 agreement;
- a current-frame-only logical demand graph that removes self traffic and
  collapses image multiplicity only after preserving the operator;
- deterministic canonical bytes and hashes across call order and
  `PYTHONHASHSEED`; and
- a standalone verifier that shares no builder, converter, or legality
  helper with the producer.

C0 stops if two canonical representations survive for one semantic edge,
sparse and dense actions disagree, a registered mutation is accepted, the
verifier shares producer authority, or source and normalized RHS signs cannot
be reconstructed exactly.

## Move 3: close the three substrate lanes in parallel

### B0/B1 generic backend

Source checkpoint (2026-07-27): the exact `experiment016-full-linux` CI
selection is frozen at 262 tests and fails on any skip, duplicate, or
selection drift. This is source readiness, not an Ubuntu execution receipt.

1. Run that exact Experiment016 selection on Ubuntu with 262 passes and zero
   skips.
2. Freeze exact SDK/source custody and qualify the inert external isolation
   launcher on a disposable host.
3. Perform one explicitly nonpromotable observation compile.
4. Freeze the observed compiler/helper schemas in a new committed checker
   state.
5. Qualify two fresh line compiles, then branch, congestion, and chemistry
   fixtures through one descriptor engine.
6. Freeze a separate timing protocol and require generated-backend cycle
   parity within the registered per-fixture threshold.

No static Boolean contract or source-unit result counts as runtime isolation.

### S0/S1 scalable scheduling

Source checkpoint (2026-07-27): the Q1 owner-index and Q2 active-payload
quadratic paths have been repaired and adversarially tested. S1 remains open:
matching-v2, authoritative checked counters and structural ledger, and
failure-path teardown invariants do not yet exist.

1. Independently review and externally freeze matching-v2 and its measurement
   addendum before implementation.
2. Implement checked counters, exact stagewise matching, complete structural
   peaks, two-policy/five-horizon execution, and independent replay.
3. Require zero fallback, truncation, overflow, uncharged work, or verifier
   rejection.
4. Retain every registered adjacent growth ratio and failure.

### C1 chemistry cohorts

1. Obtain chemistry-domain sign-off for force field, system, conditions, QEq
   style, cutoff, and numerical rules.
2. Partition whole parent trajectory groups before outcomes into development,
   transduction audit, validation/control selection, held-out A2, and
   persistent chemistry.
3. Never split frames, replicas, continuations, or seeds from one parent group
   across partitions.
4. Bind every frame to C0 replay and demand-graph receipts.

## Move 4: replace Experiment017 v2 before construction

Source checkpoint (2026-07-27): v2 is rejected with a complete immutable
disposition; the v3 transform and scalar construction contracts are
implemented and red-teamed. Motif semantics, finite embedding enumeration,
remaining schemas, feasibility-catalog generation, and balanced table
selection remain prefreeze blockers. No v3 workload has been constructed.

Preserve the deterministic disposition of all 672 v2 plans, then issue
prospective v3 identifiers, an outcome-free feasibility catalog, and new
balanced literal tables. The v3 construction contract defines:

- exact semantics for all eight planted motifs;
- per-motif feasibility constraints that exclude structurally degenerate
  axis combinations;
- whether a transform changes realized mesh dimensions;
- mirror axis and origin;
- canonical value-permutation mapping;
- source/terminal span predicates;
- focal, nonfocal, and active-background placement;
- pressure-to-profile formulas;
- incumbent-family recipe and common-input fairness;
- an isometry-equivariant candidate construction or explicit mapped-parent
  candidate sets for metamorphic children;
- deterministic failure without retries or outcome-based resampling; and
- independent reconstruction rules.

Only then implement a producer and an independent reconstructor. The
feasibility catalog retains every candidate success or deterministic
structural failure before table selection. New v3 tables select only
successful bases; a post-freeze construction failure invalidates v3 instead
of causing row deletion or replacement. The constructor outputs canonical
workload/profile bytes, a nonexecuted incumbent recipe, a construction
witness, and a receipt. It does not generate a schedule or run an optimizer.
Metamorphic children are exact transforms of their parents and invert under
an independently coded reconstruction.

## Move 5: D0a development and method freeze

D0a starts only after B0, B1, S1, and C1 pass.

1. Run only the 96 calibration cases to choose common wall, memory,
   verifier-call, tree-candidate, complete-schedule, solver-query, and
   persistent-state caps.
2. Freeze fresh-process AB/BA execution and full process-tree accounting.
3. Compute independently reconstructed exhaustive single/pair labels for all
   192 oracle bases and 192 linked children.
4. Run 192 capped scaling cases without opening validation or held-out data.
5. Implement the complete tree/packing/scheduling factorial, all mandatory
   adapted controls, and an independently verified arity-4/8 bridge.
6. Freeze every method, adapter, budget, failure rule, statistic, and source
   closure before D0b.

D0a advances only with:

- 100 percent oracle/certificate reconstruction and deterministic replay;
- strict pair advantage in at least 10 percent of oracle cases;
- essential pairs in at least 5 percent;
- width-eight endpoint recall of at least 80 percent on strict-pair and
  70 percent on essential-pair cases;
- budget-eight full-identity recall at least 10 percentage points above the
  better ordering control;
- positive matched-work A2 net win at two or more counter tiers;
- long-budget A2 loss rate at most 5 percent; and
- fixed-budget 64-to-128 selector time/RSS ratios no greater than 2.5/2.2.

A scientific failure is retained and narrows or kills the central claim.  It
does not trigger generator changes on the same cohort.

## Move 6: validation, transduction, and held-out gates

### D0b

Use validation only to choose one coherent primary control and one coherent
control per whole group for the conservative envelope.  Per-case oracle
selection and schedule splicing are forbidden.  Freeze the final closure
before T0.

### T0

On disjoint audit data, require chemistry-derived and adversarial
epoch-direction versus Fabric-Simulator-cycle direction concordance of at
least 0.80 pointwise and at least 0.60 at the lower whole-group bootstrap
endpoint, complete paired coverage, and a geometric-mean complete-cycle ratio
below one.

### A0

The joint compiler advances only if both co-primary upper 95 percent
log-ratio endpoints are below zero, chemistry and adversarial point ratios are
at most 0.95 and 0.90, full TPS beats the strongest TP/TS/PS ablation under
the same rule, exact-quality gates pass, and leave-one-grammar-out adversarial
effects remain negative.

## Move 7: flagship persistent result

Run complete persistent dual-RHS QEq and repeated sparse SpMV through the same
verified backend.  Compare rebuild, verified reuse, causal patch, and
reuse-until-invalid policies against the strongest frozen control.

The intended advance gate is:

- complete persistent QEq cycle ratio at most 0.80 in at least two chemistry
  regimes;
- pooled whole-group upper 95 percent endpoint below one;
- schedule construction, verification, upload, patch, and switching below
  5 percent of amortized complete-solve cycles;
- no differential numerical or convergence regression; and
- at least 10 percent cycle improvement on repeated sparse SpMV.

Failure removes the persistent-QEq speedup claim; it does not erase valid
compiler, mechanism, or negative results.

## Venue decision

The primary venue is ICS when the dominant result is the generic
compiler/runtime and broad sparse-iterative evidence.  PASC becomes primary
only if complete QEq/ReaxFF co-design and chemistry validation dominate.
ISC is a fallback systems/HPC venue, not a reason to submit an underpowered
paper.

The [official ISC submissions page](https://isc-hpc.com/submissions/)
currently publishes 2026-12-21 as the ISC 2027 research-paper deadline.
Treat it as an aggressive checkpoint:

- by 2026-09-15: G0, C0, and protocol/specification closures complete;
- by 2026-10-31: B0/B1/S1/C1 pass and D0a has a defensible development
  decision;
- by 2026-11-23: all retained evidence and paper claims frozen;
- by 2026-12-07: complete internal manuscript and artifact review; and
- by 2026-12-21: submit only if every claim in the manuscript has passed its
  gate.

These dates are go/no-go checkpoints, not permission to weaken a gate.  If
the October substrate or November evidence checkpoint is missed, skip ISC
2027 and target the next officially announced ICS/PASC window with a stronger
paper.  The [official ICS page](https://ics-conference.org/index.html)
announces ICS 2027 for FCRC in Atlanta, but does not yet publish a submission
date; do not invent one.

## Immediate queue

1. Owner fills the G0 decision packet.
2. Freeze v3 motif semantics, finite embedding templates, witness schemas, and
   the independent feasibility reconstructor; red-team before selecting any
   table.
3. Run the exact 262-pass Experiment016 Ubuntu source gate after G0 provides
   the baseline and current host address, then qualify the isolation launcher.
4. Freeze and independently review matching-v2, the counted structural ledger,
   and failure-path teardown; then close S1.
5. Freeze C1 whole-parent trajectory partitions without inspecting protected
   outcomes.
6. Complete B0/B1/S1/C1 and the v3 feasible balanced table freeze in parallel.
7. Start D0a only after all substrate receipts and the v3 construction receipt
   exist.

The next scientific code slice is the outcome-free Experiment017 v3 motif and
finite-embedding contract. It is not a workload generator and it must not run
a simulator, optimizer, or protected outcome.
