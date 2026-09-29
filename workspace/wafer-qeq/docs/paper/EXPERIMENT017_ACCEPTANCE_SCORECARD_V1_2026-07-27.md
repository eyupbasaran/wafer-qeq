# Experiment 017 acceptance scorecard v1

Date: 2026-07-27  
Status: prospective decision framework; not a preregistration or result

## Initiative summary

The target contribution is a resource-certified compiler and scheduler for
recurring irregular micro-multicast on a wafer-scale mesh, with QEq as the
flagship chemistry workload. The intended contribution combines:

1. a finite causal mechanism showing that link-capacity-aware co-packing can
   create second-order route interactions and strict unilateral local minima;
2. a compiler/runtime path that preserves those schedules under actual WSE
   routing, queue, color, slot, SRAM, and causality constraints; and
3. end-to-end QEq benefit on qualified chemistry workloads and physical WSE-3.

No one stage may substitute for another.

## Three primary decision metrics

| KPI | Exact definition | Pass target | Decision if failed | Current status |
| --- | --- | --- | --- | --- |
| K1 mechanism specificity | Complete S, M, and L denominators with every applicable G1-G9 gate true; S has 1,120/1,120 independent analytical certificates; no censored unit contributes to an estimand | all gates true with exact registered contrasts | Withhold or narrow the corresponding causal claim; retain descriptive failures | source-ready, no outcomes |
| K2 simulator end-to-end usefulness | For each frozen chemistry regime, complete-QEq Fabric device cycles of the selected compiler arm divided by the strongest compile-legal control, with equal scientific bits and stopping policy | ratio `<= 0.80` in at least two qualified chemistry regimes; schedule selection/build/patch management `< 5%` amortized overhead | Pivot to mechanism/compiler paper only; no end-to-end performance claim | unmeasured |
| K3 physical WSE-3 usefulness | `S = exp(mean_k(ln(exp(median_b(ln(t_C[k,b])-ln(t_A[k,b]))))))` over the frozen larger-case population | `S >= 1.25`, lower 95% paired-block bootstrap limit `> 1.0`, and at least 80% of cases have `S[k] > 1` | No physical speedup thesis; simulator and mechanism results remain separately reportable | no access/no data |

K3 uses complete paired blocks, equal case weights, exactly 100,000
stratified PCG64 bootstrap replicates, and the presealed seed and linear
percentile rule. A target of 1.5x is aspirational, not the pass threshold.

## Driver metrics

| Driver | Why it matters | Prospective target |
| --- | --- | --- |
| Chemistry occurrence and effect coverage | Establishes that the theorem is not confined to hand-built graphs | Three redistribution-qualified chemistry roots; blind trajectory groups; report motif prevalence and communication share independently of speed |
| Translation fidelity | Distinguishes an abstract scheduler from an executable WSE contribution | 100% schedule/message/status/trace agreement over the frozen cohort; zero unexplained source-to-IR-to-CSL-to-runtime deviations |
| Resource feasibility | Prevents an apparent gain that consumes unavailable target resources | at least 30% authenticated headroom in every applicable finite compiler/target resource |
| Model transfer | Determines whether simulator-guided selection survives the target | simulator-to-device cycle error `<= 10%` on commensurate cycle intervals; separately, upper 95% complete-time MAPE `<= 15%` and lower 95% Spearman `>= 0.90` |
| Compilation and schedule management | Determines end-to-end usefulness for trajectories | build, selection, patch, upload, and rebuild reported separately; selected amortized management overhead `< 5%` |

The 10% cycle-transfer endpoint and 15% wall-time-model endpoint are distinct.
They must not be merged into one favorable error statistic.

## Non-negotiable guardrails

- Every arm uses identical scientific input bits, precision, initial state,
  preconditioner, tolerance, replacement interval, iteration cap, and stopping
  policy.
- Every retained frame passes independent residual, charge-neutrality, scaled
  KKT, charge-vector, QEq-energy, and selected force/observable checks.
- Missing, interrupted, nonfinite, invalid, or guardrail-failing measurements
  invalidate their complete paired block. There is no single-arm salvage,
  imputation, unscheduled replacement, or outcome-based exclusion.
- Device cycles, loaded-kernel wall time, end-to-end wall time, simulator host
  wall time, compile time, and energy are separate quantities.
- Fabric Simulator cannot support physical time, throughput, energy, or
  full-wafer scaling claims.
- Frames, atoms, PEs, iterations, messages, and repeated deterministic
  simulator invocations are not independent statistical samples.
- If hardware energy is not exposed through a validated facility measurement,
  make no energy claim.

## Novelty boundary

The candidate contribution is not QEq, dual S/T solves, warm starts,
matrix-free CG, pipelined CG, preconditioning, generic WSE reduction, WSE
molecular dynamics, or the first WSE compiler.

The defensible proposed contribution is:

> A translation-validated, resource-certified scheduler that jointly chooses
> source-specific sparse multicast routes and cross-value packing for
> chemistry-derived two-RHS QEq traffic under directed-link capacity, causal
> epochs, router resources, and transit SRAM, together with a critical-pair
> theorem and matched intervention showing why independent route descent can
> miss coordinated co-packing gains.

This remains a proposed contribution until real QEq graphs, compile/runtime
constraints, fair baselines, and retained target evidence are complete.

The closest required controls include:

- LAMMPS `qeq/reaxff` and Kokkos matrix-free/parallel S/T paths;
- communication-reduced and preconditioned distributed ReaxFF QEq;
- vendor/global WSE collectives and Near-Optimal Wafer-Scale Reduce;
- direct XY/YX and congestion-aware point-to-point schedules;
- independent unilateral route search versus coordinated moves; and
- the strongest feasible CPU and Kokkos GPU complete-QEq baselines.

## Venue branch rule

- Target SC27 when physical WSE-3, fair CPU/GPU comparisons, multiple
  chemistry families, and end-to-end results are complete.
- Target ICS27 when the general compiler/scheduler, theorem, and executable
  systems evaluation dominate.
- Use HPDC27 for a broader runtime/communication contribution and PASC27 when
  the chemistry application consequence dominates.
- Treat IPDPS27 as an aggressive early branch only if the executable and
  chemistry evidence is already complete before its official October 2026
  deadlines.
- Do not rush PPoPP27 or the ASPLOS27 September cycle. ASPLOS explicitly
  requires an advance in architecture, operating systems, or programming
  languages rather than merely using an architecture for chemistry.
- The current ISC submissions page is internally inconsistent about its 2027
  research-paper date. Treat the deadline as unknown until a dedicated ISC27
  paper call resolves it.

## Evidence reviewed

- Frozen Experiment 017 causal protocol, runner, shard verifier, analytical
  certifier, aggregate, replay verifier, package, and anchor source.
- Experiment 017 simulator-to-WSE-3 ladder and hardware draft.
- Current chemistry acquisition plan and claim/evidence matrix.
- Official venue pages current on 2026-07-27.
- Primary/official overlap sources including LAMMPS QEq documentation,
  O'Hearn et al. ICS 2019, Near-Optimal Wafer-Scale Reduce, and existing
  matrix-free CG and molecular-dynamics work on WSE.

## Open inputs

The scorecard cannot advance without a Git identity/repository, a reviewed
license and redistribution boundary, qualified chemistry cohorts, a Linux SDK
backend, fair CPU/GPU baselines, and physical WSE-3 access.
