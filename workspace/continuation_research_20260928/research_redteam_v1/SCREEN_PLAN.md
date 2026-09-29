# Fixed temporal predictor feasibility screen

Frozen before execution on 28 September2026. Exactly two new sequences:
quadratic q extrapolation and cubic q extrapolation, each owning all of its
returned FP32 history. Frames997--1016, paid bootstrap997--1000, evaluation
1001--1016. Use the exact previously qualified FP32 projected core, ordinary
SciPy CSR Hp, full-row FP32 Kahan Hq, online5e-7, period16, maxiter200.
Independent endpoint residual/charge1e-6 and scaled-neutrality2^-24 unchanged.

Startup uses zero at997, previous q at998, linear at999. Quadratic uses
3,-3,1 newest-to-oldest from1000 onward. Cubic uses quadratic at1000 then
4,-6,4,-1 from1001 onward. Every multiply and left-to-right addition rounds
separately to FP32. No adaptive degree, parameter selection or rerun.

Reference files may be opened only after both complete candidate sequences
have terminated and their candidate records/vectors have been saved. They
never seed or alter prediction, recurrence or first-return stopping. A failed
endpoint invalidates the dependent sequence claim. Baselines are the preserved
previous-charge and linear-q records, not newly rerun cases.

One bounded process: outer180s, internal160s. All inputs/source hashes checked
before and after. Saved evidence includes all core traces, initial and final
vectors, own predecessor hashes, counters and candidate stop. Posthoc audit
checks current-frame endpoint against authenticated independent reference and
represented matrix. It does not claim independent full recurrence replay.

Prospective native-feasibility threshold: the FIRST evaluation frame1001 must
cost no more than12H including initial and every subsequent checkpoint, with
all preceding histories and that endpoint accepted. This is only a necessary
screen; actual native source/fit, setup, reductions, timing reservation and
numerical associations still need qualification. All16evaluation counts and
worst case must be retained. No lucky later-frame selection. Report bootstrap
cost separately and do not call these operation counts performance or novelty.
