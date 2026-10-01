# Conditional correctness of the neutrality decision

The proposition concerns the exact real values represented by a finite FP32
input vector, not the physical accuracy of its QEq charges or the residual of
the equation. Assume correctly rounded IEEE binary64 addition/scaling and
correct nextafter operations with no reassociation. The implementation qualifies
these assumptions through tests but is not formally verified machine code.

Each FP32 value converts exactly to FP64. The exact leaf value therefore lies
in its initial degenerate interval. If child intervals enclose their exact
subtree sums, adding their lower endpoints is a lower bound on the exact sum
of the children; its rounded FP64 value may move above the exact endpoint sum
by at most the adjacent rounding gap. Moving one representable value downward
encloses it. The upper construction is symmetric. Induction proves enclosure
at every tree node. The same argument applies to exact absolute leaf values.

On this finite domain, padded length is at most 4096 and all original values
have magnitude less than 2^128. Exact absolute subtree sums are below 2^140;
12 outward-rounded tree levels are far from FP64 overflow. Subnormal FP32
inputs are at least 2^-149 and exactly representable as normal FP64 values.
Outward errors around cancellation/zero can be FP64 subnormals; preserving
them is part of the arithmetic assumption. The zero-vector shortcut is exact.

The root transformation encloses abs(S), and downward/upward scaled L1 bounds
enclose u L1 with u=2^-24. Thus abs-upper <= scaled-L1-lower implies the exact
acceptance inequality. Conversely abs-lower > scaled-L1-upper implies exact
rejection. Both use strictness consistent with the inclusive original bound.
If neither implication holds, no rounded decision is trusted.

For fallback, every finite FP32 value is an integer multiple of 2^-149. For
exponent field e=0, its magnitude in these units is the fraction field m. For
e>0 it is (2^23+m)*2^(e-1). Integer signed sum S and integer absolute sum L
therefore represent the exact totals with a common scale. Python integers do
not overflow; comparing 2^24*abs(S) <= L exactly decides neutrality. A maximal
FP32 magnitude requires 277 unsigned bits in these units. At n<=3000, L needs
at most 289 bits and the shifted absolute sum at most 313 bits. This is a
storage bound, not a implemented fixed-limb or native-WSE cost result.

The proof and branch audit support a host predicate within this stated domain
and arithmetic model. They do not establish compiler portability, parallel
communication costs, solver performance, physical charge accuracy or novelty.
Adaptive exact predicates and exact superaccumulator sums are established prior
work; see the preceding reduction diagnostic's RELATED_WORK.md.
