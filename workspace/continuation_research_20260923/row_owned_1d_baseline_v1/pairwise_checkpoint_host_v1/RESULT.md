# Strict pairwise checkpoint outcome

The single fixed host case reached the200-update cap and did not satisfy the original5e-7 online stopping threshold. Its terminal charge vector passed the unchanged independent endpoint gates. The saved outcome remains `ITERATION_CAP`, with zero qualified accepted solves.

| Measurement | Saved result |
|---|---:|
| Updates / Hp / Hq | 200 /200 /41 |
| Total H products / logical scalar sums | 241 /2,291 |
| Restarts | 40 |
| FP32 online residual ratio | 9.373561056e-7 |
| Independent represented-H32 projected residual | 8.187344144e-7 |
| Maximum charge error | 4.698575475e-7 |
| Independent scaled neutrality | 6.107941238e-9 |

The independent endpoint limits remain1e-6 residual,1e-6 maximum charge error and2^-24 scaled neutrality. The FP64 reference residual also exceeds the stricter5e-7 online budget, so this is not solely a false rejection caused by the FP32 residual estimate.

This outcome shows that Neumaier compensation is not necessary to produce an offline-accurate terminal vector in this particular host case. It does not establish an accepted solve under the original stopping policy. The preserved naive-Hp/Neumaier-Hq control accepted at52 updates and57 H products; these are workload counts, not native performance measurements.

A separate fresh pairwise run with online threshold1e-6 is the next stopping-policy control. Its trigger sequence and trajectory may change. The current strict trajectory must not be relabelled as that experiment or as an accepted solve.

Evidence: prospective plan SHA `3ffc69333db3dee51bf9b2d47ced51ab03e284ee196364b4560eb7473d4c6619`; saved audit SHA `45fce5b0da6e8d388e46a78924bba15e7ea78867ee4ae9ab7e8efc5bae4c3ea6`. The audit authenticates the completed case, conditionally replays recurrence on saved H products, and independently checks the represented-H32 endpoint. There is no native execution, cost or generalization claim.
