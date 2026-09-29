# Independent saved-diagnostic audit

PASS. One audit child, 0.832874 seconds wall and 0.8125 seconds CPU, under a
10-second limit. No new H products, iterative solves or reference solves.

The audit verified all 15 raw arrays, 324 method/state projections, online
decisions and error summaries, 18 producer input hashes, all 54 original
gradient/fresh-residual/scalar bit comparisons, and 54 charge-quality comparisons
against the previously authenticated independent H-based audits. Reported
concentration and aggregate summaries agree.

## Interpretation

Ten saved states satisfy the offline joint criterion: true normalized residual
at most 1e-6, maximum charge error at most 1e-6, and scaled neutrality at most
2^-24. Only two of those ten have true normalized residual at most 5e-7, the
stricter online threshold. The other eight lie between 5.88604e-7 and 9.85798e-7.
Therefore, their rejection is not evidence that a perfectly evaluated residual
would accept them under the frozen online rule. The two gates ask different
questions. All ten fail the separately reported old absolute-neutrality1e-10
criterion.

CSR accepts none of the 54 states. Every other tested accumulation control
accepts two and has zero false acceptances in this saved population. Ordinary
compensation reduces the residual-evaluation gap, but does not improve the
number of online acceptances here. A changed solver trajectory could behave
differently; this diagnostic neither runs nor predicts it.

## Assurance limits

The saved truth-gradient H products were not recomputed. Their scalar quality
was cross-checked against separately pinned prior H-based audits. New Hq arrays
were not retained for every diagnostic method, so exact new-Hq comparisons rely
on the successful pinned producer's assertions; this audit independently checks
the original saved Hq plus chi against the retained gradient and all downstream
bits. Product-range/proxy values and alternative Hq implementations were not
re-executed. They retain the source-review and synthetic-test assurance, not a
new independent full-product proof.

The 54 correlated checkpoint states include duplicates across three trajectories.
No result establishes charge certification from residual alone, physical force
accuracy, new-method novelty or device performance.

Auditor SHA256: 49941c5f259d5152ab326bef71210d0f6da4f82aa36b51d9f8932d3be691addc

Result SHA256: ae9a08e25ca0c0039d772e9c8038c0d6ec1c8d35c936f1aa03ece09738f0a8e6
