# FP32-only online stopping: frozen core handoff

The core and its fifteen synthetic tests are ready for independent review. No source preparation, source trajectory, SDK or remote operation has been executed by the core implementer.

## Scope and origin

`core.py` adapts the independently audited maintenance/R32 recurrence in `../fp32_projected_stabilization_v1/stabilize.py`, SHA-256 `c99f0169d5852b356b63d91e2b2a59386fb6aeade3fa0fe948e270699d17efa8`. The preceding FP32 primitive order, Jacobi action, constrained inverse, maintained p/r, curvature checks and separate multiply/add updates are retained. Tiny tests compare the actual saved noncheckpoint traces with that preserved implementation bit for bit.

The new checkpoint computes one FP32 Hq, forms `r_fresh=-P2(Hq+chi)`, and uses it both for online stopping and any ensuing restart. There is no FP64 certificate, reference input, wider accumulator, reference loader or sparse factorization in the core. The two arms differ only in that checkpoint's Hq accumulation. Ordinary Krylov products remain canonical FP32 CSR in both arms.

All targets and schedules follow the unchanged prospective [plan](../resident_fp32_stopping_plan_v1/PLAN.md), SHA-256 `8bfd4924306a85102a6075b3bce7a1b0842c8c716bb9be5241dffbaec2b725dd`: online eta 5e-7, scaled neutrality 2^-24, period16, maximum200 updates, Jacobi-only CSR/pairwise arms. The first online candidate is returned permanently. An independent audit may later call that candidate false, but cannot continue the trajectory.

## ABI and retained evidence

```
iterate(H, chi, B, w, arm, maxiter=200, state=None, guard=None)
    -> (q32, stop_dict, state)
arrays(state) -> dictionary for NPZ
```

`arm` is `csr` or `pairwise`. H is canonical sorted FP32 CSR; chi/B/w are finite FP32 vectors; B is positive and its bits match w for the preserved Jacobi `B1` action. The solver has no reference argument. Every floating-point trace array is FP32; discrete step indices are integer. Scalars converted to Python float in JSON are exact reporting conversions of stored FP32 values, not feedback into the iteration.

Returning statuses are `ONLINE_CANDIDATE_RETURNED` and `ITERATION_CAP`; the separately tested zero-projected-RHS path returns its checked zero candidate, or the explicit `ZERO_RHS_ONLINE_CHECK_FAIL` outcome if its online check fails. Neither candidate status asserts independent true accuracy.

`NumericalBreakdown(ValueError)` identifies computed nonfinite/positivity failures. Invalid input shape, dtype, arm, canonical format and cap remain ordinary `ValueError`, so the outer harness can stop on contract faults. FP arithmetic traps remain `FloatingPointError`; external budget guards propagate `TimeoutError`. Caller-supplied state preserves available partial vectors and failed curvature values. The core contains no retry or exception-recovery solve.

Full traces include q/r/p before and after each update, p candidates, Hp/PHp, alpha/beta/rho/next-rho, recursive norms, every preconditioner r/y/z/rho, and before/after checkpoint q, Hq/g/fresh-r, online eta/charge-sum/L1/xi. Preconditioner events provide trace indices and initial/recurrence/restart origin. Checkpoint records preserve exact step, all coalesced reasons, online decision, and counters before/after checking and restart.

The counters separate Krylov and checkpoint H products, coefficient products, pairwise tree additions/padding, CSR logical accumulation, each FP32 reduction, inverse actions, projections, vector primitives and restarts. For complete ordinary trajectories, a supplementary consistency identity is `FP32 reductions = 10*k + 4 + 7*C`, where k is updates and C is checkpoints. Actual counters remain authoritative, including failed and zero-RHS paths.

## Deterministic row tree and backend caveat

`PairwiseRows` preserves canonical CSR entry order. It rounds each product to FP32, pads each row to its own next power of two with positive zero, and performs adjacent-pair FP32 addition rounds. Rows are grouped by width only to vectorize the host implementation; this does not change their individual trees. Static padding, active products and literal tree additions are counted.

**This complete-row tree is not the native hypersparse backend's two-dimensional partial-row accumulation.** A complete-row ownership backend could use the same halo inputs with extra local accumulation scratch; `4*next_power_of_two(max_row_nnz)` describes one row's arithmetic scratch only. It is not a complete memory-fit calculation and is not a drop-in native-backend cost estimate. A native 2D implementation would require a separately specified distributed row-reduction association, payload/routing cost and compiled storage. No unchanged-native-communication or device-cycle claim follows from this host core.

## Preserved synthetic test receipts

| Invocation | Outcome | Process CPU delta | Measured wall delta |
|---|---|---:|---:|
| `tests-core-v1` | 14 passed, one test-fixture assertion failed | 0.250000 s | 0.287748900009 s |
| `tests-core-v2` | all15 passed | 0.234375 s | 0.273246500001 s |

The original period16 test used a nearly diagonal Jacobi toy that legitimately returned an online candidate before the expected cap. The corrected synthetic fixture is a more slowly converging tridiagonal SPD toy. Only that test fixture changed; the core did not change between these invocations. Original test source and failed receipt are preserved under `tests-core-v1`. Both invocations include per-test CPU/wall records, frozen script hashes, no-source-operation declarations, and single-thread environment settings before numerical imports.

The receipt deltas start before numerical imports but after standard-library initialization. Tool-reported whole-command wall times were0.5792653 and0.5493033 seconds. Conservatively charge **two seconds each of CPU and active-wall allowance for both launches combined**, rather than treating the smaller deltas as whole-process accounting. Independent reviewers and the parent must add their own test/preparation/audit receipts to the shared240-second budget.

Tests cover explicit tree rounding, cancellation and padding; randomized tiny row references; all-FP32 trace dtypes; absence of oracle/wider-arithmetic access; qualified recurrence-prefix identity; first online stopping; zero RHS; fixed16/candidate/cap coalescing; fresh-residual consistency after q projection; no beta across restart; count ledgers; deliberately false online candidates; numerical failure, contract rejection and preserved timeout state.

## Frozen implementation identities

| File | SHA-256 |
|---|---|
| `core.py` | `588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe` |
| `test_core.py` | `14a7f0c137900ea5cfffe037937e22d676a913ce7c7d1664cff4a1d03883f3ad` |
| `tests-core-v1/test_core_preserved.py` | `b83f7e56bb1461fc3b1be60c0152c51fccf1a1ca302b9540a4dccf9b26c90009` |

The parent owns input isolation, process orchestration, remaining-budget accounting and any later approved source execution. Actual numerical outcomes require independent trace and H32-reference auditing. The external eta/max-charge/scaled-neutrality gate and the older absolute-neutrality1e-10 check must remain separately labeled. No chemical acceptance, physical-device behavior or novelty is established here.
