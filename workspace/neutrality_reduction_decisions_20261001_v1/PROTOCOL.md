# Unchanged vector reduction protocol

Freeze all 420 endpoint identities and these six policies before real-vector
measurements. Every policy receives the identical contiguous one-dimensional
FP32 array in stored coordinate order. The threshold is exactly 2^-24. No matrix,
H product, reference charge, recurrence, correction or VM science is required.

## Numerical policies

1. numpy32 uses np.sum(contiguous q, dtype=float32) and the same reduction of
   elementwise absolute values. Its internal tree is not assumed or reconstructed.
2. serial32 starts at positive zero and adds coordinates in increasing array index,
   rounding each addition to nearest-even FP32. This is index order, not magnitude
   sorting. The L1 reduction follows the same rule on absolute coordinates.
3. kahan32 starts s=c=+0. For each x, y=fl(x-c), t=fl(s+y),
   c=fl(fl(t-s)-y), s=t. Return s, not s-c. All four operations are separate FP32
   roundings; no reassociation or fusion. Apply independently to the L1 values.
4. pairwise32 pads on the right with positive zeros to the next power of two,
   combines adjacent pairs with one FP32 rounded addition, and repeats to one
   value. L1 uses the same tree. Empty vectors are excluded.
5. fsum64 uses Python math.fsum of exactly converted FP32 values and absolute
   values, then a separately rounded binary64 division. Its results are checked
   against exact rational totals rounded to binary64; it is not an exact predicate.
6. rational uses exact Fraction sums, absolute sums and the integer-equivalent
   comparison abs(S)*2^24 <= L1; it never rounds the ratio for its decision.

The four FP32 policies divide abs(S) by L1 with one FP32 rounding. All policies
define zero-L1 neutrality as true only for an all-zero vector. Nonfinite input or
any nonfinite intermediate is an INVALID rejection. No overflow infinity is
silently treated as a usable denominator. Absolute value clears signed zero.
Subnormals are preserved; qualification checks this implementation assumption.

## Independent verification

Production uses NumPy scalar operations and Fraction for its oracle. The auditor
decodes FP32 bit patterns into signed integers in units of 2^-149. It implements
nearest-even addition/subtraction and division using integer quotient/remainder
arithmetic, including signed zero and overflow. This independently reproduces
every serial, Kahan and tree result. It verifies binary64 sums and ratios using
exact integers/Fraction conversion. NumPy internal reduction is not independently
replayed: its sum, L1 and ratio must instead match the preserved historical gate
bitwise for every real vector, and its division is checked independently.

Qualification includes deterministic bit-pattern addition/division checks against
NumPy, explicit ties and overflow, plus named synthetic vectors. Nonfinite input
tests have no valid exact-neutrality oracle and are reported separately.

## Census and interpretation

Count TP, TN, false acceptance, false rejection and invalid results separately
against exact neutrality for every policy. Report real cases and synthetic
witnesses separately. If no real vector is exact-nonneutral, false-accept rate is
not estimable and must be null, not zero. Preserve all outcomes, per-case counts,
unique-vector counts and disagreement records. Repeated method endpoints sharing
q bytes are not independent physical samples. Historical residual/charge-error
evidence is retained without being recomputed or fed into the policies.

No reduction or solver speedup claim is planned. Single-pass wall/CPU measurements
are bookkeeping only, not a fair throughput comparison between Python and NumPy.

## Bounds and admission

Eight disjoint real-vector shards and eight audit shards are each supervised at
180 seconds, with a 150-second internal deadline, no retry and exclusive capture
names. Water is split into four five-frame shards; each other case has one
16-frame shard. The total admission is 4800 seconds for execution, auditing,
packaging, GitHub preservation and retrieval verification. Reserve 600 seconds
before 09:00 UTC for closure. Evidence is capped at 64 MiB per shard and available
disk must exceed 8 GiB. All work stays local apart from authorized private GitHub
publication and a separately bounded read-only VM status observation.
