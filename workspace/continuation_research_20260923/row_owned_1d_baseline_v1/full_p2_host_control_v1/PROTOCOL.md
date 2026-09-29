# One full-row P2 all-product host control

This prospective single zero-start frame997 case checks the solver policies of
the frozen native ABI5 candidate. It uses the exact original P2 core: two passes
for search and recursive residual, unchanged P1 operator projection, two passes
for initialization, checkpoint charge and fresh checkpoint gradient. Both Hp
and Hq use the existing increasing-column full-row Neumaier model with separately
rounded FP32 products. There is no owner merge and no ordinary CSR H fallback.

The original online threshold5e-7, offline residual/charge thresholds1e-6,
scaled-neutrality2^-24, checkpoint period16 and200-update cap are unchanged.
Only one fixed case, `fullrow-P2-neumaier-all`, is allowed. The case runs under
the pinned120-second outer watchdog with a110-second cooperative bound, one
attempt and no retry. A cap or numerical failure is retained, not replaced by
an earlier iterate. This preparation executes no actual case.

The original CPU reduction association, division and host arithmetic remain in
use. Consequently this matches solver and row-dot policies, not the SDK reduction
tree, native bit patterns, native convergence or timing. It is a useful low-cost
feasibility control: failure would warn against assuming the policy succeeds;
success would still require native endpoint qualification. It is not a baseline
speed comparison and does not settle whether compensation is necessary.

The independent saved auditor checks the P2 vector/scalar recurrence from stored
Hp/Hq, all-purpose model-call ledger and independently represented-H32/KKT endpoint.
It does not recompute every H product or claim all-floating-operation replay.
For complete accepted/capped paths, logical SUMs must equal10U+4+7C. The count is
not converted into device phases or wall time.

Run derive.py, bounded synthetic test_control.py into tests-v2, then prepare.py.
The preserved tests-v1 failure was a source-test spelling mismatch: the operator
projection uses its default one pass rather than an explicit third argument.
After review, the parent may run the single case through the plan's pinned
watchdog, using run_case.py --plan-sha256 SHA --case-id fullrow-P2-neumaier-all.
The capture directory is capture-fullrow-P2-neumaier-all-v1. Saved audit requires
the same explicit SHA and an exclusive output path. No automatic batch launcher
or reference input is provided to the candidate.
