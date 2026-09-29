# The simple FP32 projected solver fails the tighter true-error checks

2026-09-10. One authenticated water3000 initial source frame; host numerical-stability experiment. No SDK, simulator or physical device result.

## Decision

**The direct FP32 implementation tested here is not ready for integration as an accuracy-qualified solver.** At target 1e-6, all four cases reached the recursive residual target but failed the independently recomputed true-stationarity target. At 1e-8, three cases encountered a nonpositive curvature/preconditioned-residual quantity and one reached the fixed 500-update cap. The FP64 scalar-path control did not solve the problem under the prescribed FP32 vector/operator arithmetic.

All four 1e-4 cases did meet their true-stationarity target. That is a numerical result, not a statement that their charge neutrality or chemical accuracy is acceptable. The target values were stress diagnostics; no physical acceptance threshold was specified.

This limits what we can infer from the earlier FP64 work-count advantage. It does not show that all FP32 QEq methods, all projected-CG implementations or a corrected mixed-precision algorithm must fail. No correction policy was tested here.

## Fixed comparison

Exactly 12 cases ran once: Jacobi and preserved strength-6 preconditioners; all-FP32 and mixed scalar paths; targets 1e-4, 1e-6, 1e-8. Every case started at zero charge and had at most 500 updates, a 120-second case cap and a 900-second batch cap. There were no retries, residual replacements, reprojected q/r/p vectors, adaptive precision changes or fallback solves.

Both arms used identical H32/chi32, FP32 vectors, the canonical source CSR row order and identical stored FP32 inverse blocks. The mixed arm used FP64 products/sums **and derived scalar calculations**, then cast means, alpha and beta to FP32 before vector operations. It is not a test of sum precision alone. SciPy CSR and NumPy reduction association are host implementations and are not claimed bitwise equivalent to CSL or a device reduction tree.

`eta_true = ||P64(H32 q32 + chi32)||2 / ||P64 chi32||2`. True checks use the represented H32/chi32 coefficients cast to FP64. Charge error is the maximum absolute difference from the separately factorized, cross-checked H32 KKT reference. Charge sums use compensated FP64 summation of the represented q32 entries.

## Results

“Verified” below means only that the true stationarity target was met. “False stop” means the recursive target was reached but the true target failed. “Breakdown” means a prescribed numerical positivity gate stopped the case. Units for charge quantities are elementary charge, e.

| Preconditioner | Scalar path | Target | Updates | Terminal status | True eta | Max charge error | Absolute total-charge drift |
|---|---|---:|---:|---|---:|---:|---:|
| Jacobi | FP32 | 1e-4 | 29 | Verified | 7.05e-5 | 3.90e-5 | 5.30e-6 |
| Jacobi | FP32 | 1e-6 | 44 | False stop | 1.58e-6 | 1.34e-6 | 5.10e-6 |
| Jacobi | FP32 | 1e-8 | 124 | Breakdown | 2.66e-5 | 7.82e-4 | 1.29 |
| Jacobi | FP64 scalar | 1e-4 | 29 | Verified | 7.05e-5 | 3.88e-5 | 3.31e-6 |
| Jacobi | FP64 scalar | 1e-6 | 44 | False stop | 1.47e-6 | 1.40e-6 | 3.10e-6 |
| Jacobi | FP64 scalar | 1e-8 | 78 | Breakdown | 1.46e-6 | 1.35e-6 | 3.67e-6 |
| Strength-6 | FP32 | 1e-4 | 23 | Verified | 7.13e-5 | 1.28e-4 | 1.13e-6 |
| Strength-6 | FP32 | 1e-6 | 34 | False stop | 1.69e-6 | 2.19e-6 | 4.20e-6 |
| Strength-6 | FP32 | 1e-8 | 500 | Iteration cap | 5.24e-4 | 1.61e-1 | 2.66e2 |
| Strength-6 | FP64 scalar | 1e-4 | 23 | Verified | 7.13e-5 | 1.28e-4 | 1.22e-6 |
| Strength-6 | FP64 scalar | 1e-6 | 34 | False stop | 1.73e-6 | 1.89e-6 | 1.79e-6 |
| Strength-6 | FP64 scalar | 1e-8 | 63 | Breakdown | 1.37e-6 | 1.62e-6 | 5.07e-7 |

The 1e-6 cases illustrate why a recursive residual alone is insufficient: recorded recursive eta was 6.50e-7 to 9.14e-7, while true eta was 1.47e-6 to 1.73e-6. Their recursive/true residual gaps were approximately 1.33e-6 to 1.46e-6 relative to `||P64 chi32||`.

The tight all-FP32 cases also exposed charge-feasibility drift. The large drift at the 500-update cap must not be hidden by a stationarity-only summary. The mixed scalar cases retained much smaller charge drift but still failed the 1e-8 target and encountered a negative `r^T C r`. These outcomes suggest multiple finite-precision issues; this batch does not isolate their individual causal contributions.

## Quantization is a separate effect

Preparation independently matched all **1,259,866 active coefficient bits and source-column mappings** against the preserved full-water custom SpMV fixture. The sparse pattern was unchanged.

| H64/chi64 to represented H32/chi32 comparison | Value |
|---|---:|
| Maximum coefficient change | 8.15e-7 |
| Coefficient-change Frobenius norm | 5.47e-5 |
| Coefficient-change operator infinity norm | 7.28e-6 |
| Maximum chi change | 1.10e-7 |
| Maximum difference between converged H32 and H64 reference charges | 2.89e-7 e |
| RMS reference-charge difference | 9.57e-8 e |

The H32 reference was verified by independent auxiliary and augmented-KKT sparse factorizations: auxiliary relative residuals were below 2.52e-15, projected KKT eta was 5.92e-15, and reference charges agreed within 4.89e-15 e. Successful factorization is not a global SPD certificate.

Therefore a H64 charge target below the approximately 2.89e-7 maximum reference difference would conflate model quantization with iterative error on this frame. All solver acceptance checks here correctly used the H32 reference and operator.

## Arithmetic and accounting checks

Nine synthetic tests passed before source cases. They covered scalar dtypes, separate FP32 multiply/add, rounded inverse symmetry/SPD, small constrained references, zero RHS, signed zero, false recursive success, overflow, negative curvature and fixed-cap behavior. Both preconditioners passed numerical setup checks; the minimum rounded strength-block inverse eigenvalue was 0.0182. The exact-arithmetic constrained inverse remains only approximately symmetric and constraint preserving when applied with these rounded operations.

For ordinary stopped cases, each completed update used one H32 application, one operator-output projection and one constrained inverse action. The breakdown cases require care:

- Jacobi/all-FP32: 124 completed updates, 125 H applications/projections and 125 inverse actions. The next `p^T P H p` was negative; that candidate update was not applied.
- Jacobi/mixed: 78 completed updates and H applications; 79 inverse actions, with the last `r^T C r` negative.
- Strength-6/mixed: 63 completed updates and H applications; 64 inverse actions, with the last `r^T C r` negative.

Each returned case also used one independent final H application. The original case counter dictionaries omitted three final FP64 projection-helper calls: centered true stationarity, true denominator and residual-gap denominator. The supplementary [endpoint/accounting analysis](analysis-v1/result.json) explicitly records those three per case (36 total) without modifying the frozen source cases. They are validation overhead, not recurrence repairs. That analysis used 12 additional endpoint-check H applications and executed no iterative solver.

All native vector/scalar trace dtypes, endpoint metrics, H/projection/inverse call counts and preserved hashes passed the local post-run recheck. The separate [independent raw-trace review](review-v1/result.json) also passed: source/device coefficient bits and columns, stored B/w, scalar dtypes, every saved H*p and projection, scalar/vector recurrences, KKT reference, first stopping events and failed-step counts were checked without rerunning a solver. It confirmed four true-target successes, four false recursive stops, three breakdowns and one cap. Full traces, failed cases and terminal captures remain available. These remain host-screen findings, not a device stability claim.

## Research implication

The standard direct constrained formulation remains worth considering because of its verified FP64 work advantage. This implementation needs an explicit, reviewed policy for true residuals and charge feasibility before a low-precision performance claim is credible. Reliable residual updates, constraint restoration and mixed precision are established numerical techniques; implementing one does not itself create a new research contribution. No such follow-up policy is authorized or evaluated by this report.

Continue the existing kernel/baseline qualification independently. This stress test does not demonstrate that the SDK or custom SpMV kernel is wrong, nor establish a device FP32 accuracy floor. Broader claims would require matched device arithmetic, a corrected solver contract, multiple source systems/frames and physical accuracy criteria.

## Evidence

- [Frozen prospective plan](PLAN.md), SHA-256 `f044fc9059dde56f4c28bd87b82bdb72806e544301a0aa388fbc3163622fc831`.
- [Implementation](fp32_screen.py), SHA-256 `5a114af6b3ab8922e0e63828dd06308b507e2db0a267a3f75a57c69fbdeb3f2c`.
- [Synthetic tests](tests-v1/result.json), [source/H32 reference preparation](preparation-v1/result.json), [fixed twelve-case batch](evidence-v1/batch.json).
- [Canonical endpoint and count recheck](analysis-v1/result.json), [CSV summary](analysis-v1/summary.csv).

The validation checklist was used to distinguish recursive stopping from true accuracy, separate quantization from iteration error, and preserve adverse outcomes. No physical QEq acceptance or performance claim is made.
