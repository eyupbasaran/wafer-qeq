# Preconditioned-spectrum follow-up, fixed before execution

The previous screen rejected only the lowest eigenvectors of unpreconditioned
projected H. PCG convergence depends on the preconditioned spectrum, and high
outliers can matter. That result cannot reject coarse correction as a class.
This separate local test addresses that specific limitation. Preserve v1.

Let D=diag(H), L=D^(-1/2), u=L1/||L1||, T=I-uu^T and F=LT.
The existing constrained Jacobi inverse is B=FF^T. Compute the 32 smallest
and 32 largest positive modes of K=F^T H F. Use H alone, with no RHS or saved
charge access. Map modes to physical neutral vectors Z=FV and use the unchanged
balanced two-level correction and FP64 CG from the frozen previous screen.

Two fixed ARPACK calls: seed260926, k32, ncv96, tol1e-7, maxiter1000, no retry.
Lift the null direction above a row-bound for the smallest-mode call; leave it
at zero for the largest-mode call. Check residuals <=5e-6 and neutrality before
loading chi. Five cold trajectories only: Jacobi, low32, high8, high32, and a
32-vector basis combining low16/high16. Use 200 updates and true residual
<=5e-7, followed by the unchanged independent endpoint test. Read reference
charges only after all trajectories have terminated. Save all vectors/traces.

Decision threshold remains >=30% fewer accepted updates versus Jacobi for a
cost/reuse investigation. This does not authorize native promotion or imply
speedup: charge all basis construction and extra reductions/storage. A positive
result is an idealized single-frame feasibility result for an established
method; changed-frame reuse, FP32 behavior, native memory and full QEq timing
remain untested. A negative result retires these fixed spectral candidates.

Algebra tests must pass first. One local single-thread screen, 105-second inner
and 120-second outer limits. No SDK/network or change to the remote runtime.

Background: Gaul and Schlomer, preconditioned recycling for self-adjoint
systems, https://arxiv.org/abs/1208.0264. No method-novelty claim.
