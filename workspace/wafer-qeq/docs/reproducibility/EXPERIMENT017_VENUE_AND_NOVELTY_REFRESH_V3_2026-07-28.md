# Experiment 017 venue and novelty refresh v3

Date checked: 2026-07-28  
Status: working strategy; not a submission, acceptance forecast, or established
novelty claim

## Decision

The primary target is **SC27**, provided that the final paper includes physical
WSE-3 validation. The current official SC scope covers computational chemistry,
irregular applications, custom and dataflow architectures, collective
communication, performance simulation, and compiler/runtime systems. No
official SC27 paper call or deadline was located, so this strategy does not
assume one from an earlier year.

Maintain **IPDPS27** as a time-bounded early branch. Its official home page lists
an abstract deadline of 2026-10-01 and a paper deadline of 2026-10-08. Make an
internal go/no-go decision between 2026-09-10 and 2026-09-15; these internal
dates are planning gates, not conference deadlines.

If physical WSE-3 access remains unavailable, prefer a generalized
compiler/scheduler paper at **ICS27** when its call appears. **ICPP27** is the
most defensible simulator-oriented fallback if its eventual call resembles the
official ICPP26 scope, which explicitly includes computational chemistry,
compilers, scheduling, performance evaluation, and simulation models.

Do not rush PPoPP27 or ASPLOS27. PPoPP is an excellent topical fit, but its
2026-08-03 paper deadline is six days after this source check. ASPLOS has a
2026-09-09 deadline, but it explicitly requires an advance in architecture,
operating systems, or programming languages rather than only an advance in
another application domain.

## Verified official record

The statements in this section are facts from official conference pages or
explicitly identified absences from the official 2027 record. Venue judgments
appear separately below.

| Venue | Verified dates and scope as of 2026-07-28 |
| --- | --- |
| SC27 / SC26 | No official SC27 papers call or deadline was located. The [SC26 papers call](https://sc26.supercomputing.org/program/papers/) closed on 2026-04-08. Its scope includes computational chemistry, irregular applications, custom/dataflow systems, collective communication, simulation, performance analysis, and programming frameworks. |
| PPoPP27 | The [official PPoPP27 call](https://ppopp27.sigplan.org/track/PPoPP-2027-papers) gives a paper deadline of 2026-08-03 AoE, author response on 2026-10-06 through 2026-10-08, notification on 2026-10-26, and conference dates of 2027-03-20 through 2027-03-24. Its scope includes compilers, runtimes, emerging accelerators, formal analysis, performance engineering, and scientific workloads. |
| ASPLOS27 | The remaining [ASPLOS27 cycle](https://www.asplos-conference.org/asplos2027/cfp/) has a 2026-09-09 AoE paper deadline, response on 2026-12-01 through 2026-12-04, and notification on 2026-12-21. The call explicitly evaluates whether work advances architecture, operating systems, or programming languages. |
| IPDPS27 | The [official IPDPS home page](https://www.ipdps.org/) lists 2026-10-01 for abstracts, 2026-10-08 for full papers, and 2027-06-01 through 2027-06-05 for the Seattle conference. It still labels the detailed call “coming soon”; 2027 tracks and review details are therefore unknown. |
| ISC27 | The [official ISC home page](https://isc-hpc.com/) gives 2027-06-07 through 2027-06-11 in Hamburg. The [official submissions page](https://isc-hpc.com/submissions/) is internally contradictory: its dedicated ISC27 table gives 2026-12-21 for research papers, while duplicated rows give 2027-12-21, both paired with a 2027-03-15 notification. Treat the research-paper deadline as unknown until a dedicated call resolves this. |
| ICPP27 / ICPP26 | No official ICPP27 call or date was located. The [official ICPP26 call](https://icpp2026.github.io/call-for-papers/) is only a scope proxy: it explicitly covers computational chemistry, compilers, scheduling, performance evaluation, analytical models, and simulation models. No 2027 date is inferred from it. |
| ICS27 | The [official ICS series page](https://www.ics-conference.org/) states that ICS27 will be held in Atlanta as part of FCRC. It lists architectures, benchmarks and performance studies, compilers, schedulers, runtime optimization, scientific applications, theory, and experimental evaluation as its focus. No 2027 paper deadline is posted. |
| PASC27 / PASC26 | No official PASC27 papers call was located. The [PASC26 paper guidelines](https://pasc-conference.org/editions/pasc26/submission/guidelines-for-papers/) are only a scope proxy: they include Chemistry and Materials and emphasize methods, tools, algorithms, workflows, and scientific use of HPC. No 2027 date is inferred. |
| HPDC27 / HPDC26 | No official HPDC27 call or date was located. The [official HPDC26 call](https://hpdc.sci.utah.edu/2026/calls-cfp.html) is only a scope proxy and centers high-performance parallel and distributed systems; no 2027 date is inferred. |

## Artifact and evaluation expectations

These are verified policies only for the named conference year. A prior-year
policy is not asserted as a 2027 rule.

- SC26 required an Artifact Description or an explanation for its absence, a
  paper checklist, and descriptions of hardware, software, inputs, workflow,
  repetitions, expected results, and analysis. Artifact Evaluation was
  optional but integrated into review. The
  [SC26 AD/AE instructions](https://sc26.supercomputing.org/program/papers/ad-ae-appendices/)
  and
  [reproducibility initiative](https://sc26.supercomputing.org/program/papers/reproducibility-initiative/)
  are the preparation standard for WaferQEq; SC27 policy remains unknown.
- PPoPP27 encourages post-acceptance Artifact Evaluation. Its
  [official call](https://ppopp27.sigplan.org/track/PPoPP-2027-papers)
  lists artifact submission on 2026-11-09 and artifact notification on
  2026-12-14.
- ASPLOS27 Artifact Evaluation is voluntary. The
  [official AE page](https://www.asplos-conference.org/asplos2027/artifact-evaluation/)
  lists 2027-01-07, 2027-01-18, and 2027-02-08 for the second artifact
  submission, kick-the-tires, and review deadlines. It permits arranged remote
  access when rare or proprietary hardware is required.
- IPDPS27 policy is not posted. For IPDPS26 only, accepted papers with
  computational results required an Artifact Description and strongly
  encouraged Artifact Evaluation, as documented by the
  [IPDPS26 reproducibility initiative](https://www.ipdps.org/ipdps2026/2026-reproducibility-initiative.html).
- ISC27, ICPP27, ICS27, PASC27, and HPDC27 artifact policies are unknown.
  PASC26 strongly encouraged archived code, data, inputs, run and analysis
  scripts, documentation, a license, and a persistent link; this is useful
  preparation, not a claimed PASC27 rule.

## Venue decision matrix

Everything in this section is **strategic inference**, not conference policy.

| Branch | Credible only when | Decision |
| --- | --- | --- |
| SC27 | Physical WSE-3 results anchor the simulator; complete CPU/GPU controls, real held-out QEq traffic, generated CSL, numerical fidelity, compiler resource legality, and end-to-end chemistry results are retained. | Primary target and strongest prestige/fit combination. |
| IPDPS27 | All executable evidence and a complete draft exist by the internal September go/no-go gate. With no physical WSE-3, claims are narrowed to the compiler, theorem, and Fabric Simulator. | Aggressive early branch; skip rather than submit an incomplete paper. |
| ICS27 | The general compiler/scheduler mechanism, theorem, and executable systems evaluation dominate over the QEq case study. | Best top systems alternative if its official call aligns. |
| PASC27 | Multiple chemistry families and trajectories show scientifically meaningful end-to-end consequences, not merely a routing microbenchmark. | Chemistry-first alternative after its official call appears. |
| ICPP27 | The work remains simulator-centered but has real chemistry, strong controls, generated code, and rigorously bounded claims. | Most defensible simulator-oriented fallback; lower strategic priority than SC or ICS. |
| ISC27 | A corrected official deadline appears and a complete HPC evaluation is ready. | Monitor; do not schedule against the contradictory current page. |
| HPDC27 | The contribution generalizes to multi-wafer or distributed runtime and communication behavior. | Weak fit for a single-wafer result. |
| PPoPP27 / ASPLOS27 | The paper were already complete and venue-aligned, which it is not at this check. | No-go for the current cycles. |

## Physical WSE-3 evidence boundary

This boundary is a methodological inference, not a formal venue rule.

- Fabric Simulator evidence can support claims about compiler decisions,
  resource legality, causal mechanisms inside the simulator, and simulator
  cycle differences.
- Fabric Simulator evidence alone cannot support unqualified claims about
  physical WSE-3 latency, throughput, speedup, energy, or simulator-to-hardware
  fidelity.
- Any direct physical-performance claim requires representative held-out runs
  on WSE-3, the same generated program and configuration where possible,
  numerical agreement, repeated measurements, simulator/hardware concordance,
  and explicit disclosure of residual mismatches.
- If physical access is unavailable, the title, abstract, figures, and
  conclusions must say “Fabric Simulator” where applicable and must not present
  simulator cycles as measured WSE-3 performance.

## Defensible novelty boundary

The working contribution to validate is:

> A resource-certified compiler/scheduler for chemistry-derived sparse
> two-right-hand-side QEq traffic that jointly chooses source-specific
> multicast routes and cross-value packing under directed-link capacity,
> causal epochs, router resources, and transit SRAM, with a restricted theorem
> and matched intervention demonstrating when independent route descent misses
> coordinated co-packing gains.

This memo does not establish that claim as novel. A submission must complete a
current literature audit and connect the mechanism to prevalence on held-out
real QEq graphs, generated CSL, simulator evidence, fair controls, and the
applicable hardware boundary. Do not claim novelty for QEq, parallel or
matrix-free QEq, two-RHS fusion, warm starts, communication-reduced CG, generic
collectives, generic multicast scheduling, or “first WSE” chemistry, sparse,
compiler, CG, or molecular-dynamics work.

## Immediate actions

1. Finish the preregistered causal campaign without changing the registered
   estimands or denominator.
2. Map exact held-out real QEq traffic from multiple chemistry roots and report
   prevalence, not only synthetic critical pairs.
3. Complete equal-budget collective, XY/YX, congestion-aware, independent, and
   coordinated controls plus matched CPU/GPU complete-QEq baselines.
4. Generate and compile one descriptor-driven CSL backend; bind compiler
   resource reports, queues, colors, routes, packetization, SRAM, and deadlock
   evidence.
5. Seek physical WSE-3 access now and define a small simulator-to-hardware
   concordance suite before seeing hardware outcomes.
6. Prepare the artifact to the SC26 AD/AE standard even before SC27 policy is
   published.
7. Recheck only official SC27, ICS27, ICPP27, and PASC27 calls when posted.
   Do not use third-party estimated deadlines.
8. Request clarification from ISC program staff before treating any ISC27
   research-paper date as actionable.
