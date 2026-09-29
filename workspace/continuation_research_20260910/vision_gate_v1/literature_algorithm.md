# Numerical reliability: overlap and a testable remaining question

10 September 2026. Bounded primary-source review, with no new solver or source
evaluation. Read alongside `PLAN.md` and `../r1_1000_policy_v1/RESULT.md`.
The evidence supports investigating checkpoint arithmetic. It does not establish
a new algorithm, a numerical certificate, or a performance advantage.

1. **Residual replacement already has error-based selection theory.**
   Van der Vorst and Ye, *Residual Replacement Strategies for Krylov Subspace
   Iterative Methods for the Convergence of True Residuals*, SISC22(3):835–852,
   derive computable bounds for the difference between recursive and true
   residuals and use these to select replacement steps. Periodic recomputation,
   checking a true residual, and protecting convergence against residual drift
   are established ideas. Our fixed-period restart policy is a control built
   from those ideas, not a novel contribution. This review checked the official
   abstract and publication metadata, not every theorem in the full paper.
   [SIAM primary source](https://epubs.siam.org/doi/10.1137/S1064827599353865).

2. **Selective expensive arithmetic can already reduce total solve time.**
   Yamazaki, Carson and Kelley, *Mixed Precision s-step Conjugate Gradient with
   Residual Replacement on GPUs*, IPDPS2022, combine higher precision in critical
   parts of s-step CG with residual replacement. Their Summit experiments report
   improved convergence and attainable accuracy; even software higher precision
   sometimes reduces time-to-solution. This directly anticipates the broad
   proposition that extra accuracy in selected operations can pay for itself.
   The inspected publisher abstract does not establish a spatial, row-local
   checkpoint selector or our QEq stopping rule. Those narrower details require
   separate evidence; simply porting the broad idea is incremental.
   [IEEE primary source](https://ieeexplore.ieee.org/document/9820637/),
   [DOI](https://doi.org/10.1109/IPDPS53621.2022.00091).

3. **Accuracy-driven precision switching is an active, directly adjacent line.**
   Guo, de Sturler and Warburton, *An Adaptive Mixed-Precision and Dynamically
   Scaled Preconditioned Conjugate Gradient Algorithm*, arXiv2505.04155v1(2025),
   use a residual-gap/tolerance indicator to switch residual and matvec precision
   from FP64 to FP32. The solution, inner products, norms and scalar operations
   remain FP64. Section5.6 explicitly documents unreliable switching when the
   assumed residual behavior fails and sensitivity to empirical thresholds.
   Therefore neither a generic accuracy selector nor a residual-gap proxy is
   a fresh idea. A robust current-checkpoint decision on an FP32-only arithmetic
   path would differ from predicting later attainable accuracy, but still needs
   proof and controls. Full method/limitations sections were inspected; this is
   a preprint, not a claim of universal guarantees or an FP32-only baseline.
   [Author preprint](https://arxiv.org/html/2505.04155v1).

4. **Compensated block and pairwise reductions already have GPU error analyses.**
   Evstigneev and colleagues, *Compensated summation and dot product algorithms
   for floating-point vectors on parallel architectures: Error bounds,
   implementation and application in the Krylov subspace methods*, JCAM414
   (2022),114434, analyze compensated block/pairwise reductions and provide
   CUDA implementations. Their Krylov examples improve convergence/accuracy
   while matrix operations remain in base precision. A balanced tree or Kahan
   checkpoint alone is consequently a standard numerical improvement.
   The publisher links the implementation, making compensation a practical
   baseline to inspect. A native two-direction partial sum followed by an owner
   merge has a different rounding graph from complete-row CPU Kahan; both
   stages need qualification. Publisher abstract and section snippets inspected.
   [Primary paper](https://doi.org/10.1016/j.cam.2022.114434),
   [authors' code](https://github.com/evstigneevnm/high_precision_blas1).

5. **Reproducible Krylov solvers already compare several accurate accumulators.**
   Lei, Gu, Xu and Graillat, *A General Framework for Reproducible Parallel
   Preconditioned Krylov Methods Using Three BLAS Variants*, HP3C2025, compare
   OzBLAS, ExBLAS and ReproBLAS in Jacobi-preconditioned CG, BiCGSTAB and GMRES.
   Their distributed-dot replacements target process-count reproducibility;
   each SpMV row is computed locally after vector Allgatherv. Our distributed
   within-row partial sums require a different arithmetic analysis. Their study
   nevertheless rules out treating accurate reductions inside a solver as new.
   A fixed tree pins one association; it does not provide order-independent
   reproducibility or correct rounding. The full six-page paper was inspected;
   it reports both direct error and residuals and includes a code link.
   [Author-hosted paper](https://perso.lip6.fr/Stef.Graillat/papers/HP3C-2025.pdf),
   [DOI](https://doi.org/10.1145/3774949.3774958).

6. **Communication reduction under an accuracy constraint is also established.**
   Carson, *The Adaptive s-Step Conjugate Gradient Method*, SIMAX39(3)(2018),
   selects communication-avoiding block sizes using residual-gap bounds and
   Krylov-basis conditioning. Its stated target is fewer synchronizations while
   retaining requested accuracy. This is different from selecting a spatial
   checkpoint accumulation path, but it already frames communication and
   accuracy jointly. If our eventual claim is reduced solver synchronization,
   a stable communication-avoiding method becomes a relevant competing strategy.
   For the present checkpoint experiment it is related work, not an executable
   same-configuration baseline. Official abstract/preprint summary inspected.
   [Author preprint](https://arxiv.org/abs/1701.03989),
   [DOI](https://doi.org/10.1137/16M1107942).

7. **The plausible question is narrower than accuracy-aware mapping.**
   Can a fixed resident spatial layout support a cheap, non-oracle rule that
   upgrades only numerically ambiguous checkpoint rows or partial reductions,
   and lowers complete accepted-solve cost relative to uniform streaming
   compensation? The mechanism would need to combine local accumulation depth,
   current product magnitudes, the actual inter-owner merge, and paid SRAM/
   communication cost. It must permit an undecided result and a more accurate
   fallback. This is an unverified gap, not a first-of-kind claim from this
   bounded search. The current host gamma proxies are diagnostics, not outward
   bounds. A certified projected-residual decision also needs bounds for
   projection, norm and threshold arithmetic. A max-charge-error certificate
   additionally needs a valid inverse/coercivity bound on the neutral subspace;
   we do not have one. Until then, use “accuracy-controlled stopping,” not
   “certified charge accuracy.”

8. **The next gate should be allowed to reject this direction.**
   The all54-saved-state comparison in the new plan is useful: identical charges
   separate checkpoint estimation from restart-induced trajectory changes.
   It cannot establish a new solver trajectory or deployable selector. Require
   uniform native-compatible compensation as the first stable control; compare
   selective against uniform using the same acceptance criteria, including all
   checks, fallbacks, code/data SRAM and communication. Keep the six-snapshot
   population frozen and later add genuinely distinct operators/charge metrics.
   Reject selective correction if errors are diffuse, useful indicators cost
   as much as uniform correction, or the uniform method dominates accepted-solve
   cost. Reject a layout-aware claim if layout does not materially change the
   best policy. The one-update blocked/full-row difference on R1_1000 is too
   small to justify a specialized backend by itself. Simulator-only execution
   can assess implementation cost, not physical hardware speed or energy.

Verdict: there is a credible research direction to falsify. The current numerical
result is an empirical motivation. A strong contribution would require a useful
selection or stopping mechanism, reliable bounds where claimed, and measured
benefit against successful standard controls. A renamed tree-plus-restart port
would remain incremental.
