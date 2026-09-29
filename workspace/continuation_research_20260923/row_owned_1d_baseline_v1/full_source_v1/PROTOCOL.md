# Full 1D resident P2 solver: ABI5 source review

This source derives a full cold-start solver from the preserved three-product ABI4 integration. It is the prospective full-solve candidate, not another three-product remote diagnostic. The ABI4 draft remains available unchanged under `resident_source_v1`. This stage runs only source tests and writes a review preview. It does not generate a complete candidate, compile, use the SDK, or execute the solver.

## Fixed solver policy

One external `start` consumes immutable local chi[3] and B[3], with w=B, and starts at q=0. Initial, search, residual and checkpoint projections all use the preserved P2 arithmetic. Every Hp and Hq uses the complete-row Neumaier 1D transport in physical mode0. This differs from the P1 host controls with ordinary CSR Krylov products; their iteration counts are not predictions for this solver.

Checkpoints occur every 16 completed updates, when the recursive residual requests a candidate, or at the 200-update cap. The forced checkpoint after update1 and reason5 exit after the third H are removed. A rejected checkpoint replaces the residual and restarts; an ordinary noncheckpoint update takes the existing beta recurrence. The zero-RHS path still performs one explicit Hq checkpoint without a Krylov update.

At most 200 updates and 400 H calls are allowed: H=K+C with at most one checkpoint per update, except the K=0, C=1 zero-RHS path. Operator starts remain strictly consecutive in epochs1..400, per-product state resets before each call, and persistent lifecycle errors survive resets. No error path retries an H call. The immutable matrix and all SDK routes are unchanged.

Online acceptance remains relative residual <=5e-7 and scaled neutrality <=2^-24. Independent represented-H32 FP64 residual and maximum charge-error gates remain <=1e-6, with the same neutrality gate. Independent audit must qualify a returned q; native online acceptance alone is insufficient.

## ABI5 terminal meaning

Exported shapes remain unchanged. `pilot_status[23]` becomes 5. Reasons are 1 for an online candidate requiring independent audit, 2 for the update cap, 3 for a detected error, and 4 for zero-RHS checkpoint failure. Reason5 no longer exists. Only the terminal consensus callback unblocks the host.

For a clean candidate/cap checkpoint, `pilot_vectors` contains terminal q, fresh residual r, the last search vector p, and the projected checkpoint gradient, three local values each. It does not claim that p is freshly restarted. The nine snapshot words contain first Hp, the last q before checkpoint P2, and the last raw Hq. The scalar array retains its last writes; scalar slots9–11 are not presented as a final restart's coefficient or projection means. Slots3/8 are the two final Hq+chi projection means, slots4–7 are the checkpoint residual and charge metrics. A source error may terminate before these clean-path meanings hold and must remain a failure.

These exports permit independent terminal-q metrics and a conditional final residual/projection check using the actual captured Hq. They do not replay the entire native trajectory, the first update, or every division/sqrt operation. A future runtime adapter must first authenticate lifecycle counters, collective/status results, immutable input, matrix prefixes, raw snapshots and exact compile/runtime custody.

## Prospective counter checks

For a clean nonzero-RHS candidate or capped outcome, Hp=K, Hq=C, H=K+C; scalar SUM launches/completions S=11K+9C+5; restarts=C-1; sqrt count=1+K+C. Without an extra zero-L1 counter, division checks use 9K+4C+2 <= D <= 9K+5C+2 because xi division is skipped when checkpoint qL1 is zero. The clean zero-RHS outcome instead has K=0, C=1, H=1, S=15, D=6, sqrt=2, and no restart. These are source-ledger expectations, not observed native results. Error/incomplete paths must not be forced into the successful-path formulas.

## Verification before any result claim

Root and an independent reviewer must inspect the derived source before candidate generation. A future compile must verify every compute image's initialized CSR bytes and the required static-memory reserve. A future native solve requires independent endpoint qualification, preserved capped/error outcomes, and validated terminal protocol. No fit, convergence, speedup, or publication claim is made here.
