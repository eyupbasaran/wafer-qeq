# Frame997: one-pass inner projection ablation

Prospective, local CPU-only, one candidate case. Preparation and synthetic tests are allowed now; the actual source case awaits parent review. The baseline will not be rerun.

Parent is the preserved `cpu_control997_v1` under `C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1`. It uses 3,000 rows, 1,259,670 stored H32 coefficients and the seed-0 permutation, and returned its online candidate after 55 updates. This is frame997, not the different initial-frame R1_1000 fixture.

The sole numerical changes are the search-direction projection and the post-update recursive-residual projection: each performs one FP32 mean-removal pass instead of two. All other core bytes remain unchanged. Initial residual P2, checkpoint q P2, checkpoint gradient P2, operator projection, both curvature checks, Jacobi constraint action, period16 checks/restarts, FP32 arithmetic, zero start and the complete trace stay unchanged. Checkpoint Hq remains the canonical-row FP32 Kahan model; this does not substitute the newly compiled native Neumaier operator.

One mean removal preserves neutrality only approximately in FP32; a second pass may reduce remaining drift. Removing it could change curvature, checkpoints, iteration count or the first accepted candidate. Retain every failed case and do not tune projection counts or thresholds afterward. This is a standard numerical-policy ablation, not a novelty claim.

The planned case is `kahan_hq`, at most 200 updates, a 115-second cooperative limit inside the retained local_once.py 120-second parent limit, one process, no retry. The only source-case output is exclusive `case-v1/{vectors.npz,result.json}`. No baseline or reference charges are read by the candidate. Full existing step/checkpoint/preconditioner trace keys are retained in permuted coordinates.

The reference-free online gate remains eta<=5e-7 and scaled neutrality<=2^-24. A separate saved-output audit unpermutes q and evaluates represented H32 promoted to FP64, requiring true projected residual<=1e-6, maximum charge-reference error<=1e-6, and scaled neutrality<=2^-24. Online return alone is insufficient. Root owns that separate auditor.

Compare the unchanged baseline's saved accepted endpoint with the candidate's independently audited endpoint, recording updates, all H products, checkpoints, restarts and literal scalar reductions. There are two fewer projection sums per completed update at fixed execution history, but total savings depend on changed iteration/checkpoint counts; incomplete-step counts need explicit accounting. No host elapsed time or host reduction count is a device-cycle result. No source case is executed by preparation or synthetic tests.
