# Checkpoint-only compensation matches the all-compensated host control

On the fixed frame997 problem, naive full-row Hp with Neumaier full-row Hq passed
the unchanged endpoint gates in 52 updates and five checkpoints. The preserved
all-Neumaier P2 control used the same work counts. Compensating every Hp was
unnecessary for this particular host case.

The two new arms use the same original P2 recurrence, cold zero start, represented
H32 matrix, permutation, forward full-row grouping, online threshold `5e-7`,
checkpoint period16 and 200-update cap. Their only difference is checkpoint
accumulation: both use naive Hp; Hq is naive or Neumaier. The previously recorded
all-Neumaier case is reused without a rerun.

| Hp / Hq arithmetic | Outcome | Updates / Hp | Hq | Total H | Logical SUM | True relative residual | Maximum charge error |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Naive / naive | Iteration cap; offline gates fail | 200 | 32 | 232 | 2,228 | 2.6830e-6 | 3.5109e-6 |
| Naive / Neumaier | Accepted | 52 | 5 | 57 | 559 | 3.4566e-7 | 4.0915e-7 |
| Neumaier / Neumaier, preserved control | Accepted | 52 | 5 | 57 | 559 | 3.7031e-7 | 3.3642e-7 |

Offline residual and maximum-charge gates remain `1e-6`; scaled neutrality remains
`2^-24`. The new mixed arm has scaled neutrality `2.6380e-9`. The naive capped
arm satisfies scaled neutrality (`5.0730e-9`) but fails both other endpoint gates.
The cap is a completed scientific outcome, not an infrastructure error. No earlier
iterate was selected to replace it.

The useful implementation implication is narrow: this host policy needs
compensation in only five of its 57 H products to obtain the same update,
checkpoint and reduction counts as the all-compensated control. That removes
compensation from 52 products; it does not establish a percentage runtime gain.
Products still have communication and ordinary arithmetic costs, and the native
implementation's arithmetic and reduction ordering have not been reproduced by
this host model.

This result supports testing selective checkpoint arithmetic, not a general claim
that QEq requires compensation. The earlier stopping-policy sensitivity control
accepted ordinary owner-first arithmetic with a weaker online threshold while
keeping the offline gates unchanged. Its product grouping differs from this
full-row P2 experiment. It therefore refutes a universal necessity claim without
proving that changing only this arm's threshold would produce acceptance.

Both new cases were run once under the frozen 120-second outer bound, and the
independent saved audit returned `PASS_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED`, with
one qualified result and one audited cap. The audit checks the per-purpose
coefficient/call ledger, conditionally replays saved-vector/scalar recurrence and
uses represented H32 in FP64 for the final residual plus an independent reference
for charge error. It does not independently recompute every saved Hp/Hq and does
not constitute full floating-operation replay. No native speed, native convergence,
cross-frame generalization or new algorithmic novelty follows from these cases.

Evidence: frozen plan SHA-256
`482d41b6df00525e0ba12714aa7bfe0d794c9dde42d7a476cb2a28a9638cc4a5`,
`audit-result-v1.json`, `audit-capture-v1/result.json`, both `cases/` directories
and both `capture-*-v1/` directories. This note was written from those preserved
outputs; no case or audit was rerun during review.
