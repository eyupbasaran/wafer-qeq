# WaferQEq acceptance-critical execution path v4

Date: 2026-07-26

Status: managerial execution contract. This document authorizes no
experiment, pilot, beacon query, retained timing, protocol activation, or
scientific claim. It does not amend a frozen or prospective protocol. Every
requirement below that is absent from an effective protocol is a
**prospective activation condition**: it must be put in a numbered, reviewed,
committed, externally timestamped protocol or addendum before the
corresponding result is generated or inspected.

This document supersedes v3 as a planning artifact. V3 remains only as an
audit record of the dependency errors corrected here.

## Decision and claim boundary

The paper to earn is:

> A translation-validated compiler candidate for recurring irregular
> micro-multicast on a wafer-scale mesh that jointly chooses terminal trees,
> heterogeneous co-packs, and causal epochs under WSE route, queue, color,
> task, link, memory, and lifetime constraints.

Persistent QEq is the flagship scientific workload. Repeated sparse SpMV is
the primary generality workload. QEq, Krylov iteration, warm starts,
chemistry, generic WSE compilation, and generated CSL are not novelty claims
by themselves.

Use `translation-validated compiler candidate`, not `certifying compiler`,
until a separately reviewed checker TCB and certificate/proof gate supports
stronger language. Fabric Simulator evidence never implies physical WSE-3
throughput, energy, or speedup.

## Dependency graph

```text
G0 immutable baseline and offline replay
 |
 +--> B0 generic-backend conformance --> B1 separate simulator-timing protocol
 |
 +--> S0 A1.2 protocol activation --> S1 counted repair and registered matrix
 |
 +--> C0 chemistry provenance/tools --> C1 disjoint transduction cohorts
 |
 +--> E0 E1 operational freeze --> E1 beacon/exact-reference branch
 |
 +--> H0 physical-access request

B0 + B1 + S1 + C1
          |
          v
D0a full-A2 development, all controls, arity-4/8 bridge, and method freeze
          |
          v
D0b validation-only primary-control selection and final freeze
          |
          v
T0 objective-to-Fabric-Simulator-cycle transduction
          |
          v
A0 held-out A2
          |
          v
P0 held-out persistent QEq plus repeated sparse SpMV
          |
          +--> F0 simulator-only paper freeze
          |
          +--> H1 optional physical WSE-3 branch --> hardware-enhanced freeze

E1 joins S1 only for an E1/A1.2 blind-quality claim. It must not delay the
backend kill test, D0, or a paper that explicitly omits that claim.
```

B0, S0/S1, C0/C1, E0/E1, and H0 start in parallel after G0. Chemistry
provenance, acquisition tooling, and partition construction may run early;
compiler-generated chemistry performance may not run before T0 and A0 pass.
H1 is optional and never blocks F0.

## Planning ledger

Person-day ranges are capacity estimates, not scientific deadlines. The owner
must replace every placeholder before the lane starts.

| Lane | Accountable owner | Estimate | Required exit artifact | Kill/advance decision |
| --- | --- | ---: | --- | --- |
| G0 | `[OWNER-G0]` | 3--5 | baseline tag, receipt, inclusion/exclusion inventory, offline replay receipt | no activation or confirmatory work without pass |
| B0 | `[OWNER-BACKEND]` | 8--12 | generic line/branch/congestion/CHO105 conformance archive | failure removes compiler-execution claim |
| B1 | `[OWNER-MEASURE]` | 3--5 | separate simulator-timing protocol and parity archive | failure removes generated-backend performance claim |
| S0/S1 | `[OWNER-SCALING]` | 10--15 | activation receipts, counted matrix, failure ledger | failure removes finite-scalability language |
| C0/C1 | `[OWNER-CHEM]` | 8--12 | source/operator review and sealed disjoint partitions | failure removes chemistry-derived transduction |
| E0/E1 | `[OWNER-EXACT]` | 8--15 plus frozen solver envelope | operational index, beacon evidence, exact records | failure removes confirmatory E1 claim |
| H0 | `[OWNER-ACCESS]` | 1--2 | submitted bounded access request | no effect on simulator-only paper |
| D0a | `[OWNER-A2]` | 20--30 | development evidence, adapters, budgets, frozen method closure | failure removes joint-compiler claim |
| D0b | `[OWNER-A2-VALIDATION]` | 3--5 | validation-only control-selection receipt and final A2 closure | no method change after validation |
| T0 | `[OWNER-DEVICE]` | 5--8 | transduction receipt | failure keeps held-out A2 closed |
| A0 | `[OWNER-A2-EVAL]` | 5--8 | held-out abstract evidence | failure refutes or narrows joint claim |
| P0 | `[OWNER-PERSIST]` | 12--20 | QEq/SpMV simulator archive | failure removes persistent-value claim |
| H1 | `[OWNER-HARDWARE]` | 5--10 excluding queue wait | preregistered physical archive | optional; failure cannot rewrite simulator evidence |
| F0 | `[OWNER-PAPER]` | 10--15 | claim ledger, figures, artifact replay, frozen manuscript | submit only claims whose gates passed |

The live claim ledger must bind each claim to its owner, source closure,
protocol digest, expected figure/table, metric domain, current status, and
kill decision.

## G0: immutable baseline and offline replay

Immediate owner inputs:

1. real Git author name and email;
2. project license and redistribution decisions;
3. public/private remote or other immutable timestamp destination;
4. PI, institution, country, and contact for WSE-3 access;
5. accountable names and available person-days for every planning-ledger row;
   and
6. publication/replay decisions for SDK-EULA and chemistry-restricted bytes.

Exit conditions:

- resolve every `THIRD_PARTY.json` release blocker;
- inventory tracked, ignored, external, generated, SDK-EULA, chemistry,
  credential, key, hostname, and absolute-path material;
- run focused, full, Ruff, and Ubuntu no-skip symlink lanes;
- create the initial commit, annotated tag, and externally verifiable
  timestamp receipt;
- verify dependency locks from a clean machine with no network fallback;
- provide a public offline replay path for canonical inputs, checkers,
  manifests, compiler/resource receipts, traces, and every claimed table even
  when SDK or chemistry bytes cannot be redistributed; and
- bind every later result to the commit, tag, protocol hashes, environment,
  implementation closure, and receipt.

Failure permits development-only engineering, never authoritative evidence.

## Lane B: generic backend

### B0: conformance before timing

The disabled Python supervisor, v2 fact importer, and development TCB snapshot
are now checked in under `experiments/016_generic_csl_backend/`. They remain
non-authorizing and do not prove Linux isolation. Current entry blockers are
G0, an Ubuntu zero-skip result, immutable source/SDK custody, a reviewed
external isolation launcher with fd-pinned execution, a disposable-host
qualification receipt, per-run kernel attestation, and the complete reviewed
executable/helper closure. The static profile, qualification receipt, and
per-run attestation are separate proofs; the current v1 Boolean contract is
not runtime evidence. See
`docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md` and
`experiments/016_generic_csl_backend/B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md`.
The exact unqualified v2 parser/contract, disabled native C17 skeleton, and
16-node Ubuntu unit contract now exist in source with every operation gate
false. They prove no kernel containment; the actual Ubuntu zero-skip run and
disposable-host qualification remain entry blockers. Do not invoke the first
real Experiment016 compile before all of those gates.
The first compile is nonpromotable observation input; freeze its exact real
compiler/helper schemas in a new committed and timestamped checker state
before any qualifying two-fresh-compile flow.

Qualify one descriptor engine in this order:

1. fresh line compile, compiler-fact freeze, pristine audit, initial
   materialization, lineage audit, zero-delta verification materialization,
   untimed poison-line transaction, and final zero-delta audit;
2. repeat from a second fresh compile;
3. extend the same engine and receipt path to branch, packed/congested, and
   CHO105 fixtures without per-fixture programs; and
4. retain exact outputs, status transitions, traces, RPC IDs,
   route/queue/task facts, resource reports, bounded raw streams, and negative
   mutations.

Before B0 activation, freeze a checker TCB manifest, dependency graph,
prohibited imports, executable-source-size report, and independently
reconstructed facts. Mutation tests must cover receipt, tree, physical
placement, rank mapping, route, color, queue, task, ownership, descriptor,
payload, memory lifetime, barrier, terminal write, completion, symbol, and
program immutability. A shared helper cannot be the sole authority for a fact
it helps construct.

The currently disabled parser/supervisor must also close every independent
red-team blocker before production can be enabled:

- symbol range/section/executable binding and task-claim boundaries;
- PT_LOAD-aware local-memory high-water accounting;
- contradictory compiler stdout and route-success spoofing;
- exact compile-tree inventory, version, helper, and source/generated lineage;
- parent/child request-hash and nonce response binding;
- descendant-safe total deadlines and output-cap termination;
- Apptainer bind-grammar path safety;
- inode-pinned/no-follow campaign and request custody;
- an exact runnable and mounted child invocation; and
- private state-machine, strict-JSON, one-shot request, and replay invariants.

B0 is untimed functional conformance. Every fixture must pass exact readback
and worst-PE resource accounting. B0 failure removes generic CSL execution
language.

### B1: separate Fabric Simulator timing

No cycle comparison enters B0. Before B1, prospectively freeze:

- identical schedules, rectangles, payloads, mappings, compiler flags,
  completion semantics, and timed boundaries for generated and hand-written
  arms;
- cold-reset repetition and byte-repeatability rules;
- an SDK-competent independent audit of the hand-written controls;
- fixture-wise, not pooled, parity for line, branch, congestion, and CHO105;
  and
- worst-active-PE thresholds for bytes, instructions, routes, colors, queues,
  tasks, descriptors, and stack/heap.

The planned parity target is generated `fabric_simulator_cycles` no more than
10 percent above the hand-written implementation on every frozen fixture.
Because this target is not part of the frozen untimed B0 protocol, it is a
prospective B1 activation condition. It measures backend overhead on an
identical schedule, not schedule quality.

## Lane S: A1.2 activation and counted repair

### S0: activation

Before the first matching-v2 implementation commit:

- independently review the normative matching-v2 and measurement JSON;
- commit their validators, reviewed inputs, and baseline source state;
- obtain an independently verifiable external timestamp; and
- publish separate activation manifests.

Do not edit the sealed Experiment013/A1.1 closure.

### S1: operational measurement and repair

Implement checked-u128 accounting, all 20 event counters, phase
reconciliation, eight simultaneous structural peaks, the concrete structural
registry, canonical JSONL, teardown invariants, the active-link/index repairs,
stagewise maximum-cardinality matching-v2, independent capacity replay, the
two-policy/five-horizon portfolio, registered generators, supervisor, and
failure ledger.

The following red-team requirement is not silently added to the frozen parent
aggregate. Before activation it must be encoded in a numbered prospective
addendum:

- exact dominant-loop subaggregates for preparation, ready/index, deadline,
  packing, matching, greedy admission, and verifier work;
- a gate for every registered structural record class, in addition to the
  simultaneous aggregate peak;
- raw counter vectors, phase totals, normalized counts, component sizes, and
  all adjacent exponents;
- matching-only work and matching node-plus-edge peak on the growing
  single-component family; and
- explicit confirmation that no growing loop lacks an injective counter.

The addendum must say exactly which adjacent ratios are gated. Deterministic
work has no “warm-up”; host-time warm-ups remain diagnostic only.

Retained parent/matching gates include 100 percent independent verification,
hash-seed and registered-permutation byte equality, zero
fallback/truncation, 50/50 development epoch matches, M4 at no more than 19
epochs and 1,010 batches, and every prospectively enumerated post-first-pair
implied-doubling gate at most 2.5. Timeout, OOM, overflow, residue, ledger
mismatch, or verifier rejection fails the case and incident ratios.

## Lane C: early disjoint chemistry and transduction cohorts

C0 may acquire and validate data, but may not inspect validation,
transduction, or blind outcomes. Before acquisition, prospectively freeze:

- immutable LAMMPS release/commit, QEq style, matrix-free setting, neighbor
  convention, tolerance, iteration cap, units, force field, source README,
  thermodynamic protocol, frame cadence, and artifact hashes;
- net-neutral QEq groups unless a separately validated nonzero-charge
  formulation exists;
- acquisition failure when any periodic dimension is not strictly larger
  than the frozen QEq/ReaxFF nonbonded cutoff;
- independent reconstruction of S and T operator actions, both right-hand
  sides, total charge, and canonical demand graphs;
- force-field/system/condition sign-off by a chemistry-domain reviewer; and
- exact regimes for which force and trajectory/dynamics checks are mandatory.

Partition whole parent systems before outcomes into development/tuning,
transduction audit, validation/control selection, held-out A2, and persistent
chemistry. Frames, replicas, pilot continuations, and seeds from one parent
group never cross partitions. T0 needs at least eight independent
chemistry-derived groups and eight independent adversarial groups. Persistent
inference needs at least eight independent groups per chemistry regime or a
larger count selected by a development-only power calculation.

## Lane E: urgent E1 prospective branch

This lane preserves the existing prospective opportunity; it does not query a
beacon or run a solver under this managerial plan.

The implementation architecture is documented as a planning artifact in
`E1_DUAL_VERIFIER_IMPLEMENTATION_DESIGN_2026-07-26.md`. Official NISTIR,
Beacon 2.0, and XSD sources disagree on signed-byte details, so a
content-addressed historical known-answer wire-profile freeze is a hard
precondition. Agreement between two verifiers that share an undocumented
interpretation is not sufficient.

By `2026-08-09T23:59:59Z`, E0 must:

1. choose exact-execution limits using development/synthetic calibration only;
2. freeze the limits, calibration evidence, two disjoint NIST verifier source
   closures, evidence contract, operational index, and dual-evidence wrapper;
3. commit/tag with the real author identity; and
4. obtain and independently audit an external timestamp.

Only then may E1 retrieve and independently verify the first eligible NIST
pulse at or after `2026-08-10T00:00:00Z`, derive the registered root, and
generate the cohort. All 80 intended-feasible blind cases must complete
minimum-epoch solve, minimum-batch solve at that epoch, canonicalization, zero
gap, exact integer replay, and independent verification; no cap, timeout,
OOM, replacement, resampling, or denominator relaxation is allowed.

The A1.2 blind-quality claim additionally requires 100 percent schedule
verification, epoch optimum on at least 95 percent, no result above `E* + 1`,
and the frozen median/p95 batch-gap limits. Separately run the one bounded M4
`E=19` solve under the frozen 12-hour and 80-GiB caps and report its incumbent,
certified bound, gap, and cap reason. Never call 962 optimal or near-optimal
without the frozen certificate condition.

## Lane H0: physical-access preparation

Submit a bounded calibration-first request after G0. Access preparation,
security review, and publication approval run in parallel. They do not
authorize retained hardware timing and do not block F0.

## D0a: full-A2 development and method freeze

D0a starts only after B0, B1, S1, and C1 provide trustworthy substrates. It
is development-only.

Begin with the frozen Experiment017 v2 development design:

1. implement content-addressed workload construction and independent
   feasibility reconstruction;
2. run its 96 calibration plans only to freeze common wall, memory,
   verifier-call, and candidate budgets;
3. freeze fresh-process AB/BA execution and the complete attempt ledger;
4. construct exhaustive single/pair labels for all 192 oracle bases and their
   192 linked metamorphic children; and
5. execute the 192 capped scaling plans without opening validation or held-out
   A2.

The critical-pair selector advances only with 100 percent oracle/certificate
reconstruction and deterministic replay, strict pair advantage in at least
10 percent of oracle cases, essential pairs in at least 5 percent, width-eight
endpoint recall at least 80 percent on strict-pair and 70 percent on
essential-pair cases, budget-eight full-identity recall at least 10 percentage
points above the better ordering control, positive matched-work A2 net win at
two or more counter tiers, long-budget A2 loss rate at most 5 percent, and
64-to-128 selector-time/peak-RSS ratios at most 2.5/2.2.

Implement and independently verify move arities 1, 2, 4, and 8. Because the
current critical-pair study validates only arities 1 and 2, freeze and pass a
development-only arity-4/8 bridge covering enumeration completeness,
deduplication, nested neighborhoods, budgets, traces, metamorphic behavior,
strict descent, and failure handling before those arities enter A0.

Freeze the complete well-founded objective tuple, candidate order,
neighborhood order, visited-state rule, every attempted move and rejection,
stop budgets, and all eight tree/packing/scheduling factorial cells.

Every scalable arm receives equal wall time and memory on one isolated host.
Record CPU, verifier calls, tree candidates, complete schedules, solver
queries, and persistent state. Charge all arm-specific transforms, caches,
warm starts, failed candidates, and A2 construction of its A1.2 incumbent.
Timeout returns the best independently verified incumbent; missing incumbents
fail symmetrically.

Mandatory adapted controls are:

- fixed-tree A1.2 and the full factorial pairwise ablations;
- XY, YX, shortest-path-union, and SFC;
- Haeupler-style congestion/dilation scheduling;
- Sun-style precedence-safe batching/pricing/repair;
- Zhuang-style multicast, load-balance, and ordering decomposition;
- Kapre/DeHon-style placement, fanout routing, and synchronization;
- Luczynski-style SFC decomposition and communication modeling;
- SpaDA/manual explicit-stream lowering boundary;
- Santos-style square-neighborhood exchange;
- exact unicast and streamed sparse transport where legal; and
- the strongest expressible collective-synthesis arm, explicitly auditing
  HeteCCL/PCCL/TACCL-like encodings.

An inexpressible control emits a retained, independently reviewed,
fail-closed unsupported record. Unsupported WSE constraints may not be
silently removed.

Freeze all methods, adapters, partitions, numeric budgets, source closures,
statistics, and evidence schemas before opening D0b.

## D0b: validation-only control selection and final freeze

Open validation groups only after the D0a method-freeze receipt exists. Run
only the frozen arms, budgets, statistics, and failure rules. Select one
coherent primary control on validation groups and define one coherent control
per whole parent group for the conservative held-out envelope; per-case oracle
selection and schedule splicing are forbidden.

No method, adapter, candidate family, budget, stopping rule, preprocessing
path, or analysis may change after validation is opened. Bind the selected
primary control, the complete envelope roster, every validation attempt, and
the unchanged D0a closure in an independently reviewed receipt before T0.

## T0: objective-to-Fabric-Simulator-cycle transduction

T0 requires the frozen full A2 configuration from D0a, the
validation-selected primary control and final receipt from D0b, the generic
engine and timing contract from B0/B1, and the disjoint C1 audit partition.
Only verified descriptor/program and arena inputs may differ.

Retain the frozen transduction gates for both chemistry-derived and
adversarial families: point epoch-sign/`fabric_simulator_cycles`-sign
concordance at least 0.80, whole-group bootstrap lower 95 percent endpoint at
least 0.60, complete paired coverage, and geometric-mean complete-cycle ratio
below 1.

Passing supports only the registered arm-level direction on this engine. It
does not prove that every component of the five-field lexicographic objective
is a device-performance surrogate. Before activation, either prospectively
define zero-epoch and secondary-component semantics in the transduction
protocol or retain the narrower claim above. Failure spends the partition and
keeps A0 closed.

## A0: held-out A2

All gates below are conjunctive and normative; a v4 summary cannot replace the
effective machine-readable protocol:

- both co-primary whole-group bootstrap upper log-ratio endpoints are
  strictly below zero: against the validation-selected coherent control and
  against the coherent per-group control envelope;
- chemistry-derived and adversarial point ratios are at most 0.95 and 0.90;
- full `TPS` beats the best coherent `TP`, `TS`, or `PS` pairwise ablation
  under the same upper-bound rule;
- in each family, all 50 exact-quality cases complete with median normalized
  gap at most 0.10 and nearest-rank p95 at most 0.20;
- median eligible gap recovery is at least the exact rational `1/3`;
  zero-room cases remain counted, an empty eligible set fails, and scores are
  unclamped;
- at least two prospectively registered adversarial grammars exist and mean
  log ratio remains strictly negative after leaving out each grammar in turn;
  and
- no failed or missing verified incumbent is dropped, imputed, replaced, or
  converted to infeasibility.

All currently null cohort counts, manifests, adapters, budgets, host
isolation, seeds/restarts, and executable analysis fields must be closed and
independently reviewed before activation. A tie kills the joint-compiler
claim.

## P0: held-out persistent QEq and SpMV

After A0, freeze and run source-exact stable, moderate-churn, and reactive QEq
regimes plus repeated sparse SpMV through the same backend. Compare rebuild,
patch, reuse, upload, switching, and strongest compile-legal controls without
future-frame information. Execute complete dual-RHS QEq, including
convergence checks, charge construction, compute, and communication.

Primary chemistry inference:

- 100 percent paired numerical acceptance is required for the primary
  performance estimand; any differential convergence or numerical failure
  fails it and remains in an intention-to-treat sensitivity;
- whole parent group is the sampling unit, all three regimes remain visible,
  and the primary analysis uses a prospectively frozen whole-group bootstrap;
- regime claims use multiplicity control, including Holm adjustment across
  the three regimes;
- the complete-QEq `fabric_simulator_cycles` ratio is at most 0.80 in at least
  two regimes and the pooled upper 95 percent group-bootstrap bound is below
  1;
- device-side descriptor switching and synchronization are included in
  `fabric_simulator_cycles`;
- host compile and verification are reported in `host_compile_seconds` and
  `host_verify_seconds`, never added to simulator cycles;
- cold start, frozen online amortization window, break-even, warm, and
  steady-state results are all reported; and
- repeated sparse SpMV improves `fabric_simulator_cycles` by at least
  10 percent under its preregistered group-level gate.

Residual, total charge, charge vector, both right-hand-side solves, KKT,
energy, and all prospectively required force/dynamics gates must pass. A
stronger compile-legal control or failed persistent mechanism narrows the
claim; chemistry breadth cannot rescue A0.

## F0: simulator-only paper freeze

F0 may proceed without physical access when B0/B1, A0, and P0 pass. Every
title, abstract, table, figure, and conclusion must say WSE-targeting,
compiler-generated CSL, or Fabric Simulator as appropriate. Omit hardware
throughput, physical speedup, energy, and device-generalization claims.

Freeze manuscript, claim ledger, figure/table schemas including failure rows,
source closure, artifact replay, and negative results at least six weeks
before the selected venue deadline.

## H1: optional physical WSE-3 branch

Before retained timing, reconcile the simulator-to-hardware protocol and
hardware preregistration into one reviewed, hashed final protocol. It must:

- use disjoint non-retained calibration and retained hardware groups;
- name the strongest physical control and preserve matched scientific inputs,
  stopping policy, mapping inputs, and timing domains;
- freeze hardware binaries only after portability qualification and record
  every target-specific deviation;
- define the flagship test as geometric-mean complete-QEq speedup at least
  1.25 plus the final arm faster than control on at least 80 percent of larger
  retained workload/size pairs, not 1.25x on each such pair;
- freeze model-error and rank gates consistently; the current reconciliation
  target is median absolute percentage error at most 15 percent and Spearman
  rank correlation at least 0.90;
- report raw and any calibration-corrected blind error, sign concordance,
  crossovers, distributions, and every retained session; and
- keep device cycles, loaded-kernel wall time, end-to-end wall time, energy,
  and power as distinct endpoints.

No post-retained-hardware calibration may support a confirmatory claim
without a new held-out campaign. H1 failure cannot rewrite F0 evidence.

## Evidence-domain vocabulary

Never publish an unqualified “cycles,” “time,” or “speedup.” Use:

- `abstract_epochs` and `abstract_batches` for CMPS;
- `fabric_simulator_cycles` for simulator device-cycle counters;
- `simulator_host_wall_seconds` only as diagnostic host execution time;
- `physical_device_cycles` for a physical device counter;
- `loaded_kernel_wall_seconds` for loaded-program elapsed time;
- `end_to_end_wall_seconds` for application elapsed time;
- `host_compile_seconds` and `host_verify_seconds` for host work; and
- an explicitly bounded physical interval for energy or sampled power.

## Venue routing

- **IPDPS 2027:** default no-go. The 2026-09-07 internal gate may flip only if
  B0/B1, S1, D0a, D0b, T0, A0, and credible two-regime P0 evidence
  already exist. No gate may be weakened or overlapped to meet the
  abstract/paper dates.
- **ICS 2027:** primary fit. Begin official-page monitoring now; set the
  six-week evidence freeze when the official deadline is posted.
- **ISC 2027:** provisional HPC fallback. Do not treat a stale or duplicate
  date row as authoritative; record the official URL and check date.
- **SC27:** hardware-dependent stretch only after broad H1 and end-to-end
  scientific evidence.
- **SPAA 2027 Cycle 2:** only if a standalone theorem, bound, or formal
  algorithmic result survives; an empirical heuristic is insufficient.

Record official venue checks weekly from now. Venue pressure never converts
development, simulator, incomplete, or failed evidence into another domain.

## Immediate non-experimental actions

1. Obtain all six G0 owner inputs and fill every owner placeholder.
2. Close release blockers and perform the offline clean-replay audit.
3. Review and activate matching-v2, the measurement addendum, and the new
   prospective dominant-loop/structure addendum before implementation.
4. Complete the E0 operational freeze before `2026-08-09T23:59:59Z` without
   querying the future beacon.
5. Run source review and tooling work for C0 without opening protected
   outcomes.
6. Run B0's reviewed 16-node source-only Ubuntu lane with zero skips, then
   after G0 inspect the exact host closure and qualify containment on a
   disposable host with an inert probe; do not invoke or time the compiler.
7. Submit H0 after the owner supplies the access identity.
8. Build the claim ledger and venue monitor.

No experiment, simulator timing, beacon query, held-out generation, or device
run is authorized by this document.
