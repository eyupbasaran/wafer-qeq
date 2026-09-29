# Matched online-1e-6 checkpoint comparison

The fresh naive-Hp/Neumaier-Hq case returned a candidate after 47 updates and passed the unchanged independent endpoint gates. The table now compares all three checkpoint methods at the same online threshold, using cold frame997 inputs, the original P2 recurrence, period 16 and the 200-update cap.

| Hp / Hq | Outcome | Updates / Hq / total H | Logical scalar sums | Independent residual | Maximum charge error |
|---|---|---:|---:|---:|---:|
| Naive / naive | Cap; offline fail | 200 / 43 / 243 | 2,305 | 1.98047e-6 | 2.97448e-6 |
| Naive / pairwise | Accepted | 50 / 6 / 56 | 546 | 6.45116e-7 | 6.34438e-7 |
| Naive / Neumaier | Accepted | 47 / 4 / 51 | 502 | 7.58476e-7 | 9.45590e-7 |

The online threshold is 1e-6 in every row. Independent residual and maximum-charge limits are both 1e-6; scaled neutrality must be at most 2^-24. The new Neumaier case has scaled neutrality 4.707782387e-9 and online residual ratio 7.790350196e-7. It qualifies this policy, not the original stricter online-5e-7 policy.

Neumaier uses fewer products and logical scalar sums than pairwise in this case. Its per-checkpoint arithmetic is more expensive, so these counts do not establish a time advantage. Its maximum-charge error has only 5.44% of the fixed limit remaining, compared with 36.56% for pairwise. These are distances to a threshold, not statistical confidence margins. Both methods pass; one case does not establish robustness or generality.

The new case files, vectors, intent and watchdog files were independently rehashed against its successful audit. Internal plan/vector joins and the successful audit process also agree. No trajectory or auditor was rerun during this review. The independent endpoint audit uses the represented H32 problem; recurrence replay remains conditional on saved numerical H products.

Evidence: new plan `f00508c4fbdd941468c3d773a78c14aa6a106c7e05ac6f7ceea73153a169cf55`; new audit `12514e76fcd0a78e607a45ec8ecfc33d89159c36289fb17c4787a9f41144cfdf`; audit capture `1c76d83a9e3d4ba3bf177b92e3fe54a816eac02b03f04f05534fee102d3ff05e`. Ordinary and pairwise rows reuse their preserved audited outcomes without rerunning them. There is no native cycle, memory-fit or speedup claim.
