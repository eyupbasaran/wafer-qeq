# Research directions for QEq on spatial accelerators

## Technical summary

The strongest concrete outcome is a better standard baseline on a larger input, together with the rejection of several easy novelty claims. A simple coefficient-strength grouping improves both iteration counts and aggregate remote-data requirements compared with input ordering and coordinate Morton ordering. This weakens the immediate case for a complicated adaptive method. No investigated direction can yet honestly be described as a demonstrated, very strong publication contribution.

The best remaining, conditional question is: **With ownership fixed on a spatial processor mesh, can memory-budgeted, critical-path-aware overlap selection beat tuned local, uniform-overlap, and coefficient-grown preconditioners in complete verified solve cycles?** QEq supplies repeated systems, two right-hand sides, a physical accuracy target, and changing coefficients. The intended contribution would be a specific resource-aware selection and execution mechanism. Using QEq or using Cerebras alone would not establish novelty.

CPU pilots now provide a larger, source-faithful 3,000-atom water reconstruction. They reject an initially attractive spectral-reuse rule and show that a standard grouping removes much of the apparent conflict between two naive orderings. The remaining worst-owner memory and halo differences justify measuring bottlenecks, but do not establish a cycle reduction. Only simulator and VM access are available, so any eventual architectural performance claim must remain explicitly simulator-based.

The immediate recommendation is to qualify the larger source data and establish the strong standard baseline before implementing selective overlap. A two-to-three-day feasibility screen can decide whether a new mechanism is warranted. A credible new main paper by the 13 September 2026 HPC Asia deadline is unrealistic from this state. That is a judgment about the missing evidence and implementation, not a prediction of an acceptance probability. The official 2027 call also states that there is no revision/rebuttal process.[1]

## Existing results and the professor's criticism

The criticism identifies the right evaluation unit: the complete charge solve. An isolated improvement in vector exchange cannot establish a solver improvement when it changes processing-element count, local work, synchronization, or iteration count. In the existing multirow comparison, the three-row configuration is approximately 18.7% slower overall despite a substantially shorter vector-gather phase. That is a useful diagnostic result, not a competitive algorithmic advance.[L1]

The latest detailed profile is qualified with caveats. Its local SpMV call-site interval accounts for about 9.7% of the instrumented one-row timeline and 27.5% of the three-row timeline; vector gathering accounts for about 32.9% and 15.9%. The SpMV envelope includes call/return and boundary costs. The remaining approximately 57% is an aggregate of other work. These are PE-local mean decompositions, not measurements of a single distributed critical path. The remainder cannot be relabeled as pure chemistry, pure communication, or avoidable overhead.[L1]

This evidence does not support the assertion that QEq is 99% SpMV. It does support the need to measure reductions, vector operations, convergence checks, gather/packing, preconditioner application, and load imbalance separately. A validation-heavy benchmark can also contain work absent from a production solver. Its safety checks should remain enabled in correctness runs, while intrinsic solver costs and harness costs are separately accounted for.

The current CHO105 prototype remains valuable as a regression case. It is too small and too restricted to support broad performance claims. The frame-zero matrix has 4,239 nonzeros including the diagonal, approximately 38.4% density. The current gather paths replicate the two vectors rather than implement a general selective halo exchange. The row-to-PE allocation is a simple contiguous rule, not a demonstrated competitive graph partition.[L1]

## Workloads and measurement definitions

For a symmetric positive-definite QEq Hessian H, the constrained problem is to minimize one half q-transpose H q plus chi-transpose q, subject to the sum of charges being Q. The implementation solves Hs = -chi and Ht = 1, then forms q = s + alpha t, where alpha = (Q - sum(s))/sum(t). The two auxiliary residuals, total-charge error, and constrained stationarity must all be checked. A small recurrence residual alone is insufficient evidence of accurate charges.

Three kinds of evidence are kept separate throughout this note:

- **Numerical work:** CPU iteration counts and matrix-vector applications at a stated precision and true-residual tolerance.
- **Structural communication:** the number of distinct remote vector entries required by each owner, summed over owners. Repeated destinations count separately. This excludes routing distance, contention, packet overhead, and overlap.
- **Execution cost:** measured simulator cycles on matched executable configurations. No new execution-cost measurement was made in these research pilots.

The water input is the official LAMMPS ReaxFF water example at commit c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf. It contains 3,000 atoms, 1,000 oxygen and 2,000 hydrogen, in a periodic cube of side approximately 31.04 angstrom. The matrix was reconstructed using the pinned source formula and parameters, without diagonal repair or a changed cutoff. The constructor first reproduced all sixteen existing CHO105 matrix patterns, with maximum entry discrepancy about 2.02e-14. This supports the reconstruction procedure; it does not replace an exact water export from LAMMPS or validate a water trajectory.[2, L2]

The reconstructed water matrix has 1,259,866 nonzeros, approximately 14.0% density, and a mean of about 420 entries per row. Extremal Ritz estimates of the diagonally scaled matrix are positive, but their residual checks are not a proof of global positive definiteness. The stored FP64 CSR representation uses about 15.1 MB. A dense 16-frame representation would already exceed 1 GB, so the old dense dataset path is a poor foundation for scaling.[L2]

The example's short input run is not an equilibrated research trajectory. Consecutive OHH records were also not authenticated as molecular triples. A strict nearest-oxygen grouping check was ambiguous. No molecule-preserving partition is claimed. Larger data must be generated and checked by the source engine, with force-field, cutoff, periodic-boundary, and atom-identity provenance retained.

## Numerical and locality pilots

### Spatial ordering changes block-preconditioner effectiveness

The following exact lookup table reports separate CPU FP64 CG solves from zero, with independently recomputed relative true residual at most 5e-6. Block size changes within fixed twelve-row ownership; the same block-3 and block-6 numerical configurations can also be accounted for under six-row ownership. These are individual right-hand-side iteration counts, not measured simultaneous dual-RHS cycles.[L3]

| Ordering | Block size | Iterations for -chi | Iterations for 1 |
|---|---:|---:|---:|
| Input order | 1, Jacobi | 37 | 29 |
| Input order | 3 | 32 | 24 |
| Input order | 6 | 31 | 24 |
| Input order | 12 | 31 | 24 |
| Coordinate Morton | 1, Jacobi | 37 | 29 |
| Coordinate Morton | 3 | 40 | 28 |
| Coordinate Morton | 6 | 37 | 27 |
| Coordinate Morton | 12 | 34 | 26 |

Morton ordering reduces aggregate unique remote inputs by 44.97% at twelve rows per owner and 28.84% at six rows per owner. Its small block preconditioners are less effective in several cases. This is an observed numerical/locality conflict in these simple controls. A stronger standard grouping may resolve it. Neither the percentages nor the iteration counts select a fastest device configuration.

The memory accounting is restrictive. At six rows per owner and block size six, the maximum matrix/index, two-RHS halo, and factor storage is 28,082 bytes for input order and 23,892 bytes for Morton. This leaves 21,070 or 25,260 bytes from 48 KiB before code, local vectors, runtime state, alignment, and other scratch. Roughly 20 KB of unchanged solver code consumes most of the first margin. Twelve-row retained-buffer configurations leave only approximately 1–9 KB and are incompatible with that unchanged code image.[L3]

An independent preconditioner-action check used Cholesky solves instead of the main pilot's cached inverse. It reproduced the checked iteration counts. A tighter 1e-8 tolerance also showed that larger blocks can be worse: input-order block three took (47, 39) iterations, versus (48, 41) for block six. Both checks still use SciPy CG, so they are not independent implementations of the entire Krylov method.

### A standard grouping removes much of that conflict

A deterministic control grows each six-row group by the largest sum of normalized coefficient magnitudes, abs(Hij)/sqrt(Hii Hjj), to its current members. Completed groups can then be ordered by their spatial centroids without changing block membership. This is a conventional strength-based heuristic, not an invented partitioner or an inferred molecule grouping.[L8]

| Six rows per owner, block size six | Iterations for -chi | Iterations for 1 | Total remote inputs | Worst-owner remote inputs | Maximum structural bytes |
|---|---:|---:|---:|---:|---:|
| Input order | 31 | 24 | 484,112 | 1,616 | 28,082 |
| Coordinate Morton | 37 | 27 | 344,507 | 1,072 | 23,892 |
| Strength-based groups | 28 | 21 | 293,046 | 1,288 | 25,638 |

All three use 500 logical owners and independently pass the same true-residual threshold. Strength grouping reduces aggregate remote inputs by about 39.5% relative to input order while improving both iteration counts. It also beats the naive Morton control on both aggregate metrics. At tolerance 1e-8, its (44, 37) iterations remain below input order's (48, 41) and Morton's (55, 45).[L8]

This is useful engineering progress and a stricter future baseline. It substantially weakens the claim that the earlier locality/convergence conflict requires adaptation. It is not universal dominance: Morton retains a smaller worst-owner halo and structural footprint. Those differences may affect the distributed critical path more than totals. No device winner is established.

### Warm starts are a required baseline

The existing sixteen frames span only 3.75 femtoseconds. Their maximum atomic displacement is about 0.151 angstrom, and the adjacent interaction patterns change very little. At relative tolerance 5e-6 with the existing eight-step refresh convention, total paired update rounds fall from 773 with zero starts to 370 with previous-step starts and 261 with linear extrapolation. A four-history predictor takes 308 rounds because its startup cost changes the short-window result. These are solver-owned histories, not future or source-reference solutions injected as starts.[L4]

These results show why zero-start-only comparisons would exaggerate the value of a new repeated-solve method. They do not demonstrate new predictor algorithms. Extrapolation and repeated-QEq solver optimization are already present in prior work.[3]

### A simple reduction-avoiding candidate failed its practical test

Chebyshev iteration removes inner-product reductions from ordinary update steps if a useful spectral interval is available. The polynomial recurrence is classical. A CPU pilot checked both an oracle interval using the current spectrum and a causal interval based on frame-zero estimates plus the current matrix drift.[4, L5]

The causal rule becomes unusable at frame four: its lower bound falls below zero although the measured minimum eigenvalue remains about 0.097. This means that this inexpensive bound is too conservative. It does not mean that the matrix becomes indefinite or that all spectral reuse is impossible.

In the FP32-labelled host pilot with four-history starts, the whole sixteen-frame count is 384 paired matrix applications for oracle Chebyshev versus 289 for PCG without periodic refresh. Over frames four through fifteen, the counts are 140 versus 141. That one-call difference is not meaningful speedup evidence: the oracle has uncharged spectral information, each method produces its own approximate history, and some convergence diagnostics and charge checks use FP64. An independent audit confirmed the recurrence and accounting while flagging those interpretation limits.[L5]

The larger water screen gives the same caution. At tolerance 5e-6, FP32 host Jacobi-CG uses 38 and 30 applications for the separately solved right-hand sides. The oracle Chebyshev run uses 56 paired applications with seven convergence-check events. These water counts exclude the final independent FP64 residual recomputation for both methods and use a different accounting boundary from the CHO105 ledger. All independently checked auxiliary residuals pass. The spectral interval is padded from Ritz estimates, not certified, and obtaining the endpoint estimates cost 1,382 operator applications. This is a tradeoff requiring measured reduction costs and genuine reuse; it is not an established improvement.[L6]

## Prior work limits the novelty claim

The closest literature is broader than one Cerebras communication paper. The contribution needs to survive comparison along numerical, mapping, and architectural dimensions.

| Prior work | Relevant overlap | Remaining distinction to test |
|---|---|---|
| O'Hearn, Alperen and Aktulga, ICS 2019 | Pipelined CG, approximate-inverse preconditioning, extrapolation and repeated QEq | A fixed-SRAM mesh execution policy, evaluated against these numerical baselines |
| Vecharynski, Saad and Sosonkina | Coefficient-aware SPD partitioning for preconditioned iterative solves | Actual spatial critical-path and memory constraints beyond cut or convergence alone |
| Fritzsche et al., SISC 2013 | Selectively growing overlapping blocks according to coupling strength | Resource-priced admission under measured mesh costs, against equal-byte selective growth |
| PETSc ASM/GASM | Numerical subdomains need not coincide with process ownership | A specific selection and execution mechanism; decoupling itself is established |
| Fu et al., JCAM 2014 | Numerical aggregates and hardware patches balance limited on-chip resources against convergence | A specific mesh-critical-path admission mechanism beyond resource-aware block sizing |
| Azul, MICRO 2024 | Solver-wide data placement and amortized mapping for repeated sparse solves | A concrete WSE mechanism and validated prediction, not solver-wide framing alone |
| WSE molecular dynamics | Spatial atom placement, neighbor exchange, skins and reuse | Globally coupled charge convergence and preconditioning costs |
| Recent Cerebras SpMV work | General sparse data paths, distribution and detailed profiling | Full verified iterative solves with numerical/resource interaction |

ICS 2019 is a required numerical reference. It optimizes QEq using pipelined communication and preconditioning and studies much larger systems. Reusing a preconditioner or extrapolating charges cannot be presented as new here. The matrix model, precision, stopping policy, and target architecture must be matched before importing any performance comparison.[3]

Coefficient-aware partitioning and strong-coupling overlap are especially direct novelty constraints. Vecharynski and coauthors explicitly use coefficients to improve preconditioned SPD solves. Fritzsche and coauthors grow overlapping blocks using selected couplings. PETSc already permits distributed numerical subdomains. Therefore, "keep strong interactions together" and "separate numerical blocks from PE ownership" are established ideas.[5–7]

Azul already takes a solver-wide view and amortizes expensive placement over repeated solves. Recent wafer-scale unstructured-hydrodynamics work models code, data, local execution, and communication together. Fu and coauthors explicitly relate GPU resource-limited hardware patches to numerical aggregate/block-relaxation effectiveness. These make a generic cost-model-guided mapping proposal insufficiently distinctive. The additional numerical-convergence dimension matters only if a concrete method improves decisions under realistic costs.[8, 9, 15]

WSE molecular-dynamics research already uses atom placement, neighbor communication, and amortized remapping. QEq adds a global iterative charge solve, but that difference alone is an application distinction. Daniele De Sensi's collective-communication work also models more than aggregate word-hops, including latency depth and contention. "Fewer word-hops need not mean fewer cycles" is a useful lesson here, not a new general finding.[10, 11]

A 2026 Cerebras SpMV poster already profiles a 13,514-row matrix across hundreds to thousands of PEs. The SDK provides a generic hypersparse SpMV baseline. The HLRS public SpMV implementation adds a relevant host-assisted/streamed comparison, with newer resident-vector design work requiring version-specific treatment. A compile-once baseline must be allowed wherever capacities permit it. Recompiling an unchanged-capacity sparse workload every frame would create an artificial advantage.[12–14]

## Proposed question and candidate mechanism

The remaining question is deliberately falsifiable: **With ownership fixed, can critical-path- and memory-aware selection of small overlapping preconditioner subdomains lower the cost of repeated verified sparse solves beyond the best feasible local, uniform-overlap, and coefficient-grown alternatives?** The standard strength-control result means the original motivation is insufficient. This question should advance only if bottleneck measurements and stronger baseline tests leave a material opportunity.

The candidate starts from a competent fixed ownership partition. It considers small additions to numerical subdomains, including selected cross-owner entries. Each addition is charged for factor storage, code and scratch requirements, gather/apply/scatter work, and its effect on the slowest communication/compute path. A cheap numerical probe estimates whether the stronger preconditioner can save enough iterations to repay those costs. Selection may change between charge solves; the preconditioner remains fixed during an ordinary PCG solve.

For an SPD matrix, a symmetric additive construction of the form M-inverse = sum over j of Rj-transpose Wj Bj-inverse Wj Rj provides a conventional starting point. Rj restricts to subdomain j, Bj is its principal matrix block, and Wj is a positive diagonal weight matrix applied on both sides. All unknowns must be covered and local solves must remain positive definite. The formula, additive Schwarz, and overlap are not proposed inventions. The research burden lies in the admission policy and executable resource-aware schedule.[6, 7]

An admission decision can be understood through a simple break-even calculation. Saved iteration cost must exceed the added cost on every remaining iteration plus any amortized device-side setup. This calculation is a design diagnostic, not a new theorem. Real mesh costs are not necessarily additive: two individually attractive patches can contend for the same link or overfill one PE. The policy must either model that interaction or expose its prediction failures on held-out inputs.

The smallest implementation should use a small fixed candidate menu and existing reduction primitives. It should avoid a new language, a new collective algorithm, a new chemistry model, and an online learning framework. If the same useful decisions can be achieved with a simple weighted partition and fixed block size, that simpler solution wins and the claimed research contribution should be reduced accordingly.

The target paper claim would be conditional on future evidence: a bounded selection policy predicts when overlap is worthwhile, improves verified solve cycles at equal resources on held-out systems, and identifies regimes where local-only blocks remain preferable. No such result has been demonstrated by the current pilots.

## Evaluation and stopping rules

### First gate: standard methods may eliminate the opportunity

Use the exact source-exported water frame once available. Compare input ordering, coordinate Morton, the tested strength-grouping control, an unweighted balanced graph partition, and a normalized-coefficient-weighted balanced partition. For each, test Jacobi and small block sizes under fixed owner count and a full memory budget. Include strong-coupling-grown overlap and uniform overlap under matched byte limits before claiming that selective admission is needed. The first simple-control screen has already removed much of the apparent numerical/locality opportunity.

Keep a development slice separate from an unseen trajectory slice. Use the same tolerances, maximum iteration policy, residual-replacement rules, and charge-validation thresholds. Test both cold starts and causal predictors. For algorithm-only comparisons, replay a common legal starting history; for end-to-end policy comparisons, also allow each method to generate its own history and charge its startup effects.

Stop this proposed contribution if a simple standard choice dominates the candidate configurations, if the useful blocks do not fit once code and scratch are included, or if the apparent advantage depends on privileged future spectral information. A surviving Pareto tradeoff only justifies a prototype. It is not a speedup result.

### Second gate: one executable simulator comparison

Build one generic sparse resident solver path with one matched baseline and one candidate policy. Record SDK/compiler version, target geometry, full per-PE code/data occupancy, actual communication schedule, and independent correctness results. Use matched ordering of baseline/candidate runs and repeated captures sufficient to detect run-order or instrumentation effects. Preserve failed runs and report full-solver cycles as the primary metric.

Use a fixed PE budget for the primary comparison. A separate resource-efficiency experiment may vary PE count, clearly labeled. Count setup, remapping, matrix updates, factor refreshes, and convergence checks. Report host preprocessing/compilation seconds separately from simulated device cycles. Their sum has no physical interpretation without an explicit conversion/calibration model.

A practical research gate would require a repeatable full-solver gain comfortably larger than measurement distortion, for example a prespecified 15–20% development target against the best tuned competent baseline, plus successful held-out prediction. That percentage is a project-investment threshold, not a universal publication standard. A smaller gain could matter in a different setting, but would not justify the current implementation burden by itself.

### Third gate: generality and scientific validity

CHO105 should remain a regression input. Water3000 is the first larger candidate, followed by independently source-generated, physically valid water systems at larger sizes if feasible. Replicating a configuration changes the periodic problem and interactions; it is not automatic generalization. A second larger chemistry family is not yet qualified and must not be promised as an available dataset.

If the paper claims general SPD-solver behavior, add independent non-QEq SPD workloads with clear provenance and compatible memory footprints. If it claims improved reactive MD, validate forces, energies, and trajectory-level observables with the source engine. Charge-solve residuals alone do not establish better or stable molecular dynamics.

No CPU wall time, structural halo reduction, theoretical peak throughput, or simulator result should be labeled physical Cerebras speedup. A simulator-only paper can still make a systems contribution, but the evidence must match that scope and the absence of hardware validation remains a significant limitation.

## Feasibility and alternative directions

The first numerical and source-data gate is plausibly a two-to-three-day task if the exact exporter works and graph-partitioning dependencies are available. A generic sparse resident backend and one validated simulator comparison are more plausibly one to two weeks of focused engineering, with meaningful risk of longer delays. Multiple real workloads, held-out evaluation, robust setup accounting, and a defensible paper would more plausibly take several weeks. These are planning estimates, not commitments or predictions that the method will win.

The polynomial/reduction-avoiding direction should remain secondary until common-history, matched-accuracy, and affordable spectral-estimation tests show material headroom. The current causal-bound failure and oracle work counts do not justify a larger implementation effort.

The older coordinated message-packing formal work is also worth preserving, but its strict-pair result reduces total launched batches while tying epochs and maximum link load. That does not itself imply a shorter execution. Its unresolved realistic-traffic and executable-baseline burden makes it less feasible as the immediate direction.[L7]

If ordinary weighted partitioning solves the current locality/convergence conflict, the honest outcome is a better implementation and a narrower systems characterization. A useful negative result can improve the project without becoming a strong main paper. Research quality should be judged by a demonstrated mechanism, credible comparisons, and transferable findings, rather than by the complexity of the plan.

## Sources

1. HPC Asia 2027. [Call for papers](https://hpcasia2027.org/2027/pages_submission/call_for_papers.vm) and [submission schedule](https://www.hpcasia2027.org/2027/pages_submission/schedule.vm). Official pages checked 9 September 2026. Main deadline 13 September, 23:59 AoE. No revision/rebuttal.
2. LAMMPS. [ReaxFF water input](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/examples/reaxff/water/in.water.qeq), [atomic data](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/examples/reaxff/water/data.water), and pinned source files at commit c4fe7a5b. Public-source reconstruction; exact water trajectory qualification outstanding.
3. O'Hearn, Alperen and Aktulga. *Performance Optimization of Reactive Molecular Dynamics Simulations with Dynamic Charge Distribution Models on Distributed Memory Platforms*. ICS 2019. [DOI](https://doi.org/10.1145/3330345.3330359); [author manuscript](https://par.nsf.gov/servlets/purl/10110353).
4. PETSc. [KSPCHEBYSHEV](https://petsc.org/release/manualpages/KSP/KSPCHEBYSHEV/), current manual and linked implementation. Classical polynomial iteration and spectral-estimation controls.
5. Vecharynski, Saad and Sosonkina. [Graph partitioning using matrix values for preconditioning symmetric positive definite systems](https://arxiv.org/abs/1110.5709). Preprint and revisions.
6. Fritzsche, Frommer, Shank and Szyld. *Overlapping Blocks by Growing a Partition with Applications to Preconditioning*. SIAM Journal on Scientific Computing, 2013. [DOI](https://doi.org/10.1137/100803821).
7. PETSc. [PCGASM](https://petsc.org/release/manualpages/PC/PCGASM/) and [PCASMSetLocalSubdomains](https://petsc.org/release/manualpages/PC/PCASMSetLocalSubdomains/). Distributed and user-defined subdomains.
8. *Azul: An Accelerator for Sparse Iterative Solvers*. MICRO 2024. [Paper](https://yang-yifan.github.io/papers/micro24_azul.pdf), solver mapping and repeated-solve amortization sections.
9. *Unstructured Hydrodynamics on Spatial Dataflow Architectures: A Joint Code and Data Decomposition Approach*. 2026 preprint. [Full text](https://arxiv.org/html/2607.18650v1).
10. *Breaking the mold: overcoming the time constraints of molecular dynamics on general-purpose hardware*. [Preprint](https://arxiv.org/html/2411.10532); Journal of Chemical Physics 162, 072501 (2025), [DOI](https://doi.org/10.1063/5.0249193).
11. Luczynski et al. *Near-Optimal Wafer-Scale Reduce*. HPDC 2024. [Full text](https://arxiv.org/html/2404.15888v4).
12. Orihara, Sakai and Miyajima. *Towards Acceleration of Sparse Matrix-Vector Multiplication on the Cerebras CS-2*. SCA/HPC Asia 2026 poster. [Poster](https://www.sc-asia.org/2026/data/poster/post254.pdf).
13. Cerebras. [SDK hypersparse SpMV example](https://raw.githubusercontent.com/Cerebras/sdk-examples/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/README.rst). Version-pinned reference.
14. HLRS Future Computing Group. [cerebras-spmv](https://github.com/hlrs-fcg/cerebras-spmv) and [v1.0 release](https://github.com/hlrs-fcg/cerebras-spmv/releases/tag/v1.0). Release and evolving design documents are distinct evidence.
15. Fu, Lewis, Kirby and Whitaker. *Architecting the finite element method pipeline for the GPU*. Journal of Computational and Applied Mathematics 257 (2014), 195–211, online 2013, section 5.2. [Author-hosted paper](https://users.cs.utah.edu/~kirby/Publications/Kirby-84.pdf). Numerical aggregates, hardware patches and GPU resource constraints.

Local evidence, reviewed in this project on 9 September 2026:

- **L1:** QEq report version 7 and `spmv_profile_v3/README.md`, qualified prior simulator profile and matched whole-solver captures. No new simulator execution in this investigation.
- **L2:** `water3000_reconstruction_v1/reconstruction_metadata_v1.json`, pinned water source inventory and reconstruction checks. Matrix SHA-256 12b1c99034b8e9a6129cb8883f0bcc491c13878320d6df505b3aea21ff5d35bc.
- **L3:** `block_pilot/README.md`, `results_v1.json` and `independent_check_v1.json`, host FP64 block and structural-memory comparisons.
- **L4:** `workload_pilot/pilot_results_v1.json`, CHO105 trajectory, structural reuse, and warm-start screening.
- **L5:** `polynomial_results_v2.json` and `independent_pilot_review.md`, recurrence, causal-bound failure, exact application accounting, and audit limitations. The failed version-one output and failure explanation are preserved separately.
- **L6:** `water_polynomial_results_v1.json`, larger-water auxiliary-residual and operator-count screen. No charge-trajectory or device qualification.
- **L7:** `workload_pilot/legacy_review.md`, bounded review of the preserved coordinated-packing formal assets and their current limitations.
- **L8:** `block_pilot/STRENGTH_CONTROL.md` and `strength_control_results_v1.json`, standard strength-greedy grouping falsification control, including true residuals and tighter-tolerance sensitivity.

The pilot scripts and complete records are retained with this note. Literature coverage supports the identified overlap; it cannot prove the absence of every similar publication. A novelty claim requires another focused review once an exact mechanism and results exist.
