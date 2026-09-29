# WaferQEq flagship paper contract v2

Status: **historical working contract; superseded on 2026-07-25 by
`ACCEPTANCE_PLAN_2026-07-25.md` and `NEXT_MOVES_2026-07-25.md`**

Planning date: 2026-07-25.

This contract supersedes the candidate-contribution framing in `paper-contract-v1.md`. It changes no completed Gate E evidence and no frozen M4 Gate F0 preregistration.

## Novelty correction

The paper must not claim novelty for:

- one atom per WSE PE;
- horizontal-then-vertical neighborhood multicast;
- trajectory-local atom remapping;
- a WSE performance model;
- sparse kernels on CS-3;
- the first language, IR, compiler, placement system, or correctness semantics
  for spatial dataflow/WSE programs;
- offline sparse-graph load balancing, placement, fanout routing, or
  fine-grained synchronization as general ideas;
- simultaneous iteration over QEq's two right-hand sides;
- trajectory extrapolation or warm starts;
- pipelined CG or reusable sparse approximate-inverse preconditioning; or
- generic spatial sparse-compilation and multicast-tree generation.

Those areas are covered by prior WSE molecular dynamics, QEq, sparse-kernel, collective, and spatial-architecture work. The nearest mandatory comparisons include:

- Santos et al., SC 2024, “Breaking the Molecular Dynamics Timescale Barrier Using a Wafer-Scale System”: <https://arxiv.org/pdf/2405.07898>
- O'Hearn et al., ICS 2019, “Performance Optimization of Reactive Molecular Dynamics Simulations With Dynamic Charge Distribution Models on Distributed Memory Platforms”: <https://par.nsf.gov/servlets/purl/10110353>
- Aktulga et al., concurrent ReaxFF/QEq optimization: <https://arxiv.org/pdf/1706.07772>
- Shah et al., 2026 CS-3 SpMM/SDDMM study: <https://arxiv.org/abs/2604.27985>
- Gianinazzi et al., SPADA, a WSE-targeting spatial-dataflow language, IR,
  semantics, and multi-level CSL compiler: <https://arxiv.org/abs/2511.09447>
- Luczynski et al., 2026, joint code/data decomposition, SFC neighbor mapping,
  communication modeling/library, generated CSL, and physical CS-2 LULESH:
  <https://arxiv.org/abs/2607.18650>
- Stawinoga et al., an MLIR-based WSE stencil compiler pipeline:
  <https://arxiv.org/abs/2601.17754>
- Kapre and DeHon, 2011, an offline NoC traffic compiler for sparse graph
  workloads with load balancing, placement, fanout routing, and fine-grained
  synchronization: <https://doi.org/10.1155/2011/745147>
- Haeupler, Hershkowitz, and Wajc, ICALP 2021, near-optimal schedules for
  simultaneous multicasts on fixed trees:
  <https://doi.org/10.4230/LIPIcs.ICALP.2021.78>
- Zhuang et al., MLSys 2023, broadcast, load balancing, and scheduling for
  many-to-many cross-mesh multicast:
  <https://proceedings.mlsys.org/paper_files/paper/2023/hash/a42cbafcabb6dc7ce77bfe2e80f5c772-Abstract-mlsys2023.html>
- Sun et al., 2026, precedence-safe compatible batching through weighted
  clique partitioning, contracted-DAG acyclicity, Lagrangian pricing/repair,
  and FPGA-oriented lowering: <https://arxiv.org/abs/2606.31481>
- topology-aware collective synthesizers including TACCL, TACOS, PCCL, and
  ForestColl: <https://arxiv.org/abs/2111.04867>,
  <https://arxiv.org/abs/2304.05301>, <https://arxiv.org/abs/2606.07019>, and
  <https://arxiv.org/abs/2402.06787>
- LAMMPS-Kokkos QEq/ReaxFF optimization, including sparse-matrix and two-solve
  reuse context: <https://arxiv.org/abs/2508.13523>
- quasi-linear particle-mesh QEq: <https://arxiv.org/abs/2403.02155>
- GPU shadow-QEq: <https://arxiv.org/abs/2503.21176>
- Luczynski et al., “Near-Optimal Wafer-Scale Reduce”: <https://arxiv.org/abs/2404.15888>
- SHIRO: <https://arxiv.org/abs/2512.20178>
- Quartz: <https://doi.org/10.1145/3725843.3756035>

## Revised candidate contribution

Working title:

> WaferQEq: Compiling Persistent Irregular Small-k Krylov Communication for a Wafer-Scale Engine

Candidate paper question:

> Can a WSE-specific compiler and runtime jointly optimize atom placement, exact irregular terminal-set multicast, conflict-free scheduling, causal trajectory reuse, and sparse/dense selection for resident small-k iterative SpMM, and thereby accelerate complete QEq solves?

The defensible novelty center is narrower than a generic WSE compiler: a
certifying optimizer for arbitrary irregular **multi-hop shared multicast**
with activation-aware packing/scheduling, causal persistent reuse, checkable
lower-bound gaps, and dense/selective/hybrid plan choice. The paper must show
this delta explicitly against SPADA, prior sparse NoC traffic compilation, the
SC24 WSE MD mapping, the 2026 LULESH SFC/model pipeline, and existing CS-3
sparse kernels. It must also distinguish variable-payload co-packing and its
cross-value causal precedence from classical fixed-tree simultaneous multicast
scheduling and accelerator collective synthesis. It must not claim that
precedence-aware batching, batch-DAG contraction, or clique-partition
optimization is itself new; the claimed delta is joint tree/pack/epoch
selection under concurrent mesh-link, payload, PE, and device constraints.

QEq supplies an unusually demanding workload:

- a resident sparse matrix whose graph evolves over an MD trajectory;
- `k=2` vectors repeatedly multiplied by the same matrix;
- tiny per-source payloads;
- exact global charge and solver-reduction requirements; and
- many iterations over which routing and placement costs may be amortized.

These properties motivate the contribution, but dual RHS, PCG, warm starts, and QEq itself are not claimed as new.

## Required technical novelty

The flagship contribution requires all three components below.

### 1. Joint WSE mapping, routing, and scheduling

Define a formal optimization problem that jointly selects:

- atom-to-PE placement;
- a rectilinear multicast tree or dense-collective choice for each source or source group;
- packing of co-traveling small-k payloads;
- conflict-free epochs under WSE color, task, queue, router, memory, and injection constraints; and
- optional hybrid selective/broadcast regions.

The objective must model critical-path cycles, not total word-hops alone. It must include maximum directed-link load, dilation, injection load, receiver work, task activations, stage barriers, and local storage.

Provide lower bounds for at least dilation, maximum link congestion, injection, and receiver acceptance. On small graphs, compare generated schedules with exact ILP or Steiner-style solutions. On larger graphs, report optimality gaps against the strongest computable bound.

### 2. Causal persistent operation

Trajectory claims must use only past and current state. A valid policy may use a cutoff-plus-skin union graph, but it must:

- define when a schedule is reused, patched, or rebuilt;
- include graph construction, placement, schedule generation, upload, and switching costs;
- require no future-frame oracle;
- require no per-change CSL recompilation; and
- bound or measure the amortized reconfiguration cost.

The target is less than 5% amortized schedule-management overhead in the regimes claimed beneficial.

### 3. Hardware-calibrated hybrid selector

Build a selector over legal exact communication strategies:

- optimized dense SDK collective;
- accepted packed exact planar exchange;
- a Santos-style uniform square-neighborhood control where applicable;
- exact unicast/ghost exchange;
- exact graph-selective multicast; and
- the proposed hybrid per-source or per-region schedule.

Predict cycles and choose an arm from schedule features. Evaluation must reserve complete chemistry/size/trajectory groups as held-out cases and report:

- cycle MAPE;
- wrong-arm rate;
- regret relative to the measured oracle arm;
- performance by sparsity/locality/churn regime; and
- ablation of every model term.

The flagship target is at most 10% held-out cycle MAPE and at most 5% median selection regret, with the chosen arm within 5% of oracle on at least 90% of held-out cases.

## Role of M4 Gate F0

M4 remains a valid preregistered mechanism experiment. It tests whether exact irregular terminal pruning can beat a same-image packed-exact control for one dense CHO105 graph.

Its host schedule reduces payload word-hops from 21,840 to 12,576, but proposed physical sends fall only from 2,100 to 2,017 and one PE receives up to 98 of 105 owners. Therefore:

- M4 can validate correctness, ABI, causal scheduling machinery, and task-cost dominance;
- M4 cannot establish the revised compiler/runtime contribution;
- a slow M4 result is retained as evidence that traffic volume is an inadequate objective; and
- CHO105 is a dense-end sanity case, not the paper's scaling workload.

The frozen M4 progression rule remains unchanged. Passing M4 authorizes one-update PCG integration; it does not by itself authorize a flagship speedup claim.

## Benchmark and baseline contract

The paper requires source-exact QEq graphs from at least three causal trajectory regimes:

1. stable/cold low-churn structure;
2. liquid, interface, or moderate-churn structure; and
3. reactive or high-temperature high-churn structure.

Scale should span roughly `10^3` atoms through the largest physical-WSE case available, targeting `10^5+` atoms if memory and partner access permit. Freeze complete family/size/temperature/cutoff groups as held-out cases; adjacent frames from one trajectory must not be split across training and test.

Placement baselines must include row-major, geometry projection, Morton or
Hilbert ordering, a Santos-style greedy remapping policy, and a graph or
hypergraph partitioner. Communication baselines must include the four controls
listed in the selector section. Solver context must include LAMMPS
OpenMP/Kokkos QEq, simultaneous dual iteration, PIPECG where legal, and
iEL-SCF as a numerical-method context.

Where source/tooling permits, add a SPADA or equivalent manual explicit-stream
implementation for the expressible subset, plus a streamed sparse baseline
modeled after the published CS-3 SpMM design. The key mechanism comparisons
must hold placement fixed for unicast versus shared multicast and separately
ablate placement, multicast, packing, scheduling, persistence, and full joint
optimization.

The fixed-placement controls must include a Sun-style candidate-batch and
Lagrangian-pricing pipeline adapted to the same fixed trees and CMPS verifier,
in addition to the simultaneous-multicast and Zhuang-style controls. Its
candidate generation, repair, and scheduling time count against the same
budget.

Report:

- schedule feasibility and resource usage;
- critical stages and maximum link load;
- accepted versus transit payload;
- task and DSR operation counts;
- memory per PE;
- schedule build/upload/reuse cost;
- SpMM, reduction, iteration, QEq-solve, and full MD-step time;
- residual, KKT, charge-neutrality, FP64 charge error, tolerance sensitivity, and NVE energy drift; and
- physical-system variability, power, and energy only when measured.

## Paper-strength success gates

The flagship paper remains on the performance track only if:

1. qualification and provenance pass for every reported arm;
2. selective or hybrid communication wins by at least 20% at kernel level over the strongest WSE baseline in multiple real regimes;
3. the complete selected QEq solver achieves at least 1.25x geometric-mean speedup on at least 80% of preregistered larger workload/size pairs;
4. schedule management remains below 5% amortized overhead in the claimed reuse regimes;
5. the held-out selector targets above are met;
6. every chemistry regime passes the numerical and dynamics guardrails;
7. physical WSE-3 results reproduce direction and ranking; and
8. every headline value regenerates from a sealed artifact manifest.

If exact sparse communication does not expose a broad favorable region after two mechanism-driven optimization rounds, stop the faster-QEq claim. A compiler/model paper remains viable only with formal insight, low optimality gaps on small cases, and strong held-out regret results.

## Venue strategy

- **PASC first** if the final paper demonstrates complete QEq/ReaxFF co-design, chemistry validity, scientific regimes, and physical WSE-3 benefit.
- **ICS first** if the dominant result is a general WSE mapping/routing/scheduling compiler with bounds and broad sparse-iterative workloads.
- **SC as a stretch target** only with large physical WSE-3 scale, strong production baselines, end-to-end impact, and a clear advance beyond the SC 2024 MD design.

Simulator-only CHO105 evidence is insufficient for any flagship version of this paper.

## Immediate go/no-go sequence

1. Complete M4 V2 compile and timer-free qualification.
2. Retain the preregistered P,S,S,P simulator result without regard to sign.
3. In parallel, export causal trajectory graph traces at materially larger sizes.
4. Build a host mapping/routing evaluator with directed-link congestion and lower bounds.
5. Compare row-major row-spine routing against geometry, space-filling, graph, and Santos-style controls before investing in full PCG.
6. Select the next device implementation from predicted critical-path improvement, not hop reduction.
7. Secure physical WSE-3 access before treating a top-tier submission schedule as credible.
