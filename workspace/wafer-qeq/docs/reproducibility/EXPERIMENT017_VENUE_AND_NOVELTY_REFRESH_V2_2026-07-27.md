# Experiment 017 venue and novelty refresh v2

Date checked: 2026-07-27  
Status: working strategy; not a submission or novelty claim

## Decision

Do not submit the current source-only result. The strongest route is:

1. SC27 if physical WSE-3, complete CPU/GPU controls, multiple chemistry
   families, and end-to-end results are ready;
2. ICS27 if the scheduler/compiler, theorem, and executable systems evaluation
   dominate;
3. HPDC27 for a generalized runtime/communication contribution;
4. PASC27 when the chemistry application consequence dominates; and
5. IPDPS27 only as an aggressive early branch if all executable and chemistry
   evidence is already complete.

No official SC27, ICS27, HPDC27, or PASC27 paper deadline was located as of the
date above. Do not infer one from a prior year.

PPoPP27 is not credible for this project: its official paper deadline is
2026-08-03 AoE. The ASPLOS27 September deadline is 2026-09-09 AoE, but its CFP
explicitly says that merely advancing another domain while using architecture,
OS, or PL does not satisfy its acceptance criterion. The current work does not
yet clear that bar.

The official IPDPS27 home page lists abstract and paper dates of 2026-10-01 and
2026-10-08, while the detailed call was still incomplete. The current ISC
submissions page displays internally inconsistent 2027 research-paper timing,
including a research-paper row dated 2027-12-21. Treat ISC27's paper deadline
as unknown until a dedicated call resolves the inconsistency.

## Defensible novelty boundary

Proposed contribution:

> A resource-certified compiler/scheduler for chemistry-derived sparse
> two-RHS QEq traffic that jointly chooses source-specific multicast routes
> and cross-value packing under directed-link capacity, causal epochs, WSE
> router resources, and transit SRAM, with a critical-pair theorem and matched
> intervention showing why independent route descent can miss coordinated
> co-packing gains.

Do not claim novelty for:

- QEq or ReaxFF charge equilibration;
- parallel S/T solves, two-RHS fusion, or matrix-free QEq;
- previous-frame/extrapolated starts or extended-Lagrangian guesses;
- preconditioned, pipelined, or communication-reduced CG;
- generic WSE Reduce/AllReduce;
- the first WSE sparse kernel, compiler, CG solver, or molecular-dynamics
  implementation; or
- generic multicast scheduling or mesh-routing hardness.

The theorem alone is too small for the intended venue. It must be connected to
prevalence on real held-out QEq graphs, actual CSL/resource legality,
simulator-measured impact, fair controls, and physical target evidence.

## Closest mandatory overlap

| Prior capability | Consequence for WaferQEq |
| --- | --- |
| LAMMPS `qeq/reaxff` has parallel S/T modes and Kokkos matrix-free support | Dual-RHS and matrix-free execution are baselines, not novelty |
| Nakano and later ReaxFF work already parallelize QEq/PCG | Do not claim the first parallel QEq solver |
| O'Hearn et al., ICS 2019, reduce distributed QEq communication and add effective preconditioning | “Communication-efficient QEq” is too broad; compare against the strongest feasible method |
| iEL-SCF and prior ReaxFF work use temporal/auxiliary guesses | Warm-start savings are context, not the central contribution |
| Near-Optimal Wafer-Scale Reduce models, lower-bounds, and code-generates WSE collectives | Compare against its strongest expressible collective and distinguish irregular source-specific multicast |
| Existing WSE matrix-free CG, spatial models, sparse-kernel/compiler work, and WSE molecular dynamics | Avoid every “first WSE” claim; establish the unique resource-certified irregular communication problem |
| Generic multicast scheduling and mesh hardness theory | State the exact restricted theorem and do not imply a general optimal scheduler |

## Evidence required before submission

- Apply Experiment 017 to exact real QEq traffic rather than only synthetic
  critical pairs.
- Implement equal-budget vendor collective, direct XY/YX,
  congestion-aware, independent local-search, and coordinated-move controls.
- Bind colors, queues, slots, packetization, SRAM, deadlock, routes, and
  compiler-reported resource limits.
- Compile one common descriptor-driven CSL backend and authenticate Fabric
  execution.
- Evaluate multiple chemistry roots, sizes, trajectory regimes, and held-out
  groups with graph/mapping/local-only nulls.
- Report numerical fidelity, iterations, epochs, link load, word-hops, SRAM,
  compile/remap cost, simulator cycles, and complete-solver/end-to-end cost.
- Add LAMMPS CPU and Kokkos GPU complete-QEq baselines with matched precision
  and stopping policy.
- Obtain physical WSE-3 or explicitly submit only a simulator/theory prototype
  to a venue where that boundary is acceptable.

## Official and primary sources

- PPoPP27: <https://ppopp27.sigplan.org/>
- ASPLOS27 CFP: <https://www.asplos-conference.org/asplos2027/cfp/>
- IPDPS27: <https://www.ipdps.org/>
- ISC submissions: <https://isc-hpc.com/submissions/>
- ICS series and 2027 location: <https://www.ics-conference.org/>
- HPDC series: <https://www.hpdc.org/>
- PASC series: <https://pasc-conference.org/>
- SC latest official paper scope proxy: <https://sc26.supercomputing.org/program/papers/>
- LAMMPS QEq/ReaxFF: <https://docs.lammps.org/fix_qeq_reaxff.html>
- O'Hearn et al., ICS 2019:
  <https://doi.org/10.1145/3330345.3330359>
- Near-Optimal Wafer-Scale Reduce:
  <https://doi.org/10.1145/3625549.3658693>
- Existing WSE matrix-free CG:
  <https://doi.org/10.1109/SC41406.2024.00034>
- Parallel ReaxFF/QEq:
  <https://doi.org/10.1016/j.parco.2011.08.005>

## Go/no-go rule

Prefer a later, stronger submission over a deadline-driven weak one. Re-evaluate
the branch only when the causal mechanism, real chemistry mapping, generated
CSL, fair baselines, and the applicable simulator/hardware gates have actual
retained evidence.
