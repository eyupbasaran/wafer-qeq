# WaferQEq execution roadmap v2

Status: historical; superseded on 2026-07-25 by
`ACCEPTANCE_PLAN_2026-07-25.md` and `NEXT_MOVES_2026-07-25.md`.

Authority for current work: `NEXT_MOVES_2026-07-25.md`.

## Workstream A: close M4 without changing its hypothesis

1. Finish the authoritative V2 runner, ABI, static tests, and campaign wrapper.
2. Compile only `layout_m4_sparse_multicast_v2.csl` under the pinned WSE-3 SDK.
3. Run fresh timer-free P and S qualification with device-read schedule validation.
4. Freeze qualification, compiled tree, SDK, source, inputs, and wrapper in the pre-run manifest.
5. Run the fixed fresh-process order P,S,S,P.
6. Retain the result whether S is faster or slower.

M4 answers one narrow question: whether pruning exact terminal sets helps on dense CHO105 after packing is controlled. It is not the flagship paper.

## Workstream B: establish whether a publishable region exists

Build a host-only evaluator before another large CSL implementation.

Inputs:

- causal QEq graph traces from stable, moderate-churn, and reactive regimes;
- sizes from roughly `10^3` toward `10^5+` atoms;
- multiple cutoff, skin, density, and trajectory-reuse settings.

Methods:

- row-major placement;
- geometry projection;
- Morton and Hilbert ordering;
- Santos-style greedy remapping;
- graph/hypergraph placement;
- dense collective;
- uniform square-neighborhood multicast;
- exact unicast/ghost exchange;
- exact selective multicast; and
- a hybrid per-source or per-region choice.

Metrics:

- maximum directed-link load;
- dilation and stage count;
- injection and receiver load;
- task/color/route feasibility;
- accepted and transit payload;
- physical operation count;
- memory per PE; and
- build, upload, patch, and amortization cost.

Go forward only if multiple real regimes show a credible critical-path advantage, not merely fewer aggregate word-hops.

## Workstream C: create the actual research contribution

Formulate the joint atom-placement, multicast-tree, packing, and conflict-free epoch problem under WSE constraints.

Deliver:

1. lower bounds for dilation, link congestion, injection, and receiver acceptance;
2. exact ILP or Steiner comparisons for small graphs;
3. a scalable heuristic with measured optimality gaps;
4. causal cutoff-plus-skin schedule reuse and incremental repair;
5. a hybrid sparse/dense selector; and
6. code generation that requires no graph-change recompilation.

The next device kernel is selected from this analysis. Do not simply scale the current row-spine schedule.

## Workstream D: integrate the complete solver

After a device communication design passes:

1. replace only `gather_p` in one QEq PCG update;
2. prove bitwise or tolerance-bounded recurrence parity;
3. integrate the complete dual-system solve;
4. include reductions, independent convergence, charge reconstruction, preconditioning, and schedule management;
5. compare against simultaneous CG, PIPECG where legal, and LAMMPS OpenMP/Kokkos; and
6. report complete QEq and MD-step impact with chemistry and dynamics guardrails.

Dual RHS, warm starts, and pipelined CG are baselines or workload properties, not novelty claims.

## Workstream E: model, hardware, and paper

- Freeze complete workload groups as held-out before fitting.
- Predict critical-path cycles and arm choice.
- Target at most 10% held-out cycle MAPE, at most 5% median selection regret, and a choice within 5% of oracle on at least 90% of held-out cases.
- Obtain physical WSE-3 access and reproduce performance direction, ranking, correctness, and scaling.
- Keep schedule-management overhead below 5% in claimed reuse regimes.
- Seal raw counters, source, compiler output, manifests, and regeneration scripts.

Venue decision:

- PASC for end-to-end chemistry co-design;
- ICS for a general compiler with bounds;
- SC only as a hardware-scale stretch target.

## Immediate next actions

1. Finish the local M4 compile bundle.
2. Restore access to the simulator host and run compile qualification.
3. Execute M4 exactly as preregistered.
4. Export the first three causal larger graph traces.
5. Implement the host congestion/lower-bound evaluator.
6. Decide whether the next kernel is selective, dense, or hybrid from that evidence.
7. Begin WSE-3 partner/access discussions now; do not wait for the simulator study to finish.
