# Independent polynomial-pilot review

Date: 2026-09-09. Read-only audit of `polynomial_pilot.py` and `polynomial_results_v2.json`; existing artifacts were not changed. No SSH or device execution.

## Verdict

**PASS WITH CAVEATS for local numerical/operation-count screening. No measured speedup and no successful deployable spectral-reuse policy.**

Independent executable checks are in `independent_pilot_checks.py`, with exclusive output `independent_pilot_checks_v1.json`. All checked inputs retained their hashes.

## Verification performed

- 84 Chebyshev states across four general SPD matrices, including nonzero initial guesses and nontrivial Jacobi scaling, agree with the independently constructed eigenbasis error polynomial. Maximum absolute discrepancy: `1.632e-14`.
- 12 cases instrumented actual NumPy matrix multiplication calls. All reported paired-matvec counts agree exactly, for both PCG refresh policies and Chebyshev.
- All 384 per-frame records were checked against aggregate counts and gate lists.
- Causal interval arithmetic was recalculated for both precisions. Its lower endpoint first becomes nonpositive at frame 4.
- The QEq reconstruction sign is consistent: for `Hs=-chi`, `Ht=1`, `q=s-lambda*t`, the reported stationarity residual is `Hq+chi+lambda`.

These checks verify the recurrence and bookkeeping, not the equivalence of dense CPU arithmetic to the device implementation or the validity of the intended chemistry.

## Results that are safe to state

For FP32 operations with FP64 norm/reconstruction diagnostics and the native four-history predictor:

| Method | Paired matvecs, all 16 frames | Paired matvecs, frames 4–15 |
|---|---:|---:|
| PCG, refresh/restart every 8 updates | 392 | 165 |
| PCG, no periodic refresh; true check before acceptance | 289 | 141 |
| Chebyshev, current-frame dense spectral oracle | 384 | 140 |
| Chebyshev, frame-zero interval plus infinity-norm drift | Fails from frame 4 | Fails throughout this subset |

The successful rows pass the pilot's independent auxiliary residual and scaled-KKT gates. The last row's zero matvec counts after frame 3 reflect rejected intervals and skipped solves; they must never be included in a performance comparison.

The 140-versus-141 steady count is a 0.7% operation-count difference. The full trajectory uses 32.9% more paired matvecs with oracle Chebyshev than the no-periodic-refresh PCG. Chebyshev avoids per-update scalar products, so identical matvec counts might still allow a cycle advantage, but this has not been measured and spectrum acquisition is not included.

The frame-zero normalized minimum eigenvalue is approximately 0.097287. At frame 4 it is approximately 0.096740, while the simple accumulated perturbation envelope is already 0.110891. This demonstrates pessimism of this particular bound, not an instability of the actual matrix and not a generally novel mathematical phenomenon.

## Important limitations and next ablations

1. **The interval is causal, but not certified.** Frame-zero numerical eigenvalues and padding are not rigorous endpoints. FP32 scaling also introduces small asymmetry: maximum `|S-S^T|` is `5.9605e-8`. `eigvalsh` uses a symmetric interpretation, so a strict certificate needs symmetric operator construction or an explicit rounding/error treatment. This perturbation is far too small to plausibly explain the frame-4 negative endpoint, but matters for terminology and guarantees.

2. **The solvers have different numerical histories.** Each method predicts from its own accepted previous auxiliary solutions. Chebyshev's batched checks oversolve some startup frames, yielding charge errors around `1e-6`, while PCG startup errors are around `2e-5` to `4e-5`. High-order extrapolation can amplify those differences. The steady 140-versus-141 comparison therefore does not isolate the polynomial recurrence. A common-history ablation and a matched-charge-error trajectory comparison are required. This is not a flaw in a whole-policy comparison; it is a limit on causal attribution.

3. **The four-frame split has a defensible initialization interpretation but must remain visible.** The predictor has four history slots and zero-fills unavailable history. Report startup and full totals alongside the steady suffix; do not discard startup when claiming total benefit.

4. **PCG's refresh option restarts directions.** The code resets the search direction for refreshed active RHS. This is a real algorithm-policy choice, not simply free residual monitoring. The no-periodic-refresh control is important, and a future single-reduction/pipelined control should use a comparably justified stability policy.

5. **There is no implemented adaptive policy or fallback.** Rejected causal frames retain the initial guess and place it into their history, so subsequent errors are not a realistic hybrid fallback trajectory. The present test correctly records failure; it does not evaluate a guarded production algorithm.

6. **Gate scope is limited.** FP32 functions use FP64 norm accumulation; the final charge combination and KKT reference also use FP64. The reference uses the rounded operator supplied to the algorithm, not an independent full-precision physical source. Auxiliary relative-residual and scaled-KKT thresholds do not by themselves establish matched maximum charge error, forces, or MD energy drift. There is no `atol` in this pilot, so its thresholds are not a byte-for-byte reconstruction of the previous device campaign.

## Does this motivate a sharper research question?

Yes, as a hypothesis to test rather than an achievement:

> Can an online QEq solver decide when reliable spectral information and accurate temporal prediction make fixed polynomial epochs cheaper than adaptive PCG, with all setup, validation and fallback costs included?

The significant unresolved issue is cheap trustworthy spectral information, plus the interaction between stopping accuracy and future predictor quality. Basic Chebyshev, extrapolation and bound pessimism are old. A convincing result would require an effective causal selection mechanism, meaningful cycle savings against strong controls, robustness on independent changing workloads, and explicit failure cases.

The separately reconstructed water3000 matrix is a useful next numerical screen, but remains a candidate rather than an exact LAMMPS export. Its estimated normalized condition number is about 57.2 and its spectrum estimates took 1,382 matrix applications. Treating that estimation as free would be untenable for one or a few solves. Exact-source extraction and a trajectory are needed before temporal amortization claims.

My recommendation remains: complete a small common-history/matched-accuracy ablation and a larger-matrix oracle screen before investing in a device polynomial implementation. If those show no useful margin, reject the polynomial route rather than turning the failed simple bound into the main paper story.
