# Prospective resident-primitives FP32 stopping screen

2026-09-10. **Plan only; parent review required before implementation or execution.** No new solver, source preparation, compilation or remote operation has run under this plan.

## Recommendation and question

Run two small, fixed Jacobi-preconditioned controls only if implementation and independent synthetic review can finish comfortably before 04:30 UTC. Otherwise defer execution. The experimental work cutoff remains 04:45 UTC.

**Can a restarted FP32 projected solve stop using only its stored FP32 state and a fresh FP32 residual, then pass independent true stationarity and charge-error checks on the same represented H32 problem? Does changing only checkpoint row summation from the current CSR accumulation to a fixed pairwise tree improve that outcome?**

This is the smallest useful bridge from the preceding host-certified repairs toward a resident solver. It removes the high-precision decision from the iteration and tests a standard, locally implementable summation change. A success would justify a later device-arithmetic qualification. It would establish neither a new solver nor a performance advantage.

## What the existing evidence actually establishes

- The [audited stabilization screen](../fp32_projected_stabilization_v1/REPORT.md) reached eta <= 1e-6 under R32 and R64, using FP64 host checks. Jacobi R32 stopped with maximum H32-reference charge error 1.540e-6 e, and strength-6 R32 with 3.027e-6 e. Those endpoints fail a separate 1e-6 e charge-error requirement. Their eta successes cannot be called matched charge accuracy.
- The fixed R32/R64 tight cases all reached the 500-update cap without eta <= 1e-8. Repeating that target tonight has low value. The [rounded-reference diagnostic](../fp32_projected_stabilization_v1/preflight-v1/result.json) had eta 1.687e-7 and maximum component rounding error 2.976e-8 e. This is one attainable rounded vector, not a proof of an FP32 accuracy floor.
- The same rounded reference has absolute charge sum 1.788e-7 e. Consequently, the preceding FP64 comparison's absolute-neutrality threshold 1e-10 cannot silently be replaced by the FP32 scaled threshold and still be called the same joint gate.
- The [quality-matched FP64 dual audit](../dual_quality_matched_fp64_v1/review/actual-audit-v1/result.json) found fewer scalar H applications for the projected formulation but only one to three fewer critical rounds. Any additional projections, checkpoint H products and reductions remain material costs.

## Frozen inputs and separation of solver from auditor

Use the unchanged canonical water3000 H32 and chi32 from `../fp32_projected_stability_v1/preparation-v1`:

| Artifact | SHA-256 |
|---|---|
| Preparation metadata | `97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1` |
| H32 CSR | `824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7` |
| Prepared arrays | `fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36` |
| Exact source H64 ancestor | `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236` |

Use only the preserved Jacobi inverse, w32 and source ordering. Jacobi makes this an immediately local preconditioner under three rows per PE and avoids introducing a new rounded strength-three inverse or cross-owner strength-six action in the same experiment. There is no claim about which preconditioner is best.

Create a fresh solver-only bundle containing H32, chi32 and the required Jacobi/w32 arrays. It must contain no reference q, reference residual, H64 coefficients, eigenvectors or converged initial guess. The solver process must load only that bundle. The separate audit process can load the already independently checked H32 KKT reference after each source case has terminated. No new sparse reference solve is needed. The audit never sends corrections or acceptance decisions back to a running or stopped solver.

## Two fixed arms and arithmetic

Fixed order: `jacobi_csr_checkpoint`, then `jacobi_pairwise_checkpoint`. Both start q=0, permit at most **200 completed updates**, and use one continuous trajectory. No target, interval, preconditioner or summation-order search is allowed.

Retain the preceding R32 recurrence's explicit FP32 vector operations, scalar products/sums/divisions and square roots, constrained inverse `C=B-ww^T/d`, and canonical SciPy H32 Krylov products. All arithmetic data crossing a recurrence or decision boundary must have FP32 dtype. FP64 setup arithmetic used in the old, already frozen preconditioner is not a new recurrence operation. Global scalar association remains the same frozen host FP32 helper as the prior R32 screen; it is not claimed equal to a CSL collective tree.

Use the same maintained recurrence: apply P2 to p before each Krylov product; apply P once to Hp; apply P2 to the updated recursive r. Here P removes one FP32 mean, and P2 performs exactly two such passes. Keep both prescribed curvature checks and the positive preconditioned-residual check. No clipping or on-breakdown recovery is allowed.

The common checkpoint schedule is the absolute completed-update numbers divisible by **16**, any recursive candidate, and the 200-update cap. A candidate is `eta_recursive <= 5e-7`. Coalesce simultaneous reasons. The interval is unchanged from the preceding screen. The common online threshold 5e-7 provides a prospectively fixed factor-two margin relative to the external eta gate 1e-6; **it is a heuristic margin, not a bound on true stationarity or charge error**, and must not be changed after observing a case.

At each checkpoint:

1. Save q_before and recursive r. Set q_after=P2(q_before).
2. Compute a fresh checkpoint product hq using the arm's specified FP32 accumulation. Form g=add32(hq,chi32), then r_fresh=-P2(g).
3. Compute `eta_online=norm32(r_fresh)/norm32(P2(chi32))` and `xi_online=abs(sum32(q_after))/sum32(abs(q_after))`. Use the separately tested zero-vector convention. These are FP32 estimates, not certified true metrics.
4. At the **first** checkpoint with eta_online <= 5e-7 and xi_online <= 2^-24, stop with `ONLINE_CANDIDATE_RETURNED`. Do not label it a true success inside the solver. If the independent audit later fails, preserve a false online stop; do not resume it.
5. Otherwise, if the cap is not reached, use exactly r_fresh as the replacement residual, discard the old direction, reapply C, recompute rho and restart with p=z. There is no beta across a restart and no second H product at the same checkpoint. Every changed q is followed by the fresh residual before continuation.

The arms differ **only** in checkpoint Hq accumulation:

- **CSR control:** the unchanged canonical FP32 SciPy CSR operation used by the preceding H32 host screen.
- **Pairwise intervention:** compute each active FP32 product `H_ij*q_j` separately, in the exact same canonical row-entry order. Pad to the next power of two with +0 and repeatedly add adjacent pairs with explicit FP32 rounding until one value remains. Include no chi term in that tree; add chi afterward exactly as in the control. No magnitude sorting, compensation, FMA substitution, wider accumulator or value-dependent order is permitted.

The Krylov operator, vector updates, projections, scalar reductions and online thresholds are identical between arms. Their later trajectories may differ because the changed fresh residual feeds a restart. That is part of this precisely scoped intervention.

## Independent, common quality gate

After termination, independently compute from the actual returned FP32 q:

`eta_true = ||P64(H32_as64*q_as64 + chi32_as64)||2 / ||P64 chi32_as64||2`,

`max_charge_error = max_i |q_i - q_reference_H32_i|`, and

`xi_true = |fsum(q)| / fsum(abs(q))`.

The common primary **numerical feasibility gate** for both arms is:

- eta_true <= **1e-6**;
- maximum H32-reference charge error <= **1e-6 e**;
- xi_true <= **2^-24**.

All three must pass at the first returned online candidate. Report the absolute charge sum and the old FP64 threshold `|sum q|<=1e-10` separately, even if it fails. Do not describe the new scaled-neutrality screen as fully matched to the earlier FP64 joint gate. The two new arms are matched to one another, and the charge-error requirement is stronger than the earlier R32 eta/neutrality-only screen.

The 1e-6 e charge tolerance is an explicit numerical comparison target. No teacher-approved chemical tolerance or trajectory/force criterion exists yet. Moreover, no computable charge-error bound has been derived from the online eta test. Passing this audit would qualify the empirical stopping policy for this frame only; it would not prove that an unseen matrix must pass. Report H32-versus-H64 reference quantization separately, without counting it as iterative error.

Audit all stored checkpoint q values to expose the online/true residual gap and charge-error history, but never select an earlier or later q as the reported solver output. Audit-only products and reductions receive their own ledger.

## Resident feasibility and costs

Both arms use FP32 products, adds, scalar reductions, a local Jacobi action and FP32 state. Neither requires a host reference or FP64 correction during iteration. This is an implementability sketch, not a compiled device result. The pairwise checkpoint can process one owned row at a time with `4*next_power_of_two(max_row_nnz)` scratch bytes; report the actual value before any future compilation. No new halo payload is required by changing local row summation. All checkpoint halo exchanges and global projection/norm reductions still have to be paid.

Count actual Krylov H products, checkpoint H products, active coefficient multiplications, tree additions including padding, all vector operations, C/B actions, each FP32 scalar reduction, restarts, failed-step operations and setup work. Do not equate the more expensive pairwise checkpoint H with a free ordinary H call. No reduction fusion or communication overlap is credited. Root-owned future device work must determine arithmetic association, subnormal behavior, SRAM and cycles; this host study establishes none of them.

## Tests, bounds and continuation decision

Before any source trajectory, synthetic tests must cover: exact FP32 product/tree rounding and padding; cancellation examples where the methods differ; unchanged noncheckpoint recurrence; absence of FP64/reference inputs to the solver; P2 and post-q residual consistency; fixed16/candidate/cap coalescing; first online return with no audit-driven continuation; fake false candidates; strict curvature, nonfinite and zero-RHS handling; exact counters; and no retry after process failure. Both candidate and cap/failure outputs are preserved.

Budget: at most 90 wall seconds and 90 process CPU seconds per source case; at most 240 seconds of total measured CPU and active wall allowance for preparation, tiny tests, both source cases and bounded audit combined. Record both CPU and wall separately. Single-thread BLAS/OpenMP; sampled 2 GiB process/output guards. The prior shared 900-second source-work ledger already consumed 142.9978575019777 seconds and has 757.0021424980223 seconds remaining after the quality-matched dual cases. Deduct any new source-case duration from that existing ledger; do not reset it. The tighter new 240-second allowance also applies.

A completed numerical cap, breakdown or false online candidate is a scientific outcome, so the other prespecified arm may still run once if all infrastructure and remaining-budget checks pass. Missing evidence, authentication failure, timeout/termination ambiguity or resource-monitor failure stops the batch. No recovery run or third arm is authorized by the plan. Start no source case after 04:30 UTC; stop experimental activity at 04:45 UTC.

Interpretation:

- If the pairwise arm passes and CSR fails, the fixed checkpoint accumulation change is useful on this frame. It warrants one future device-equivalent correctness check, not a publishability claim.
- If both pass, the simpler control may suffice; compare literal extra work before choosing a device path.
- If an online candidate fails the independent charge or stationarity gate, this stopping policy remains unqualified. Do not present eta-only success as sufficient.
- If neither qualifies within 200 updates, stop this branch tonight. The next design would need a separately reviewed stronger accumulator/charge representation or a justified looser chemical tolerance; no such change is included here.

This is worthwhile before morning only as a small feasibility gate. It should not displace completing the native/custom baseline interpretation or preparing a clear report of the already audited adverse results.

## Established-method context

[Higham, *The Accuracy of Floating Point Summation*, SISC 14(4), 783–799 (1993)](https://nhigham.com/wp-content/uploads/2023/10/high93s.pdf) analyzes summation methods, including pairwise trees, and explicitly warns that no method is uniformly more accurate. Its logarithmic-depth summation-error argument motivates this control; it does not guarantee QEq convergence or charge accuracy. [Van der Vorst and Ye, *Residual Replacement Strategies for Krylov Subspace Iterative Methods for the Convergence of True Residuals*](https://epubs.siam.org/doi/10.1137/S1064827599353865) establishes residual replacement as prior art. The fixed16 restart here remains a simple diagnostic policy, not their error-bound-driven method.

The validation workflow motivated the separate online and audited outcomes, explicit unmatched neutrality criterion, common charge-error target and retention of false stops. No new empirical result is claimed by this plan.
