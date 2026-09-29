# Independent FSAI feasibility review

28 September 2026. Local source/evidence review; no factor construction, solver,
compiler, simulator or remote action in this review. The selected proposal is
the mutual-31 **strongest normalized-coupling** graph in the existing fixed
geometric order, not a newly selected nearest-coordinate graph.

## Algebra that must remain explicit

For each ordered row i, S_i contains i and only retained lower-ordered neighbors.
Solve H[S_i,S_i] y=e_i and set G[i,S_i]=y/sqrt(y_i). S_i must use a declared
index order with the location of i identified correctly; e_i is not blindly the
first basis vector. Positive y_i makes G_ii=sqrt(y_i)>0. G is triangular, so
M=G^T G is SPD in exact arithmetic when every diagonal is nonzero.

The constrained action is C=M-ww^T/d with w=M1 and d=1^T w. Hence C is symmetric,
C1=0, and C is positive on the charge-neutral subspace. Apply it as y=Mr,
z=y-w*(sum(y)/d). This generalizes Jacobi without setting w equal to a diagonal
array. When building from diagonally scaled A=D^-1/2 H D^-1/2, the inverse action
must additionally contain both D^-1/2 factors; omitting them changes the method.

Both matrix H and stored FP32 coefficients must be distinguished from their FP64
screen representations. Existing frame997 reference/audit records explicitly
do not provide an SPD certificate. Successful LU, small reference residuals,
Ritz estimates, and successful small principal Cholesky factorizations do not
by themselves certify full or charge-restricted H positivity. A bounded screen
can still be an exploratory experiment with positive-curvature checks and an
explicit conditional assumption. It must not report a new SPD proof.

Keep G fixed throughout PCG. Store the exact transpose of the same coefficient
bits; independently rounded or updated factors can break the symmetric action.
Reject nonfinite factors, nonpositive normalization, and any zero/subnormal
diagonal under the intended FP32 domain. Do not rescue a failed factorization
with an undisclosed diagonal shift, pattern expansion, or modified physical H.
FP32 factor application, cancellation in the constrained subtraction and native
reduction order remain separate qualification work after a successful FP64 run.

## Storage and operation bounds

Mutual selection gives undirected degree at most 31. Orienting each retained
edge into one triangular entry bounds both G and G^T row length by 32, including
their diagonals. For n=3000, E<=46500 and nnz(G)<=49500. Two applications therefore
touch at most 99000 factor coefficients, 7.86% of the current H's 1259670 nonzeros.
This ratio is an arithmetic-work bound, not a timing estimate.

For one physical row the combined G/G^T entries are degree+2<=33. For three rows
per PE, packed storage is at most 99 coefficient/index pairs (594 B with f32/u16)
plus eight u16 CSR pointers (16 B): 610 B. Separate uniform 32-entry row slots
instead cost 1168 B. Factor input/output halos, intermediate vectors, w, compiled
code, queues, routing metadata, alignment and stack are additional. The existing
46000-B dense resident image leaves 2128 B below the reserved 48128-B endpoint;
610 B alone cannot establish linked fit.

Pattern selection and 3000 independent local factorizations are paid setup.
With row sizes m_i<=32, report actual sum(m_i^2), sum(m_i^3), construction wall
time and peak memory; a coarse worst-case Cholesky arithmetic model is
sum(m_i^3)/3 <= 32.768 million operations, plus triangular solves, extraction,
normalization and graph preparation. Materializing all 3000 dense 32x32 local
blocks at once would take 24.576 MB in FP64, whereas sequential scratch is only
8 KiB per maximum block. Neither is per-PE native setup evidence.

Charge two sparse products for EACH application Mr=G^T(Gr), and two more for
w=G^T(G1). The preconditioning constraint sum is comparable to the Jacobi sum,
but two new communicated products cannot disappear from the cost ledger.
Using the same H halo schedule does not reuse r or Gr values already delivered
for a different H input. An implementation with two full-vector distributions
would pay roughly 2*185476=370952 distribution cycles per action under the old
dense transport measurement, before factor arithmetic. That is similar to its
394442-cycle H interval. This scenario requires roughly halving iterations to
break even before setup if reductions and other costs are ignored. A dedicated
sparse factor exchange may do better; it needs its own measurement.

## Necessary screen conditions

Compare exactly one predeclared FSAI pattern with a matched Jacobi cold solve on
the same represented H32/chi32, using the same arithmetic precision, stopping,
initialization and explicit-residual policy. References stay withheld until both
candidate trajectories terminate. Keep residual/charge error <=1e-6, neutrality
<=2^-24, and online residual <=5e-7. Preserve all attempts and positive-curvature
failures. Do not rerun with wider fill after a disappointing result.

Count H_krylov, H_checkpoint, initial checks, G products, G^T products and global
reductions separately. If the FP64 screen evaluates true residual every update,
those products remain in its full ledger; any projected periodic-native cost is
a separately labelled estimate, not an observed full-solve time. The <=12H
native-feasibility target is necessary only: it must include all products native
execution would actually require and cannot waive factor-product cost, source
admission, memory, or the remaining wall-time budget.

Published or native promotion additionally needs favorable charged total cost,
not just iteration reduction, and an equally capable SDK-derived control. Fixed
frame997 factors may later be reused on subsequent real frames only with the
initial factor cost paid and no future information. Reuse effectiveness must be
measured; it does not follow from M remaining SPD.

FSAI and QEq approximate-inverse preconditioning are established. A successful
screen would strengthen the project baseline or justify one implementation
experiment; it would not establish algorithmic novelty or a publishable result.
