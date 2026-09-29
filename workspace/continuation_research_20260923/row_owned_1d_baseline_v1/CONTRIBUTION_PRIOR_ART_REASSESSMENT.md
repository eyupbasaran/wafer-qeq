# Contribution reassessment after exact gather

Reviewed 2026-09-23. Bounded local evidence review and three primary-paper fulltexts; no new experiment, compiler, simulator or VM operation. This supplements `../PRECISION_PRIOR_ART.md` and `../research_directions_v1.md`; their earlier experimental status is historical.

## Decision

The 24.09% matched operator-cycle reduction is real progress. It is insufficient evidence for a strong paper by itself. Its comparator constructs a replicated vector by reducing mostly-zero vectors. Directly exchanging the owned words is the natural semantic alternative, and the result currently covers one product, one matrix and one run per arm.

The strongest plausible question is:

**Within a fixed per-PE memory budget, when should a complete QEq solver keep complete rows local and replicate its vectors, and when should it distribute rows, once communication and the arithmetic needed for a verified solution are both paid?**

Checkpoint-specific arithmetic is a candidate implementation choice within this question. A useful contribution would be a validated decision boundary and lower measured accepted-solve cost against strong alternatives. Merely combining a known gather, PCG and compensated summation would remain implementation work. Novelty is presently unproven.

## What the three primary papers already establish

| Primary source and inspected sections | Specific evidence | Boundary for our work |
|---|---|---|
| [Luczynski et al., Near-Optimal Wafer-Scale Reduce, HPDC 2024](https://arxiv.org/html/2404.15888v2), §§3, 6.2, 7.4, 8.1–8.3 | Models depth, distance, contention and traffic; ring AllReduce includes an allgather phase; the 2D discussion avoids redundant broadcasts. Evaluation uses physical CS-2 and repeated measurements. Their implementation also avoids artificially expensive router reconfiguration in its vendor-equivalent baseline. | Topology-aware collectives and reducing redundant communication are established. Our specialized copy exchange has a different contract from general SUM-AllReduce; these sections do not establish that their implementation is identical to ours. The measured improvement over our zero-SUM gather does not establish superiority over their tuned collectives or optimality. |
| [Clark et al., Solving Lattice QCD systems of equations using mixed precision solvers on GPUs](https://arxiv.org/html/0911.3191), §§5.2–5.4 | Reliable updates combine cheaper iteration arithmetic with more accurate residual/solution updates. The paper distinguishes restarting defect correction, examines extra storage, and evaluates time to an accurate solution. | Cheap Hp with more accurate Hq is an established numerical strategy in a new implementation context. Our same-format FP32 summation and projected charge constraint differ, but the principle is not novel. Our explicit restart policy also differs from their reliable-update construction. Their speedups and convergence guarantees do not transfer to our method. |
| [Kocer et al., Iterative charge equilibration for fourth-generation high-dimensional neural network potentials](https://arxiv.org/html/2502.07907v1), §§II.2–II.3, III.1–III.3 | Constrained iterative QEq is integrated into LAMMPS/n2p2. The implementation uses GSL BFGS-2; it discusses CG predecessors. It studies core count/system size, convergence tolerances, charges, forces and MD. The operator includes long-range electrostatics. | Iterative QEq and tuning its accuracy/performance are established. This is a chemistry/validation comparator, not a like-for-like sparse-H32 timing baseline. Our algebraic residual and charge gates do not establish force or trajectory accuracy for their model, or for our own model. |

This is a targeted overlap check, not an exhaustive novelty search. In particular, it does not clear a first-Cerebras-SpMV, first-QEq-on-Cerebras, or new-stable-solver claim.

## Evidence that now changes the research choice

- `EXACT_GATHER_RESULT.md`: 661,728 → 502,320 matched simulator cycles; all 3,000 output words are identical. Arithmetic, matrix, ownership and timing hooks are matched. The interval is a guarded operator interval, not isolated communication or full-solver time. Eight replica readbacks do not prove complete gather on every PE.
- `selective_stop_policy_v1/RESULT.md`: at the same online threshold 1e-6, cold frame997 and P2 policy, naive-Hp/pairwise-Hq passes in 50 updates, 56 H products and 546 logical sums. Naive-Hp/Neumaier-Hq passes in 47 updates, 51 H products and 502 logical sums. Naive/naive caps and fails the independent endpoint. All three retain the same offline gates.
- Both stable checkpoint choices remain credible. Neumaier saves host work counts here, but its checkpoint cost is unknown natively, and its charge error is closer to the fixed limit. Neither result establishes general compensation necessity or a native winner. Earlier owner-first relaxed-policy ordinary runs also passed.
- `FEASIBILITY.md` and the retained full-SUM compile establish that N=3,000 does not force the SDK's 2D matrix partition: the row-owned resident solver compiled with maximum static end 43,008 bytes. This is one compiled implementation, not proof that row ownership stays feasible or faster at larger N.

These facts support a mapping/accuracy/cost study. They do not yet demonstrate an interaction: faster gather and better checkpoint summation could be two independent optimizations. If a joint-selection claim is desired, its advantage over choosing each independently must be measured.

## Two minimum experiments that can change the decision

### 1. Find the cheapest accepted native solve under one policy

After the current integration attempt, freeze a matched comparison of naive Hp with pairwise versus Neumaier Hq, using the same exact gather, matrix, initial state, preconditioner, stopping rule and validation costs. The current frozen strict native gate must remain unchanged; using the host sensitivity's online-1e-6 policy requires separate prospective sources for both arms.

Measure startup-inclusive complete solver cycles, actual packed collective phases, Hp/Hq counts, rejected checks/restarts, maximum compiled memory and the final independent residual/charge/neutrality gates. Repeat successful measurements enough to expose variability; report every cap/failure. Do not translate logical sums into one assumed collective cost or use a failed ordinary solve as a speedup denominator. Keep the matched zero-SUM result as an ablation, not the main performance baseline.

**Support:** one stable policy wins total accepted-solve cost after its extra arithmetic and startup are paid. **Falsification:** the apparent work-count advantage disappears, the endpoint fails, or full-solve cost is dominated elsewhere. Equal cost is informative: retain the simpler implementation and drop an arithmetic-speed claim. This is the cheapest decisive step; another q55 product cannot replace it.

### 2. Test the proposed decision boundary on held-out problems

Freeze a small held-out set before tuning: at least one different size/density regime and a disjoint trajectory window. Compare the strongest feasible complete-row/replicated-vector implementation with the existing distributed-row SDK-based alternative. Use host/source screening first to eliminate impossible memory configurations; validate only discriminating finalists natively. Include complete code, task tables, buffers and solver state in the memory budget.

Pay identical initialization and test both common cold starts and private, method-owned warm-start histories. Include the already qualified reliable auxiliary formulation if claiming the cheapest QEq solver, rather than only the cheapest projected-PCG variant. Warm starts must not borrow another method's accepted trajectory or omit history setup. Neighboring frames are correlated; they are not independent chemical systems.

**Support:** a small model based on memory fit, communication and checkpoint accuracy predicts an accepted-solve winner on held-out cases. **Falsification:** rankings are case-specific, a fixed conventional configuration matches the proposed choice, warm starts erase the benefit, or the claimed memory crossover never occurs. Two regimes are an initial falsification test, not a publication-sized benchmark suite.

## Sharper fallback and simulator-only scope

If no predictive mapping/accuracy interaction survives, narrow the contribution to an implementation and evaluation of resident QEq on a wafer-scale simulator. A transparent negative result can show why generic SUM is a poor vector-replication primitive and why arithmetic policy changes solver work; neither observation should be presented as a new collective or numerical method.

A communication-only paper would need an independent strong owner-word allgather baseline and a range of geometries/message sizes, not just the zero-SUM surrogate. A solver paper instead needs an independently accepted full solve and strong solver baselines first. Simulator cycles can support controlled architectural comparisons, with fixed SDK/configuration and repeatability checks. They do not establish physical-wafer throughput, energy, dollar cost, or superiority to GPU/CPU systems. Chemistry-wide usefulness additionally needs a justified tolerance and force/energy or trajectory evidence. Conference acceptance cannot be inferred from the current result.
