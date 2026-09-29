# One blocked-checkpoint FP32 trajectory

2026-09-10, prospective plan only. Parent review is required before implementation or execution. No source trajectory is authorized by this document.

## Question and prerequisite

Does the same FP32 maintained/restarted Jacobi solver still return a charge-accurate online candidate when only its checkpoint Hq uses the newly qualified two-level block-pairwise association?

The saved-state producer accepted update58 under both associations: online eta3.9049257e-7 for the complete-row tree and4.5380403e-7 for the blocked tree. All seven decisions were unchanged. Those fixed-q probes do not establish the behavior of a changed trajectory: every failed checkpoint supplies a different replacement residual and can change later directions. Execute this one trajectory only after the independent saved-state audit passes and the parent seals its custody and final aggregate budget.

## Exactly one new case

Case ID: `jacobi_blocked_checkpoint`. Reuse the exact solver-only H32, chi32, positive Jacobi B32 and w32 bundle from `resident_fp32_stopping_v1/preparation-v1/solver-only`, manifest SHA8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3. H32 SHA824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7. Start q=0. Reference q, H64 and audited residuals remain unavailable to the running solver.

Preserve the qualified `resident_fp32_stopping_v1/core.py` recurrence, FP32 scalar association and vector primitives. The only arithmetic change is checkpoint Hq: substitute the exact frozen `native_checkpoint_association_v1/model.py` two-level product, SHA6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452. Forty contiguous75-column blocks use canonical sorted columns, separately rounded products, minimal-width local trees and a40-to64 padded global tree. No native arrival-order emulation is introduced. The canonical SciPy FP32 Krylov H products stay unchanged.

Retain200 maximum completed updates, period16 checkpoints, recursive-candidate trigger5e-7, cap-triggered checkpoint and coalesced reasons. At every checkpoint project q with P2, compute the new fresh residual consistently from that q, and test the unchanged online eta<=5e-7 and scaled neutrality<=2^-24. Return the first candidate. Otherwise restart from the fresh residual without beta across restart. Keep both curvature gates, positive preconditioned-residual gate and all existing nonfinite/zero-vector handling. No on-failure recovery, new threshold, new interval, different preconditioner or additional arm.

Reuse the already audited CSR and complete-row cases as historical fixed controls; do not rerun them. Their numerical contract and source bundle are identical. Compare actual work and final quality, not host duration as a device prediction. This is one new observation, not a new repeated-sample timing comparison.

## Verification and adverse results

Use a fresh narrow copy/adapter with a reviewable diff, leaving the old core and model untouched. Keep iterate/projection/preconditioning/reason/update logic byte-identical; changes are restricted to checkpoint model selection/action, added counters and evidence. Tiny tests must establish unchanged ordinary recurrence and scalar decisions, exact blocked checkpoint rounding, first-candidate return, cap/restart coalescing, partial-breakdown preservation and fail-closed/no-retry custody. On the actual new trace, verify the pre-first-checkpoint prefix through update16 against the sealed old pairwise trace without rerunning that source control. Avoid a broad harness rewrite.

Retain the complete trace ABI used by the qualified resident cases, including partial failed steps, checkpoint q_before/q_after, Hq, gradient, replacement residual, online scalars, all count snapshots and the3000-by40 partials for every completed checkpoint. Count Krylov and checkpoint H actions separately; count every active product, local/global tree addition, padding, projection, global scalar reduction and restart. Tree construction and serialization also consume the budget.

A separate auditor checks every saved recurrence and checkpoint association independently, recomputes the first online predicate, and supplies canonical H32-as64 quality for every checkpoint. Count its H work separately and explicitly: one CSR reconstruction per saved Krylov product; one blocked reconstruction per completed checkpoint; one canonical H32-as64 product per checkpoint plus at most one additional endpoint product if the returned partial-failure endpoint is different. Reuse the frozen H32 KKT reference; no new reference solve. Audit does not feed corrections back or select a different endpoint.

At the actual first returned candidate require all three existing external gates: true eta<=1e-6, maximum H32-reference charge error<=1e-6 e, and true scaled neutrality<=2^-24. Report absolute charge sum and the old1e-10 threshold separately; these gates remain unmatched to that earlier FP64 neutrality requirement. The charge tolerance is a numerical comparison target, not a validated chemical/force tolerance.

Stop this branch tonight on a false online candidate, numerical breakdown,200-update cap, missing/mismatched evidence, failed independent audit or exhausted budget. Preserve the adverse evidence. Do not continue the trajectory, substitute a saved full-row q, or tune another tree. A passing endpoint justifies later device/ownership work; it establishes no novel method, physical result, native numerical equivalence or speedup.

## Time and resource decision

Reserve at most60 new CPU seconds and60 new active-wall seconds for preparation, all tiny tests, this one source trajectory and its independent audit, deducted from the parent's latest remaining resident ledger without resetting it. Within that allowance, cap the one source child at30 CPU/active-wall seconds and use the reviewed outer monitor/kill/reap mechanism. Retain sampled2GiB process/output bounds. Preserve and charge failed tests/preflight/launch and all child CPU. If the remaining audited budget is smaller, use that smaller allowance or defer; never enlarge it implicitly.

The implementation is plausibly small enough for the remaining pre04:30 window because the recurrence, source bundle, blocked model, trace audit and bounded launcher already exist. Aim to finish source, tests and the independent auditor by04:22 UTC; defer if that review cannot complete cleanly, rather than consume the final minutes with an unreviewed derivative. The absolute implementation-review deadline is04:25 UTC, leaving time for one source case and audit. Start nothing at or after04:30 UTC; experimental work ends04:45. The independently audited saved-state result is already a useful qualified stopping point.

Actual local tree width was64 in the fixed source matrix. Simultaneous local padded-tree components reached12060 bytes/PE; these are array components, not compiled residency proof. Ordered local row access, retained x values and deterministic distributed merge remain unimplemented native changes. The host global scalar sums also remain distinct from an SDK collective. Success cannot be described as a drop-in native solver.
