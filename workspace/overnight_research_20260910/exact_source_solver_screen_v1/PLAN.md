# Exact-source FP64 solver screen

This is the approved fixed replication screen, with no parameter search or device operation.

Use the authenticated source FP64 CSR and raw source QEq vectors: `b_s=-chi`, `b_t_raw=-1`. Start every solve at zero. Preserve the previous identity, atom-coordinate Morton, and six-row strength-greedy seed-order permutations. The preflight confirms that all three permutations are identical between reconstructed and source matrices. Strength block-3 means **strength6_split_r3**; it does not mean newly optimized three-row groups.

Exactly 36 solves are prescribed: three permutations × Jacobi/block-3/block-6 × relative Euclidean tolerances `1e-6,1e-8` × two separate RHS. SciPy FP64 CG uses `atol=0`, `maxiter=500`. The earlier main screen used `5e-6`; only its `1e-8` sensitivity cases are directly tolerance-matched. Source LAMMPS uses a preconditioned residual convention, so its native iteration counts are not directly tolerance-matched.

Check every encountered `pᵀHp` and `rᵀM⁻¹r` for strict positivity. Check each small dense diagonal block and cached inverse numerically for positive eigenvalues, Cholesky success, symmetry and inverse residual. These are observed finite-precision checks, not a formal global SPD certificate. Preserve the earlier identity/Morton inverse construction (`L⁻ᵀL⁻¹`) and strength-control construction (`cho_solve`) separately.

Record actual Krylov matrix/preconditioner calls and completed updates. Independently recompute one canonical true residual per solve and count that validation product separately. Preserve solution vectors, encountered curvatures and every case result, including failures. A recursive stopping success with a failing true residual is a failed case; there is no retry or tolerance adjustment.

For each completed RHS pair, form `u=sum(s)/sum(t_raw)`, `q=s-u*t_raw`, `lambda=-u`, using compensated Python `math.fsum` for scalar sums. Report charge neutrality, stationarity, scaled backward error and errors relative to the separately audited sparse-LU/augmented-KKT reference. These are numerical solution diagnostics on one source frame, not chemical accuracy evidence.

Each scalar case runs in a fresh local subprocess, capped at 120 seconds. The fixed batch is capped at 900 seconds. No SSH, SDK, simulator, compiler or physical-device operation is allowed. BLAS thread environment is fixed to one per subprocess for bounded deterministic host execution, not CPU performance comparison. No failed case is overwritten or automatically repeated.

The matrix delta, exact RHS mapping, preserved permutation hashes and reference recheck are in `preflight-v1/result.json`. Output directories remain exclusive and all earlier evidence is preserved. The purpose is to assess whether the standard strength-control advantage survives the exact exported matrix, not to characterize the heuristic as novel.
