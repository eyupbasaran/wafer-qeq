# Next test: optimized control versus existing exact path

Status: this plan was executed by `../matched_paths_v1` on 2026-09-05. Both paths passed their original science and repeat checks; control measured 781,717 cycles and exact 822,868, each twice. Exact used 5.2642% more cycles. The protocol below is retained as the original experiment plan. This document does not describe an M4/Run003 operation or hardware execution.

## Question

Does the existing exact owner-word path improve whole-solver cycles over the SDK-AllReduce control after both receive the same local buffer-clear optimization?

The zero-fill campaign measures only `solve_control`. Its changed helper functions are shared by `solve_exact`. Historical unoptimized path rankings therefore cannot establish the optimized ranking.

## Bounded comparison

After all six zero-fill captures pass local analysis, use the qualified `allbuffers` source as the common parent. Compare both entrypoints in one authenticated compiled image, with four fresh simulator captures in the order control/exact/exact/control. Retain the exact CHO105 frame-zero inputs, 15-by-7 ownership, two RHSs, FP32 arithmetic, Jacobi preconditioner, convergence tolerances, refresh policy, guards, and trace writes.

The current frozen `run_profile.py` explicitly calls `solve_control`. A new, separately named driver must expose only the selected entrypoint difference and invoke the corresponding unchanged original scientific validator. Preserve the original driver and all earlier evidence. Review a source diff before any future launch. No compiler change, new routing schedule, graph reordering, check removal, frame change, or unrelated optimization belongs in this comparison.

## Acceptance and reporting

- Bind source, dataset, SDK, compile parameters and complete post-load compiled-tree identity for every capture. Preserve the pre-load identity and exact generated support-file reconciliation as well.
- Run the original mode-specific scientific gates on every raw capture. Compare shared scientific outputs and traces across modes; handle the expected mode-dependent path audit explicitly rather than ignoring arbitrary differing fields.
- Preserve the expected stopping and refresh behavior for an identical-work comparison. A discrepancy must be explained before any speedup claim.
- Compute whole-solver cycles as the corrected cross-PE envelope, `max(end) - min(start)`. The existing p-gather markers are partial diagnostics, not total communication cost.
- Require repeatability within each mode. Report the two raw cycle values, reduction denominator, speedup ratio and direction; do not choose the faster single repeat.
- Stop on capture failure, retain outputs and logs, and inspect the failure before further actions. Never rerun a completed capture under its old identity.

## Interpretation

This is a fairer comparison of the existing paths on one small simulator case. It does not introduce sparse halo exchange, eliminate full-vector replication, or establish a general SpMV or QEq research result. If the earlier exact-path advantage shrinks or reverses, report that directly.

The subsequent architecture experiment is specified in `../MULTIROW_DESIGN_REVIEW.md`: a correct multiple-row control, then a same-ownership sparse halo, followed by a separately validated overlap change if the measured profile supports it. Genuine larger systems and multiple frames remain necessary for generalization.
