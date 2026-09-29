# Selective accumulation: novelty red-team

28 September 2026. Source/literature review before the selective runtime outcome;
no candidate edits, solver, SDK, compilation or remote operation. This is a
focused three-source assessment, not an exhaustive priority search.

## Bottom line

Ordinary FP32 Hp with compensated FP32 Hq is a credible optimization hypothesis.
The general numerical idea is established: cheaper iteration work can coexist
with more accurate true-residual computation. A >=10% accepted CHO105 cycle gain
would justify a bounded follow-up. It would not, by itself, establish a new
algorithm or a publication-quality systems contribution.

Both policies here use FP32 storage/arithmetic. The difference is accumulation
work and association, so call it **selective accumulation accuracy**, not a
half/single/double mixed-precision implementation. The compensated residual
check is more accurate, not exact arithmetic.

## Three directly relevant primary sources

1. **Clark et al., “Solving Lattice QCD systems of equations using mixed precision
   solvers on GPUs,” Computer Physics Communications 181 (2010), 1517–1528.**
   [Author manuscript](https://arxiv.org/pdf/0911.3191), section 5, Algorithm 2
   (PDF pages 19–20), and Figure 7. The authors combine lower-precision Krylov
   iterations with higher-precision residual/solution updates, evaluate CG and
   BiCGstab, and compare complete time to solution. This is direct precedent
   against claiming that cheaper iteration products plus accurate checks are
   new. Their update trigger is residual-reduction based; our fixed checkpoint
   policy, constrained QEq controller and FP32 compensation differ. Those
   implementation differences do not constitute a new convergence theorem.
   The manuscript also discusses memory overhead and warns that CG needs care
   when updating its gradient.

2. **Simoncini and Szyld, “Theory of Inexact Krylov Subspace Methods and Applications
   to Scientific Computing,” SIAM J. Scientific Computing 25(2) (2003), 454–477.**
   [Publisher abstract and paper identity](https://epubs.siam.org/doi/10.1137/S1064827502406415).
   This establishes an analysis framework for inexact matrix-vector products
   and criteria controlling their error to retain convergence. The stated
   analysis assumes exact arithmetic. Our ordinary Hp errors, asynchronous
   association, finite-precision projected recurrence and fixed compensation
   policy have not been shown to satisfy its hypotheses. Accurate endpoint
   verification accepts one returned solution; it does not certify every
   intermediate Hp or prove universal convergence. Do not cite this paper as a
   theorem validating our unchanged period-16 controller.

3. **O’Hearn, Alperen and Aktulga, “Fast Solvers for Charge Distribution Models on
   Shared Memory Platforms,” SIAM J. Scientific Computing 42(1) (2020), C1–C22.**
   [Publisher abstract and paper identity](https://epubs.siam.org/doi/10.1137/18M1224684).
   They customize incomplete-factorization and sparse-approximate-inverse
   preconditioners for charge models in PuReMD, evaluating convergence and
   combined preconditioner construction plus solve time. Consequently, improved
   QEq convergence through SAI/preconditioning is established too. A Jacobi-only
   comparison can isolate today's accumulation policy, but is insufficient for
   a broad claim of a superior QEq solver. A future preconditioned comparison
   must charge construction, application, reuse and extra communication.

The first source was inspected at the relevant full-paper algorithm and results;
the latter two conclusions are restricted to their publisher abstracts. No
claim that these works study this exact Cerebras implementation is made.

## What could be a distinct systems finding?

A defensible question is: **Under which per-PE memory and numerical-accuracy
constraints does purpose-specific compensated accumulation reduce complete
QEq solve cycles on a wafer-scale dataflow implementation?**

Potentially useful evidence would connect the arithmetic policy to measured
whole-solve savings, restart/checkpoint inflation, on-chip storage/code costs
and failure boundaries across real systems. A reusable accuracy/communication/
storage trade-off could be a systems result. “We disabled compensation for Hp”
on one small matrix is an optimization observation. “First on Cerebras” is not
established by this limited review and would not alone supply a strong research
contribution.

## Decision criteria for the current experiment

- **First require unchanged acceptance and custody.** Full cold solve, same
  inputs/ownership/communication/checkpoints/setup/brackets, independent original-
  order endpoint checks, first-Hp/last-Hq product checks and all-owner policy
  census. A faster failed endpoint is no gain.
- **Use the strongest accepted accurate baseline.** Compare against both the
  matched ABI30 all-compensated arm and the faster accepted accurate control,
  including ABI29's 3,708,288 cycles. The existing 10% follow-up threshold applies
  to that strongest denominator. Extra selector overhead in the paired control
  must not manufacture the saving.
- **Explain the whole-solve result.** Report K, C, H=K+C, restarts and collective
  counts beside cycles. The baseline has 48 Hp among 51 H calls; 94.1% of calls
  is not 94.1% of time. Cheap Hp may require more iterations/checkpoints. A lucky
  trajectory on one frame is not a generally faster kernel or solver.
- **If >=10% passes:** preserve this as an accepted small-system implementation
  improvement and prioritize one prospectively fixed robustness/scaling follow-up.
  Require more than one real frame and size, a repeatability check, unchanged
  gates and disclosure of all failures. Do not start an open-ended threshold or
  checkpoint sweep to recover the claim.
- **If gains vanish against the strongest control, or quality fails:** stop this
  policy as a performance direction under this contract. If it is correct but
  <10%, retain the engineering observation without calling it a breakthrough.

Ten percent is a resource-allocation threshold, not a publication criterion.
Even a much larger one-frame gain remains preliminary until generality and a
strong baseline are demonstrated. A paper could eventually rest on a broader
accuracy/storage/performance finding; this experiment alone cannot establish it.

## The current scaling blocker is real

The retrieved `sdk_pruned_compile_v2` result is `FAIL_COMPILE`, one compiler
invocation, zero runtime sessions. Its compiler stderr explicitly reports PE
memory exhaustion in the task table, `.data.hi` and `.bss`; the complete receipt
is `3ceed806210393f2d6a7a2331e88c6cd9f607586eb220aa17630ed02d85ab2ef`.
Thus no accepted full 3,000-row result follows from today's small solve.

The current selective source retains correction buffers/reset work because Hq
still needs them, and adds selector/census code. It does not solve that capacity
problem. Before investing heavily in a broad performance paper, require a
credible linked-image memory route for a full larger solve. Repeated CHO105
speed tuning while full-size capacity remains unresolved has diminishing
research value, even if each micro-optimization is correct.

Local evidence read: `selective_accumulation_v1/PLAN.md`,
`selective_accumulation_v1/ROOT_COMPARISON_RULE.md`, and
`sdk_pruned_compile_v2/retrieval-v1/{result.json,retrieved/operation.json,
retrieved/logs/compile.stderr}`. Relative paths in this paragraph are within
`continuation_research_20260928`.
