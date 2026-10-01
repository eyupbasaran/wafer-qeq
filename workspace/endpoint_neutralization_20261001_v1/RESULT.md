# Complete online gate replay of the saved AuO rejection

One additional two-pass FP32 charge projection makes the preserved AuO frame-6 vector pass the **unchanged complete online gate**: residual 4.3777455971394375e-7 is below FP32(5e-7), and scaled neutrality 3.6040667339420907e-8 is below 2^-24. This is a post-hoc, exposed-vector feasibility result, not a newly accepted QEq solve. The original campaign and its rejected endpoint remain unchanged.

All ten prescribed states were checked: the original rejected output, one through eight additional two-pass projections, and the raw FP32 library cast. The original rejection is reproduced exactly. Every Kahan H product agrees bitwise with a separate row-major implementation; every saved gradient, projected residual and scalar gate is independently reconstructed. The earlier saved-vector probe already established independent charge-error and original-equation acceptance of the one-extra-projection state. No state was installed into the old campaign.

| State | Online residual | Online scaled neutrality | Full online gate |
|---|---:|---:|---|
| Original rejected output | 4.194027667381306e-7 | 7.208134178426917e-8 | Fail |
| One additional two-pass projection | 4.3777455971394375e-7 | 3.6040667339420907e-8 | Pass |
| Two additional two-pass projections | 4.698738393926760e-7 | 0 | Pass |
| Three through eight additional applications | Same as the two-application state | 0 | Pass |
| Raw FP32 library cast | 4.334611674039479e-7 | 7.208134178426917e-8 | Fail |

The extra correction slightly worsens the online residual while fixing the neutrality decision. More correction is therefore not assumed to be better. A zero reported FP32 total is also not exact neutrality: the two-application state's exact charge sum is nonzero in the prior rational probe.

The prospective follow-up policy allows at most two additional two-pass projections with a paid full H check after each, only when a library/direct return passes residual but fails neutrality. It stops at the first full pass and uses the same rule for all controls. Initial acceptance, library-info rejection and numerical thresholds are unchanged. This policy requires a separate frozen campaign; the observed one-frame success supplies no generalization or total-cost claim.

Sources: [protocol](PROTOCOL.json), [complete ten-state result and counts](saved-full-gate-v1/RESULT.json), [independent replay source](replay_saved.py), [bounded capture](replay-capture-v1/result.json), [original partial campaign](../matched_projected_controls_20261001_v1/RESULT.md), [exact rational probe](../matched_projected_controls_20261001_v1/saved-neutrality-probe-v1/RESULT.json).

This diagnostic was performed after the immutable matched-controls archive was produced. Its small source, arrays and captures are a separately identified Git follow-up, not retroactively claimed members of that Release. No solver recurrence, remote science, native execution, performance comparison or novelty verification was performed here.
