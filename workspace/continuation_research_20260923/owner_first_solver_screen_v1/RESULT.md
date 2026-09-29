# Matched owner-first host solver outcomes

All four prespecified cases ran once and all four saved outcomes passed the independent evidence/recurrence audit. Both ordinary-arithmetic caps are complete scientific outcomes, not execution failures. No case was omitted or rerun. Audited result: `PASS_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED`, with two accepted endpoints.

| Checkpoint arithmetic / owner order | Termination | Updates | H products | Logical scalar SUMs | Independent final residual |
|---|---|---:|---:|---:|---:|
| Ordinary / east then west | 200-update cap | 200 | 232 | 1,828 | 1.3315e-6 |
| Ordinary / west then east | 200-update cap | 200 | 232 | 1,828 | 1.4153e-6 |
| Neumaier / east then west | Online candidate, independent endpoint passes | 56 | 62 | 494 | 3.6001e-7 |
| Neumaier / west then east | Online candidate, independent endpoint passes | 56 | 62 | 494 | 3.6001e-7 |

Both compensated cases have maximum charge error2.8745e-7 and scaled neutrality6.6761e-9. They pass the unchanged residual/charge1e-6 endpoint limits and scaled-neutrality2^-24 gate. Their true residual also passes the stricter5e-7 online residual budget. Both ordinary terminal residuals fail1e-6, although maximum charge error and scaled neutrality pass. The historical absolute charge-sum1e-10 diagnostic fails in all four cases; it is not the acceptance gate.

The ordinary trajectories contain earlier checkpoints that satisfy the looser independent endpoint gates (first at updates60 and54 respectively), but none of their saved checkpoints meets the stricter true5e-7 residual budget. Do not retrospectively select those iterates as returned solutions. This result includes a convergence/accuracy-floor issue under these fixed associations; it is not explained solely by an inaccurate final stopping estimate. Residual replacement also changes subsequent iterates.

Only checkpoint Hq arithmetic differs. All search Hp products remain the same ordinary CPU CSR multiplication; inputs, recurrence, projections, tolerances and maximum updates remain fixed. Owners consume their own block first and then one of two per-train-order-preserving interleaves. The local own-chunk branch is fixed north for every PE. These are source-informed host association controls, not a native schedule or native collective-arithmetic emulator.

The independent audit verifies represented-H32/KKT endpoint metrics and every scalar/vector recurrence conditional on saved Hp/Hq. It does not independently recalculate all modeled H products. All initial inputs and source identities are authenticated. Plan SHA`d789697484158514435aeaefc76e00159c717ce299c7ebca16d209f0b1a4bc66`; auditor SHA`c4f23866ccdf3a02f1a1ca87f23082693d7e9b06ff73c13a76bde97d4cfa0137`.

These findings support native validation of accurate checkpoint products. They do not establish a new compensation algorithm, generality beyond this matrix, or end-to-end speedup. A capped nonconverged baseline has no measured time-to-solution;232/62 must not be presented as a speedup.
