# Exactness argument and scope

For a finite FP32 normal value with biased exponent e, its magnitude is an integer of at most24 bits times 2^(e-150). A subnormal is an integer of at most23 bits times 2^-149. Ignore signed zeros when computing exponent extrema; their arithmetic contribution is zero.

For nonzero exponent extrema m,M and k=max(m-1,0), every input is an integer multiple of u=2^(k-149). Each integer magnitude is strictly less than2^(23+M-k). With c=ceil(log2(n)), the sum of all integer magnitudes is strictly less than2^B, B=23+M-k+c. If B<=53, the absolute magnitude of every intermediate sum in any ordinary reduction tree that uses each input once is below2^53 in these integer units. Every such scaled integer is exactly representable by binary64. Induction over additions proves that any such summation order yields the exact signed sum and exact L1. FP32's exponent range, n<=3000 and u>=2^-149 rule out binary64 overflow or underflow in these operations. Scaling the exact L1 by2^-24 remains exact and normal for nonzero L1. Comparing abs(s) <= ldexp(L1,-24) therefore decides the original rational predicate exactly.

The bound is sufficient, not necessary. A wide-span vector can still sum exactly, but this fast path makes no claim there: it dispatches to the preserved interval/exact-integer implementation. Guard failure is not numerical failure or a rejected charge. Zero is handled exactly; nonfinite and invalid domains are refused.

The checker does not use the candidate's bit-field arithmetic to derive its bound. It reconstructs exponent limits using scalar frexp, confirms every q is on the stated lattice, bounds the exact rational L1 in integer units, and compares all returned totals with independent Fraction sums. Its fallback check includes every original interval tree node. Deliberately incorrect decisions, guard fields and totals must be rejected before real-corpus execution.

## Prior art and assumptions

This is an application of ordinary exact-representability and wider-accumulator arguments, not a novelty claim. NumPy documents the FP64 accumulator choice and partial pairwise reduction; the proof does not depend on one pairwise grouping, but does assume a normal additive reduction using each input once and conforming binary64 operations. The runtime/version is recorded and all evaluated totals are checked independently.

- [NumPy sum documentation](https://numpy.org/doc/stable/reference/generated/numpy.sum.html): dtype controls the accumulator; reduction grouping may vary. That documentation does not itself guarantee exact summation for unrestricted input.
- [Demmel and Hida, Accurate Floating Point Summation](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2002/5662.html): prior work on summing narrower values in a wider accumulator.
- [Ahrens, Demmel and Nguyen, Efficient Reproducible Floating Point Summation and BLAS](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html): broader reproducible-summation context; this implementation is not their algorithm.

This proof addresses represented FP32 charge neutrality only. It says nothing new about molecular physics, solver convergence, exact original real-valued charges, best-method application latency or wafer-scale implementation.
