# Ordinary FP32 dual PCG also reaches false recursive stopping points

2026-09-10. One authenticated water3000 initial source frame; fixed host numerical control. No SDK, simulator, physical-device or trajectory result.

## Finding

All 24 ordinary auxiliary PCG cases reached their recursive stopping target. Twelve passed the independent true-RHS-residual check and twelve failed it. None encountered a curvature breakdown or the 500-update cap. Thus the recursive/true residual gap also occurs in the conventional dual formulation under the tested FP32 operator and vector arithmetic.

The dual control did not reproduce the large neutrality drift and numerical breakdowns of the preceding unrepaired projected implementation. This helps characterize those observed failures, but does not isolate a single cause: the formulations, search spaces, normalizations and reconstruction operations differ.

Using FP64 for products, sums and derived scalar calculations did not restore the tight requested accuracy while operator and vector arithmetic remained FP32. This arm is a host diagnostic; equivalent FP64 scalar arithmetic is not assumed available or inexpensive on Cerebras.

## Fixed contract and metrics

The 24 cases were the Cartesian product of two preconditioners (Jacobi and the preserved strength-6 groups), two scalar paths (FP32 or FP64), three relative auxiliary targets (1e-4, 1e-6, 1e-8), and two actual QEq right-hand sides. Every case ran once from zero, with at most 500 updates and a 120-second limit; the complete batch had a 900-second limit. No repair, restart, warm start, replacement residual or constraint projection was used inside PCG.

Both arms reused the exact frozen H32, chi32 and B32 preparation from the projected screen. All 1,259,866 H32 coefficients and source columns had already been independently matched to the full-water custom SpMV fixture. Matvec used canonical sorted SciPy CSR order. Vectors, inverse actions and updates remained FP32. The scalar path includes multiplication, summation, square root and division, with alpha and beta rounded to FP32 before separate vector multiply/add operations. These host associations are not claimed to match CSL or device reductions.

The systems were `H32 s = -chi32` and `H32 t = -1`. Each true auxiliary residual is recomputed in FP64 against the represented H32 operator and normalized by its own RHS norm. For each endpoint pair, `u = sum(s)/sum(t)` uses the specified scalar path; u is rounded to FP32, and `q = s - u*t` uses separate FP32 multiply/subtract operations. No final charge correction is applied.

The reported charge-stationarity metric is

`eta = ||P64(H32 q32 + chi32)||2 / ||P64 chi32||2`, with `P64 v = v - mean64(v)`.

Charge errors use the independently factorized, cross-checked H32 KKT reference. Charge sums use compensated FP64 summation of the stored FP32 charge vector. All targets are numerical diagnostics; no physical charge-accuracy threshold has been specified.

## Results

“Target” in this table is the auxiliary residual target, **not a charge-stationarity stopping criterion**. Both arms have the same iteration counts here. Each iteration performs one scalar H application; these are separate host solves, not a paired device implementation.

| Preconditioner | Scalar path | Target | s / t updates | True charge eta | Max charge error (e) | Absolute total-charge drift (e) |
|---|---|---:|---:|---:|---:|---:|
| Jacobi | FP32 | 1e-4 | 28 / 19 | 3.257e-4 | 2.402e-4 | 4.470e-7 |
| Jacobi | FP32 | 1e-6 | 44 / 35 | 3.565e-6 | 3.319e-6 | 7.510e-6 |
| Jacobi | FP32 | 1e-8 | 59 / 50 | 2.168e-6 | 2.851e-6 | 4.768e-7 |
| Jacobi | FP64 scalar | 1e-4 | 28 / 19 | 3.257e-4 | 2.402e-4 | 3.695e-6 |
| Jacobi | FP64 scalar | 1e-6 | 44 / 35 | 3.399e-6 | 3.229e-6 | 2.533e-6 |
| Jacobi | FP64 scalar | 1e-8 | 59 / 50 | 2.103e-6 | 2.971e-6 | 3.874e-7 |
| Strength-6 | FP32 | 1e-4 | 21 / 14 | 2.961e-4 | 8.217e-4 | 1.341e-6 |
| Strength-6 | FP32 | 1e-6 | 33 / 25 | 3.697e-6 | 1.233e-5 | 1.967e-6 |
| Strength-6 | FP32 | 1e-8 | 44 / 37 | 2.110e-6 | 2.257e-6 | 1.490e-7 |
| Strength-6 | FP64 scalar | 1e-4 | 21 / 14 | 2.960e-4 | 8.216e-4 | 2.831e-6 |
| Strength-6 | FP64 scalar | 1e-6 | 33 / 25 | 3.508e-6 | 1.119e-5 | 1.878e-6 |
| Strength-6 | FP64 scalar | 1e-8 | 44 / 37 | 2.226e-6 | 2.355e-6 | 6.258e-7 |

The true auxiliary checks follow the same pattern for both preconditioners and scalar paths:

- At 1e-4, both s and t pass: eight true-target successes.
- At 1e-6, s fails and t passes: four successes and four false recursive stops. True s residuals are approximately 1.047e-6 to 1.283e-6.
- At 1e-8, both fail: eight false recursive stops. True s residuals are 7.73e-7 to 8.75e-7, and true t residuals are 3.00e-7 to 3.16e-7.

At the tightest auxiliary target, the four reconstructed charge vectors have true eta 2.10e-6 to 2.23e-6 and maximum H32-reference charge error 2.26e-6 to 2.97e-6 e. These are observed endpoints of this host implementation on this frame, not a general FP32 accuracy floor.

No denominator-cancellation gate fired. The raw t sums were approximately -11.818, with no sign cancellation in the stored t entries. Nevertheless, the represented reconstruction does not enforce exact neutrality.

## Comparison with the projected screen

The preceding direct projected cases targeted charge eta itself. Their all-FP32 1e-8 cases either broke down after 124 updates or reached 500 updates with large charge drift; both mixed-scalar cases broke down on a nonpositive constrained-preconditioned residual quantity. All these raw failures remain preserved and independently audited.

Ordinary dual PCG reached all its recursive endpoints without those breakdowns, but still failed its tight true-residual checks. A reliable true-error policy is therefore relevant to both formulations. The additional feasible-subspace issues of the unrepaired direct implementation also require attention before integration.

Equal numerical target labels do not make the two methods equally accurate. The auxiliary and charge-stationarity denominators differ, and the dual method adds a rounded charge reconstruction. This table establishes neither a matched-accuracy speedup nor a reduction-count or hardware-latency advantage. Strength-6's lower auxiliary iteration counts also cannot be read as an unconditional charge-accuracy gain: at the 1e-6 label its maximum charge error is larger than Jacobi's.

Quantization remains separate: the converged H32 and H64 reference charges differ by up to 2.89e-7 e on this frame. The iterative metrics above use H32 consistently. No comparison to a physical trajectory acceptance criterion has been performed.

## Evidence and checks

Seven synthetic tests passed before the source cases, including native dtypes, the ordinary SPD recurrence, raw RHS signs and charge algebra, represented reconstruction order, false recursive success, numerical failures and fixed caps. The saved local recheck verified endpoint residuals, native trace dtypes, counters and preserved hashes. Full scalar x/r/p/Hp/z and scalar traces, terminal captures and the reconstructed pair vectors are retained.

The batch performed 818 Krylov H applications and 818 inverse actions, plus 24 final true-residual H applications. The endpoint/pair recheck performed 36 additional H applications and 24 FP64 projection calls, with no iterative solver. The complete batch took about 16.5 host wall-clock seconds; this is execution provenance, not a performance comparison.

A separate [independent raw-trace and pair-reconstruction audit](review-v1/result.json) passed. It checked all 24 scalar recurrences and first crossings, work counts, all 12 represented q/u reconstructions, canonical true residuals, stationarity, neutrality and reference errors without rerunning a solver. It confirmed twelve true-RHS successes, twelve false recursive stops and no breakdown/cap; no material issue was found. The assessment is **share with caveats as a host numerical diagnostic**. No generic solver, chemistry, hardware or novelty claim is supported by this control alone.

- Frozen plan: [PLAN.md](PLAN.md), SHA-256 `3d5c0096c1e025be9f6c51af0ec0b6fee79b131880ed82a10255dd8e945c9605`.
- Implementation: [dual_control.py](dual_control.py), SHA-256 `8009f59fdd82bcdef9aa39ac121fc1a069a6d35b1072ef4f3948061e94121354`.
- [Seven-test evidence](tests-v1/result.json), [fixed 24-case batch](evidence-v1/batch.json), SHA-256 `5ce3cb47e01f7380d29c3850dc1d45525f3880aa65a0462c8210cebbe24eb8a0`.
- [Saved endpoint/pair analysis](analysis-v1/result.json), SHA-256 `8245f1dd5af9963980aa344c6c9d2087e3b67b41733cee6d3c5eb37f7b4db93b`; [CSV table](analysis-v1/summary.csv), [native pair vectors](analysis-v1/pairs.npz).
- [Shared preparation](../fp32_projected_stability_v1/preparation-v1/result.json), [preceding projected report](../fp32_projected_stability_v1/REPORT.md).

The validation checklist guided the separation of recursive convergence, true auxiliary residuals, charge stationarity, neutrality and quantization. It also required that adverse endpoints and unequal stopping criteria remain visible.
