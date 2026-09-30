# Represented QEq charge enclosure experiment

This prospective local experiment replaces estimated inverse constants by
verified upper bounds for the exact represented KKT operator. It then encloses
charge errors of all fifteen fixed vectors using their previously saved FSAI
corrections. It does not change the native solver, matrices, thresholds,
correction trajectories or previous results. Both matrices are exposed data.

## Mathematical certificate

Let K=[H,1;1 transpose,0]. Fix D=2^32. Quantize an arbitrary approximate inverse
to R=Rint/D and K to K0=Kint/D. Preserve the original H exactly: use a rational
upper bound deltaK on the infinity norm of K-K0, not a modified operator.
Compute the integer residual Eint=D^2 I-Kint Rint exactly. Then

`epsilon = norm_inf(Eint)/D^2 + deltaK*norm_inf(R)`.

If epsilon<1, K is nonsingular. With E=I-KR, K inverse equals
R(I-E) inverse. The difference from R in each of its first n rows has row-one
norm at most `d= max_first_n_row_one_norm(R)*epsilon/(1-epsilon)`.
Thus valid scalar upper bounds are

`C = max_row_two_norm(R[:n,:n]) + d`
and `zmax = max_abs(R[:n,n]) + d`.

The row-two norm is rounded upward with integer square root, never a floating
norm. All subsequent certificate calculations use Python integers and exact
rationals. Nonsingularity alone does not prove energy convexity; the certified
target is the unique neutral KKT solution of the represented matrix.

For a saved q and correction t, compute x=q-t exactly from their stored binary
representations, r=P(Hx+chi) exactly, and s=sum(x) exactly. The maximum error
relative to that exact KKT charge solution lies in

`[max(0,max_abs(t)-rem), max_abs(t)+rem]`,
where `rem=C*upper_norm2(r)+zmax*abs(s)`.

Here P subtracts the exact arithmetic mean. For integer residual numerators,
use an upward integer square root. Compare rational bounds with 1/1000000,
not a rounded decimal. No reference charge vector enters this certificate.
The lower bound can establish a charge violation; a large upper bound alone
does not establish a violation.

## Exact matrix product implementation assumptions

Kint and Rint must fit two sign-magnitude base-2^20 digits. Multiply the four
digit pairs with binary64 matrix multiplication. Every integer product and
every partial sum has magnitude below `m*(2^20-1)^2 < 2^53`, where m=n+1.
Therefore classical correctly implemented IEEE binary64 dot products, in any
association or with FMA, are exact here. Reduced-precision products, Strassen
transforms or nonconforming arithmetic are outside this proof. Record the
NumPy/SciPy/BLAS environment and check digit bounds before every product.

Recombine digits using Python arbitrary-precision integers and subtract D^2
on the diagonal. Require every resulting Eint entry to fit int64 only after
exact recombination. Save a full row-major residual digest and every exact
row sum, not a norm obtained in floating point. Test both signs, cancellation,
large digits, zero products, dimensions and exact upper-bound rejection.
This is a computer-assisted certificate under explicit arithmetic/software
assumptions, not formal verification of the BLAS binary or physical hardware.

## Fixed experiment and gates

Use only H and chi from the pinned predecessor checker inputs. Build R once
with a general dense binary64 LU solve, then quantize it to denominator D.
Do not retry with a different precision, scale, inverse solver or parameter.
The arbitrary quality of the approximate inverse is not assumed in the proof.
Stop if a range condition fails or epsilon>=1.

An independent implementation must recompute the exact residual with base
2^19 digits and different row blocking, compare all exact row sums and the
full residual digest, check selected entries by plain integer dot products,
and recompute rational constants. It must not import the candidate's helper.
Unit tests compare with exact rational inverses on small analytic systems and
must include fail-closed singular or invalid certificate examples.

Then process all 150 FSAI states: two methods (stationary and projected CG),
fifteen vectors and five saved checkpoints. No new correction is computed.
The primary result is whether all seven actual endpoints obtain a certified
upper bound <=1e-6 by their previously observed first passing checkpoints,
with no certified accept of a stress vector. Report certified lower-bound
violations separately. Do not use the known true-error labels to tune constants
or select states. Independent post-checks may access saved reference evidence.

Three separately capped local children: inverse/certificate construction and
unit tests, independent certificate audit, and exact saved-state checking.
Each cap is 300 seconds wall/CPU, total at most 15 minutes plus under 5 minutes
for local evidence inspection. This fits before 2026-09-30 05:00 UTC at the
01:30 UTC admission. No VM use, physical WSE, new agents, purchases or retries.
Record every dense factorization, digit product, coefficient product, memory
buffer and check time. This offline dense setup is not free or a native fit.

## Source identity and novelty limits

Predecessor stationary manifest:
`e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092`.
Predecessor CG manifest:
`21d2755e3c7baa67925df1641b12704ca1a51038da037e5c4938f99ce9f84971`.
Input manifest:
`d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589`.

Approximate-inverse defect verification and error correction are established
techniques. See [Rump 2010, Theorem 1.1](https://www.tuhh.de/ti3/rump/intlab/ActaNumerica2010.pdf)
and [Minamihata et al. 2013, Theorem 4.2](https://www.reliable-computing.org/reliable-computing-19-pp-127-141.pdf).
This document derives the row-norm enclosure used here; it does not claim a
new theorem or novel exact matrix multiplication. Success would strengthen
correctness evidence only. Novelty, generalization, cheaper alternatives,
full cost, native fit and publication readiness would still need evaluation.
