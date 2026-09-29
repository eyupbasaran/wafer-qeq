# WaferQEq flagship paper contract v1

Status: **working contract; future flagship claims are unproven**

Evidence cutoff: 2026-07-25

## Candidate contribution

Working title:

> WaferQEq: Topology- and Trajectory-Aware Charge Equilibration on a
> Wafer-Scale Dataflow Engine

Candidate paper question:

> Can a WSE-native QEq solver jointly exploit a sparse chemistry interaction
> graph, two right-hand sides sharing one Hessian, and trajectory coherence to
> replace global vector replication with persistent mapped communication, while
> predicting when sparse exchange will beat optimized collectives?

The intended contribution is not QEq itself, generic PCG, two right-hand-side
execution, warm starting, or a port of a chemistry kernel. The intended
systems contribution is the combination of:

1. persistent graph-selective dual-RHS neighbor exchange;
2. atom/graph-to-mesh placement and reusable routing;
3. fused QEq iteration and scalar-reduction scheduling;
4. a schedule-aware analytical crossover model and selector; and
5. chemistry, trajectory, scaling, and physical WSE-3 validation.

None of those five flagship contributions is established by Gate E-A alone.

## Canonical completed evidence

The completed Gate E-A evidence is bound to:

```text
archive:
  evidence/gate-e/campaign-v4/
  m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz
archive SHA-256:
  d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
root result:
  m3-geometry-batching-campaign-v4/result.json
```

The archive and its `.sha256` sidecar are authoritative. Paper numbers must be
read from the archived `result.json` through the JSON pointers recorded in
`claim-evidence-matrix-v1.json`; they must not be recomputed ad hoc from prose.

## Evidence strata

1. **Chemistry provenance** proves the origin, identity, and independent
   reconstruction of a source-exact LAMMPS/ReaxFF QEq problem.
2. **Functional and numerical evidence** proves host/device agreement,
   convergence, charge conservation, and chemistry observables for the stated
   input and precision.
3. **Fabric Simulator timing evidence** supports controlled simulator-cycle
   comparisons, route/task behavior, and mapping feasibility only.
4. **Physical WSE-3 evidence** is absent at this cutoff. Hardware runtime,
   throughput, scaling, variability, power, energy, and CPU/GPU speedup claims
   remain ineligible.

Evidence from one stratum must not be promoted into a stronger stratum.

## Exact completed scope

Gate E-A covers:

- dataset `lammps-reaxff-cho105-exact-v1`;
- source timestep zero;
- 105 atoms, composition H60/C25/O20;
- SDK 2.10 WSE-3 Fabric Simulator;
- one atom per PE;
- six preregistered nondegenerate factor rectangles:
  `3x35`, `35x3`, `5x21`, `21x5`, `7x15`, and `15x7`;
- three arms per rectangle: SDK allreduce control, split exact planar
  transfer, and batched exact planar transfer;
- 18 timer-free qualification invocations and 54 retained timed invocations;
  and
- the frozen solver tolerance, replacement interval, schedule, correctness
  gates, and provenance policy recorded in the archived result.

The supported primary result is only the split-versus-batched comparison over
that finite six-rectangle grid. Batched exact transfer remained slower than
the SDK control on every measured rectangle.

## Terminology

- **Fused two-RHS PCG** means one matrix traversal with two independent scalar
  recurrences and convergence masks. It is not block-PCG.
- **Exact planar transfer** means the implemented allgather-like schedule that
  reproduces the complete two-vector state on every PE.
- **Graph-selective sparse exchange** is reserved for the planned method that
  communicates only values demanded by local sparse rows. Gate E-A did not
  implement it.
- **Universal finite-grid benefit** may be used only with the immediate
  qualifier “over all six preregistered nondegenerate CHO105 factor
  rectangles.”
- **WSE-3 Fabric Simulator** must be stated wherever Gate E timing is quoted.

## Inference policy

The three retained blocks are deterministic drift and provenance checks, not
independent physical samples. Inner gather events, rectangles, and reciprocal
orientation pairs are not statistical replicates. Gate E-A supports no
p-values, confidence intervals, standard errors, or aspect-ratio regression.

Reciprocal-orientation contrasts are descriptive. Geometry changes reduction
association, solver path, routes, extents, and scheduling together, so the
contrasts are not pure orientation coefficients.

## Post-run validator correction

After all retained invocations and all six per-geometry results had completed
and independently verified, the original campaign combiner stopped on two
deterministic compile-provenance expectation defects:

1. integer expectations versus decimal-string compiler parameters; and
2. a local layout path expectation versus the recorded repository-relative
   compiler path.

The corrective combiner changed only those validator expectations and added an
argv hashing audit. It did not modify or rerun any raw capture, timing value,
scientific array, compiler output, per-geometry result, hypothesis, endpoint,
or support rule. This must be disclosed in any paper or artifact description.

Correction record:

```text
post_run_corrections/m3_geometry_batching_campaign_v4/
  validator_correction.json
SHA-256:
  f6aa1f1fab53f0e78a9ca1427e583bdfe92b2e74442e9acebdf8045a4a7d67a8
```

This correction is not a fourth preregistration amendment.

## Current exclusions

At the evidence cutoff, the paper must not claim:

- physical WSE-3 latency, throughput, variability, power, or energy;
- CPU/GPU speedup;
- system-size, full-wafer, chemistry-family, or trajectory generalization;
- that traffic reduction implies latency reduction;
- that batched exact transfer beats the SDK control;
- a pure per-task, per-packet, route, DSR, bandwidth, or latency coefficient;
- that a prior-frame or extrapolated QEq guess is a novel algorithm; or
- end-to-end reactive molecular-dynamics acceleration.

## Flagship success gates

The candidate flagship claim becomes eligible only after all of the following:

1. graph-selective sparse exchange is correct and beats the strongest
   WSE-side baseline by at least 10% in its microkernel qualification;
2. the complete auto-selected WaferQEq solver achieves at least 1.25x
   geometric-mean speedup over the strongest WSE baseline on at least 80% of
   preregistered larger workload/size pairs, with 1.5x as the target;
3. an analytical model achieves at most 10% held-out simulator MAPE;
4. at least three chemistry families and trajectory regimes pass frozen
   residual, charge, KKT, and observable guardrails;
5. physical WSE-3 runs validate performance direction and scaling, with at
   most 15% median model error and at least 0.9 rank correlation; and
6. all headline results regenerate from a sealed artifact manifest.

If the sparse method does not beat the SDK baseline after two focused
optimization rounds, the speedup thesis is stopped. A performance-model paper
is a valid pivot only if the model generalizes on held-out cases.

## Versioning policy

- Frozen Gate E-A documents and amendments must not be edited.
- This contract summarizes evidence; it is not a prospective preregistration.
- Prospective experiments receive new versioned design and preregistration
  files before retained timing is inspected.
- Claim records are append-only. A broader claim receives a new claim ID.
- A correction must name the affected validator or analysis layer, preserve
  the original record, and state whether data, hypothesis, endpoint, or support
  rules changed.
