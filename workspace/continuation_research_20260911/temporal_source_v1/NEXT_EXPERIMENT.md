# Next decision: how much work does an ordinary warm start leave?

Proposed after full source-window qualification. No candidate or new reference has run on this window yet.

The next useful experiment is one previous-charge sequence using the existing FP32 projected solver with Kahan checkpoints. This is a standard control, not a proposed new algorithm. Its purpose is to determine whether a more elaborate temporal method has a meaningful opportunity.

## Candidate and accounting

- Process every frame 997–1016 in order. Start 997 from zero. Each later frame receives only the charge returned by this candidate at the previous frame. No source charge, source auxiliary history or reference vector enters the candidate.
- Treat 997–1000 as paid bootstrap and 1001–1016 as the evaluation window. Report both the 16-frame evaluation cost and the entire 20-frame cost. The bootstrap is not free.
- At every frame project the incoming charge and perform an initial paid Kahan checkpoint. Permit zero-update return when that checkpoint passes. Otherwise initialize the recurrence with its freshly computed residual.
- Keep the denominator based on the projected electronegativity, ||P chi||, rather than normalizing by the smaller warm-start residual. Preserve the current online thresholds, period-16/recurrent-candidate checkpoints, restart policy and 200-update cap.
- Count all initialization, Krylov and checkpoint H applications; reductions; projections; restarts; preconditioner setup/application; coefficient arithmetic; and history storage. Host process duration is resource accounting, not a Cerebras benchmark.

## Independent quality check

Construct each frame's represented H32 problem explicitly. Prepare independently checked represented-system references separately; candidate code may not read them. At the first online return, evaluate true projected residual <=1e-6, maximum charge error <=1e-6 e and scaled neutrality <=2^-24. Report the old absolute-neutrality threshold separately. These are algebraic screens, not a force-accuracy certificate.

Numerical breakdown or iteration cap stops the candidate sequence. An independently detected false acceptance invalidates the dependent continuation; preserve any computed outputs and exclude them from successful sequence claims. Do not tune tolerances after inspecting outcomes.

## Interpretation

Report initial-checkpoint acceptances and the distribution of correction counts, including the worst frame. If ordinary warm starts already remove most corrections, an anchor/difference method has little remaining solver work to save and must pay its own setup and refresh costs. Significant remaining work is a reason to test stronger controls, not evidence of novelty.

The next stronger control is the ordinary two-auxiliary-solve s/t extrapolation with candidate-owned histories and equivalent accepted-charge quality. Cubic prediction of q is a different method and must not be called the LAMMPS predictor. Source FP64 counts and the old single-frame 55-update cold solve are not quality-matched sequence denominators.

Reuse `../kahan_solver_v1/core.py`, `kahan_model.py` and the independent trace machinery. The only required recurrence extension for this first control is explicit nonzero initialization with a paid initial checkpoint. No new general-purpose qualification framework is needed.

This short water trajectory is a development window. A positive result still needs matched cold/warm baselines, further geometries and workloads, native memory/communication accounting, and simulator accepted-solve cycles before an architecture claim.
