# Research-question selection

This is a new exploratory research namespace. Existing reports, presentations,
sealed campaigns, raw evidence and source trees remain unchanged. The available
execution environment is a local CPU and the existing SDK simulator VM; physical
Cerebras hardware is unavailable. No hardware-speedup claim is possible here.

## Decision

Select a falsifiable, implementable research question with a meaningful technical
contribution beyond standard SpMV tuning. A conference acceptance guarantee or a
novelty guarantee is neither a selection criterion nor a deliverable.

## Evidence tracks

1. Primary literature: QEq numerical methods, wafer-scale communication and
   mapping, sparse iterative-solver accelerators, recent same-venue work.
2. Existing qualified measurements: local SpMV versus gather costs, whole-solver
   latency, instrumentation effects, resource and workload limits.
3. Bounded CPU pilots: trajectory structure and standard predictors; a separate
   polynomial-solver numerical feasibility test. These are screening tests, not
   accelerator benchmarks or independent workload generalization.
4. Adversarial review: strongest competing explanation, competent baselines,
   reproducibility, numerical validity, implementation cost and stopping rules.

## Polynomial pilot specified before execution

- Input: all 16 frozen CHO105 Hessians and both auxiliary right-hand sides. No
  future-frame information is allowed in a candidate's initialization or reused
  spectral interval. Each method maintains its own computed solution history.
- Standard Jacobi PCG baseline with cold and native four-history prediction;
  residual-replacement interval 8 and no periodic replacement are separate arms.
  Compare true residuals, not only recursive residuals.
- Chebyshev first-kind iteration: per-frame dense spectral oracle is an optimistic
  feasibility control, not a deployable bound estimator. A causal interval uses
  frame-zero extrema padded for numerical safety and the current symmetric
  row-sum norm of the operator change (Weyl bound). This is conditional on valid
  initial bounds, not a formal floating-point certificate.
- First inspect FP64 convergence; test FP32 separately against the corresponding
  stored FP32 input and an independent FP64 KKT solve. Check only every 8 updates
  for the deployable-style polynomial arm, with a fixed cap and explicit failures.
- Count matrix applications, reductions/checks and auxiliary vector storage;
  do not convert operation counts into WSE cycles or combine CPU seconds with
  simulated cycles. Do not claim that a per-iteration checked diagnostic is a
  reduction-free algorithm.
- Test diagonal/scalar and small known-spectrum matrices before chemistry.
- Record failure if the reused lower bound loses positivity, recurrence becomes
  nonfinite, true residual misses the target at the cap, or charge error is poor.
  If even oracle intervals need too much extra work, deprioritize the candidate.
- Outcomes may narrow the question. A promising pilot is not sufficient to call
  a standard polynomial solver new or publishable.

## Scope boundary

No SSH or simulator launch is needed until host tests identify a question worth
implementing. The old one-shot Run002/Run003 governance wrappers are outside this
work. This selection exercise does not activate the deferred 48-hour campaign.
