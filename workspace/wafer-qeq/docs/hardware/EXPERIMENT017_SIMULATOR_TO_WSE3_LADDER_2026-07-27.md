# Experiment 017 simulator-to-WSE-3 validation ladder

**Dated:** 2026-07-27  
**Status:** prospective execution plan; not a preregistration and not evidence  
**Scope:** WaferQEq primary-sham scheduling, matched controls, chemistry
qualification, generic CSL lowering, Fabric Simulator, and physical WSE-3

## Executive decision

Experiment 017 has passed local gate **E17-L0** but has not passed
**E17-L1**. Campaign A contains exactly eight append-only terminal sentinel
shards at ordinals `0, 1, 78, 79, 146, 147, 204, 205`; 552 of its 560 cells
remain unexecuted. Campaign B is absent. The causal follow-up protocol records
that the sentinel outcome values were not inspected before that protocol was
frozen. No Experiment 017 CSL image has been generated, compiled, audited, or
run in Fabric Simulator or on physical WSE-3.

The prospective compiler-cohort base freeze is now complete and independently
verified. It contains 490 base records: 292 current-plan members, 192
restricted fixed-state topology representatives, and 6 exact zero-edge/
local-only controls. This closes only the pre-outcome membership prerequisite;
E17-L4 source generation and every compiler/runtime gate remain pending.
The eight sentinel shards were produced while unrelated pytest PID `29784`
overlapped the local lifecycle interval. The unrelated process was observed at
`2026-07-27T17:40:30` Europe/Istanbul; the sentinel lifecycle ran from
`2026-07-27T17:41:44` through `2026-07-27T17:41:57`. Therefore:

- the shards and their exact simulator scientific counters remain eligible
  only under the current local-development, non-evidence policy;
- their administrative wall time, throughput, and any derived wall-time
  comparison are permanently ineligible;
- this run must never be described as uncontended; and
- the shards must be preserved rather than deleted, replaced, or retrofitted
  into the new same-source paired causal campaign.

Repository-wide **global G0** remains unresolved: project license, authorship,
commit/tag, remote, and external custody are not closed. Global G0 and the
Experiment 016 B0 Linux runbook are hard prerequisites to even the
non-promotable E17-L5 observation compile. A zero-exit observation compile
cannot promote itself into qualifying compiler, simulator, or device evidence.

The hard dependency chain is:

```text
retain the eight shards and permanently exclude their wall time
  -> freeze the prospective compiler cohort before any more L1/L2 outcomes
  -> complete local Campaign A, Campaign B, replay, and causal controls
  -> complete structural and source-conformance gates
  -> close global G0 and backend execution authority
  -> run the non-promotable observation compile
  -> run independently audited qualifying compiles
  -> pass authenticated timer-free Fabric correctness
  -> run retained Fabric cycles and chemistry/null campaigns
  -> pass target-side untimed physical qualification (L10a)
  -> run disjoint non-retained physical calibration (L10b)
  -> freeze, externally timestamp, and blind-custody the physical analysis
  -> run the retained physical WSE-3 cohort
  -> independently regenerate and seal
```

No later gate may repair, substitute for, or retroactively promote a failed
earlier gate.

## Gate and claim matrix

| Gate | Required artifact or execution | Pass condition | Claim unlocked | Claims still forbidden |
|---|---|---|---|---|
| E17-L0 | Outcome-free portfolio, analysis, custody, failure policy, and exact campaign plan | Every digest and independent verifier reproduces; the eight later sentinel shards are separately disclosed | A prospective local experiment was specified | Optimizer outcome, compiler, simulator, chemistry, WSE |
| E17-L1 | Local 560-cell Campaign A plus distinct 560-cell Campaign B | Both matrices complete; every shard certifies; exact canonical replay has zero mismatches; caps/failures fully retained | Deterministic behavior of the configured local candidate-neighborhood implementation | Global optimality, mechanism causality, CSL/Fabric/WSE |
| E17-L2 | Exact S restricted fixed-state, M masked main-versus-sham, and L legacy-only augmentation protocols | S=1,120, M=1,120, L=560, and the separately rerun matched sham-enabled 560-cell denominator are complete; registered contrasts and all failures are reported | Only the finite local mechanism, masked intervention, and augmentation claims whose gates pass | Chemistry prevalence, compiler, simulator, hardware |
| E17-L3 | Synthetic structural lowering of every certified E17-L1/E17-L2 schedule | Device construction and independent structural verification pass on the full named denominator; failures are retained | Structural representability in the synthetic DeviceSchedule contract | CSL syntax, compiler acceptance, image legality, runtime |
| E17-L4 | Prospective compiler-cohort manifest plus one descriptor engine for frozen line, branch, and congested fixtures | The pre-outcome base cohort is externally sealed; additive failures never remove a member; one engine and ABI cover every fixture | Source-generation conformance for the named fixtures | Compiler acceptance or executable image |
| E17-L5 | Global-G0- and B0-gated non-promotable observation compile in a fresh isolated Linux root | Global G0 passes; B0 has zero skipped requirements; exact SDK/container/helper/source closure and bounded complete output tree are retained | Facts about the observed compiler interface only | Qualifying compile or simulator launch |
| E17-L6 | Trusted compile-tree/compiler-fact audit from two fresh roots | Independent checker authenticates symbols, routes, placement, PT_LOAD-aware memory, and all applicable resource capacities; byte-identical semantic bindings reproduce; every applicable capacity has at least 30% headroom | SDK/WSE-3 compilation and audited image/resource feasibility for named fixtures | Runtime correctness, cycles, physical performance |
| E17-L7 | Authenticated timer-free Fabric Simulator qualification | One-shot launch authority, genuine runtime adapter, immutable input/program readback, poison/status/trace causality, claim-critical device readback, negative mutations, and whole-process-tree cleanup all pass | Functional correctness and communication behavior on WSE-3 Fabric Simulator | Performance, physical WSE-3, CPU/GPU speedup |
| E17-L8 | Retained Fabric Simulator cycle campaign | Frozen binaries; fresh processes; fixed counterbalanced order; exact cycle interval; deterministic repeats; no host-wall substitution | Simulator-cycle cost and relative simulator-cycle comparisons | Physical runtime, throughput, energy, full-wafer scaling |
| E17-L9 | Real-chemistry and null simulator campaign | At least three redistribution-qualified chemistry families, held-out frames, physical-system qualification, matched mappings, and all null/control arms pass | Chemistry relevance and simulator behavior on the evaluated finite cohort | General chemistry coverage or physical WSE performance |
| E17-L10 | Ordered physical substages E17-L10a then E17-L10b | L10a qualifies every prospective retained target arm/case without timing; only then L10b fixes timing/session/environment rules on a disjoint non-retained cohort | A sealed physical campaign may be frozen | Retained hardware inference |
| E17-L11 | Blind retained counterbalanced physical WSE-3 cohort | Every frozen complete paired block is retained; correctness, denominator, primary speed, model, multiplicity, and blind-release rules are evaluated exactly as frozen | Physical WSE-3 claims allowed by the passed endpoints | Any endpoint not directly measured |
| E17-L12 | Independent regeneration and archive seal | Fresh process regenerates byte-identical result; complete manifest, source/data/binary receipts, deviations, and corrections are retained | Reproducible artifact claim within the disclosed trust boundary | Cryptographic authorship unless externally signed/timestamped |

## Live Campaign A custody and concurrency disposition

The Campaign A lifecycle root is
`diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1`.
The string
`e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00`
is `context_bindings.dry_plan_sha256`; it is not the raw SHA-256 of a plan
file.

The append-only lifecycle bindings are:

| File | File SHA-256 | Inner record SHA-256 |
|---|---|---|
| `lifecycle/preflight.json` | `80ab8ff32e6fce76ad7e431bbf523b15f974909d025cbe5200b187f3b19c6802` | `231fe2047dd9b0957ccf95c416ffdec344dcaffc552e3df5c21761ea08ccadb9` |
| `lifecycle/invocation-000000-start.json` | `5ed0b8cdf3c9fdbd0399a02dd0fc635d6d3f12958360d11ea59b4f345c62970e` | `345ce60ae582404fe1ffec8766d7366950a278eb6d55057fa65ac49927def74b` |
| `lifecycle/invocation-000000-completion.json` | `006eaf01d531cd52180c034e8334eb3fffa75ae477bb3766386d9fa50c28f357` | `9dc49329b3262bb0d0dbf26c02807b826110bb3a787797c4b93fad3db18f933f` |

The exact retained shard inventory is:

| Ordinal | File | File bytes | File SHA-256 |
|---:|---|---:|---|
| 0 | `shards/outcome-0000.json` | 71,542 | `8fc676eadbbc4935b47be185cd1edd933142667a79281ac3e53a480b0bb3a947` |
| 1 | `shards/outcome-0001.json` | 84,402 | `82a458c1145aa36a584172f077ba841fa0a6724d0a303ca82ad3c5bd03e7edd7` |
| 78 | `shards/outcome-0078.json` | 96,459 | `b6323c5451718c33a2abfe74c1922d57f366d601dbd2c6f5cef03d5f14939be5` |
| 79 | `shards/outcome-0079.json` | 150,025 | `c6975cd5b592e3f214ad4eba568ef05dce399aa9b7acb6730ee1201c2ed6dab8` |
| 146 | `shards/outcome-0146.json` | 63,644 | `728498167684c4b18876d3128c0f39245b0b75bfd71e8a4807c6916d75b14f49` |
| 147 | `shards/outcome-0147.json` | 104,803 | `deeae63c73e81643f0166b062173d33e97d4a16716ffc909f66e8d63ac3a678d` |
| 204 | `shards/outcome-0204.json` | 136,906 | `4404221804d5f24c1fb051681e02a017b330ad874dc674805dfdeb1f3ac2e0d9` |
| 205 | `shards/outcome-0205.json` | 193,518 | `98de55d7f44256f5ad067c7dd2f1009ae5738671b308afc16a1857a373d3eebc` |

No other Campaign A terminal shard and no Campaign B root is claimed. The
future causal S/M/L campaigns require a newly frozen combined source and runner
closure; these eight old treatment shards are not eligible for the future
same-source paired causal claim.

## Frozen local bridge into CSL

### Local Campaign A, Campaign B, and causal follow-up

- Campaign A must keep the append-only lifecycle root above.
- The combined compiler-cohort and zero-edge verification receipts are green;
  the 552 unexecuted cells are now eligible under this prerequisite to resume
  through the existing bounded append-only lifecycle. They have not run yet.
- Campaign B must use a different fresh root with the identical plan, source,
  solver, and runtime closure.
- The replay comparator must require all 560 exact filenames and report every
  byte, record, objective, stop, cap, stage, and endpoint mismatch.
- A single terminal shard per cell is matrix custody, not deterministic replay.
- Candidate-solve and descent caps remain censoring, never local optima.

The stable causal follow-up protocol is
`primary_sham_causal_followup_protocol_v1.json`, file SHA-256
`709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203`.
It freezes three non-poolable designs:

1. S: 1,120 restricted fixed-state cells.
2. M: 1,120 masked main-versus-sham cells; this is required for any
   production-optimizer main-versus-sham claim.
3. L: 560 new legacy-only cells plus a same-closure rerun of the matched 560
   sham-enabled cells.

The prespecified batch interaction predictions are:

```text
restricted sham interaction = -2a
restricted main interaction = -(2a + c)
main-minus-sham interaction contrast = -c
```

The original 560 cells are a sham-enabled search over the complete legacy plus
explicit candidate neighborhood. They are neither a pure-sham matrix nor a
causal main-versus-sham comparison. Legacy-alias cells remain a separate
implementation-control stratum.

### Verified compiler-cohort base freeze

The outcome-free base-membership rule is now frozen and independently
verified. The exact closure is:

| Artifact | File bytes | File SHA-256 | Inner identity/status |
|---|---:|---|---|
| `compiler_cohort_freeze_v1.json` | 197,478 | `27ad7b115601184b55e33579f7177efdb88e0b14d9e024a0d27ad198c3ff845f` | freeze SHA-256 `19690a6855ddbdc773e0ad4576361e5a95dbfd3ff5197a2a800d981c8482b429` |
| `compiler_cohort_freeze_verification_v1.json` | 803 | `acbf2134aaafd2ec44582bc5f25c9b761af3e73a99fd9f53dab81069ee3e72c8` | `verified` |
| `zero_edge_local_only_control_manifest_v1.json` | 9,721 | `ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed` | manifest SHA-256 `14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74` |
| `zero_edge_local_only_control_verification_v1.json` | 611 | `3312eee91d45f81a232596a1ef48c116a13e110ec1a95fb416e0776e2631f77c` | `verified` |

The 490-record base is the ordered, non-deduplicated union of three
scientifically distinct sources:

1. 292 current sham-enabled plan records: the eight disclosed sentinels, the
   complete confirmatory core, and the complete exact legacy-alias negative
   control census;
2. 192 restricted fixed-state representatives: within the confirmatory core,
   the lowest source ordinal for every distinct ordered
   `(main_benchmark_fixed_tree_sha256, sham_fixed_tree_sha256)` topology key;
   and
3. 6 local-only records: the complete three-case by two-arm cross product from
   the independently verified zero-edge manifest.

The builder forbids outcome shards, aggregates, optimizer result fields,
compiler trees, and Fabric/physical timing. Membership is additive-only after
the base: every registered structural-lowering, compiler, Fabric-correctness,
or scientific-counterexample event must be appended in frozen source order;
no favorable metric may be queried, and no base member may be deleted or
replaced.

The incomplete preclosure draft remains transparently retained at
`diagnostics/experiment017-compiler-cohort-preclosure-draft-v1`, with draft
file SHA-256
`852b61e32315b0da3816f52663101a0ea105c8bf74cd153ff318aa91dd35a2bb`,
inner freeze SHA-256
`1ac4f232a269023a9db63428392e4c14ce6ba82868d4883cc66d16f3627540ed`,
and receipt file SHA-256
`ed174bf9e35e13920f44b7ff580a9cf76cd90da2e347c4b881b60241e1613b9a`.
No optimizer or causal outcome execution occurred between that incomplete draft
and the verified closure.

The exact zero-edge/local-only base closure is satisfied, and the combined
verification is green. Therefore the remaining 552 Campaign A cells may
resume under the existing append-only lifecycle. This does not pass E17-L4:
the common descriptor-engine source generation is still pending, no Experiment
017 compiler has run, and all additive failure/counterexample records remain
mandatory when those later denominators exist.

The source engine must be common across line, branch, and congested schedules.
Fixture-specific source algorithms are not a generic backend.
### Gate namespace mapping

Repository-wide `global G0` is the immutable-baseline gate and is never the
same object as a source document's local `G0`.

| Source-local name | E17 ladder interpretation |
|---|---|
| outcome-analysis `G0` | E17-L0 |
| outcome-analysis `G1`, `G2` | E17-L1 |
| outcome-analysis `G3`, `G4` | E17-L2 |
| outcome-analysis `G5` | E17-L3 |
| causal protocol `G0` | E17-L0 custody only |
| causal protocol `G1` through `G9` | E17-L2, with each source-local subgate retained |
| causal protocol `G10` | applicable runtime/hardware barrier spanning E17-L7 through E17-L11 |

This mapping prevents a passed local custody gate from being mistaken for
global G0 or for any compiler/runtime gate.
## Global G0 and compiler/image qualification

### Hard authorization barrier

No E17-L5 observation compile may launch until:

1. every item in `docs/G0_IMMUTABLE_BASELINE_CHECKLIST.md` passes with
   independently checked receipts;
2. the Experiment 016 B0 executable-readiness/runbook is executed on Linux
   with zero skipped or caller-asserted requirements;
3. operator authority, the in-container SDK entrypoint, Apptainer executable,
   SIF/image, helper, runtime modules, and source closure are authenticated;
4. descriptor-relative containment, no-follow traversal, bounded output
   inventory, egress policy, cgroup/pidfd custody, and cleanup are proven; and
5. a fresh one-shot campaign root and cooperative compiler/simulator lock are
   established.

Development source generation remains allowed. Compiler invocation does not.

### Observation and qualifying compiles

The first real compile is discovery-only and permanently non-promotable even
if it exits zero. It establishes the real compiler-output layout needed to
freeze the independent checker.

Before a qualifying compile:

- the trusted checker is committed, externally timestamped, and isolated from
  producer imports;
- symbols, routes, PE placement, PT_LOAD memory, and resource facts are parsed
  from compiler artifacts rather than caller declarations;
- a retained negative-mutation corpus demonstrates rejection of every
  authorized fact when altered;
- two fresh roots reproduce the complete semantic image binding; and
- unknown warnings fail.

For each retained fixture, at least 30% of every available finite
compiler-reported or independently authenticated capacity must remain unused:
local memory, instruction storage, routes, colors, queues, task slots, DSRs,
descriptors, buffers, and any target-specific finite resource. A missing or
unauthenticated applicable capacity report fails E17-L6; local-memory headroom
alone is insufficient.

## Authenticated timer-free Fabric qualification

E17-L7 uses the genuine SDK runtime and disables timing-symbol copying. A
static contract boolean or Python replay is not runtime proof. Every arm/case
must:

1. receive a purpose-bound, non-serializable, one-shot launch authority
   produced by the independent compiler auditor; JSON or reconstructed Python
   objects are never launch authority;
2. authenticate the production runtime adapter, SDK constructor/module
   identities, audited image digest, exact RPC symbols, logical schedule,
   device schedule, inputs, routes, queues, and mapping;
3. use a fresh empty runtime directory, reject unexpected materialization, and
   prove a second lifecycle leaves generated-support bytes unchanged;
4. upload exact poison-initialized inputs and read back input/program bytes
   unchanged before and after execution;
5. prove fresh execution through launch/completion status transitions, poison
   replacement, ordered trace semantics, and claim-critical device output
   readback;
6. independently reconstruct ordered-f32 communication and sparse products,
   both fresh residuals, total charge, scaled KKT backward error, energy, and
   selected observables;
7. run negative mutations over image/tree identity, symbols, input bytes,
   route/queue facts, status, trace, readback, materialization, authority
   reuse, and cleanup; every mutation must fail closed; and
8. unconditionally stop the runtime and prove full process-tree cleanup with
   cgroup/pidfd custody and `populated 0`, including timeout/failure paths.

Required controls include local-only/zero-edge, payload permutation,
degree-preserving mapping shuffle, legacy alias, c1 negative feasibility, and
fixed-state critical-pair controls. A host replay cannot substitute for device
readback.

## Retained Fabric cycles and chemistry

At minimum compare the strongest SDK/global-collective baseline, current
legacy-main engine, explicit-sham-enabled engine, restricted fixed-state
controls, and frozen selected WaferQEq schedule. All arms use identical
scientific bits, precision, stopping policy, mapping inputs, and timed-region
boundaries.

Keep device cycles, loaded-kernel wall time, end-to-end application wall time,
simulator host wall time, and compile/materialization time separate. Only the
device cycle-counter interval around the frozen kernel is a simulator-cycle
endpoint; simulator host wall time is administrative.

Primary chemistry evidence requires redistribution-cleared, source-bound
families covering CHO hydrocarbon/combustion, aqueous or oxide chemistry, and
an energetic molecular family. Held-out periodic frames must have qualified
density/thermodynamic/stationarity checks and recomputed neighbor lists,
coefficients, and reference solutions. Byte replication is calibration only.

Required chemistry nulls include degree-preserving atom-to-PE shuffles,
demand/payload permutations, topology-ignorant collective and route-only
controls, size/degree-matched non-chemical graphs, cold/previous-frame/
extrapolated starts, and no-communication/local-only cases. Report motif
prevalence and communication share separately from performance.

## Physical WSE-3 retained design

### E17-L10a: target-side untimed qualification

Before any physical calibration or timing, bind the exact target/site, SDK,
firmware, clocks, usable fabric, source, binary, compiler tree, placement,
runtime, and deviations. On the physical target, every prospective retained
arm/case must pass:

- target-side compile and the full E17-L6 resource audit with at least 30%
  headroom for every applicable finite capacity;
- the authenticated one-shot runtime, poison, status, trace, immutable
  input/program, device-readback, mutation, and whole-tree-cleanup controls
  from E17-L7 with timing fields disabled or access-controlled;
- identical scientific input bits, precision, solver/preconditioner,
  tolerance, replacement interval, iteration cap, and stopping policy; and
- independent FP64 residual, charge, KKT, charge-vector, energy, and observable
  guardrails.

Failure of any prospective arm/case fails L10a. Repair requires a new campaign
root and complete requalification; a failed case cannot simply be removed.

### E17-L10b: disjoint non-retained calibration

Only after L10a passes may a cohort disjoint by chemistry case, frame, size,
and schedule from the retained finite set calibrate timer semantics, warmups,
pairing window, session count, environmental thresholds, and counterbalanced
ordering. Calibration outcomes are permanently ineligible for the retained
analysis. L10b fixes the rules; it may not select favorable retained cases,
arms, thresholds, or model features.

### Frozen finite population and speed estimand

Before retained outcomes, freeze a nonempty finite primary case set `K`.
Every member has `larger_case=true`. The primary arms are `C` (the strongest
qualified SDK/global-collective baseline) and `A` (the frozen model-selected
WaferQEq arm). The primary endpoint is loaded-kernel complete-QEq wall time,
not an inner iteration, microkernel, simulator-host time, or compile time.

For each case `k` and complete paired block `b`, define:

```text
d[k,b] = ln(t_C[k,b]) - ln(t_A[k,b])
S[k] = exp(median_b(d[k,b]))
S = exp(mean_k(ln(S[k])))
```

`A` is faster on case `k` only when `S[k] > 1`; ties are not faster. Cases are
equally weighted in `S`, regardless of atom count or number of blocks.

The target is exactly 30 valid complete paired blocks per case. A lower exact
denominator of 20 is allowed only if frozen, justified, and externally sealed
before retained timing. An interrupted, invalid, missing, nonfinite, or
guardrail-failing member invalidates its whole C/A block. There is no
single-arm salvage, imputation, result-based exclusion, or unscheduled
replacement. Fewer valid complete blocks than the frozen denominator fails
E17-L11.

### Confidence intervals and primary gates

Use exactly 100,000 stratified paired-block bootstrap replicates. Within every
case, resample complete paired blocks with replacement while keeping `K`
fixed; recompute all case and aggregate statistics. Use NumPy
`Generator(PCG64)` with a seed whose canonical bytes and SHA-256 are sealed
before retained outcomes. The 95% interval uses linear 2.5th and 97.5th
percentiles.

The primary speed gate passes only if all correctness guardrails pass and:

```text
S >= 1.25
lower 95% bootstrap confidence limit for S > 1.0
fraction of K with S[k] > 1 >= 0.80
```

`S >= 1.5` is a target, not a pass threshold.

### Frozen model population

Freeze one prediction before retained timing for every exact matched
`(case, arm)` cell in the model population. The observed value is that cell's
median loaded-kernel complete-QEq time over its valid blocks. Define:

```text
APE = abs(predicted_time / observed_time - 1)
MAPE = median over exact matched cells of APE
rho = Spearman correlation of predicted and observed times using midranks
```

Missing predictions or observations, fewer than 12 exact matched cells, or a
constant predicted or observed vector fails the model gate; no cell is
imputed. Apply the same 100,000 stratified paired-block bootstrap while holding
predictions fixed. The model gate requires the upper 95% MAPE confidence limit
to be at most 0.15 and the lower 95% Spearman confidence limit to be at least
0.90.

### Multiplicity and blind release

Use hierarchical gatekeeping at familywise alpha `0.05`: test the complete
primary speed intersection first; test the MAPE-and-Spearman intersection only
if speed passes. All other prespecified inferential endpoint families use Holm
correction at two-sided familywise alpha `0.05`. Descriptive endpoints remain
descriptive.

Calibration and retained cohorts must be disjoint. Before the first retained
block, externally timestamp the exact contract, source/binaries, finite `K`,
predictions, schedule, analysis code, thresholds, seed, and blind-custody
policy. An append-only supervisor retains every attempt and terminal
invalidation. Timing and model fields are access-controlled from the analysis
and optimization team; a designated custodian releases the complete dataset
only after the frozen terminal ledger is closed. Correctness/safety fields may
be exposed only as prospectively specified. No tuning, removal, schedule
change, threshold change, selective unblinding, selective release, or
outcome-dependent stopping is permitted.

## Immediate executable order

1. Preserve the eight shards, disclose PID `29784`, and exclude their wall
   time permanently.
2. Freeze and independently verify the compiler-cohort base membership before
   any more E17-L1 or E17-L2 outcomes.
3. Complete the remaining 552 Campaign A cells append-only.
4. Aggregate Campaign A without selecting or filtering results.
5. Execute Campaign B in a distinct root and require exact replay.
6. Execute and aggregate S, M, L, and the matched same-closure sham rerun.
7. Complete E17-L3 and E17-L4, including additive failures in the compiler
   cohort.
8. Close global G0 and backend execution authority.
9. Run the permanently non-promotable E17-L5 observation compile.
10. Freeze the checker; complete E17-L6 and authenticated E17-L7.
11. Complete retained E17-L8 cycles and E17-L9 chemistry/nulls.
12. Bind the physical target and pass untimed E17-L10a.
13. Run disjoint E17-L10b; then seal and externally timestamp the exact
    analysis, schedule, predictions, and blind-custody contract.
14. Execute blind E17-L11, close its terminal ledger, release once, and complete
    E17-L12.

## Stop conditions

- Stop before E17-L5 if global G0, B0 zero-skip execution authority, or any
  compiler/helper/image fact remains unresolved.
- Stop compiler claims if any source/tree path is not descriptor-contained,
  any authorized fact is caller-declared, or any applicable resource lacks
  authenticated capacity and at least 30% headroom.
- Stop simulator performance claims if authenticated timer-free correctness,
  exact lineage, mutation rejection, or cleanup fails for any named arm/case.
- Stop the mechanism claim if the complete restricted/masked denominator or
  registered contrasts fail; never substitute the old eight shards.
- Stop chemistry-generalization claims if source/license/physical-system gates
  fail or effects disappear under matched graph/mapping/local-only nulls.
- Stop all physical timing if E17-L10a fails.
- Stop physical inference if the frozen complete-pair denominator, confidence
  interval procedure, multiplicity gate, blind custody, or release rule fails.
- Stop the flagship speedup thesis unless all correctness gates pass,
  `S >= 1.25`, the lower 95% limit exceeds 1, and at least 80% of `K` is
  strictly faster.
- Without retained physical WSE-3 evidence, make no physical runtime,
  throughput, energy, or production time-to-solution claim.