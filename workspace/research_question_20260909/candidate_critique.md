# Critique of the resource-constrained preconditioning candidate

## Verdict

The proposed direction is a reasonable, falsifiable investigation. It is not yet a strong novel contribution. Coefficient-aware partitioning, hardware-sized numerical blocks, subdomains crossing ownership boundaries, and selective overlap growth all have close prior art. A WSE implementation and a parameter sweep would establish feasibility; they would not by themselves establish a new algorithm or a convincing systems contribution.

The potentially defensible contribution is narrower: a measured method for choosing a small amount of cross-owner overlap under **per-PE code-plus-data SRAM and communication critical-path constraints**, with choices that generalize to held-out inputs. This remains a hypothesis. No device cycles currently demonstrate that such a method has useful headroom.

## Closest conflicts

| Source | What it establishes | Consequence for our claims |
|---|---|---|
| Vecharynski, Saad and Sosonkina, *Graph partitioning using matrix values for preconditioning symmetric positive definite systems*, 2011 preprint, revised 2013 [1] | Builds SPD block-Jacobi partitions using matrix coefficients and a preconditioner-quality objective. Its normalized edge weight is already `abs(a_ij)/sqrt(a_ii*a_jj)`. It explicitly discusses the resulting communication-versus-convergence tradeoff. | Convergence-aware partitioning and normalized strong-coupling weights are established ideas. This is a more direct numerical predecessor than an application-specific partitioning example. |
| Fu, Lewis and Kirby, *Architecting the finite element method pipeline for the GPU*, online 2013, journal volume 2014, Section 5.2 [2] | Uses numerical aggregates inside hardware patches. Patch size must fit limited GPU resources while avoiding cuts that weaken block relaxation. The implementation uses low-latency local memory. | Hardware resource constraints plus numerical/hardware partition hierarchies are established. Their application is AMG relaxation, rather than our resident QEq solve. |
| Fritzsche, Frommer, Shank and Szyld, *Overlapping Blocks by Growing a Partition with Applications to Preconditioning*, SISC 2013 [3] | Selectively adds vertices from other blocks according to connection strength, rather than adding every vertex in a graph-distance layer. It analyzes growth complexity and compares against conventional overlap. | This directly challenges a claim based on selectively preserving important cross-owner couplings. A coefficient-only growth policy is an essential baseline. |
| PETSc `PCASM`, `PCGASM` and `PCGASMSetSubdomains` [4] | Supports several subdomains per process and subdomains spanning multiple processes; inner and outer subdomain index sets define correction and residual support. | Numerical subdomains need not coincide with data ownership. Decoupling them is not a new abstraction. |

None of these sources establishes the exact WSE per-PE budget and routed critical-path selection policy proposed here. The bounded search also does not establish that this exact policy is unprecedented. Its novelty would have to reside in a concrete selection mechanism and the evidence explaining why standard policies fail.

## One question to test

**For a fixed communication-efficient row ownership on WSE, can a per-PE SRAM-budgeted policy select cross-owner overlap that reduces simulator cycles to a verified true residual, compared with the best feasible no-overlap, uniform-overlap, and coefficient-driven overlap policies at the same PE footprint?**

Keep ownership fixed in the first experiment. This isolates one decision: which extra variables a numerical subdomain should include. A joint search over ownership, block sizes, overlap, solver recurrences, precision, and temporal rebuilding would obscure the mechanism and multiply implementation risk.

The candidate selector must estimate the change in whole-solve cost, including convergence, preconditioner application, critical-path communication and setup. A ratio called “convergence per byte” is insufficient: iteration reduction is a global, nonlinear quantity, and adding work to a bottleneck PE can slow every iteration. Summed bytes and word-hops cannot substitute for the actual limiting PE or route.

To make this more than ordinary tuning, the policy should demonstrably reject some high-coupling additions because their placement is expensive, and accept some cheaper additions that produce a better total solve. Those decisions must remain beneficial on inputs not used to fit or select the policy. Include a small exhaustive feasible search as an oracle to measure selection regret; charge its cost only to the oracle, not to the deployed policy.

### Required controls and kill criteria

- Use the same ownership, arithmetic, dual-RHS execution policy, initial guesses, true-residual acceptance, and resource budget. Compare zero overlap, the best feasible uniform overlap, and coefficient-driven selective growth before claiming improvement.
- Preserve a symmetric positive-definite preconditioner for standard PCG. A symmetric additive construction with exact SPD local solves is a valid starting point. Default restricted Schwarz is generally nonsymmetric and cannot simply replace it inside unchanged PCG.
- Charge replicated coefficients/factors, residual gathering, correction accumulation, buffers, code, routing state, and setup/refactorization. Reusing the SpMV graph does not make preconditioner communication free: it moves different vector values and can require additional synchronization.
- Freeze a meaningful improvement threshold before expensive work. A provisional engineering gate is at least 15% lower full simulator solve cycles over the strongest feasible baseline on several held-out cases, with no correctness failures. This is a project continuation threshold, not a publication guarantee.
- Stop this candidate if useful overlap does not fit after compilation, if application/communication cost erases the iteration savings, if simple coefficient growth achieves the same result, or if savings occur only on the one reconstruction used for tuning.
- If it wins only against unpreconditioned/Jacobi or poor identity ownership, report an implementation improvement. Do not claim the selective policy was necessary.

## What the water pilot currently supports

The block pilot supplies evidence that the choice matters, not that the proposed policy wins. At 12 rows per logical owner, Morton ordering lowers aggregate distinct remote vector inputs by about 45%, while its block-3 preconditioner requires 40 iterations for the `-chi` RHS, versus 32 under identity ordering and 37 for Jacobi. Identity block-6 and block-12 both take 31 iterations at the tested tolerance. These observations rule out “larger blocks are always better” and motivate whole-solve accounting. They do not predict cycle rankings.

The largest apparent locality saving is in a configuration that is not currently a demonstrated device fit. Structural storage leaves only 1,018 bytes for the identity 12-row/block-6 configuration, before code and omitted state. Six-row ownership is a more plausible starting point. Identity row order is not authenticated molecule grouping; a molecule-preserving label must not be attached to its numerical benefit.

Evidence: [block pilot README](block_pilot/README.md), [results](block_pilot/results_v1.json), and [independent check](block_pilot/independent_check_v1.json). All are host screening of a reconstructed 3,000-atom candidate, not an exact exported MD trajectory or device execution.

## Water polynomial verdict

The larger matrix does not rescue polynomial iteration as the primary recommendation.

| Arithmetic and tolerance | Jacobi-CG iterations, separate RHS | Chebyshev paired rounds | Fresh residual gate |
|---|---:|---:|---|
| FP64, `5e-6` | 37 and 29 | 56 | All pass |
| FP32, `5e-6` | 38 and 30 | 56 | All pass |
| FP64, `1e-10` | 72 and 65 | 96 | All pass |

In FP32, 56 paired rounds means 112 single-RHS matrix-vector actions, compared with 68 counted inside the two separate CG solves. Relative to a hypothetical fully paired lockstep CG schedule, 56 is about 47% more rounds than 38. Neither comparison is a timing ratio: pairing, inactive-RHS handling, collective costs, fresh final checks, and vector updates change execution cost. The Chebyshev implementation checks norms every eight rounds and recomputes the residual in each round. The final independent FP64 residual diagnostics are outside the recorded operator counts for both methods.

There may still be a hardware regime where fewer global reductions pays for this additional work. No evidence currently shows that regime. The supplied interval is padded from Ritz estimates and is not certified; its estimation cost is not included in these solve counts. This input is one cold-start reconstruction with no temporal history. The earlier CHO105 result also favored PCG over the complete 16-frame trajectory and exposed a failed causal interval bound. Taken together, these pilots justify deprioritizing Chebyshev until a calibrated cycle model shows substantial reduction-dominated headroom.

Evidence: [water polynomial results](water_polynomial_results_v1.json), [implementation](water_polynomial_pilot.py), and [independent CHO105 review](independent_pilot_review.md). No additional experiments were run for this critique.

## Sources

1. Eugene Vecharynski, Yousef Saad and Masha Sosonkina. [Graph partitioning using matrix values for preconditioning symmetric positive definite systems](https://arxiv.org/html/1110.5709v4). Revised November 2013. Sections 1, 3.1–3.2 and conclusions reviewed.
2. Zhisong Fu, T. James Lewis and Robert M. Kirby. [Architecting the finite element method pipeline for the GPU](https://users.cs.utah.edu/~kirby/Publications/Kirby-84.pdf). *Journal of Computational and Applied Mathematics* 257 (2014), 195–211; online September 2013. Sections 5.1–5.2 reviewed. DOI: [10.1016/j.cam.2013.09.001](https://doi.org/10.1016/j.cam.2013.09.001).
3. David Fritzsche, Andreas Frommer, Stephen D. Shank and Daniel B. Szyld. [Overlapping Blocks by Growing a Partition with Applications to Preconditioning](https://epubs.siam.org/doi/10.1137/100803821). *SIAM Journal on Scientific Computing* 35(1) (2013), A453–A473. Publisher abstract and author-uploaded manuscript text reviewed; no result reproduced.
4. PETSc 3.25.5 documentation: [PCASM](https://petsc.org/release/manualpages/PC/PCASM/), [PCGASM](https://petsc.org/release/manualpages/PC/PCGASM/), [PCGASMSetSubdomains](https://petsc.org/release/manualpages/PC/PCGASMSetSubdomains/). Accessed September 9, 2026.
