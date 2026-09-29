# Standard FP32 compensation reduces checkpoint evaluation error

10 September 2026. A new matched-state diagnostic evaluated six checkpoint
formulations at all 54 saved charge vectors from the R1_1000 trajectories.
Standard FP32 Kahan accumulation produced smaller residual-evaluation error
than both tree methods. This weakens a novelty claim based on the tree alone.
It does not establish a faster solver: no new solver trajectory was run.

## Result at identical charges

The error below is ||r_computed - r_FP64(H32)||2 / ||P chi||2. It measures
checkpoint evaluation error, not the charge error or the solver residual itself.
The population consists of correlated checkpoints from one 3000-atom water
geometry, including repeated charges across trajectories.

| Checkpoint formulation | Median normalized evaluation error | States passing the fixed online gate |
|---|---:|---:|
| Original FP32 CSR | 6.976e-7 | 0 / 54 |
| Full-row pairwise | 3.540e-7 | 2 / 54 |
| 40-block pairwise | 3.448e-7 | 2 / 54 |
| Kahan Hq, then add chi | 2.613e-7 | 2 / 54 |
| Kahan gradient, starting from chi | 2.556e-7 | 2 / 54 |
| FP64 Hq rounded to FP32, then add chi | 7.191e-8 | 2 / 54 |

Kahan Hq had lower evaluation error than full-row pairwise at every saved state;
its median was 26.2% lower. Chi-seeded Kahan had lower error than blocked at
every state; its median was 25.9% lower. These percentages compare evaluation
errors, not iterations or runtime. Complete-row host Kahan does not reproduce
the SDK's directional local partials and final-owner accumulation.

All five more accurate methods accept exactly the same two charges: the final
pairwise state at update 59 and final blocked state at update 58. No method
accepts a state that fails the independent charge/residual/neutrality screen in
this saved population. This observation is not a general safety proof.

Ten states meet the independent screen, but eight have true normalized residual
between 5.886e-7 and 9.858e-7. They exceed the deliberately stricter online
threshold of 5e-7. Their rejection by the more accurate methods is therefore
consistent with the frozen threshold; it is not evidence that rounding alone
caused eight missed stopping opportunities. Do not tune the threshold using
these outcomes. The offline residual limit remains 1e-6, accompanied by maximum
charge error <=1e-6 e and scaled neutrality <=2^-24.

## What this says about selective accuracy

- Conventional roundoff proxies are too pessimistic here: normalized ranges
  are approximately 1.392e-3 (CSR), 3.321e-5 (pairwise) and 4.037e-5 (blocked).
  Even the smallest is about 66 times the online tolerance. These proxies
  cover the observed raw-gradient error but are not rigorous certificates.
- The top 10% of rows contain a median 58.1% of squared error for CSR and
  45.4-45.5% for the trees. Kahan's share is 43.6-43.8%. Much of the error
  remains outside the most affected rows. This weakens a very-small-row-mask
  opportunity; it does not prove every selective method impossible.
- A row mask does not by itself save native vector traffic or horizontal
  coaches. Selection cost, replay, global reductions and worst-PE completion
  would all need to be paid. No such savings have been measured.

Decision: defer a selective/certified-checkpoint implementation. Establish the
competent uniformly compensated native control first. Test temporal prediction
and complete accepted-solve cost before attributing application value to a new
spatial arithmetic policy. The frozen six-snapshot study remains incomplete;
its remaining cases are preserved, not replaced or silently redefined.

## Evidence and limits

One diagnostic process completed normally: 5.734 CPU seconds and 5.900 wall
seconds under the 120-second watchdog. Those durations are resource accounting,
not algorithm-performance measurements. All 54 original Hq, raw gradient, fresh
residual and online-metric evaluations reproduced their source trace bits.
Six independent synthetic test groups passed before execution.
An independent saved-output audit subsequently passed: it recomputed all 324
method-state reductions, decisions and error summaries, verified input hashes,
and cross-checked charge/residual quality against the earlier independent
matrix-based trace audits. It performed no new H products and does not
independently recompute the diagnostic roundoff proxies or all six Hq kernels.

- Plan and root review: PLAN.md and ROOT_GATE.md.
- Saved results: evidence-v1/result.json, SHA-256
  a105fa301356c1ef71d6e545db80f15f6336e1fe8efcc1a4acda1e80870308dc.
- Saved vectors: evidence-v1/arrays.npz, SHA-256
  e7bcee0c62e58cbf75eaf9541edcafefdb0ae608d6d5de72a77e0f3f8fb1de19.
- Whole-child receipt: run-v1/result.json.
- Independent audit: audit-v1/result.json, SHA-256
  ae9a08e25ca0c0039d772e9c8038c0d6ec1c8d35c936f1aa03ece09738f0a8e6.
  Its whole-child receipt passed at 0.813 CPU / 0.833 wall seconds.

Truth is the stored H32 problem evaluated in FP64, with the existing separately
qualified charge reference. It is not exact arithmetic or a chemical force
certificate. The higher-precision Hq control is not an FP32-only implementation
and is not a guaranteed gradient-accuracy ceiling. Product range checks exclude
intermediate accumulation, projection and norm arithmetic. No new source run,
reference factorization, VM connection, compiler, simulator, physical execution,
old report/presentation edit or shutdown occurred.
