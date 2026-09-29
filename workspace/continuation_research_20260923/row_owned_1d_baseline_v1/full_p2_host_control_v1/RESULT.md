# P2/full-row Neumaier host control: accepted endpoint

The single prospective zero-start control completed 52 updates and passed the
unchanged online and independent offline endpoint gates. It used full-row,
increasing-column Neumaier arithmetic for both Hp and Hq, with the preserved P2
inner search/residual projections. This supports the numerical feasibility of
that host policy on frame997. Native convergence and performance remain unproven.

| Recorded quantity | Result |
|---|---:|
| Completed updates / Hp calls | 52 |
| Checkpoint Hq calls | 5 |
| Total H calls | 57 |
| Fresh-residual restarts | 4 |
| Logical scalar SUMs | 559 |
| Online FP32 residual ratio | 3.938704367e-7 |
| Independent represented-H32 residual ratio | 3.703089834e-7 |
| Maximum charge error against reference | 3.364152406e-7 |
| Independent scaled neutrality | 1.461035836e-9 |

The online threshold remains FP32(5e-7); independent residual and maximum charge
error thresholds remain1e-6, and scaled neutrality remains2^-24. The replayed
counter identity is10*52 + 4 + 7*5 =559. All57 model requests completed:
65,502,840 coefficient terms in Hp and6,298,350 in Hq, totaling71,801,190. The
saved call ledger contains no ordinary CSR fallback.

The independent auditor replays the vector/scalar recurrence conditional on
saved Hp/Hq, checks the P2 projection sites and checkpoint/restart decisions, and
checks the endpoint using the represented FP32 matrix in FP64 against the saved
reference. It does not independently recompute every H product or establish
all-floating-operation replay.

This control matches the upcoming ABI5 solver's projection and full-row-product
policies. It does not reproduce the SDK reduction tree, device division, emitted
arithmetic or native scheduling. It also differs from earlier P1/checkpoint-only
host controls in two policy choices, so its52 updates cannot isolate the effect
of either change. Its roughly10.11-second host process duration is operational
evidence, not a Cerebras speed measurement or a fair performance comparison.

Read-only review confirmed the exact one-attempt, one-process command, clean
termination, saved vector archive SHA and literal work-count identity. No solver,
model or saved audit was rerun for this review. All original captures remain.

- Frozen plan SHA: `4e009d3a5d6fbd3b02db618e6da73e628f63f69a336455e0cd08625cf6a43f84`
- `audit-result-v1.json` SHA: `b217e7a30626050b7473b2155803f3ff63113610f124c3fd1f29ecd59d1774de`
- Audit capture result SHA: `47ba8b3a5401ec513194b04f73cebbbae7e1c4ab8052a880833dea702c8347df`

The next decisive evidence is an accepted native cold solve with the same
independent endpoint gates. This host result is an encouraging feasibility
check, not a native result or a publishable speedup by itself.
