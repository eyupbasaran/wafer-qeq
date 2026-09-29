# Experiment 017 venue and evidence strategy

Date checked: 2026-07-27  
Status: working strategy, not a submission claim

## Decision

The project is not ready for PPoPP 2027. Its 2026-08-03 AoE deadline is too
close to complete the executable merge, chemistry activation, independent
baselines, and simulator-to-hardware evidence without weakening the work.

Use this venue order:

1. **IPDPS 2027, conditional early target.** Submit only if the executable
   family, causal controls, chemistry occurrence analysis, scaling study, and
   counter-to-cycle chain are frozen by the internal go/no-go date below.
2. **ISC 2027, primary working target.** The additional time is more compatible
   with a rigorous simulator paper and a possible physical-WSE extension.
3. **SC27, hardware-prestige target.** Prefer this branch if physical WSE-3
   access yields end-to-end chemistry results with strong CPU/GPU comparisons.
4. **PASC27, chemistry-specific target.** Prefer this branch if the strongest
   result is a scientifically consequential QEq/reactive-MD application rather
   than a general routing or compiler contribution.
5. **ICS27, systems alternative.** Prefer this branch if the main contribution
   becomes architecture/runtime/optimizer methodology with broad evidence.

No 2027 call was found yet for SC, PASC, or ICS. Their deadlines must remain
unknown until the official calls appear.

## Official-source clock

| Venue | Official status on 2026-07-27 | Planning consequence |
| --- | --- | --- |
| PPoPP 2027 | Paper due 2026-08-03 AoE; 10 pages; scope includes emerging accelerators, parallel algorithms, scientific applications, and performance analysis. | No-go for the present work. Do not trade rigor for this deadline. |
| IPDPS 2027 | Main page lists abstract 2026-10-01 and full submission 2026-10-08; full call is still marked “Coming Soon.” | Conditional target; re-check the full call before freezing format or policy assumptions. |
| ISC 2027 | The ISC submissions page has an ISC 2027 section listing research paper due 2026-12-21 and notification 2027-03-15. The same page contains stale duplicated rows with conflicting years. | Use 2026-12-21 as a provisional planning date only and confirm against the dedicated research-paper call. |
| SC27 | No official SC27 paper call found. The current SC26 paper scope includes chemistry, emerging/custom architectures, graph applications, performance modeling, and evaluation on testbed or production hardware. | Treat SC27 as a target class, not as a scheduled deadline. Physical hardware evidence is the expected differentiator. |
| PASC27 | No official PASC27 call found. The current PASC26 submission page explicitly includes Chemistry and Materials and Computational Methods. | Treat as an application-science branch; do not infer a deadline from PASC26. |
| ICS27 | Official series site says ICS27 will be in Atlanta as part of FCRC, but gives no call or deadline. Its standing scope includes architectures, performance studies, systems, scientific applications, and theory plus experimental evaluation. | Treat as a systems branch; wait for the official call. |

Official pages:

- PPoPP 2027 call:
  <https://ppopp27.sigplan.org/track/PPoPP-2027-papers>
- IPDPS 2027:
  <https://www.ipdps.org/>
- ISC submissions:
  <https://isc-hpc.com/submissions/>
- SC26 paper scope, used only as the latest official scope proxy:
  <https://sc26.supercomputing.org/program/papers/>
- PASC series:
  <https://pasc-conference.org/>
- PASC26 submission domains, used only as the latest official scope proxy:
  <https://pasc-conference.org/editions/pasc26/submission/>
- ICS series:
  <https://www.ics-conference.org/>

## Three credible paper forms

### A. General algorithm and optimizer paper

Working claim:

> Capacity constraints create provable cross-source route complementarity,
> and joint selection captures it where unilateral descent cannot.

Minimum evidence:

- a general characterization that extends beyond one hand-built family;
- a stated algorithm with complexity and correctness results;
- independently verified optimizer outputs;
- exact or approximation baselines, including greedy/unilateral methods;
- broad frozen graph families and chemistry-derived demand graphs;
- failure cases, sensitivity analysis, and artifact-ready reproducibility.

Simulator evidence strengthens this form but does not replace generality.

### B. Executable wafer-scale routing paper

Working claim:

> Joint route selection exposes capacity-dependent cross-source fusion in an
> executable wafer-scale communication substrate.

Minimum evidence:

- production-path candidate generation across the frozen family;
- selected schedules lowered to device IR and then to executable CSL;
- emitted route, packet, lane, capacity, and merge validation;
- homologous simulator counters tied to an a priori analytic model;
- the within-main capacity intervention;
- a primary overlap-preserving sham if feasible and a clearly labeled
  secondary overlap-annihilation control;
- scale sweeps, negative controls, compiler/runtime overhead, and robust
  baselines;
- a transparent statement that Fabric Simulator is not physical WSE-3.

### C. End-to-end chemistry paper

Working claim:

> Wafer-scale charge equilibration removes a dynamic-charge bottleneck in
> reactive molecular simulation while retaining validated chemistry.

Minimum evidence:

- real, source-audited chemistry systems and frozen train/qualification/test
  partitions;
- graph and placement nulls with preregistered parameters;
- QEq numerical correctness and convergence against trusted CPU/GPU solvers;
- end-to-end reactive-MD or chemistry workflow integration;
- multiple systems, sizes, conditions, and seeds;
- strong CPU, GPU, and WSE baselines with matched precision and tolerances;
- physical WSE-3 timing, scaling, utilization, and energy evidence;
- a demonstrated application consequence, not only a synthetic routing gain.

This is the strongest chemistry story and the most dependent on external
hardware and domain collaboration.

## Internal go/no-go gates

### Gate V1 — executable mechanism

Required before calling the work a simulator result:

- exact route family passes production generator and optimizer checks;
- every admitted selected schedule lowers through device IR;
- CSL compilation and Fabric Simulator execution pass on a generic Linux
  environment;
- the measured activity endpoint corresponds to the analytic packed-link
  endpoint;
- capacity and sham predictions are preregistered before aggregate results.

### Gate V2 — causal specificity

Required before attributing the gain to coordinated overlap:

- main-family capacity interaction has the preregistered sign;
- an overlap-preserving sham with signature `(a, 0, 0, a)` is either admitted
  and validated or its infeasibility under the frozen nuisance constraints is
  proved and reported;
- the `(a, 0, 0, 0)` mirrored construction is described only as an unmatched
  structural overlap-annihilation control;
- nuisance differences are measured rather than hidden;
- literal schedule identity and scientific-objective equality are reported
  separately.

Current geometry disposition:

- an outcome-free exhaustive search found the `(a, 0, 0, a)` fixed-endpoint
  sham feasible if and only if `c >= 2`;
- this admits 70/112 registered parents and 24/36 core parents;
- all 42 `c = 1` parents are infeasible while preserving the frozen endpoints
  and directional nuisance counts;
- the primary sham contrast therefore uses the preregistered `c >= 2`
  subfamily, while the within-main capacity intervention may retain all
  parents;
- no direction-mismatched relocated `c = 1` construction may be silently
  substituted;
- production candidate generation, optimizer replay, device lowering, and
  Fabric Simulator execution for the admitted sham remain pending.

### Gate V3 — chemistry occurrence

Required before any chemistry prevalence or enrichment claim:

- real acquisition and partition manifests are source-audited;
- raw frames are reconstructed independently;
- all nine currently null activation parameters are frozen;
- graph-null and placement-null generators pass mixing and reconstruction
  checks;
- an independent verifier reproduces every parent, lift, witness, and metric;
- synthetic qualification fixtures remain explicitly nonevidentiary.

### Gate V4 — venue branch

- **IPDPS go:** V1 and V2 complete, V3 activated on a broad frozen corpus, all
  major baselines complete, and a ten-page argument can be supported by
  2026-09-21.
- **ISC go:** V1 and V2 complete, V3 complete or a broad nonchemistry graph
  corpus supports a general systems claim, by 2026-11-23.
- **SC27 go:** physical WSE-3 results establish a substantial end-to-end result
  and survive matched CPU/GPU comparison.
- **PASC27 go:** the application consequence and chemistry validation dominate
  the systems mechanism.
- **ICS27 go:** the optimizer/runtime contribution generalizes beyond QEq and
  has strong system evaluation.

These are internal dates, not conference deadlines.

## Immediate execution order

1. Finish the primary-sham search and freeze the causal-design disposition.
2. Promote the synthetic occurrence vertical slice into a real-data activation
   implementation without filling any preregistered null by convenience.
3. Complete generic-Linux CSL compilation and Fabric Simulator execution for
   the rectilinear core, then the full registered family.
4. Define one homologous activity endpoint and prove its correspondence from
   analytic objective through device IR, emitted CSL, and simulator receipt.
5. Build CPU/GPU baselines and a scale matrix before optimizing presentation.
6. Secure physical WSE-3 access and a chemistry-domain reviewer in parallel.
7. Re-evaluate the venue branch at each internal gate instead of targeting a
   conference by calendar alone.

## Current external blockers

- no physical WSE-3 access;
- no confirmed remote repository, license, author identity, or first signed
  custody point;
- no frozen real-chemistry acquisition/partition manifests;
- no confirmed official calls yet for SC27, PASC27, or ICS27.

None of these prevents completing the local simulator, theorem, control, or
synthetic-to-real activation engineering now.
