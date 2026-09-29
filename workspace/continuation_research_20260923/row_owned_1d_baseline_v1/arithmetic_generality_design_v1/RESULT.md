# Four-frame checkpoint-arithmetic comparison

All twelve planned host cases completed and passed the saved-evidence audit. **Eight solves qualified:** pairwise and Neumaier checkpoints passed on every frame. All four ordinary-checkpoint cases reached the 200-update cap and failed both the independent residual and charge-error gates. A successfully audited cap is not a qualified solution.

The comparison fixes cold zero starts, N=3,000, the same seed0 permutation, original P2 recurrence, forward-naive Hp, period 16, cap 200 and online threshold 1e-6. Only checkpoint Hq accumulation differs. Independent limits remain projected relative residual ≤1e-6, maximum charge error ≤1e-6 and scaled neutrality ≤2^-24. These qualify the online-1e-6 policies; they do not change the separately frozen strict native policy.

| Frame | Checkpoint arithmetic | Outcome | Updates / Hq / total H | Logical sums | Independent residual | Maximum charge error |
|---|---|---|---:|---:|---:|---:|
| 998 | Ordinary | Cap; fail | 200 / 42 / 242 | 2,298 | 1.94407e-6 | 3.66924e-6 |
| 998 | Pairwise | Accepted | 51 / 6 / 57 | 556 | 7.66367e-7 | 6.68902e-7 |
| 998 | Neumaier | Accepted | 47 / 4 / 51 | 502 | 7.52393e-7 | 6.71318e-7 |
| 1004 | Ordinary | Cap; fail | 200 / 42 / 242 | 2,298 | 1.95914e-6 | 3.41382e-6 |
| 1004 | Pairwise | Accepted | 49 / 5 / 54 | 529 | 8.91853e-7 | 7.73414e-7 |
| 1004 | Neumaier | Accepted | 47 / 4 / 51 | 502 | 7.05745e-7 | 7.00452e-7 |
| 1010 | Ordinary | Cap; fail | 200 / 42 / 242 | 2,298 | 1.99081e-6 | 2.39033e-6 |
| 1010 | Pairwise | Accepted | 50 / 6 / 56 | 546 | 6.79267e-7 | 7.19113e-7 |
| 1010 | Neumaier | Accepted | 47 / 4 / 51 | 502 | 7.57550e-7 | 7.82455e-7 |
| 1016 | Ordinary | Cap; fail | 200 / 46 / 246 | 2,326 | 2.37257e-6 | 2.30610e-6 |
| 1016 | Pairwise | Accepted | 49 / 5 / 54 | 529 | 8.41093e-7 | 6.07356e-7 |
| 1016 | Neumaier | Accepted | 46 / 4 / 50 | 492 | 8.60472e-7 | 9.23559e-7 |

Scaled neutrality passes for all twelve endpoints; its largest value is 1.92197e-8, below 2^-24 ≈5.96046e-8. The historical absolute-neutrality diagnostic is not an active acceptance gate.

## Accepted-solve work comparison

Across the four accepted solves, pairwise requires **199 Hp + 22 Hq = 221 products** and **2,160 logical sums**. Neumaier requires **187 Hp + 16 Hq = 203 products** and **1,998 logical sums**. That is 18 fewer products (**8.14%**) and 162 fewer logical sums (**7.50%**), using pairwise as the denominator. Neumaier uses fewer products on each frame.

These are host work counts, not speedups. The two checkpoint kernels have different arithmetic and storage costs; logical sums are not measured packed collective phases. The 972 products and 9,220 sums spent by the four capped ordinary cases remain recorded, but are not an accepted-solve speedup denominator.

Neumaier does not dominate endpoint accuracy. For frame1016 its maximum charge error is 9.23559e-7, versus 6.07356e-7 for pairwise. Its remaining allowance is 7.64% of the fixed charge-error limit, not a statistical confidence margin. Both pass.

## Scope and evidence check

This extends the observation beyond frame997 within four previously used, correlated trajectory frames. It is not held-out validation, four independent chemical systems, warm-start testing, native arithmetic qualification or a physical-hardware result. Conditional recurrence replay uses saved Hp/Hq values; the endpoint check independently uses each represented H32 problem and its own FP64 KKT reference. No solver or H-product model was rerun for this review.

The independent review rehashed every case result/intent/vector archive and watchdog artifact, joined all four frame-input/reference preparations, reconciled raw and audited counts, recomputed totals and checked all endpoint Boolean decisions. The count identity is `10*updates + 4 + 7*checkpoints`; every case agrees. All twelve attempts terminated without timeout or infrastructure failure. The canonical audit ran once and returned success; this review did not rerun it.

Evidence identities:

- Plan: `5095b164039e62b13dbbdd34ae2f719c74065251f73162107c607fe870043dd8`.
- [Canonical audit](audit-result-v1.json): `5e8a6126d78746c67fc839000d5ca24a029619223984c007ecab3e4b5fdbec7d`.
- [Batch result](batch-v1/result.json): `36ebca2a95a1eaa0694aba5284e323467a8d7840252d8268a53bffcd97818d69`.
- [Audit capture](audit-capture-v1/result.json): `c81f1da7ed861dbb1098855e7794fb16b1608daa19fa164e1207cd648c2eb7be`.

Ready within this reviewed host-experiment scope, with the limitations above.
