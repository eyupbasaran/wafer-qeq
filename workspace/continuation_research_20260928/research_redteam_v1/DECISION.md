# Red-team decision for the 28 September window

Scope: local source/evidence review and primary literature only. No new solver,
compiler, simulator, SSH or AWS operation was performed by this reviewer.

## Decision

There is no evidence-backed route to promise a publication-quality result in
six hours. There is a useful, bounded route to determine whether a complete
warm-frame solve can fit the simulator window. Do that before any long run.
Do not commit to the 57-H cold dense solve: current runtime evidence makes a
full completion in this window implausible. A smaller/warmer prototype must be
labelled as such; it cannot replace the missing cold full-system result.

### 1. Fixed quadratic/cubic charge prediction: cheap feasibility falsifier

**Hypothesis.** Higher-order chronological charge prediction makes a genuine
next-frame water3000 correction short enough for one complete native solve.
This is a standard-control hypothesis, not a new algorithm.

Real complete matrices and independent references already exist for frames
997--1016 in `continuation_research_20260911/warm_start_v1/inputs/evidence-v1/`.
Each frame has separate `solver-only` and `reference` data. No reference charge,
same-frame endpoint, source trajectory charge or future frame may initialize a
candidate. Preserve frame997 cold bootstrap and candidate-owned returned
history; charge every predictor, initial Hq, projection, restart and final check.

Freeze at most two new rules before running: quadratic charge extrapolation
`3*q[t-1] - 3*q[t-2] + q[t-3]`, and cubic charge extrapolation
`4*q[t-1] - 6*q[t-2] + 4*q[t-3] - q[t-4]`, with an explicit FP32 operation order.
Use ordinary previous/linear startup until sufficient history exists. Keep
the current online and independent endpoint requirements unchanged. These
fixed q predictors were not located in the reviewed retained experiments.

**Important negative evidence.** Previous-charge was already tested on the
complete20-frame sequence: evaluation44--46updates and50--53H. Linear-q was
also already tested:39--41updates and45--47H. Its initial true residual dropped
from about0.016 to0.0036 without making correction cheap. Do not repeat either
as a new hoped-for shortcut. The source-derived cubic-s/quadratic-t predictor
is different: its raw FP32 charges failed all20common endpoints. Its fully paid
projected-correction hybrid still cost734H over16evaluation frames, versus745
for linear-q. The16--19projected correction updates in that hybrid exclude the
already paid auxiliary solves and are not its total cost.

**Falsifier and native gate.** Reject native promotion if history error grows,
an endpoint fails, or there is no large charged-H reduction. A planning target
of at most roughly12H for the first prospectively selected evaluable frame
would leave useful runtime margin; root must derive the actual time reservation
from the exact candidate and remaining deadline. Do not pick a later lucky
frame after seeing the counts. Report the whole fixed sequence, bootstrap and
the worst frame. A native single warm-frame result would establish a complete
3000-row warm correction under a declared history assumption, not a full native
trajectory, a cold solve, or a method speedup.

**Minimum baseline.** Existing previous-charge and linear-q controls, with
matched accepted quality, chronology and paid history. A future practical claim
also needs a competent reliable auxiliary-history method. High-order prediction
is well established in QEq; the possible research value would have to come from
a later measured architecture/resource/accuracy tradeoff, not extrapolation itself.

### 2. Selective arithmetic: substantive mechanism, contingent on a short solve

**Hypothesis.** Ordinary Hp plus parallel-compensated Hq reduces total cycles
to the same accepted QEq charge relative to compensating every H application.
The retained geometric host pair already accepted both in52updates/57H, with
only5compensated Hq calls needed by the selective policy. Those counts do not
predict SDK association, native stopping, or runtime.

This is worth implementing after an admissible complete-solve regime exists.
It is not a justification for another two-saved-vector operator benchmark.
Keep the same partition, controller, initial condition, stopping/checkpoint
policy, setup and timing interval. Include complete readback and unchanged
residual<=1e-6, max charge error<=1e-6, scaled neutrality<=2^-24, and online
residual<=5e-7. Source/memory admission remains essential; the old SDK resident
mode-specialization/noinline branch does not establish fit.

**Falsifier.** The candidate fails independent acceptance, extra iterations
erase the arithmetic saving, or an equally optimized ordinary/accurate SDK
policy matches or beats it. No timeout or failed baseline may enter a speedup
denominator. Merely beating our dense all-compensated implementation does not
establish a strong result: the newly verified accurate SDK control already
uses715586cycles for matched2H versus792997dense and887739sparse.

**Minimum baseline.** Same-controller all-compensated and selective policies;
an accepted ordinary policy where it satisfies the fixed requirements; and
the strong SDK-derived implementation for any mapping-superiority claim.
Allowing selective arithmetic only in our arm would create a weak comparator.

## Directions to stop spending this window on

- More geometric sparse-word traffic optimization: the complete sparse arm
  already loses despite lower traffic; granularity counts are not cycles.
- Small-block/spectral preconditioners already screened: block3saved13.3%of
  idealized updates; high32spectral saved20%but carries setup/products/global
  reductions. Neither passed its prospective promotion threshold.
- Ordinary Hp range-certificate removal: retained22of52search vectors violate
  the sufficient domain. This is not proof of actual underflow, but the proposed
  all-H certificate cannot authorize the optimization.
- Borrowing a near-endpoint q55 from the same system and calling the resulting
  few-iteration run a full or realistic warm QEq solve.
- Treating CHO105 results, a principal submatrix, or an artificial block-diagonal
  replication as large-system/chemical generalization.

## Primary prior-art limits (rechecked 28 September)

Clark et al. already used reliable updates to combine cheap iteration
arithmetic with higher-accuracy information in GPU Krylov solvers. Their result
does not prove our projected FP32 recurrence:
https://arxiv.org/abs/0911.3191

Leven and Head-Gordon already use auxiliary dynamical history for QEq and report
large SCF-cycle reductions across several systems. A charge extrapolator is
not that integrator, but temporal-history acceleration is clearly prior art:
https://arxiv.org/abs/1905.10872

O'Hearn, Alperen and Aktulga explicitly study total preconditioner-construction
plus solver cost for charge models; their abstract reports ILU/IC/SAI
improvements over Jacobi. Therefore a fixed-Jacobi study must be labelled as
such and cannot claim fastest QEq:
https://epubs.siam.org/doi/10.1137/18M1224684

## Retained evidence read

- `continuation_research_20260926/RECOVERY_RESULT_20260928.md`
- `continuation_research_20260926/RESEARCH_DECISION_2150.md`
- `continuation_research_20260926/sdk_next_mechanism_review_v1/REVIEW.md`
- `continuation_research_20260926/preconditioned_spectral_screen_v1/DECISION.md`
- `continuation_research_20260923/block_preconditioner_ceiling_v1/READOUT.md`
- `continuation_research_20260926/resident_compile_feasibility_review_v1/REVIEW.md`
- `continuation_research_20260926/GEOMETRIC_COLD_HOST_OUTCOME.md`
- `continuation_research_20260911/{warm_start_v1,linear_q_v1,source_dual_history_v1,aux_seeded_projection_v1}/RESULT.md`
- `continuation_research_20260923/CHO_WARM_START_OUTCOME.md`
- `continuation_research_20260923/CHO105_FAIR_FORMULATION_OUTCOME.md`

This review changes experiment priority. It produces no new timing, accepted
endpoint, source qualification, or publication-ready scientific finding.
