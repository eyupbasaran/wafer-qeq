# First evolved-geometry comparison

10 September 2026. Full-row pairwise and blocked checkpoint accumulation both
passed the independent numerical criteria on R1_1000, the first preselected
evolved water3000 geometry at 0.5 ps. CSR checkpoint accumulation reached the
200-update cap and failed the charge-error criterion at that endpoint.

This reproduces the qualitative development-frame result on one new geometry.
It strengthens the evidence for same-model numerical generalization. It does
not establish a Cerebras speedup or a compelling advantage of blocked over
full-row pairwise accumulation.

## Audited results

| Checkpoint accumulation | Updates | Checkpoints | Restarts | Maximum charge error (e) | True projected residual | Outcome |
|---|---:|---:|---:|---:|---:|---|
| CSR | 200 | 40 | 39 | 1.28993e-6 | 9.87119e-7 | Capped; charge error exceeds limit |
| Full-row pairwise | 59 | 7 | 6 | 3.29976e-7 | 3.88899e-7 | Accepted |
| 40 x 75-column blocked pairwise | 58 | 7 | 6 | 4.13154e-7 | 3.71283e-7 | Accepted |

Fixed offline criteria: true projected residual <=1e-6, maximum charge error
<=1e-6 e against the qualified represented-H32 reference, and scaled neutrality
<=2^-24. Online stopping uses the first FP32 residual estimate <=5e-7 together
with scaled neutrality <=2^-24. No reference values enter candidate execution.
Evidence validity and numerical success are separate result fields.

All three endpoints pass scaled neutrality. Their signed total charges are
+5.24521e-6 e (CSR), -1.03712e-5 e (full-row pairwise), and +5.21541e-6 e (blocked).
All fail the older 1e-10 e absolute-neutrality threshold. These numerical screens
have not been established as force or molecular-dynamics accuracy requirements.

## Controlled difference and cost

All candidates started from zero with identical newly qualified H32, chi, Jacobi
B and w=B. The recurrence, SciPy FP32 CSR Krylov products, NumPy FP32 scalar
reductions, period16/recursive checkpoint trigger and 200-update cap were fixed.
Only checkpoint Hq accumulation differed. Every saved update, checkpoint,
preconditioner action, transition, first return and work counter was independently
verified. The two changed arms match this new CSR trajectory bit-for-bit through
update16, including the first checkpoint input/projected charge. Different
checkpoint Hq values then change subsequent restart trajectories.

| Audited logical work | CSR | Full-row pairwise | Blocked |
|---|---:|---:|---:|
| Krylov H products | 200 | 59 | 58 |
| Checkpoint H products | 40 | 7 | 7 |
| FP32 global scalar reductions | 2,284 | 643 | 633 |
| Checkpoint pairwise-tree additions | Not applicable | 10,731,000 | 12,698,938 |

Blocked saves one Krylov product and ten scalar reductions relative to full-row
pairwise here, while using 1,967,938 more checkpoint-tree additions. Its maximum
charge error is also higher; both accepted errors meet the screen. This trade
does not identify a performance winner. These are logical arithmetic counts,
not native instructions, network collectives or accelerator timings. The failed
CSR cap is not a valid speedup denominator.

On the development geometry, both pairwise policies needed 58 updates, seven
checks and 633 reductions. The new case supports persistence of the qualitative
effect. A one-update difference on one deterministic case provides little
evidence for selecting the blocked policy.

## Source qualification and scope

Before candidate execution, this snapshot's matched stock/exporter run0 outputs,
complete 628,301-pair periodic reconstruction, sparse operator, new H32 reference
and independent reference audit all passed. The matrix has 1,259,602 nonzeros.
Reference auxiliary/KKT charges agree within 4.663e-15 e. References and H64 remain
outside the solver-only bundle. See ../r1_1000_qeq_v1/RESULT.md.

This is a cold-start solve at one evolved geometry of the same 3000-atom water
model. It is not an independent chemical system or a native warm-history MD
solve. The other five preselected snapshots remain pending. Equilibrium,
positive definiteness, chemical accuracy and broad reliability are unproven.
No complete native solver, compiled storage/communication comparison or
accepted-solve simulator timing was measured. Pairwise accumulation and residual
replacement are established techniques; this experiment does not establish
algorithmic novelty or publication-ready superiority.

## Next decisions

1. Keep the six-snapshot selection and three policies fixed. Next source sample
   is R2_1000, seed8675309. Do not replace cases or adjust thresholds.
2. Under a separate prospective plan, compare checkpoint estimation error at
   identical saved charge vectors against higher-accuracy evaluation and a
   standard compensated-FP32 control. Label current-case diagnosis exploratory;
   do not change these completed trajectories.
3. Require a successful stable baseline and complete accepted-solve cost before
   investing in a native blocked path. A simpler lower-cost control would weaken
   the reason for that implementation.

## Evidence and closure

- CSR audit: audit-csr-v1/result.json,
  SHA256 0cf16c5660effbcf5b312f419114806c8e145e942d401485a821c422532daa00.
- Pairwise audit: audit-pairwise-v1/result.json,
  SHA256 8e05dd02878e74d83ef4f17b38eaab7a9a7af9ee58365d6850fa9f6c32016603.
- Blocked audit: audit-blocked-v1/result.json,
  SHA256 7ab9d0cd1289523ec112576be1c1ccec0f429dd6e827c0230b8c356fd32e2516.
- Plans/bindings: PLAN.md, ROOT_EXECUTION.md, ROOT_AUDIT_GATE.md.
- Three source directories: case-{csr,pairwise,blocked}-v1. Their parent receipts
  are run-{csr,pairwise,blocked}-v1. Each ran once in that order, exited0 and was
  reaped. All three independent audit parents also passed and were reaped.
- Audit-only H products: 280, 73 and 72 respectively. These are excluded from
  candidate work. No additional reference factorization was performed.
- Candidate whole-child CPU/wall seconds: CSR 1.703125/1.76022;
  pairwise 0.859375/0.89560; blocked 1.015625/1.04803. Audit CPU/wall seconds:
  CSR 1.125/1.19743; pairwise 1.078125/1.11479; blocked 1.09375/1.16297.
  These are resource-accounting observations, not performance claims.

No process from these operations remains active. The VM was left on; saved-data
diagnostics can run locally. No compiler, simulator, physical hardware,
installation, cleanup, VM shutdown or old report/presentation change occurred.
This does not activate a recurring 48-hour campaign.
