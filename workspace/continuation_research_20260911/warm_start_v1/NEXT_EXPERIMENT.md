# Next controlled test: linear charge prediction

Prospective plan only. No linear-predictor candidate or actual audit has run at this entry.

## Question

Does ordinary linear prediction materially reduce accepted-solve work relative to the independently qualified previous-charge control on the same twenty represented water3000 systems?

Use the existing reference-free input sequence and independently checked references without regenerating them. Preserve steps 997–1000 as paid bootstrap and score every step 1001–1016. Do not select frames using the predictor's results.

## Single intervention

- Step 997 starts from FP32 zero.
- Step 998 starts from this new candidate's own preceding returned charge.
- From step 999 onward, calculate a separate FP32 multiply followed by a separate FP32 subtract: q_initial = FP32(FP32(2 * q_previous) - q_previous_previous).
- Use only this new sequence's own returned charges. Do not inject the preceding experiment's charges, source histories, source charges or reference values.
- Retain and charge two FP32 history vectors, 24,000 bytes for 3,000 atoms; record prediction arithmetic and history copies separately.
- Keep the projected core, compensated initial check, fixed projected-chi denominator, all online/offline thresholds, restart/checkpoint rules and 200-update cap identical.

Every frame pays the initial projection and Kahan residual check, including zero-start bootstrap. Preserve the same stopping and false-acceptance rules. No threshold tuning or second predictor variant based on results.

## Preparation and limits

Create a fresh experiment directory, preserving the completed previous-charge evidence. Review the minimal driver/predictor change and independently test exact FP32 arithmetic, own-history custody, startup, initial acceptance, invalid inputs and abort behavior on tiny synthetic cases. Adapt the saved-trace audit to verify the predictor bits and arithmetic without importing candidate code.

After review, run one single-thread local candidate under a 120-second whole-child bound, followed by one independent saved-output audit under a 180-second whole-child / 170-second internal bound. Use the existing no-retry watchdog, exclusive outputs and the established resource caps. No VM, new source trajectory, reference solve or simulator is required. A failure is preserved and analyzed; it does not authorize an automatic retry.

## Measurements and interpretation

Compare paired frames and aggregate evaluation costs against `review/evidence-v1/result.json`, SHA-256 `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee`. Report bootstrap and complete-sequence costs separately. Require independent quality before calling any reduction accepted-solve savings.

Record initial fresh residual, first recursive-candidate update, further updates/checks to acceptance, immediate initial acceptances, Krylov/checkpoint H products, reductions, full checkpoint arithmetic, setup and history costs. A lower initial residual by itself is insufficient.

- Lower residual and lower total work support using ordinary prediction before adding more machinery.
- Lower residual with similar first-candidate count motivates separating convergence/conditioning and restart effects.
- Earlier first candidate with a persistent rejection tail makes the stopping tail a larger fraction of remaining work; it does not establish that deleting restarts is safe.
- Frequent initial acceptance leaves little correction work for a complex method to save.
- No useful reduction should stop a broad search over charge-predictor variants; reassess the research direction and stronger baseline instead.

There is no novelty claim for linear charge prediction. It is not the dual s/t predictor. A matched cold sequence and a competent candidate-owned dual-history baseline at the same endpoint quality remain necessary. This window alone cannot establish generality, chemistry accuracy or device speedup. The separate five outstanding preselected cold-start samples remain pending.
