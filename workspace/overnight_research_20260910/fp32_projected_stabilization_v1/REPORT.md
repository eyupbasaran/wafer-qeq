# Standard checkpoint corrections reach the 1e-6 numerical target

2026-09-10. Fixed host screen on one authenticated water3000 initial source matrix. No SDK, simulator, physical-device or trajectory result.

## Finding

Both tested residual-replacement policies reached the joint numerical gate at eta target 1e-6 with both preconditioners. They required extra projections, residual recomputations and FP64 host certification. Neither policy reached 1e-8 within 500 updates. Explicit subspace maintenance alone reached recursive candidates but still failed the true-stationarity checks.

This is useful baseline repair, not a new numerical method or a performance result. It shows that the earlier naive projected implementation's failures do not justify abandoning the constrained formulation. It also shows that the repaired implementation cannot claim its original FP64 work advantage without including substantial new costs.

## What ran

Exactly twelve cases ran once under the approved [prospective plan](PLAN.md): Jacobi or preserved strength-6; three policies; eta targets 1e-6 and 1e-8. Each case had at most 500 updates and 120 seconds, with a 900-second batch cap. There were no retries or parameter searches.

All cases used the same H32, chi32, B32/w32 and canonical sorted source CSR as the preceding screens. q, Krylov vectors, inverse actions and recurrence scalars remained FP32. The common maintenance projected r twice after each update and p twice before each H product. The original constrained inverse `C=B-ww^T/d` and single mean removal from Hp were retained.

- **M:** maintenance only. At the first recursive candidate, project q twice and perform the common true check. Return the failed candidate if that check fails.
- **R32:** additionally, at completed updates divisible by 16 or a recursive candidate, project q, check it, and if necessary recompute its residual in FP32 and restart the search direction. A checkpoint serving both reasons runs once.
- **R64:** the same policy, but reuse the canonical FP64 gradient to form the replacement FP32 residual. q and all subsequent recurrence operations remain FP32.

Every changed q was followed by a fresh residual before any continuation; no beta update crossed a restart. The retained old traces, including failed cases, were untouched.

All policies used the same postprojection gate:

`eta_true = ||P64(H32 q32 + chi32)||2 / ||P64 chi32||2 <= target`, and

`xi = |sum64(q32)| / ||q32||1 <= 2^-24`.

The neutrality threshold is a fixed roundoff-scaled diagnostic, not a physical charge-accuracy criterion. The certificate includes an actual FP64 sparse H32 product and compensated sums. Therefore **R32 is an FP32 inner iteration with a high-precision host certification step**, not an entirely device-native FP32 solver. R64 also feeds that high-precision residual back into the recurrence. Host arithmetic is not claimed to match CSL associations.

## All terminal outcomes

Charges/errors are in elementary charge, e. “Verified” means only that both stated numerical gates passed. Charge error uses the fixed independently cross-checked H32 KKT reference.

| Preconditioner | Policy | Target | Updates | Outcome | True eta | Max charge error | Absolute charge sum |
|---|---|---:|---:|---|---:|---:|---:|
| Jacobi | M | 1e-6 | 44 | False candidate | 1.570e-6 | 1.338e-6 | 3.189e-6 |
| Jacobi | M | 1e-8 | 59 | False candidate | 1.541e-6 | 1.278e-6 | 3.815e-6 |
| Jacobi | R32 | 1e-6 | 50 | Verified | 8.140e-7 | 1.540e-6 | 1.276e-5 |
| Jacobi | R32 | 1e-8 | 500 | Cap | 9.608e-7 | 2.315e-6 | 1.413e-5 |
| Jacobi | R64 | 1e-6 | 46 | Verified | 9.759e-7 | 7.507e-7 | 3.040e-6 |
| Jacobi | R64 | 1e-8 | 500 | Cap | 4.986e-7 | 1.620e-7 | 8.464e-6 |
| Strength-6 | M | 1e-6 | 34 | False candidate | 1.644e-6 | 2.014e-6 | 6.080e-6 |
| Strength-6 | M | 1e-8 | 45 | False candidate | 1.366e-6 | 2.133e-6 | 4.798e-6 |
| Strength-6 | R32 | 1e-6 | 37 | Verified | 9.454e-7 | 3.027e-6 | 1.013e-6 |
| Strength-6 | R32 | 1e-8 | 500 | Cap | 7.656e-7 | 1.719e-6 | 1.067e-5 |
| Strength-6 | R64 | 1e-6 | 35 | Verified | 9.116e-7 | 3.683e-6 | 2.801e-6 |
| Strength-6 | R64 | 1e-8 | 500 | Cap | 3.579e-7 | 8.140e-8 | 1.419e-5 |

Every checkpoint passed the scaled neutrality diagnostic. The largest checkpoint absolute charge sum across this screen was 2.763e-5 e. No curvature breakdown occurred. Unlike the preceding naive all-FP32 tight cases, the maintained cases returned their first recursive candidates at 59 and 45 updates with small charge sums; the restarted tight cases stayed bounded through 500 updates. Maintenance-only cases were not continued past their failed candidate, so they do not establish unrestricted long-run stability of maintenance alone.

At 1e-6, strength-6 required fewer updates but had larger maximum charge errors than Jacobi. A common eta threshold does not make every error metric identical. At 1e-8, R64 improved endpoint charge errors relative to R32 yet still failed the requested true-stationarity gate. Those cap endpoints must remain failures of the specified screen.

## Cost of the successful cases

Keep FP32 and FP64 matrix products separate; they are not equal-cost units.

| Case at target 1e-6 | Krylov H32 | Additional refresh H32 | Certificate H64 | Restarts | Literal FP32 scalar reductions | FP64 setup/check/neutrality reductions |
|---|---:|---:|---:|---:|---:|---:|
| Jacobi R32 | 50 | 5 | 6 | 5 | 526 | 50 |
| Jacobi R64 | 46 | 0 | 3 | 2 | 474 | 26 |
| Strength-6 R32 | 37 | 3 | 4 | 3 | 388 | 34 |
| Strength-6 R64 | 35 | 0 | 3 | 2 | 364 | 26 |

Scalar reductions here are literal host sum/dot/norm primitives. They are not measured allreduce calls or network phases. The explicit maintenance adds four FP32 sum reductions per completed step relative to the preceding modular recurrence, before checkpoint costs. No hypothetical fusion is credited.

For all twelve completed cases, the local ledger verified `FP32 reductions = 10k + 4 + 2C + 2R`, where k is updates, C checkpoints and R restarts. FP64 setup, certificate and r/p-neutrality diagnostics used `2+8C` reductions. Reference-error reporting adds three separately labeled max/RMS reductions per checkpoint. Each case used k inverse actions; each restart reset the direction without a beta update. R32 added one H32 per restart; R64 reused its certificate product.

The four tight restarted cases consumed 500 Krylov products each, with 31/58/60/88 restarts and 32/59/61/89 FP64 certificates respectively (Jacobi R32/R64, strength R32/R64). This is poor efficiency for a target they did not meet. No interval adjustment or second run was performed.

## Precision and interpretation

The once-only prescribed rounded-reference diagnostic gave eta 1.687e-7 when the independently converged H32 KKT charge was rounded componentwise to FP32; its maximum charge rounding error was 2.976e-8 e. This helps explain why a requested eta of 1e-8 deserves caution with an FP32 charge representation. It is **not** a proof that no other FP32 vector can attain that eta, and the rounded reference was never used as a solver start or correction.

The H32 versus H64 reference difference remains a separate maximum 2.89e-7 e quantization effect. This screen's true stationarity and iterative charge errors consistently use H32.

The two practical conclusions are limited:

1. Standard checkpoint repair is sufficient for this frame's selected 1e-6 numerical gate under a host-certified contract.
2. Maintenance alone leaves false convergence, and the tested repair policies do not deliver 1e-8 within the fixed budget.

Residual replacement, projected feasibility maintenance and mixed-precision residual calculation are established techniques. [Gould et al.](https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf) treat constrained-projection stability; [van der Vorst and Ye](https://epubs.siam.org/doi/10.1137/S1064827599353865) study residual replacement. Our checkpoint restarts should not be conflated with [nonrestarting reliable/groupwise updates](https://www.staff.science.uu.nl/~sleij101/Reprints/SVo96d_Computing_ReliableUpdated.pdf). No new-method claim follows from implementing these controls.

The FP64 host check, increased reduction work and unequal endpoint charge errors block any immediate hardware-speedup interpretation. Further performance work needs an explicit implementable accuracy/certification policy and matched accuracy, alongside the existing SDK/custom-kernel qualification. Broader scientific claims require multiple matrices/frames and a justified chemical error criterion.

## Validation and evidence

Twelve synthetic tests passed before the source batch, including projection dtypes, constrained inverse preservation, small KKT agreement, changed-q residual consistency, coalesced triggers, restart accounting, common gates, false candidates, zero RHS, cap and numerical failures. Authenticated source/preconditioner preparation also passed. The source batch completed once in about 19.8 host seconds; this is execution provenance, not timing evidence.

The local saved-data recheck passed all 261 postprojection certificates and literal count identities. It independently reconstructed all 261 preprojection residual gaps at the saved q_before, using 522 audit-only H64 products in total and no iterative solver. The separate [independent full-trace audit](review-v1/result.json) also passed all 2,350 updates and 261 checkpoints: exact P2 maintenance/C action, trigger coalescing, no beta across restart, replacement precision, counters and common numerical gates. It confirmed four passes, four false candidates and four caps. Its independently reconstructed precheckpoint residual gaps used 261 further audit-only H64 products and reached a maximum relative gap of 1.5403e-6. Raw native traces and every failure/cap are preserved. The assessment is share with caveats as a host numerical diagnostic.

- [Frozen plan](PLAN.md), SHA-256 `6dc3ff98b1123ea43a2bc634ec7dc7604ba29e3084dab69e1ec59582263e3e56`.
- [Frozen implementation](stabilize.py), SHA-256 `c99f0169d5852b356b63d91e2b2a59386fb6aeade3fa0fe948e270699d17efa8`.
- [Synthetic tests](tests-v1/result.json), [authenticated preparation/rounded-reference diagnostic](preflight-v1/result.json), [fixed twelve-case batch](evidence-v1/batch.json).
- [Local checkpoint/count recheck](analysis-v1/result.json), [CSV summary](analysis-v1/summary.csv), [analysis source](analyze_saved.py).

The validation checklist guided the shared canonical gates, literal work accounting, separation of physical and numerical acceptance, and retention of adverse outcomes.
