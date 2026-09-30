# Prospective standard MINRES host control

Frozen before any real-frame MINRES solve, 2026-09-30. Question: does the new
dense-gather fixed-FSAI host result survive a conventional library KKT control?
This is not a native arithmetic-equivalence or best-possible CPU benchmark.

Two arms, dense-fixed-cubic and minres-kkt-cubic; all 20 Water3000 and 16 CHO105
frames, three repeats, orders [dense,MINRES], [MINRES,dense], [dense,MINRES].
Histories/factors reset at every arm/repeat; each arm predicts from its own last
four accepted FP32 charges using the existing cubic/bootstrap expression.
No reference reads in the candidate, no parameter search, retries or fallback.

MINRES solves [H,1;1^T,0][q,lambda]=[-chi,0] in FP64 with SciPy 1.17.1,
diagonal positive M=diag(1/Hii,1), shift=0, rtol=1e-10, maxiter=200, check=True.
H and chi are exactly the represented FP32 inputs promoted to FP64. Initial
lambda is zero. The RHS norm, online Hq and acceptance use the existing frozen
FP32 Kahan-checkpoint operator. At entry, every 16 completed library iterations,
and library return, cast q to FP32, project neutrality twice, then evaluate
eta<=5e-7 and xi<=2^-24. Intermediate rejection continues the library recurrence
without replacing it. An accepted checkpoint stops it. SciPy info=0 is NEVER
sufficient acceptance. No claim of the same PCG recurrence or replacement rule.
Maximum 400 actual H products, counting ALL library products (including symmetry
checks and initial residual) and FP32 gate products. Save all callback iterates
and all online checkpoint arrays/scalars. No full MINRES recurrence replay claim.

Independent saved-output original-H32 checks require residual<=1e-6,
max charge error<=1e-6 and scaled neutrality<=2^-24; reference residual and
neutrality<=1e-11. All 216 endpoints must pass before timing conclusions.
Dense-arm traces/factors must equal the previous accepted dense-gather campaign.
MINRES histories/predictors and checkpoint acceptance are independently checked.

Same ten disjoint host components as the earlier campaign, including input
integrity loading, permutation, reciprocal, factor setup/build, operator setup,
prediction, solve and history commit. MINRES H64 conversion, KKT LinearOperators
and M setup are charged to operator_setup. Timing includes instrumentation:
PCG traces are richer than MINRES traces, so this is an instrumented matched
host pipeline, not a production throughput or solver-only comparison. Evidence
serialization is separately recorded for both. No historical absolute clocks
are compared. Single-thread environment; no omitted initial factor construction.

Report all three paired sequence totals and reduction of medians. A robust
10-percent gate requires all paired candidate totals faster, separated ranges,
and >=10% reduction of medians; test both directions, without choosing repeats.
Three repeats on two already-seen trajectories do not establish generalization.

Admission: synthetic qualification and source freeze first, launch strictly
before 04:35 UTC. Candidate internal150/outer180s, audit internal150/outer180s,
publication and verification600s, closure180s; full1140s fits by04:54 UTC at latest
admission. No extrapolation from two-H/native measurements. Absolute candidate
and audit deadline04:41 UTC. RSS<2GiB, raw evidence<2GiB, free disk>=4GiB on D:.
Fresh output only under D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2/
standard_minres_control_v1. Preserve every failure, never silently relaunch.
Hard user deadline05:00 UTC; no later science. Existing VM remains untouched.

Primary algorithm contract: https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.minres.html
The local installed implementation and version are hash-bound in FREEZE.json.
