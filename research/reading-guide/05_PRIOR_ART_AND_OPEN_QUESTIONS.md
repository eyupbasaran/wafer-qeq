# Primary literature and open questions

This is a seed list from retained reviews, not an exhaustive priority search.
The reviewing Pro model should independently check broader/current literature.

- Clark et al., *Solving Lattice QCD systems of equations using mixed precision
  solvers on GPUs*, CPC181 (2010): https://arxiv.org/abs/0911.3191 . Cheap Krylov
  iterations plus more accurate reliable updates are established. This does
  not prove our constrained FP32 recurrence or make selective accumulation new.
- Simoncini and Szyld, *Theory of Inexact Krylov Subspace Methods and Applications
  to Scientific Computing*, SISC25(2), 2003:
  https://epubs.siam.org/doi/10.1137/S1064827502406415 . Inexact products have
  theory, but this implementation has not established its hypotheses.
- O'Hearn, Alperen and Aktulga, *Fast Solvers for Charge Distribution Models on
  Shared Memory Platforms*, SISC42(1), 2020:
  https://epubs.siam.org/doi/10.1137/18M1224684 . Charge-model preconditioning and
  combined construction/solve costs are established comparison requirements.
- Temporal-history QEq reference retained in local reviews:
  https://arxiv.org/abs/1905.10872 . A charge extrapolator is not automatically
  equivalent to an auxiliary dynamical integrator or a new method.

Detailed local novelty review:
`workspace/continuation_research_20260928/research_redteam_v1/SELECTIVE_ACCURACY_NOVELTY_REDTEAM_V1.md`.
Earlier scheduling/control-family requirements:
`workspace/wafer-qeq/docs/paper/NOVELTY_CAPABILITY_MATRIX_V1.md` and associated JSON.

## Questions deserving independent judgment, not predetermined answers

- Can a generalizable selection rule for accumulation accuracy reduce total
  accepted-solve cost across real systems without losing correctness?
- Is there a practical, fair full resident SDK control memory design, rather
  than repeating failed geometry/pruning ideas?
- Is the negative traffic-versus-cycles result broad and explanatory enough to
  support an architecture study, or still only a collection of case studies?
- Does any original scheduling/compiler thesis remain independently supported
  after its strongest controls and kill rules are enforced?
- Would further investment close decisive evidence gaps, or merely produce
  more engineering confirmation without a new scientific contribution?

The latest assistant's assessment favored a narrow accuracy/memory/total-cost
hypothesis, not a proven winner. Please challenge that assessment. Do not infer
a fresh runtime budget or authorization from any proposed direction.
