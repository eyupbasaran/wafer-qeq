# Fixed sparse factor certificate screen

This prospective local screen asks whether the frozen FSAI factor can replace
the dense inverse in a sufficient-condition certificate on the two already
exposed matrices. It is not a new solver, a native experiment, a parameter
search or a performance claim. Use exactly the existing first-frame G and
its permutation, without rebuilding, damping or changing sparsity.

## Mathematical condition

Let Hp be the original represented symmetric H in factor order. G must be
lower triangular with nonzero diagonal. Define B=G Hp G transpose. If
delta=norm_inf(I-B)<1, symmetry implies lambda_min(B)>=1-delta and therefore
H is positive definite with lambda_min(H)>=a=(1-delta)/(norm_1(G) norm_inf(G)).
The norm condition is sufficient, not necessary: failure does not establish
indefiniteness, FSAI divergence or impossibility of all sparse certificates.

For x=q-t, s=sum(x), r=P(Hx+chi), the neutral exact QEq solution qstar obeys
norm_inf(x-qstar)<=C norm_2(r)+z abs(s), where
C=1/a and z=1/n+norm_2(P H 1)/(n a).
This follows by decomposing x-qstar=s/n 1+v, with v neutral, and bounding
the inverse of P H P restricted to that subspace. Add norm_inf(t) to obtain
the upper bound for q-qstar. These conservative constants need not be as
tight as the preceding dense-inverse row bounds.

## Rounded product enclosure

Compute Ahat=fl(G Hp), Bhat=fl(Ahat G transpose) with classical binary64
dot products, no reduced-precision or Strassen kernels. Use u=2^-53 and
gamma=2*n*u/(1-2*n*u), evaluated as an exact fraction. This conservative
gamma accommodates up to 2*n multiplication/addition roundings per dot.
Under the stated no-overflow/no-underflow assumptions,
norm_inf(Bhat-B)<=gamma*(norm_inf(G)*norm_inf(Hp)+norm_inf(Ahat))*norm_1(G).
All norms on the right and norm_inf(I-Bhat) are summed from exact stored
binary64 values as rational numbers. The diagonal subtraction is exact
rational subtraction, not floating-point subtraction. Thus delta is enclosed
by max(0,delta_hat-error) and delta_hat+error.

We explicitly check finite inputs/results and dyadic exponent ranges to
exclude underflow in the dot operations under the classical arithmetic model.
Absolute-sum bounds exclude overflow. This is not formal verification of the
library or CPU. The error model and its assumptions are established, not new;
see Theorem 2.1 of [Rump 2010](https://www.tuhh.de/ti3/rump/intlab/ActaNumerica2010.pdf).

## Fixed branches and evidence

Primary condition: delta_upper<1 on BOTH matrices. If delta_lower>=1 for a
matrix, preserve a negative result and do not tune parameters or compute
powers. If the interval crosses one, report indeterminate, not failure of H.
Only for a passing matrix, derive C,z with upward rational norm bounds and
re-evaluate the 150 already saved FSAI states available across both systems
and methods. No correction update or new trajectory is generated. Counts
are reported for the actual subset visited. A passing norm condition alone
does not establish that the constants accept endpoints or are economic.

Preserve full exact row-norm summaries and hashes of the transient products,
plus the maximal-defect row. A separate implementation independently computes
that entire row of G Hp G transpose using Python integer dot products, checks
it lies in the enclosure, and obtains an exact lower witness. This is row
coverage only, not an independent exact recomputation of the full product.
For any pass, the full bound remains conditional on the reviewed rounding
model, not promoted into an independently exact full-matrix audit.

Use the pinned input manifest
`d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589`
from `charge_check_correction_20260930_v1/inputs-v1` and the frozen certified
state manifest `6aa943c6674ba8df41119ed4993eb51223c9cacd27debe1646f68e4b3e57ec8a`.
Do not load the saved dense inverse or reference charges. Saving two dense
transient products still costs O(n^2) memory, even though G is sparse; report
their actual bytes and do not call this a native-memory solution.

Two local children (screen, independent row audit), each capped at 180 wall
and CPU seconds, single numerical thread, no automatic retry. Account input,
products, exact norm work, output serialization and previous factor setup.
No host-speed advantage is inferred from unmatched historical timings.
Root solo under authority ending 2026-09-30 05:00 UTC; no remote science.
