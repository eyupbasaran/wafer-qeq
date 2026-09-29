# Algorithmic novelty review for QEq research

Date: 2026-09-09. Scope: primary-source literature and implementability; no SSH, experiment, or physical Cerebras execution. Only simulator and VM access may be assumed. This is a bounded review, not an exhaustive novelty clearance.

## Decision

There is a credible *experiment* to run next, but I cannot honestly label either candidate below a strong paper contribution before its first falsification tests. Most obvious QEq solver improvements already have substantial prior art. The best cheap discriminator is a spectrum-guided polynomial solve versus stable PCG, separating an oracle feasibility upper bound from a genuinely causal spectral-reuse policy. Broad partition/preconditioner co-design is a useful second route but currently has more implementation cost and equally serious novelty overlap.

Any simulator result must be described as simulated cycles/resource use. It cannot establish achieved physical throughput, energy, wafer-scale speedup, or superiority to a GPU measured in wall time.

## Closest literature and what it actually establishes

### 1. QEq pipelining, preconditioning, two RHS and temporal reuse already coexist

O'Hearn, Alperen and Aktulga, **Performance Optimization of Reactive Molecular Dynamics Simulations With Dynamic Charge Distribution Models on Distributed Memory Platforms**, ICS 2019, pp. 150–159. [DOI](https://doi.org/10.1145/3330345.3330359), [author manuscript](https://par.nsf.gov/servlets/purl/10110353).

The manuscript was retrieved and its methods read. It combines one nonblocking global reduction per PIPECG iteration with sparse approximate inverse (SAI) preconditioning. The baseline already simultaneously iterates the two auxiliary systems and extrapolates preceding solutions. The SAI can be reused for tens to hundreds of timesteps; the authors select reconstruction every 250 steps in their experiments. They explicitly identify online tuning of sparsity and reconstruction frequency as future work. They compare full/half matrix storage and test water and amorphous silica from thousands to millions of atoms on Cori. These are direct overlaps, not merely generic solver background. Their paper is based on PuReMD; the exact historical implementation commit and reproducible input bundle have not been verified here. A numerical-method port alone would be incremental.

### 2. Stronger local preconditioners and amortized total cost are established QEq work

O'Hearn, Alperen and Aktulga, **Fast Solvers for Charge Distribution Models on Shared Memory Platforms**, SISC 42(1), C1–C22, 2020. [Publisher](https://epubs.siam.org/doi/10.1137/18M1224684).

The abstract explicitly targets combined preconditioner construction and solver time, with incomplete LU/Cholesky and SAI in open-source PuReMD. Thus fewer iterations or inclusion of setup time is necessary evaluation practice, not novel by itself. Full article access was unavailable through the publisher; no detailed numerical claim beyond the accessible abstract is made here.

### 3. Temporal prediction has stronger alternatives than a previous-charge initial guess

Leven and Head-Gordon, **Inertial extended-Lagrangian scheme for solving charge equilibration models**, PCCP 21, 18652–18659, 2019. [Author preprint](https://arxiv.org/abs/1905.10872), [publication metadata/abstract](https://pubmed.ncbi.nlm.nih.gov/31460521/).

The reported iEL-SCF approach propagates two auxiliary charge variables to initialize the self-consistent solution and reports 50–80% fewer SCF cycles across water, ferric hydroxide, RDX and hexanitrostilbene. This prevents a claim that exploiting smooth time evolution or two auxiliary systems is new. Reduced iteration counts must not be compared directly with our cycle speedups. This review has not independently reproduced their results or verified the exact code release.

### 4. Long-range and matrix-free QEq are active, implemented alternatives

**Accelerating Fourth-Generation Machine Learning Potentials Using Quasi-Linear Scaling Particle Mesh Charge Equilibration**, JCTC 2024. [Open paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11360134/), [DOI](https://doi.org/10.1021/acs.jctc.4c00334).

The accessible primary material describes a matrix-free particle-mesh formulation and constrained/projected CG. A projected single solve or replacing explicit H storage is therefore not a safe novelty claim. This electrostatic model is different from our tapered ReaxFF-style operator; changing the operator would require a clearly separated scientific comparison.

Kaymak et al., **GPU-Accelerated Charge-Equilibration for Shadow Molecular Dynamics in Python**, 2025 preprint. [Full text](https://arxiv.org/html/2503.21176v1), [software](https://github.com/LANL/sedacs).

They implement neighbor lists, Ewald and PME with PyTorch/Triton and apply shadow molecular dynamics to flexible charges. They validate energy behavior, radial distribution functions and charge distributions; use double precision for electrostatic calculations; and report large-system GPU experiments. The shadow formulation reduces the need for tightly converged inner solutions while preserving forces for its shadow potential. This is stronger temporal/accuracy-related prior art than simple warm starts. It is not an apples-to-apples timing baseline for our tapered operator. Reproducing the shadow integrator, training and long MD validation would be a substantial scope expansion, with weak feasibility under simulator-only evaluation.

### 5. Production LAMMPS already handles parallel auxiliary solves and matrix-free H

[LAMMPS qeq/reaxff documentation](https://docs.lammps.org/fix_qeq_reaxff.html), release documentation inspected 2026-09-09.

The Kokkos variant always solves the auxiliary S and T systems in parallel. Its `matfree` option recomputes H entries during application, trading computation against storage. Do not present either capability as ours. This documentation also warns about periodic cells smaller than the cutoff; larger fixtures must respect the operator's periodic-image assumptions.

### 6. Joint communication/convergence partitioning has direct prior art outside QEq

Thune, Cai and Rustad, **On the impact of heterogeneity-aware mesh partitioning and non-contributing computation removal on parallel reservoir simulations**, 2021. [Full paper](https://link.springer.com/article/10.1186/s13362-021-00108-5).

The paper explicitly balances ghost communication against the numerical effectiveness of block-Jacobi preconditioning using graph-edge weights. Its matrices arise from reservoir discretization; the sparsity pattern is fixed while coefficients change. It modifies the open-source OPM Flow simulator. This substantially overlaps with “keep strongly coupled variables together while reducing communication.” A specific dynamic fine-grained mesh mechanism would still need to be demonstrated beyond a weighted graph partition and local block solve.

### 7. Chebyshev, spectral estimation and multiple-RHS hybrids are established

[PETSc KSPCHEBYSHEV](https://petsc.org/release/manualpages/KSP/KSPCHEBYSHEV/) exposes spectral endpoints and Krylov-based estimation; it requires an appropriate SPD operator/preconditioner and is configured as a smoother by default. Our solve baseline must cover the complete spectrum, not inadvertently compare against a smoothing-only configuration.

Golub, Ruiz and Touhami, **A Hybrid Approach Combining Chebyshev Filter and Conjugate Gradient for Solving Linear Systems with Multiple Right-Hand Sides**, SIMAX 29(3), 774–795, 2007. [Publisher](https://epubs.siam.org/doi/10.1137/060649458).

This is explicit prior art for polynomial filtering combined with CG and reuse across multiple RHS. [A 2018 primary preprint](https://library.keldysh.ru/preprint.asp?id=2018-172&lg=e) additionally studies adaptive lower spectral bounds with a Gershgorin upper bound. Bounded searches did not find a directly matching tapered-QEq Chebyshev implementation; that is an unresolved literature gap, not proof of novelty.

## Candidate A: causal spectrum-guided reduction-free epochs

Question: **Can a low-overhead, causal spectral-reuse policy turn evolving QEq solves into predictable polynomial epochs with only periodic global checks, while beating stable PCG at the same final charge accuracy in a fine-grained dataflow mesh?**

The potential contribution would be a quantitatively successful policy and explanation of its regime of benefit, not Chebyshev itself. A fixed-interval Chebyshev port with a hand-tuned degree would be a weak result.

### Cheap host pilot

1. Normalize the operator as S_t = D^(-1/2) H_t D^(-1/2). D can remain fixed when species hardnesses remain fixed.
2. Compare Jacobi-PCG with a stable three-term Chebyshev recurrence on both RHS. Retain independent true-residual, charge conservation and final charge-error checks. Compare identical initial guesses, both cold and causal temporal prediction.
3. First test an exact-current-spectrum **oracle**. This estimates the most favorable possible polynomial work count; dense eigenvalue computation is explicitly excluded from any deployable-method claim.
4. Then use only an initial certified interval [a0,b0] and past/current information. For symmetric S, delta_t = max_i sum_j |(S_t-S_0)_ij| gives the safe widened interval [a0-delta_t,b0+delta_t]. This follows from elementary norm/eigenvalue perturbation bounds and is not a new theorem. Numerical certification requires accounting for errors in the initial endpoints and in computing delta_t.
5. Count endpoint construction/refresh, drift checks, extra SpMVs, halo exchanges, vector work, final checks and any PCG fallback. Unchecked Lanczos Ritz extrema are estimates, not guaranteed bounds.
6. Run chronological trajectories with no future-frame union or data-driven tuning on the evaluation suffix. A CPU pilot distinguishes convergence and numerical feasibility; only matched simulator kernels can determine cycle benefit.

### Kill criteria

- The exact-spectrum oracle already needs enough extra SpMVs that it cannot beat PCG even under an optimistic cost model removing all scalar-reduction time.
- The causal interval becomes nonpositive or excessively loose after very few frames, requiring expensive frequent refreshes.
- The method only wins from a cold start; ordinary extrapolation removes the advantage.
- FP32 stagnation, repeated fallback or verified charge errors eliminate the benefit.
- The advantage vanishes against a stable single-reduction/pipelined CG baseline after matched setup, checking and memory costs.

Even successful pilot results would justify development, not an acceptance prediction. A strong eventual result needs multiple real systems, changing coefficients/topology, meaningful sizes, robust failures/fallbacks, and a simulator evaluation that stays within its claim boundary.

## Candidate B: locality versus preconditioner strength

Question: **Under fixed PE and SRAM budgets, when is it worth keeping more strongly coupled atoms inside each local preconditioner block, even if the mapping increases routed halo cost, across evolving QEq systems?**

This is an established domain-decomposition tradeoff. A publishable version needs an additional fine-grained-mesh mechanism or a demonstrably better selection rule than standard weighted graph partitioning.

Host pilot: at fixed N/P compare identity, RCM, geometric, unweighted graph and normalized-|H_ij| weighted graph partitions. For each use Jacobi and exact local Cholesky block preconditioning; measure both RHS convergence, factor/storage/setup cost, maximum per-PE unique remote input demand, and changes over time. Small exact blocks are a useful optimistic preconditioner test. Do not equate unique remote words with cycles. Keep ordinary PCG's SPD requirements: generic nonsymmetric SAI or restricted additive Schwarz cannot simply be substituted without checking mathematical compatibility.

Kill if no useful Pareto separation remains against standard weighted partitioning, or the necessary blocks exceed available SRAM/introduce prohibitive setup. This route is more costly to implement than Candidate A and should not proceed merely because the partition has a nicer picture.

## Overall recommendation

Run Candidate A's oracle-versus-causal host falsification first. It has a specific algorithmic uncertainty and a low implementation cost. Retain Candidate B as a baseline/alternative if A fails. Do not combine all ideas into an oversized system before finding one demonstrated mechanism. Avoid extended-Lagrangian, ML charge prediction or long-range PME pivots at this stage: those are substantial chemical/modeling projects with strong recent baselines and an unfavorable validation burden under simulator-only access.
