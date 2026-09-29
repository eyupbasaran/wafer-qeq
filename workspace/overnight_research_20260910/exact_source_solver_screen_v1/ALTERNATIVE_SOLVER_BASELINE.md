# Direct constrained CG is a necessary standard baseline

2026-09-10. Bounded literature and algebra review; no new host solve, SDK operation, SSH connection, or device implementation was performed.

## Decision

**Yes: test a direct charge-constrained CG baseline before interpreting the partition/preconditioner result as a strong contribution.** It solves for the quantity we need, the neutral charge vector, in one constrained system. Its convergence and communication cost can differ substantially from solving two auxiliary systems. A win would establish a better baseline, not a new algorithm.

The present 36-case screen compared standard choices within the auxiliary-solve formulation. At auxiliary relative tolerance `1e-8`, strength-6 used 81 scalar Krylov matrix products versus 89 for identity-6; this is about a 9% work-count reduction, with different final charge errors. That small difference is insufficient evidence for a strong mapping result while a standard alternative formulation remains untested. See [the exact-source screen](REPORT.md).

## Direct prior art and its limits

- **Gubler, Finkler, Schäfer, Behler and Goedecker, JCTC 2024**, *Accelerating Fourth-Generation Machine Learning Potentials Using Quasi-Linear Scaling Particle Mesh Charge Equilibration*. Section III.1 of the author manuscript applies CG on the charge-conservation hyperplane; Eq. (19) subtracts the mean of the gradient. Their principal contribution includes matrix-free particle-mesh electrostatics and derivatives. The electrostatic operator differs from our cutoff ReaxFF-style matrix, but the projected-QEq algebra is directly relevant. [Primary full text](https://arxiv.org/html/2403.02155), [published DOI](https://doi.org/10.1021/acs.jctc.4c00334).
- **Gould, Hribar and Nocedal, SISC 23(4), 1376–1395, 2001**, *On the Solution of Equality Constrained Quadratic Programming Problems Arising in Optimization*. Sections 2–3 give reduced-space and projected preconditioned CG, including the scaled constraint projection in Eq. (3.10). The paper also studies loss of feasibility from rounding. This is established numerical linear algebra, not QEq-specific novelty. [Author-hosted paper](https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf).
- **O'Hearn, Alperen and Aktulga, ICS 2019**, *Performance Optimization of Reactive Molecular Dynamics Simulations With Dynamic Charge Distribution Models on Distributed Memory Platforms*. The primary abstract explicitly combines single-allreduce, nonblocking PIPECG with sparse approximate-inverse preconditioning for reactive-MD charge solves. Therefore ordinary two-reduction CG is not the strongest communication baseline. [Primary manuscript](https://par.nsf.gov/servlets/purl/10110353), [DOI](https://doi.org/10.1145/3330345.3330359). The manuscript was inspected in our earlier algorithm review; this check reconfirmed its abstract, while the full-text web endpoint failed. No new detailed speedup claim is taken from it.
- **LAMMPS `qeq/reaxff` documentation** explicitly supports simultaneous auxiliary S/T solves in the OpenMP variant and always uses them in the Kokkos variant. Two RHS need not incur twice the latency of one RHS. The inspected release documentation identifies itself as 2 September 2026. [Official documentation](https://docs.lammps.org/fix_qeq_reaxff.html).

These sources establish competent baseline families. They do not establish which one wins on our exact sparse operator or the WSE simulator. Reproducing their complete application implementations is outside this small check.

## Algebra for our frozen operator

For the neutral system, minimize

\[
E(q)=\chi^Tq+\tfrac12q^THq,
\qquad \mathbf1^Tq=0.
\]

The KKT conditions are

\[
Hq+\chi+\lambda\mathbf1=0,
\qquad \lambda=-\operatorname{mean}(Hq+\chi).
\]

Define the orthogonal projector and neutral subspace

\[
P=I-\frac{\mathbf1\mathbf1^T}{N},\qquad
\mathcal S=\{v:\mathbf1^Tv=0\}.
\]

Then the equivalent direct solve is

\[
(PHP)|_{\mathcal S}\,q=-P\chi,\qquad q\in\mathcal S.
\]

No dense projector or dense projected matrix is needed: `P(v) = v - mean(v)`. `PHP` is singular on the full space because it annihilates the constant vector. CG is justified on the neutral subspace if `H` is symmetric and positive definite **on that subspace**. Full-space SPD is sufficient, but stronger than necessary. Successful LU factorization and positive curvature along sampled CG directions are not a global SPD certificate. Ordinary CG must not be applied directly to the indefinite augmented KKT matrix.

For comparison, the preserved source convention is

\[
Hs=-\chi,\quad Ht=-\mathbf1,\quad
u=\frac{\mathbf1^Ts}{\mathbf1^Tt},\quad q=s-ut,\quad\lambda=-u.
\]

Both approaches have the same exact charge solution when their respective uniqueness conditions hold. They generally have different finite-tolerance errors and iteration sequences. The direct formulation avoids computing the two full auxiliary solutions; this does not imply a factor-of-two runtime saving.

## Preconditioning must preserve the constraint and symmetry

Let `M` be a fixed SPD diagonal or block-diagonal approximation to `H`, and let `B=M^{-1}` denote its inverse action. Two valid choices on the neutral subspace are:

1. **Orthogonally projected inverse:** `C_o = P B P`. For a neutral residual, apply `Br` and remove its mean. For every nonzero neutral `v`, `v^T C_o v = v^T B v > 0`.
2. **Constraint-aware inverse of the block model:**

\[
w=B\mathbf1,\quad d=\mathbf1^Tw>0,\qquad
C_c=B-\frac{ww^T}{d}.
\]

This applies `Br - w * sum(Br)/d`. It is symmetric, annihilates the constant vector, and is positive definite on the neutral subspace. It is the inverse action associated with the constrained block quadratic model. The two choices are generally different; calling both simply “projected block Jacobi” would hide a material algorithm choice.

**Use `C_c` for the proposed first check**, with exactly the already-preserved blocks. It is a standard, constraint-aware comparator and only needs `B1` plus one setup scalar sum. Merely applying `Br` without projection generally allows charge drift. A nonsymmetric preconditioner, restricted additive Schwarz, or a variable local solve cannot be substituted into ordinary PCG without a separate compatibility argument. Conventional two-RHS iteration is also distinct from mathematical block CG, which couples search spaces and requires small dense coefficient matrices and rank-breakdown handling.

## Communication accounting

Count scalar matrix products, paired halo rounds, transmitted words, reduction **phases**, vector work, setup, and accuracy checks separately.

| Method, excluding setup/final checks | Sparse work | Conventional reduction phases |
|---|---|---|
| Two sequential auxiliary PCG solves | `k_s + k_t` scalar `H` products | Approximately `2(k_s+k_t)` |
| Two auxiliary solves sharing a paired implementation | Two scalar `H` products while both are active; potentially one shared halo round | Approximately `2 max(k_s,k_t)` when scalar reductions are packed and converged RHS handling is explicit |
| One direct projected PCG solve | `k_q` scalar `H` products | A modular implementation may use four per iteration; two are algebraically possible with fusion |

Why two are possible: for neutral `p`, compute `v=Hp` and pack `sum(v)` with `p^Tv` in one collective, then form `Pv`. After the residual update, compute `y=Br` and pack `sum(y)`, `r^Ty`, `r^Tw`, and the residual-norm sum in the second collective. Form `z=y-w sum(y)/d` and `rho=r^Ty-(r^Tw)sum(y)/d`. This provides the projection/preconditioned dot product without another sequential collective in exact arithmetic. Projection still adds scalar payload and vector operations.

This is an algebraic scheduling opportunity, **not a demonstrated stable FP32 implementation**. A straightforward explicit projection followed by a dot product has extra dependencies. Neutrality drift, explicit reprojection of the search direction before `H`, stable dot products after centering, or true-residual replacement can add reductions and matrix products. Record the operations actually executed. Do not assume the fused scalar subtraction remains accurate near convergence.

A paired auxiliary implementation can share communication setup and matrix-value loads and already has established pipelined variants. Conversely, a direct solve has only one RHS payload and may use fewer vector buffers. Simulator cycles and compiled memory are needed to determine the balance; iteration counts do not settle it.

## Correct stopping and comparison

The true stationarity vector is

\[
g(q)=P(Hq+\chi),\qquad
\eta(q)=\frac{\|g(q)\|_2}{\|P\chi\|_2}.
\]

Use the nonzero denominator only after checking it. A constant electronegativity vector is a separate degenerate case; for this neutral quadratic its projected RHS is zero. `||Hq+chi||` is not the right stopping norm because the stationary unconstrained gradient can be a nonzero constant vector. A preconditioned residual norm is not the same as `eta`.

Recompute `Hq+chi`, explicitly subtract its mean, then norm the centered vector; avoid cancellation-prone `sum(a*a)-sum(a)^2/N` as the final accuracy certificate. Independently report total-charge error, `max|q-q_LU|`, and the projected stationarity norm. Use the authenticated, independently KKT-audited source LU reference. Reprojection of `q` changes the iterate and must be followed by a fresh true stationarity check.

The existing auxiliary tolerances `1e-6` and `1e-8` normalize two different RHS residuals. They cannot be equated to the same numbers for `eta`, nor used to announce accuracy-matched speedups. The direct check should report all these quantities and the existing dual endpoints, allowing “unmatched accuracy” as an explicit outcome.

## Proposed small fixed host check; not yet executed

- Exact authenticated source `H` SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`; source `chi`, neutral `q0=0`, FP64 arithmetic. No synthetic SpMV vectors, new frame, modified coefficients, or dense matrix.
- Four fixed controls: Jacobi; identity-6; Morton-6; preserved strength-6. Same factors/permutations as the 36-case screen, with `C_c` above. No new partition search.
- Two projected true-residual targets, `eta <= 1e-6` and `eta <= 1e-8`: eight cases; at most 500 updates each, 120 seconds per case, 15 minutes total. Preserve failures without retries.
- Before the batch, test small independently solved constrained quadratics, symmetry/constraint action of `C_c`, projected-operator consistency, and failure on negative curvature. During each case record `p^THp`, `r^TC_cr`, recursive residual, final true stationarity, charge drift, reference charge error, and explicit operator/projection/check counts. Do not claim sampled curvature proves SPD.
- Stop from the recursive projected residual, then independently verify the true target. If verification fails, preserve failure rather than silently extending/restarting. Any later residual-replacement policy needs its own fixed contract.
- Compare to the preserved auxiliary endpoints by both accuracy and work. If the direct formulation changes the ranking or removes most auxiliary work, adopt it as a stronger baseline. If it needs more work, fails accuracy, or only improves an unmatched tolerance, report that result without promoting it to a device benefit.

The test could expose a more relevant solver baseline. It cannot establish physical MD accuracy, throughput, simulator speedup, or research novelty. The current SDK/custom SpMV qualification should remain the immediate implementation priority.
