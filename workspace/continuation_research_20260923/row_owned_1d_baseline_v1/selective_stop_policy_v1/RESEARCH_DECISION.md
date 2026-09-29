# Matched-policy decision: two stable checkpoint methods remain viable

This note adds the completed Neumaier online-1e-6 control to the prior pairwise research decision. At the same stopping policy, ordinary full-row checkpoint summation fails, while both pairwise and Neumaier checkpoints produce independently accepted host solutions.

| Checkpoint method; Hp always naive | Online threshold | Accepted? | Total H / logical sums | Remaining charge-error allowance |
|---|---:|---|---:|---:|
| Ordinary forward summation | 1e-6 | No; cap and offline fail | 243 / 2,305 | Limit exceeded |
| Adjacent balanced pairwise | 1e-6 | Yes | 56 / 546 | 36.56% |
| Forward Neumaier | 1e-6 | Yes | 51 / 502 | 5.44% |

Neumaier is not necessary for acceptance in this tested configuration. The previous contrast between compensated and ordinary arithmetic is better described as a need for sufficiently reliable checkpoint products under this full-row mapping and policy. That statement is still case-specific: different row ordering, grouping, frames or stopping policies may change the outcome.

Keep both stable methods as contenders. Neumaier has the smaller logical workload here; pairwise has the larger endpoint accuracy allowance and uses a different operation/storage schedule. Neither is a measured native winner. A mapped pairwise implementation and measured time to an independently accepted solve are needed before choosing on cost. A capped ordinary run is not a valid speedup denominator.

The immediate native integration remains governed by its separately frozen source and strict 5e-7 online gate. These host sensitivity results do not authorize silently changing that gate. A successful native solve, then a prospective multi-frame/problem-size comparison of both stable methods, would strengthen the research. The known summation methods themselves are not the novelty.

Use the three-way comparison in `RESULT.md` as host evidence, preserving all earlier strict-policy outcomes. Do not infer seconds from products or logical sums, equate those sums with packed collective phases, or claim broad numerical robustness from the narrow Neumaier charge-error allowance.
