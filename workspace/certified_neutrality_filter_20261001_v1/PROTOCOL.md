# Fixed interval filter qualification protocol

The domain is a nonempty one-dimensional contiguous FP32 array with at most
3000 entries. Nonfinite values and out-of-domain shape/dtype/length are refused.
The exact predicate is abs(sum(q))*2^24 <= sum(abs(q)); all-zero vectors pass.
No candidate, threshold or selection rule may change after input freeze.

## Arithmetic

Convert each FP32 value exactly to FP64, pad to the next power of two with +0,
and initialize lower and upper endpoints identically. For each pair of child
intervals, lower=nextafter(fl64(lower_left+lower_right),-infinity) and
upper=nextafter(fl64(upper_left+upper_right),+infinity). All additions are
separate NumPy FP64 operations. Repeat the same tree on absolute values.

At the root, clamp L1 lower to zero. The absolute-sum lower bound is zero if
the signed interval crosses zero, otherwise the smaller absolute endpoint;
the upper bound is the larger absolute endpoint. Scale both L1 bounds by
2^-24 with FP64 ldexp, then expand lower downward and upper upward once more
with nextafter, clamping lower to zero. Accept fast only if abs upper <=
scaled L1 lower. Reject fast only if abs lower > scaled L1 upper. Otherwise
decode every input FP32 bit pattern into integer units of 2^-149 and compare
exact sums. The all-zero branch is a separate exact decision before the tree.

No ratio division, projected charge, approximate reference or old gate result
is used by the candidate. Record fast accept, fast reject, exact fallback and
zero separately. Save all tree nodes, root bounds, exact fallback totals when
used and unchanged q bytes. Record branch timings as bookkeeping, not a solver
speedup comparison. FP64 interval correctness assumes standard nearest-even
arithmetic with gradual underflow and functioning adjacent-value operations.

## Development and prospective populations

First use the 18 prior synthetic vectors, explicit out-of-domain/nonfinite
tests and deterministic small arithmetic tests to qualify the implementation.
Then freeze source hashes and the synthetic generator before generating new
policy outcomes. The prospective synthetic population is exactly 640 vectors:
five families, sixteen prescribed lengths and eight variants. The families
are arbitrary finite FP32 bits, shuffled cancellation pairs, nonnegative wide
range, signed subnormal values, and power-of-two-scaled boundary constructions.
The lengths are 1,2,3,4,7,8,15,16,31,32,105,257,960,1024,2999,3000. Boundary
constructions use a predeclared zero/positive-minsub/negative-minsub fourth
coordinate and zero padding; they are intentionally difficult and not chemistry.

Use the fixed seed 202610010601, with no outcome-dependent fixture selection.
The generator and complete produced bit patterns are preserved. This is new
synthetic evaluation, not a random chemical sample or proof by testing.

All 420 parent real vectors are an additional exposed regression population,
using the exact same frozen identities as the reduction diagnostic. Retain
the 171-unique-vector limitation and the absence of real exact-negative cases.
Report synthetic and real results separately, all family/case counts and every
failure. No dropping, retrying, best-policy selection or historical reclassification.

## Independent audit

A separate checker must read each saved q and all tree nodes. It reconstructs
every FP64 rounded node from Fraction addition and scalar adjacent-value
operations, checks enclosure of each exact subtree sum, and validates the root
bounds against exact rationals. It verifies both fast-path implications and
the fallback decision using Fraction, not the production integer decoder.
Qualification also tests deliberately corrupted bounds and decisions to ensure
the auditor refuses them. A full census checker joins every worker/audit record.

## Finite execution bounds

Run eight real-vector and eight synthetic shards, then sixteen separate audits.
Each process has a 150-second internal budget and a 180-second external
supervisor, no automatic retry, 128 MiB output cap and 8 GiB free-disk floor.
Total admitted bound is 7800 seconds including qualification, all 32 shard
bounds, packaging, private GitHub preservation and a 600-second closure reserve.
Admit only before 09:00 UTC minus that bound. No new science after 09:00 UTC.
The existing VM remains idle, running and shutdown-unarmed during the window.
