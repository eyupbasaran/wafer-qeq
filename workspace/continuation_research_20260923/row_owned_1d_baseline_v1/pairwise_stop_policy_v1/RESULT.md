# Pairwise checkpoints accepted with the matched online threshold

The single fresh host case returned an online candidate after 50 updates. Its independent represented-H32 residual, reference-charge error and scaled neutrality all passed. This qualifies the new online-1e-6 policy only; the preserved online-5e-7 pairwise run remains a capped, unqualified solve.

| Measurement | Saved result |
|---|---:|
| Updates / Hp / Hq | 50 / 50 / 6 |
| Total H products / logical scalar sums | 56 / 546 |
| FP32 online residual ratio | 7.578415193e-7 |
| Independent projected residual | 6.451158255e-7 |
| Maximum charge error | 6.344384644e-7 |
| Independent scaled neutrality | 1.116069062e-8 |

The independent limits remain 1e-6 residual, 1e-6 maximum charge error and 2^-24 scaled neutrality. The run uses forward-naive Hp and adjacent, per-row zero-padded pairwise Hq, with the original P2 recurrence and cold frame997 inputs. It was a fresh trajectory, not a reclassification of the strict capped trace.

Every saved case artifact and watchdog file was independently rehashed against the pinned audit. The case's plan and vector bindings agree, and the independent audit capture completed successfully. The audit qualified one of one planned outcomes. Recurrence replay remains conditional on saved H products; the endpoint checks are independent. No new numerical trajectory was run for this review.

Evidence: plan `ce9fe30bfe55367453cd8c428a5fd632079a5ddaf44c44688eaefca5f7e8e9f2`; audit `5d6dda3e1998d4aadb2cbb6f55b4175f2cf529e01164b8b0f3caf11943dcd7c3`. These host counts do not establish native cycles, memory fit or a hardware speedup.
