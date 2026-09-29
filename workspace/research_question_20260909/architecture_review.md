# Independent architecture and novelty review

Date: 2026-09-09. Scope: primary-source scan; SDK simulator and VM only. No remote experiment or existing project file was changed. This is a research-direction assessment, not proof of novelty or a publication forecast.

## Bottom line

The strongest defensible direction is **time-to-accurate-solution co-design**, where spatial allocation changes both iteration cost and numerical convergence. A new sparse transport or a larger SpMV profiling exercise is unlikely to be sufficient by itself. Recent work already covers considerably more of that territory than our earlier related-work discussion implied.

I would investigate the following question, conditionally:

> Can a convergence-aware policy choose spatial blocks, local preconditioning strength, and reuse duration that reduces total cost to an independently checked solution across changing sparse systems, under a fixed PE and SRAM budget, better than communication-minimizing partitions and well-tuned fixed policies?

QEq can supply repeated, changing, physically meaningful systems. It must supply enough variation and size to test the mechanism; CHO105 alone cannot. The actual contribution would have to be the policy and its predictive model, supported by out-of-sample evidence. Merely combining block Jacobi, METIS, warm starts, and halo exchange is established engineering.

## Closest sources and what they rule out

### Near-Optimal Wafer-Scale Reduce, HPDC 2024

Primary text: https://arxiv.org/html/2404.15888v4

Sections 3–8 already model depth, distance, endpoint contention, and aggregate word-hops, develop architecture-specific Reduce/AllReduce, automatically generate algorithms, and establish lower bounds. Section 1.4 describes physical CS-2 evaluation and cycle-accurate simulation under ideal conditions. Section 1.5 acknowledges a weaker optimality gap in 2D. The paper's equation includes several costs, so word-hop minimization alone is explicitly insufficient in its framework. A new cost-model claim must extend a defined limitation, rather than rediscover that observation.

### Towards Acceleration of Sparse Matrix-Vector Multiplication on the Cerebras CS-2, SCA/HPCAsia 2026 poster

Primary poster: https://www.sc-asia.org/2026/data/poster/post254.pdf

Orihara, Sakai, and Miyajima evaluate 2D block SpMV on Poisson3Da (13,514 rows, 352,762 nonzeros), using the SDK simulator and 900–3,600 PEs. They show per-PE computation, broadcast, and reduction heatmaps. Their explanation is that the last local computation completion controls total time, while much of the measured collective interval is waiting from imbalance. Thus “larger matrix + per-PE profiling + communication wait is really imbalance” is already directly represented at the target venue. This is a poster, not evidence that a similarly scoped main paper would be accepted.

### SpMV for the Cerebras Wafer-Scale Engine, ISC 2026 research poster

Primary conference abstract: https://isc.app.swapcard.com/event/isc-high-performance-2026/planning/UGxhbm5pbmdfNDQ1NjYxMg==

The abstract reports direct CSR input with arbitrary sparsity, no reordering, host-assisted computation, initial weak/strong scaling, and a host-WSE communication bottleneck. Contributors listed are Daniel Renschler, Johannes Gebert, and Mark Parsons; Jonathan Schafer is the listed presenter. Full device-resident SpMV and Krylov solvers are described as ongoing work. The source supports this abstract-level description only; it does not establish their unpublished implementation details.

### Exploring Sparse Matrix Multiplication Kernels on the Cerebras CS-3, 2026 preprint

Primary text: https://arxiv.org/html/2604.27985

The August 2026 revision studies CSL SpMM and SDDMM with sparse storage, matrix streaming, additional I/O channels, and on-chip output buffering. Evaluation uses synthetic matrices and physical CS-3, with SpMM width 256. It finds sparse-format and transfer overhead increasingly problematic at extreme sparsity. Its discussion explicitly identifies application-level reuse and alternate mapping as future opportunities. It is not a completed resident two-RHS iterative solver, but sparse formats, batching, and storage/communication tradeoffs alone are occupied ground.

### Azul, MICRO 2024

Primary author manuscript: https://feldmann.nyc/micro24_iterative.pdf

Azul is a proposed distributed-SRAM accelerator for irregular iterative solvers. It already maps matrix values and solver dependencies jointly, including SpMV and sparse triangular preconditioning. Section II-C assumes that matrix/preconditioner sparsity is static over timesteps. Section VI-D reports an average 6.16-minute mapping cost, justified by extensive reuse. Therefore resident iterative solvers and solver-DAG-aware mapping are not new ideas. Changing sparsity and bounded preparation cost are a real difference in assumptions, but do not independently establish a new algorithm. Its custom hardware is not an apples-to-apples runtime baseline for CSL on Cerebras.

### SPADA, 2025

Primary paper abstract: https://arxiv.org/abs/2511.09447

Primary implementation: https://github.com/spcl/spada

SPADA specifies placement, streams, and asynchronous work, provides formal routing/data-race/deadlock semantics, and generates CSL with automatic routing assignment. Examples include collectives, dense linear algebra, and stencils; the repository includes simulator tests. A new automatic-safe-routing framework must be differentiated from this existing compiler. The inspected sources do not demonstrate a general topology-changing QEq solver, but absence from these examples is not an exhaustive novelty finding.

### Unstructured Hydrodynamics on Spatial Dataflow Architectures, July 2026

Primary text: https://arxiv.org/html/2607.18650v1

This paper already combines local execution cost, instruction/data SRAM limits, communication, and joint code/data decomposition. It supplies reusable 3D neighborhood communication and code generation, including DSD-aware transformations, and evaluates LULESH. This substantially overlaps a generic “model-guided rows/PE plus communication choice” proposal. Its explicit hydrodynamic stepping does not optimize iterative-solver convergence, making convergence-dependent spatial decisions a potentially substantive additional axis.

### Wafer-scale molecular dynamics, 2024

Primary texts: https://arxiv.org/html/2405.07898 and https://arxiv.org/html/2411.10532

These EAM studies already use locality-preserving atom placement, bounded neighborhood multicast, neighbor-list screening/skin, and periodic greedy remapping. The first evaluates remapping intervals and amortization; the later work distributes atom interactions across multiple cores. Therefore moving atoms, reusing neighborhood routes, or tuning atoms/PE is not by itself a new wafer-scale idea. QEq adds repeated global linear solves; a contribution must demonstrate why that changes the optimal policy. EAM and QEq also have different mathematical workloads, so EAM performance numbers are not QEq reference speedups.

### QEq solver optimization, ICS 2019

Primary manuscript: https://par.nsf.gov/servlets/purl/10110353

O'Hearn, Alperen, and Aktulga already combine single-allreduce nonblocking pipelined CG with sparse approximate inverse preconditioning for reactive MD. Thus “reduce synchronizations + stronger preconditioner for QEq” is directly prior art. A targeted search did not find a Cerebras s-step QEq paper; this is only a search result, not proof that none exists. Block-Jacobi/domain-decomposition and adaptive solver selection are also established techniques and need their own focused literature comparison before any algorithmic novelty claim.

## Candidate A: numerical-convergence-aware spatial policy

### Concrete method worth testing

Start with a small fixed family of legal implementations: equal-resource spatial partitions, local block sizes/preconditioners, and a compiled exact halo transport. Fit a separable model of local work, gather/routing, scalar collectives, and memory from bounded calibration kernels. Predict convergence using a short, explicitly charged pilot or history from previous systems. Choose a policy for total remaining solve cost; include factorization/inspection/data-update cost and fallback when prediction is unreliable.

The scientific question is whether graph-cut/traffic objectives choose the wrong allocation because matrix values and conditioning change iteration count. It is falsified if their selected configuration already matches the full-solve optimum, or if a single fixed configuration dominates the proposed policy across held-out systems.

The model must predict **decisions**, not merely retrospectively fit times. Evaluate selected-to-oracle regret, preparation cost, full-solve cycles, residual/charge checks, and failure rate on held-out sizes and trajectories. A complex learned selector is unnecessary unless a simple explicit model fails.

Keep an SPD preconditioner fixed within each ordinary PCG solve. Changing it mid-solve requires a mathematically appropriate flexible method. A new partition can alter accumulation order, so compare achieved accuracy, not blindly demand identical iteration counts or bitwise vectors across algorithms.

### Strongest objections

1. This may collapse to ordinary weighted partitioning plus block Jacobi; that would be insufficient novelty.
2. A cheap spectral/convergence predictor may be inaccurate, and repeated pilots may consume all benefit.
3. Block preconditioning may be expensive or offer negligible improvement for the chosen QEq systems.
4. Code and buffers share tight local memory; factorization and overlap may be impractical.
5. Existing QEq PIPECG/SAI can change the baseline enough to erase an apparent win.

Proceed only if a host feasibility sweep demonstrates a useful tradeoff before investing in CSL implementations.

## Candidate B: synchronization avoidance versus halo expansion

> When does reducing Krylov synchronization on a fine-grained mesh lose more to extra local work, expanded dependency neighborhoods, memory, and finite-precision corrections than it saves, and can a model select the lowest-cost stable formulation?

A fixed family such as conventional CG, PIPECG, and a very small s-step implementation would test a sharper architecture/algorithm interaction than further AllReduce tuning. The contribution cannot be the existing recurrences. It would need a useful predictive crossover model including actual sparse topology, memory bounds, global-collective distance, and measured loss-of-accuracy recovery cost. QEq's two RHS and timestep reuse are workload properties, not novelty by themselves.

This candidate has greater implementation and numerical risk than Candidate A. The low intrinsic latency of wafer collectives may mean conventional CG wins everywhere reachable in the simulator. That is a valid negative result but not automatically a strong paper. Do not implement several new solvers before checking a quantitative upper bound on potential synchronization savings against extra work.

## Exact reusable halo transport: useful supporting component

A compile-once transport with runtime sparse indices and verified updates is worthwhile infrastructure, but not the main research question yet. It must beat a competent compile-once generic SDK-style path. A baseline that recompiles for every matrix change would manufacture a preparation advantage. A future-union of all trajectory edges also gives the specialized method information unavailable to an online deployment.

## Simulator-only evidence requirements

- Report simulated device cycles and measured host preparation wall time separately. Any combined time is a projection with stated clock/I/O assumptions, not measured hardware time-to-solution.
- Do not claim device energy, thermal behavior, real host-device bandwidth, or physical full-wafer speedups.
- Use matched PE budgets, matrix values, stopping requirements, and validation policy. Count all active compute and routing PEs, not just owners.
- Validate representative settings with the actual SDK simulator, not only a home-built packet model. Use broad host-side structure/numerics sweeps to select a bounded simulator campaign.
- Include an independently reproduced generic baseline and a deliberately simple policy. Report failed configurations and memory/code infeasibility.
- Avoid only comparing against CHO105 or synthetic replication of the same motif. Genuine independent systems plus controlled synthetic stressors are needed to separate chemistry, geometry, and scale effects.

## Recommendation to the main investigation

Do not promise a strong paper from any question yet. First establish whether numerical/spatial co-design exhibits a nontrivial, reproducible crossover on larger genuine systems. If it does, Candidate A offers an implementable way to turn that observation into a method. If it does not, adding an adaptive selector is unjustified. Candidate B is a reserve question only if a synchronization-versus-extra-work bound identifies enough headroom. Generic kernel selection, dynamic halo routing, and profiling should currently be treated as supporting mechanisms, with modest novelty claims.
