# WaferQEq WSE-3 research-access brief

> **SUPERSEDED — DO NOT SUBMIT.** This dated brief is retained as historical
> planning evidence. Its 4–8- and 8–16-system-hour estimates were not confirmed
> by a facility and are not approved request amounts or accounting units.
> Prepare any future ALCF request from
> [the current ALCF DD submission template](../../docs/hardware/ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md),
> using only facility-confirmed units and quantities after PI and institutional
> approval.

Status: superseded internal planning artifact; not submission-ready and not submitted.

## Request

We request research access to a physical Cerebras WSE-3 system and, if
available, technical guidance on low-level CSL routing, timing, and performance
counter semantics. The immediate objective is to validate a sparse,
charge-constrained dual-RHS iterative solver derived from reactive molecular
dynamics.

## Why WSE-3

Charge equilibration solves two linear systems with the same sparse Hessian at
every reactive-MD step. The workload combines:

- an irregular but spatially local chemistry graph;
- repeated sparse matrix-vector products;
- two simultaneous right-hand sides;
- several scalar reductions per iteration; and
- strong temporal reuse across trajectory frames.

This makes QEq a useful test of when a wafer-scale dataflow fabric should use
graph-selective communication rather than global collectives.

## Completed simulator evidence

Using SDK 2.10 and a source-exact 105-atom LAMMPS/ReaxFF CHO problem, we:

- reproduced distributed f32 sparse products and a constrained two-RHS PCG
  solution against independent FP64 and ordered-f32 oracles;
- replayed 16 consecutive chemistry frames with residual, neutrality, KKT,
  energy, and dipole checks;
- compared SDK allreduce, split exact planar transfer, and batched exact
  planar transfer over six reciprocal factor rectangles;
- executed 18 timer-free qualification and 54 retained simulator invocations;
  and
- sealed a complete evidence archive.

The preregistered batching endpoint passed over all six rectangles with
`D_worst=-335` cycles per implemented gather. Exact routes used 71.82–74.81%
fewer modeled payload word-hops than the SDK control, but batched exact transfer
remained slower than control on every layout. This negative result motivates a
schedule-aware performance model and a genuinely graph-selective exchange.

Canonical evidence:

```text
evidence/gate-e/campaign-v4/
  m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz
SHA-256:
  d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
```

## Proposed hardware campaign

The final campaign will compare:

1. the strongest SDK collective baseline;
2. the best exact planar implementation;
3. graph-selective dual-RHS sparse exchange; and
4. a model-selected hybrid.

We plan source-exact chemistry systems across approximately 1K, 4K, 16K, 64K,
and 256K atoms/PEs, subject to mapping and allocation limits. Every retained
run will use frozen sources, datasets, precision, tolerance, correctness gates,
and a counterbalanced schedule. Hardware cycles, loaded-kernel wall time, and
energy/power, if available, will remain separate endpoints.

## Requested resources

- Initial portability and correctness session: 4–8 system hours.
- Performance-model calibration session: 8–16 system hours.
- Retained campaign: to be estimated after timer-free qualification and
  measured per-run duration, without inspecting retained endpoints.
- Access to exact SDK/firmware identifiers and documented cycle/timer semantics.
- Permission to publish methodology, non-sensitive performance results, and
  open artifacts.

## Deliverables

- open-source CSL/Python artifact, subject to dependency licensing;
- simulator-to-hardware fidelity study;
- chemistry and numerical validation records;
- analytical schedule/crossover model; and
- a peer-reviewed HPC/chemistry co-design submission.

Contact and institutional details: **to be completed by the project team before
sending**.
