# Decision after the fixed twelve-case arithmetic cohort

Keep both pairwise and Neumaier checkpoints as strong candidates. Neumaier is **not necessary for acceptance** in this cohort: pairwise passes all four frames using the same stopping policy and independent gates. Any general compensation-necessity claim is therefore unsupported.

The concrete improvement in evidence is consistency across four nearby frames. For this fixed full-row, cold-start P2 configuration, ordinary checkpoint summation fails four times, while both stable alternatives succeed four times. Neumaier has the smaller logical workload in every pair, totaling 203 versus 221 H products and 1,998 versus 2,160 logical sums. This is a useful candidate-selection result, not a native performance result or a new numerical algorithm.

Three limits matter for the next decision:

1. **Kernel cost may reverse the count ranking.** Pairwise and Neumaier perform different work per Hq. Compare complete accepted native solves with matched gather, validation, stopping policy and paid startup before naming a winner. The current strict native integration must retain its frozen threshold; any online-1e-6 comparison needs separately frozen sources for both arms.
2. **The benchmark remains narrow.** These frames were already available and are temporally correlated. Four independent cold starts do not test private warm-start histories, another chemical system, a different size/density regime or a different row grouping. Earlier ordinary owner-first controls passed under another policy/mapping, so the present failure cannot be generalized to ordinary FP32 QEq.
3. **Accuracy is not uniformly better with Neumaier.** Its frame1016 charge error is closer to the limit than pairwise's, despite fewer iterations. A stopping trajectory trades work against endpoint accuracy. Do not describe the lower counts as a robustness improvement or change the threshold after seeing them.

The priority remains a completed, independently accepted native solver followed by one matched arithmetic-cost comparison. Further nearby-frame sweeps offer less information than that missing measurement. Once native integration is reliable, freeze a genuinely new problem/size regime and a paid warm-start window; use them to test whether the same choice survives without retuning. Include a viable conventional reliable auxiliary solver when claiming the cheapest QEq solution, not only the best projected-PCG implementation.

The measured 24.09% exact-gather operator improvement and this host arithmetic result are separate findings. Their percentages cannot be added or multiplied into a predicted solver speedup. A paper claim needs measured end-to-end benefit against a strong feasible baseline, or a predictive memory/accuracy/mapping trade-off that holds beyond the development cases. The present result improves the experimental basis for that test; it does not yet establish either claim.

Source: [all twelve outcomes and evidence joins](RESULT.md), [canonical audit](audit-result-v1.json), and [prior-art reassessment](../CONTRIBUTION_PRIOR_ART_REASSESSMENT.md). No new experiment, code change, threshold change or remote action was performed for this decision.
