# Sufficient mathematical certificate

This proof concerns the existing scalar Neumaier sequence under **separate,
correctly rounded IEEE binary32 multiplication, addition and subtraction**.
It is not a statement about emitted CSL instructions. Neither contraction nor
reassociation is admitted. It does not authorize removal of current checks.

## Lower bound through an exact lattice

For a nonzero normal binary32 value with unbiased exponent E, its exact value
is an integer multiple of 2^(E-23). Let EH be the smallest such coefficient
exponent. For every admitted input, x=0 or 2^EX <= |x| <= 2^32. Then every exact
product H*x is an integer multiple of delta=2^(EH+EX-46). EX is chosen so that
delta >= 2^-126, and EX itself is at least -126.

Finite round-to-nearest binary32 preserves this lattice. If the exact integer
multiple has at most 24 significant bits it is already representable; otherwise
the local binary32 spacing is a power-of-two multiple of delta. Exact sums and
differences of lattice values remain on the lattice. Consequently each rounded
nonzero result is at least delta in magnitude, including cancellations in the
Neumaier correction. Zero of either sign is allowed; signed-zero equivalence
is not asserted by this magnitude certificate.

This argument establishes normal-or-zero status before applying the normal
relative-rounding bound. A magnitude upper bound alone would not establish it.

## Upper bounds for every operation

Let u=2^-24 and Q=2^-126. For any nonnegative exact-argument upper bound z, define

    R(z) = Q * ceil((1+u)*z/Q).

The implementation evaluates this with exact rational/integer arithmetic.
It rejects unless both z and R(z) are at most the exact binary32 maximum finite
value `(2^24-1)*2^104`. Thus no overflow is presumed away. R(z) is a conservative
bound on the rounded magnitude; its ceiling is only analysis bookkeeping.

Let M be the maximum coefficient magnitude, P=R(M*2^32), and S=C=0 initially.
For every term, the checker evaluates both possible correction branches:

    U = R(S + P)
    DL = R(S + U);  EL = R(DL + P)
    DR = R(P + U);  ER = R(DR + S)
    Cnext = R(C + max(EL, ER))
    Final = R(U + Cnext)
    Snext = U

Triangle inequalities bound all operands regardless of signs or branch choice.
The proof does not assume that the magnitude branch limits cancellation.
Products, updated sums, both subtraction branches, both delta additions,
correction updates, and the final addition are all checked. Evaluating this for
the longest actual row and largest actual coefficient bounds every shorter row,
because the recurrence is nonnegative and monotone. It is deliberately loose.
The saved step table exposes every exact rational bound for independent replay.

## Binding and limitations

The run checks frozen source/archive hashes, all 4,000 source initializer
objects, and all 1,259,670 active coefficient words/coordinates against original
H32 under the geometric permutation. Padding is not used to determine EH.
q55/q48 are checked as source input words only; no matrix-vector product or
solver is executed and no numerical result is read.

A future executor must explicitly reject out-of-domain inputs on every H call
before row arithmetic and propagate failure through consensus. It also needs
an authenticated immutable-matrix/exact-copy input contract and stable dynamic
values throughout evaluation. Transient arithmetic or memory faults are not
covered by this induction. This must not be presented as identical detection
to checking every arithmetic result under arbitrary dynamic faults.

Deleting result checks can change compiler optimization opportunities. The
current retained natural-CSL evidence does not prove separate rounding for a
new unguarded binary. A compiler/instruction-level argument, or a separately
justified mechanism preserving the required sequence, remains a blocker.
Passing today's two inputs would not resolve that general compiler obligation.

The existing SDK fixture already contains fixed-input product-grid reasoning.
This work extends its mathematical idea to a prospective dynamic domain and
the Neumaier correction intermediates; no algorithmic novelty is claimed.
