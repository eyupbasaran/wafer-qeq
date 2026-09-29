# Prospective FP32 constrained-CG numerical stress screen

2026-09-10. This plan fixes the arithmetic and case sequence before results. It authorizes no remote/device operation. Full-source preparation and the twelve production cases must wait for the parent's review of this plan. Small synthetic arithmetic/solver tests may be prepared independently.

## Question and claim boundary

Can the standard direct constrained-CG formulation maintain usable true stationarity and charge feasibility with FP32 resident vectors and matrix products? Does a FP64 scalar path materially change its failure mode? This is a numerical-stability screen on one authenticated initial source frame, not a chemical acceptance test, new method, performance benchmark or simulator result.

The two arms differ in dot-product/sum precision **and subsequent scalar calculations**. The second arm is a mixed-precision scalar-path control, not an isolated test of summation accuracy.

## Fixed inputs and preflight

- Read the authenticated full source H64 CSR, SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`, and source chi. Set each H32 coefficient to one FP32 cast of the source coefficient. Retain the source row pointers, sorted column order, and stored zeros; do not rebuild, reorder within rows or drop entries.
- Cast chi once to FP32. Every solve starts at exactly zero charge. Use only Jacobi in input order and the **preserved six-row strength permutation** from the prior source screen; do not regrow groups using H32.
- Authenticate all preserved source, permutation and reference files before and after. Freeze new H32/chi32 and preconditioner arrays, software versions, input hashes and source script digests in an exclusive preparation namespace before cases.
- Check H32 coefficient bits against the prior full-water device fixture's matrix coefficients through its source ownership/CSR mapping, or against its documented exact single-cast construction with independent source replay. The frozen H32 operator, not synthetic fixture RHS, is used here.

### Canonical H32 reference and quantization floor

Treat H32 coefficients and chi32 values as exact represented numbers, cast them to FP64, and compute two independent sparse references: (i) the auxiliary H32 solves for `-chi32` and `-1`, then neutral charge reconstruction; (ii) a separately factorized augmented KKT system for charge and multiplier. Use sparse LU and a sparse KKT matrix; no full dense matrix.

Require finite references; auxiliary relative residuals <=1e-11; true projected stationarity relative to `||P64 chi32||` <=1e-11; charge sums <=1e-10 e; and charge agreement between references <=1e-10*max(1,||q_KKT||inf). A reference/preflight failure preserves its evidence and prevents all production cases. Successful LU does not certify global SPD.

Report pattern equality, coefficient max/Frobenius/operator-infinity changes from H64 to H32, chi changes, and the difference between H32 and preserved H64 reference charges. Separate matrix/RHS quantization error from iterative error. No H64 charge-error target is used to accept a H32 solve.

## Identical stored preconditioners in both arms

All setup below is host FP64 and is counted separately from iteration arithmetic.

- **Jacobi:** `Bdiag32 = float32(1 / float64(diag(H32)))`.
- **Strength-6:** for each preserved six-row diagonal block of H32, cast the block to FP64, factor it by Cholesky, solve for its inverse, symmetrize the inverse as `(B64+B64.T)/2`, then cast once to FP32. Check each source block numerically SPD and each stored B32 block exactly symmetric and numerically SPD when inspected in FP64. Fail that preflight if any check fails; do not repair, shift, refactor differently or change groups.
- Apply Jacobi by one FP32 multiplication per word. Apply a block inverse in local column order 0..5, initializing each output at +0 and performing a separate FP32 multiply followed by FP32 add for every term. Use explicit NumPy FP32 ufunc operations, no `dot`, BLAS or FMA for this action.
- Compute the common stored `w32 = apply_B32(ones32)` using that same action. The two arms share identical B32 and w32 bits.

The intended exact-arithmetic inverse is `C=B-(B1)(B1)^T/(1^TB1)`. Its actual rounded application below is only approximately symmetric and constraint preserving. Numerical SPD of each B32 block does not prove that every rounded C application has those properties.

## Arithmetic contract

Let R be FP32 in the all-FP32 arm and FP64 in the mixed scalar-path arm. All vector and matrix storage, sparse output, preconditioner output and vector updates remain FP32 in both arms.

### Scalar primitives

- `sum_R(v)`: convert represented vector values to a contiguous R array and call NumPy `sum(..., dtype=R)`.
- `dot_R(a,b)`: convert both inputs to R, explicitly form the elementwise product in R, then use `sum_R`. Thus the mixed arm also changes dot-product product precision.
- Scalar division and square root use R, with R-typed operands/results. `rho`, curvature, derived alpha/beta, norm and eta use R. Cast alpha and beta to FP32 **before** vector multiplication.
- Means and constraint correction scalars are computed in R, then cast to FP32 before they multiply/subtract from vectors. Case stopping compares the represented recursive eta, converted to Python float, with the same specified target value in both arms.

NumPy reduction association is host implementation dependent and is recorded through version/build information. It is not claimed to match a Cerebras allreduce tree. Both arms use the same input order and code path except R. The all-FP32 arm must not accidentally promote sum, multiplication, division or sqrt to FP64.

### Vector/operator primitives

- `P_R(v32) = subtract32(v32, float32(sum_R(v32)/R(N)))`.
- `y32 = apply_B32(r32)`; `d_R=sum_R(w32)` once at setup; `c32=float32(sum_R(y32)/d_R)`; `C_R(r32)=subtract32(y32, multiply32(w32,c32))`.
- Sparse matvec is `a32 = CSR(H32) @ p32`, requiring a FP32 output. It uses the fixed SciPy CSR implementation and sorted row order. Record SciPy/build details; internal compiler contraction/association is not claimed to reproduce CSL separate multiply/add. No per-row Python reconstruction or hidden FP64 product is substituted.
- `v32=P_R(a32)`; `alpha_R=rho_R/dot_R(p32,v32)`; `q32=add32(q32,multiply32(float32(alpha_R),p32))`; `r32=subtract32(r32,multiply32(float32(alpha_R),v32))`.
- If another update is needed, form `z32=C_R(r32)`, `rho_new=dot_R(r32,z32)`, `beta_R=rho_new/rho_old`, and `p32=add32(z32,multiply32(float32(beta_R),p32))`.
- Start with `r0=-P_R(chi32)`, `z0=C_R(r0)`, `p0=z0`. The recursive denominator is `sqrt_R(dot_R(r0,r0))` and is fixed throughout that case. Require it nonzero for this source.

No explicit reproject of q, r or p; no true-residual replacement, iterative refinement, fallback, restart or adaptive precision. This deliberately exposes loss of feasibility and residual gaps. Its use of `H p` relies on approximate neutral search directions; record their drift rather than silently repairing it.

## Exactly twelve cases and failure rules

Case order: Jacobi, then strength-6; within each, all-FP32 then mixed scalar path; within each arm, recursive eta targets 1e-4, 1e-6, 1e-8. Maximum 500 updates, 120 seconds per case and 900 seconds for the complete batch. One execution per case, no retry. BLAS/OpenMP thread environment fixed to one for a bounded host experiment, not performance comparison.

Require finite data and scalar operations, positive setup `d_R`, and strictly positive represented `p^T H32 p`, `p^T P_R H32 p`, and `r^T C_R r` whenever a step is attempted. Preserve the trace on the first breakdown. A nonfinite value or loss of positive curvature is a failed numerical case, not a cue to switch algorithms.

Stop when the recursive target is reached or the iteration cap/breakdown occurs. Independently compute the final true stationarity using canonical H32/chi32 represented in FP64:

\[
g_{\rm true}=P_{64}(H_{32}q_{32}+\chi_{32}),\qquad
\eta_{\rm true}=\|g_{\rm true}\|_2/\|P_{64}\chi_{32}\|_2.
\]

The true mean is computed with FP64 compensated summation; form the centered vector explicitly before computing its norm. A recursive success with true eta above target is labeled `RECURSIVE_TARGET_TRUE_ETA_FAIL`; no continuation or rerun is allowed. Other states distinguish verified true-stationarity success, cap and numerical breakdown.

## Charge feasibility and evidence

Report absolute `|sum(q)|` in e, and dimensionless `|sum(q)| / ||q||1` when q is nonzero (zero for exactly zero q). Do not import the FP64 1e-10 gate as a physical FP32 threshold. Charge neutrality is reported separately from stationarity status; there is no blanket `PASS_QEq` label.

Report max/RMS charge error versus canonical H32 KKT, final true eta, recursive/true residual gap, charge drift, min/max positivity diagnostics and all work counts. The H64 reference difference is a separately labeled model-quantization comparison.

Save full FP32 q/r iterates, search p, raw H32p, projected product, preconditioned z, and scalar rho/alpha/beta/norm/curvature traces in native recorded dtypes; also B32, w32, initial projected RHS, permutation and terminal true vectors. Include all initial/setup, recurrence and final-audit H/projection/preconditioner counts. Diagnostic host reductions are separate from any proposed device reduction schedule. Save partial traces and captures even for failure or timeout where available. Do not overwrite previous versions.

Before source cases, small tests must cover exact constrained references, scalar dtype/promotion, signed zero, projection/constraint action, rounded block symmetry/SPD, float32 update rounding, false recursive success caught by true verification, nonfinite arithmetic, zero projected RHS, negative curvature and cap/no-retry behavior. Independent review of source setup and actual traces follows the batch, without replaying iterative cases.
