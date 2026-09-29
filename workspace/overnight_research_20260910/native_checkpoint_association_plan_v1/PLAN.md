# Next gate: checkpoint summation under native-shaped matrix blocks

2026-09-10. **Plan only. No implementation, arithmetic experiment, solver, source edit or remote operation is authorized by this document.** Parent review is required.

## Recommendation

Before introducing a new SDK kernel, perform one short offline association check on the seven already saved pairwise-solver checkpoints. Recompute their checkpoint products using the native40-by-25 matrix partition and an explicitly defined two-level pairwise sum. This tests whether the complete-row numerical benefit survives a plausible distributed summation hierarchy. It does not attempt to imitate an unobserved native arrival order.

The independent actual audit now reports that the full-row pairwise candidate at update58 passed the current H32 numerical gate: true eta3.7108e-7, maximum charge error3.5667e-7 e, and scaled neutrality9.5574e-10. Its absolute charge sum1.4007e-6 e still fails the separately reported old FP64 threshold1e-10. The CSR arm capped at200; its maximum charge error2.3742e-6 e failed even though true eta was below1e-6. These findings remain conditional on the parent's accepted audit/custody seal, and establish no device result.

If the actual candidate had failed its charge-error gate, the appropriate decision would be to stop this branch tonight. This plan authorizes no threshold retuning or continuation of a failed trajectory.

## Why a block-shaped check comes first

The inspected SDK-derived source is materially different from the complete-row host tree:

- `compute_north_fn` and `compute_south_fn` update two separate row accumulators while their input-column trains move in opposite directions (`pe.csl`, lines614–668).
- `start_reduce` adds north/south partials and begins horizontal forwarding (lines760–863).
- Local outputs receive additional block partials in the horizontal receive tasks (lines889 and925).

Thus a complete-row binary tree cannot be called the existing native accumulation. The native source also allows the local input segment to enter one directional accumulator according to completion state. A simple canonical-CSR host replay would miss those details. Source multiplication/addition lowering and receive interleaving require device evidence before claiming native bit equivalence.

The next check instead defines a **new deterministic, native-shaped arithmetic model**. Keeping this label avoids presenting an approximate emulator as the working SDK baseline.

## Fixed inputs and exactly two associations

Authenticate the accepted `resident_fp32_stopping_v1` input bundle, first-run result, seven saved postprojection checkpoint q arrays, and independent actual audit. The parent freezes their hashes before execution. Retain all checkpoints in recorded order; no selection of favorable states and no new q projection or iterative update. Use the exact same H32 coefficients, chi32 and canonical row/column identities.

For each of the seven q arrays, evaluate exactly:

1. **Full-row control.** Reproduce the already frozen `PairwiseRows` checkpoint Hq, including product rounding, per-row next-power-of-two padding, tree order, chi addition, P2 and FP32 online reductions. Every returned bit must match the preserved checkpoint arrays. A mismatch is an evidence/implementation failure and stops this check.
2. **Two-level block-pairwise model.** Native PE(x,y) holds matrix rows120*y through120*y+119 and columns75*x through75*x+74. For each row/block, order its active terms by the same global column IDs, round every product to FP32, pad the local term list to its own next power of two with +0, and reduce adjacent FP32 pairs. Empty blocks produce +0. Then order the40 block partials by x, pad to64 with +0, and reduce adjacent FP32 pairs. Add chi and apply the **unchanged** online P2/norm/sum policy afterward.

Do not introduce a serial-block arm, alternative tree, reordered term list, different global reduction, extra precision or native timing experiment in this check. The seven known input states are arithmetic probes; they are not seven new solver restarts.

The two-level model changes rounding association while preserving the mathematical H32q. The independent true charge error and stationarity of a fixed q do not change between these evaluations. The question is whether the **computed checkpoint residual and online decision** remain useful under that changed association. Passing at fixed saved states is insufficient to prove convergence of a future solver whose restart residuals use the new model.

## Required measurements and decisions

Save the complete3000-by40 FP32 block partial array, each final Hq, raw/centered gradient, online eta/xi, exact coefficient-coverage inventory and operation counts. An independent auditor computes canonical H32-as64 residuals after all evaluations and counts those audit products separately.

Report, for every checkpoint:

- full-row versus blocked online eta and candidate decision;
- absolute/norm differences between their Hq and projected residuals;
- each computed residual's gap from the canonical true residual;
- the fixed q's H32-reference maximum charge error and both neutrality metrics;
- active products, local/global tree additions, padding and proposed buffer extents.

Predeclared practical gate: the full-row control reproduces all saved bits, all blocked values are finite, and the blocked online test still accepts the actual returned update58 q under the unchanged5e-7/2^-24 thresholds. Report every changed earlier decision rather than hiding it. This is a limited association-feasibility gate, not a correctness theorem or a requirement that the two arithmetic trees agree bitwise.

If that gate fails, preserve the result and defer further numerical redesign until after morning. Do not relax the threshold or try another tree. If it passes, the next separately reviewed step is a **new fixed blocked-checkpoint solver screen**, or a tiny device checkpoint primitive, with the blocked association implemented exactly. Do not infer that the earlier58-update trajectory would remain58 updates.

## What a future device gate would need

An8-by8/192-row device check would be an implementation diagnostic on the principal slice, not the physical full-water QEq problem. It could use the same two-level local-partial/tree-merge definition and verify FP32 bits plus output ownership. It should follow the offline association gate rather than be improvised tonight.

The native horizontal coaches currently communicate sparse row/value partials; an ordered tree additionally needs an authenticated source-column slot for each contribution and storage until the required siblings arrive. For the full40-column geometry, retaining one partial per column for three owned output rows costs at least3*40*4=480 bytes/PE of values, before presence masks, source tags, alignment, packet buffers, code and routing state. A padded64-leaf workspace would instead use768 bytes for those three rows. These are component counts, not a compiled fit proof or a complete protocol design. Reusing the current trains unchanged is not assumed.

Likewise, local block-pairwise products require their own ordered accumulation storage or streaming-tree logic. Whole-row2048-byte scratch from the earlier sketch is not the relevant complete native cost. Input redistribution, local/global reductions, timestamps, restarts and online scalar reductions all remain paid work.

## Bound and value before morning

Exactly14 offline checkpoint H evaluations, at most seven additional canonical audit H evaluations if existing authenticated true residuals cannot be reused safely; no solve and no new reference factorization. Cap the complete preparation/evaluation/audit operation at30 CPU seconds and30 active wall seconds, with a sampled512 MiB additional-memory target and a2 GiB hard planning ceiling. Deduct all measured work from the parent's remaining resident-screen budget; do not create a fresh allowance if that budget is exhausted. Start nothing after04:30 UTC.

This should take much less engineering than an altered native packet protocol. Its value is deciding whether native-shaped arithmetic immediately removes the promising checkpoint behavior. If implementation/review cannot fit cleanly before the cutoff, preserve this plan and stop experimental work. The already audited numerical and timing results are more valuable than an unaudited late kernel change.
