# Prospective standard dual-PCG FP32 control

2026-09-10. Plan before implementation/results. No production cases until parent review. No SSH, compiler, SDK, simulator, physical device, new molecular frame or repair algorithm.

## Question

Do the same FP32 operator/vector arithmetic and conventional unconstrained auxiliary solves exhibit the residual gaps and breakdowns observed in the simple projected solver? This is a standard baseline check to help separate general finite-precision limitations from the constrained implementation's behavior. The formulations and residual normalizations differ, so this is not a perfectly isolated causal intervention and equal numerical tolerance labels are not equal QEq-accuracy policies.

The FP64 scalar-path arm is a diagnostic host control. No assumption is made that equivalent FP64 scalar arithmetic is cheap, available natively or beneficial on Cerebras.

## Immutable shared preparation

Use `../fp32_projected_stability_v1/preparation-v1` unchanged:

- Preparation metadata SHA-256 `97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1`.
- H32 CSR SHA-256 `824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7`.
- Prepared arrays SHA-256 `fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36`.
- Exact source H64 ancestry SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.

This preparation already verified all 1,259,866 H32 coefficient bits and global columns against the custom device fixture, checked the stored rounded block inverses, and cross-checked an H32 auxiliary reference with a separately factorized H32 KKT reference. Authenticate preparation, original source/reference and helper files before/after this control. Do not rebuild or alter H32, chi32, B32, groups or the reference.

Use the two real auxiliary RHS `b_s=-chi32` and `b_t=-ones32`, and zero starts for every scalar solve. H32 matvec always uses the canonical source sorted CSR order. Strength-6's inverse action alone gathers/scatters the preserved permutation. The same stored Jacobi and six-row inverse blocks are used in both scalar arms, with the same explicit FP32 separate multiply/add action as the preceding screen.

## Exact arithmetic contract

Reuse the authenticated arithmetic primitives from `../fp32_projected_stability_v1/fp32_screen.py`, SHA-256 `5a114af6b3ab8922e0e63828dd06308b507e2db0a267a3f75a57c69fbdeb3f2c`, without importing any entrypoint that executes a case.

R is FP32 for the all-FP32 arm and FP64 for the diagnostic mixed scalar-path arm. Dot products explicitly convert both arguments to R, multiply in R, then sum contiguous values with NumPy `sum(dtype=R)`. Sums, scalar division, square root, rho, curvature and derived alpha/beta use R. FP64 products and scalar calculations are part of the mixed control; it does not isolate summation alone. Record NumPy/SciPy versions and host build information. Reduction association and SciPy CSR contraction are not claimed to match CSL/device arithmetic.

All solution/residual/search/preconditioned vectors are FP32. Sparse matvec is `Hp32 = CSR(H32) @ p32` with FP32 output. Apply the stored B32 in the same FP32 order as the projected screen. **No constraint projection is applied inside these ordinary auxiliary solves.**

The recurrence is standard PCG:

1. `x0=0`, `r0=b32`, `z0=B32(r0)`, `p0=z0`, `rho0=dot_R(r0,z0)`.
2. `v32=H32*p32`; `alpha_R=rho_R/dot_R(p32,v32)`.
3. Cast alpha to FP32. `x32=add32(x32,multiply32(alpha32,p32))`; `r32=subtract32(r32,multiply32(alpha32,v32))`.
4. If another step is required, `z32=B32(r32)`, `rho_new=dot_R(r32,z32)`, `beta_R=rho_new/rho_old`, then `p32=add32(z32,multiply32(float32(beta_R),p32))`.

Stop on `sqrt_R(dot_R(r,r))/sqrt_R(dot_R(b,b))`, comparing its represented value to the same target value after conversion to Python float. No dense global matrix; no q/r/p projection, residual replacement, iterative refinement, restart, warm start, fallback or adaptive precision. Require finite vectors/scalars and strict positivity of attempted `p^T H p` and `r^T B r`. Preserve the first numerical failure and its partial trace.

## Exactly 24 scalar cases

Order: Jacobi then strength-6; within each, all-FP32 then mixed scalar path; within each, tolerances 1e-4, 1e-6, 1e-8; within each tolerance, s then raw t. Thus 24 separately executed scalar solves and 12 diagnostic QEq endpoint pairs. This is not a paired or pipelined device implementation.

Each scalar case runs at most 500 updates and 120 seconds. The complete scalar batch is capped at 900 seconds. BLAS/OpenMP thread environment is fixed to one. Each case executes once with no retries; failed earlier cases do not change the later fixed case specifications. Preserve unstarted cases explicitly if the total cap is exhausted.

After a recursive stop, independently recompute `b64-H32_as64*x32_as64` and normalize by `||b64||2`. Classify true RHS-target success, recursive-success/true-RHS failure, iteration cap and numerical breakdown separately. A failing true check does not extend a solve. Targets are numerical diagnostics, not chemical acceptance criteria.

## QEq reconstruction for each terminal pair

For every pair with finite available s/t endpoints, use the corresponding represented scalar path:

\[
u_R=\operatorname{sum}_R(s_{32})/\operatorname{sum}_R(t_{32}),\qquad
q_{32}=\operatorname{subtract}_{32}\bigl(s_{32},
\operatorname{multiply}_{32}(\operatorname{float32}(u_R),t_{32})\bigr).
\]

Require a finite, nonzero represented denominator. Record the denominator and its ratio to the exact FP64 sum of absolute t values; flag severe cancellation instead of changing the formula. Do not apply a final neutrality repair or reconstruct q in FP64 and round afterward. Save u_R, u32 and q32 bits. The raw negative-ones convention is preserved; the exact-arithmetic multiplier corresponding to this convention is `lambda=-u`, but the true stationarity check independently centers the represented gradient.

If one scalar case failed or hit the cap, the reconstructed pair remains an explicitly incomplete/failed-pair diagnostic even if a final metric happens to be small. If both stopped recursively, report their true RHS statuses alongside the pair metrics; do not silently equate RHS failure with chemically invalid charges or RHS success with physical acceptance.

Compute the canonical pair metrics in FP64 using the same H32/chi32 KKT reference as the projected screen:

- True projected stationarity `||P64(H32 q32+chi32)||2 / ||P64 chi32||2`.
- Absolute total-charge drift, and `|sum(q)|/||q||1` (zero for exactly zero q).
- Maximum/RMS charge error versus H32 KKT, plus a separately labeled H64 reference difference.
- Both true auxiliary residuals, recursive/true gaps, terminal reasons and work counts.

Pair eta may be compared with the numeric target as a separately labeled diagnostic; no q-based stopping policy was executed. In comparisons with projected cases, show true eta, charge error and drift directly. State when no equal-accuracy comparison can be made. Do not turn the same-tolerance pair table into a speedup claim.

## Evidence and gates

Before production cases, small tests must cover FP32 scalar/vector dtypes, ordinary PCG versus a small independently solved SPD system, both source RHS signs and reconstructed KKT/charge algebra, exact represented reconstruction order, false recursive success rejection, nonfinite/negative-curvature failures and cap/no-retry behavior.

Save full x/r iterates, p, H32p, z and scalar rho/alpha/beta/norm/curvature in their native dtypes, with all failed traces and source hashes. Record every actual H application and inverse action, including attempted failing steps. Record initial and final audit products separately; there is no `H*0` call. Pair reconstruction and final projected checks are separate audit work, including their projection calls; the auxiliary recurrence itself has zero projection calls.

Freeze this plan and source before cases. Preserve every older projected result and preparation file. Attach an independent saved-trace/reconstruction review after the batch without replaying the iterative solves. Any future stabilization policy requires a new prospective contract; it is outside this control.
