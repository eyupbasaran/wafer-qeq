# Updated decision: compare stable checkpoint arithmetic at the same stopping policy

Compensated summation is not required for an accepted host solve in the tested full-row P2 case. Pairwise checkpoints also succeed when the online threshold is 1e-6. Ordinary checkpoints fail at that same threshold, so merely changing the threshold does not explain the improvement.

| Hp / Hq | Online threshold | Outcome | Updates / total H | Logical sums |
|---|---:|---|---:|---:|
| Naive / naive | 1e-6 | Cap; independent endpoint fails | 200 / 243 | 2,305 |
| Naive / pairwise | 1e-6 | Accepted; independent endpoint passes | 50 / 56 | 546 |
| Naive / Neumaier | 5e-7 | Accepted; independent endpoint passes | 52 / 57 | 559 |

The first two rows form the matched arithmetic comparison. The Neumaier row uses a stricter online threshold, which changes checkpoint triggers and the resulting trajectory. Its counts cannot establish that pairwise is cheaper. A fresh naive-Hp/Neumaier-Hq control at online 1e-6 is the next required comparison; it is prepared separately and must be reviewed before execution.

The defensible research question is which stable checkpoint accumulation and stopping policy gives an independently accepted solution at the lowest measured cost. Neither pairwise summation nor Neumaier compensation is novel. Any contribution must come from a demonstrated architecture-aware cost/accuracy trade-off and reliable integration, with a broader problem set and native measurements. One frame and host arithmetic do not establish that contribution.

Do not use capped ordinary runs as speedup denominators. Do not call logical sums packed collective phases or device cycles. Do not claim Neumaier is necessary, or that pairwise is natively cheaper before a mapped implementation is measured. Preserve both strict pairwise cap and relaxed-policy acceptance as distinct outcomes.

Evidence: ordinary online-1e-6 audit `d92f61d2052bfdb3c1dd6d3e854b259fe92e56e2e3bee2903b7a1f8bb68e44dd`; pairwise online-1e-6 audit `5d6dda3e1998d4aadb2cbb6f55b4175f2cf529e01164b8b0f3caf11943dcd7c3`; strict Neumaier comparison audit `de0909246a96555a9f70dc86c3864563ab2604506cde6cae8a2668cd7d649d2b`.
