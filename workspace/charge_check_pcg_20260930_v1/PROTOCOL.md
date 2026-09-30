# Projected CG correction controls

This prospective local follow-up tests whether the preceding stationary FSAI
result survives a stronger correction control. It uses all fifteen identical
vectors, two identical exposed matrices and frozen preconditioners from
`charge_check_correction_20260930_v1`. No new native solve occurs. No reference
charge vector, true error label or dense inverse is supplied to the candidate.
The input manifest SHA256 is
`d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589`.
The frozen predecessor manifest SHA256 is
`e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092`.

## Fixed algorithms

Run exactly four projected preconditioned CG correction updates, recording
steps 0 through 4, with two controls M: original Jacobi diagonal and frozen
G transpose G. Use FP64 host arithmetic with original FP32 coefficients.
Initially t is the uniform vector sum(q)/n. The first residual is
`r=P(H(q-t)+chi)`. Precondition using `z=P(Mr)`, direction p=z on step zero,
then p=z+beta*p with beta=(r dot z)/(old r dot old z). Form Ap=P(Hp),
alpha=(r dot z)/(p dot Ap), update t+=alpha*p and r-=alpha*Ap.
Do not replace the recursive residual with the diagnostic true residual.
At each checkpoint independently form `P(H(q-t)+chi)` and the same provisional
bound as the predecessor. This additional H is charged. Require all values
finite and positive CG curvature; fail closed on breakdown, with no retries,
damping sweep or fallback algorithm.

## Comparison and decision rule

The primary equal-H-budget checkpoint is PCG step 2 (five H products), compared
with stationary step 4 (five H products). Also report all fixed checkpoints,
including PCG steps 3 and 4 as explicitly higher-cost observations, not primary
successes. The unchanged provisional charge threshold is 1e-6. Report separately
whether each arm accepts every one of the seven real endpoints and none of
the eight constructed stress vectors. Never classify these repeated records
as fifteen independent physical systems.

Count every H, factor or diagonal product, SUM or dot reduction, MAX, square
root, scalar division and permutation gather. Account for uniform-neutrality
initialization. Compare total work, not iteration count alone. The historical
factor and inverse costs are inherited, not free, and are not a contemporaneous
timing benchmark. The constants and arithmetic remain uncertified; all results
are provisional and imply neither a native speedup nor publication readiness.

## Boundaries and verification

One candidate child and one independently implemented audit child, each capped
at 180 seconds wall/CPU. Save t, true residual, recursive residual, direction,
preconditioned vector, Ap, alpha and beta. The audit uses scalar fsum sparse
products, recomputes transitions and every operation count, then reads saved
reference charges only for post-run classification. Preserve any failure.
Root works locally and solo. Authority ends 2026-09-30 05:00 UTC; this protocol
does not admit remote science or extend the window.
