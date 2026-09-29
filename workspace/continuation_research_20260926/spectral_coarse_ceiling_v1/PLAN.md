# Bounded spectral-coarse-space feasibility screen

Prospective, 26 September 2026. Three host-only FP64 cold solves of the same
complete frame-997 H32/chi32 problem: constrained Jacobi, then balanced
two-level corrections of ranks 8 and 32. No native candidate is selected or run.

Construct the 32 lowest projected-H modes using H alone, before loading chi or
reference charges. Use one fixed ARPACK call, deterministic starting vector,
tolerance 1e-7, maximum 1,000 iterations and ncv=96. The constant mode is lifted
above a matrix row-sum upper bound. Project/orthonormalize the returned basis and
check its residuals. No retry, alternative eigensolver or parameter search.

For neutral basis Z, A=P H P, E=Z^T A Z and C=Z E^-1 Z^T, use
M=(I-C A) B (I-A C)+C, where B is the existing constrained Jacobi inverse.
This is a standard balanced coarse correction, not a new preconditioner.
The initial charge is zero. Retain the previous idealized FP64 CG routine,
200-update cap, true residual <=5e-7 stop and independent residual/charge/
neutrality endpoint requirements. Read reference charges only after all three
trajectories have stopped. Save every returned vector and trace.

Report eigensetup time and H applications, coarse construction cost, required
basis/az storage, and two additional rank-k global dot-vector reductions per
preconditioner application. These are unpriced native costs. Reusing a basis
across changing MD matrices is untested and would require new AZ/E work; this
single-frame screen does not amortize construction for free.

Decision: a >=30% accepted update reduction permits a cost/reuse investigation,
not native promotion or a speedup claim. If neither rank reaches it, retire this
specific low-rank direction for today's work. This is an optimistic screen;
FP32 loss of orthogonality, native division, linked memory and communication can
only be assessed by separate implementation and measurement.

One bounded single-thread local operation: 120-second outer limit and
105-second cooperative limit. No SDK, network, cleanup, or change to the active
remote experiment. Small algebra tests must pass before the scientific screen.

Deflation and Krylov recycling are established methods. For relevant primary
background see [Gaul and Schlomer](https://arxiv.org/abs/1208.0264) and
[Panagiotopoulos et al.](https://doi.org/10.1016/j.cma.2022.115765).
These sources do not establish a new QEq/WSE contribution for this project.
