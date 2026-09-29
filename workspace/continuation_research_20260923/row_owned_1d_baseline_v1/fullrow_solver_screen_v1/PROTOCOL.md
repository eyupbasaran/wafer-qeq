# Two full-row checkpoint convergence controls

These two host-only cases test whether complete-row grouping changes the checkpoint accuracy and convergence behavior observed in the preserved directional owner-first controls. They do not run a native full solver or predict native timing.

## Fixed cases and arithmetic

- `fullrow-naive`: separately rounded FP32 coefficient products, accumulated in increasing CSR-column order.
- `fullrow-neumaier`: the same products and order, Neumaier updates and one final rounded `s + c`.

Both call the pinned `compensation_local_v1/model.py` function `local_partials` with `width=1`, `band=3000`, and `reverse=False`. The sole row partial is returned directly. There is no owner reduction, north/south split, or extra collapse. The Neumaier arm follows the frozen 1D kernel arithmetic. The naive arm is a host counterfactual; this plan does not claim a compiled naive 1D implementation.

## Unchanged solver and acceptance

The preserved frame997 represented H32 matrix, permutation, chi/B/w, cold start, P1 inner projections, P2 initial/checkpoint projections, ordinary SciPy CSR Krylov products, period16, and 200-update cap are unchanged. Only `Ops.Hproduct` for checkpoint calls is overridden. Online eta remains 5e-7; independently audited residual and maximum charge error remain 1e-6; neutrality remains 2^-24.

Exactly one attempt per case is allowed. Each has a 120-second outer watchdog and 110-second cooperative guard. Outputs are exclusive; exceptions and capped outcomes retain recorded work, saved vectors and counters. No retries, fallback arithmetic, threshold changes, best-iterate selection or actual source cases are part of preparation.

## Independent saved-evidence audit

The audit authenticates the frozen plan and sources, both actual watchdog captures, complete trace archives, full-row model call/term/row ledgers, and unchanged conditional vector/scalar recurrence. It accepts the same complete 200-update cap transition as the preserved auditor and evaluates capped endpoints independently. It recomputes represented-H32 FP64 endpoint/KKT metrics from the saved q. It does not recompute the saved Hp/Hq products or claim to replay every floating operation. Both cases remain visible, including infrastructure failures and numerical nonacceptance. Logical scalar SUM counts are not native packed collective-phase counts.

Together with the preserved two fixed directional interleaves, these controls can distinguish arithmetic/grouping effects on this one frame. They do not establish a general necessity claim, temporal generalization, full native communication behavior or a publishable novel compensation method.
