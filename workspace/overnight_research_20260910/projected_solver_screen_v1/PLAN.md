# Fixed direct constrained-CG screen

Approved by the parent after the literature/mathematical review. Exactly eight FP64 CPU cases: Jacobi, identity-6, atom-Morton-6, preserved strength-6, each at projected relative residual target 1e-6 and 1e-8. Use the authenticated full source water3000 CSR and chi, q0=0, fixed inverse actions from the earlier screen, C=B-(B1)(B1)^T/(1^TB1). No partition or parameter search.

Use r0=-Pchi, p0=C r0, then ordinary PCG on the neutral subspace: a=H p; v=P a; alpha=(r^T C r)/(p^T v); q+=alpha*p; r-=alpha*v. Apply C to the new r and beta=r_new^T C r_new / rho_old when another iteration is required. All reductions use host FP64; means use math.fsum. No per-iteration reproject of q/r/p and no residual replacement. Record their actual charge drift. No dense full matrix or projector.

Stop on the recursive projected residual target, then require an independently recomputed canonical true eta=||P(Hq+chi)||/||Pchi|| to satisfy the same target and |sum(q)|<=1e-10 e. A failing true check is a preserved failed case without extension or retry. Limit 500 updates, 120 seconds per case, 900 seconds for the batch. Constant-chi tests use the exact zero solution; the production source requires nonzero ||Pchi||.

Save each q and recursive r iterate, every search p, H p, P H p, preconditioned z, rho/alpha/beta and curvature scalar. Keep initial/setup, recurrence and final audit H applications, preconditioner actions and projections separately. Save final canonical q, centered true stationarity and LU-reference charge error. Full traces are diagnostic work; no CPU/device performance claim.

First run constrained-quadratic, preconditioner, recurrence, zero-RHS and negative-curvature tests. Existing evidence and helpers are authenticated and preserved. Compare with all eight corresponding preserved dual endpoints using newly evaluated projected eta and charge error, explicitly allowing unmatched accuracy. No SSH, compiler, SDK, scientific source run or physical hardware execution.
