# Future separated-vector reset test

Recommendation: `q55` followed by its exact sign-negation is a useful
**complementary arbitrary-input lifecycle test** for this frozen matrix. It is
not a replacement for today's q55/q48 workload, a QEq endpoint experiment, or a
performance/publication result. No new fixture or remote experiment was created.

## Local evidence

`analysis-v1.json` binds the original frame-997 CSR matrix (3,000 rows,
1,259,670 coefficients), current input archive and local exact oracle by SHA-256.
`analyze.py` decodes FP32 words into signed odd integers times powers of two and
independently evaluates every original CSR row for both signs. All 6,000 exact
row checks pass in 2.82 seconds wall time. Six small unit tests pass, including
exact-zero and near-zero counterexamples to unconditional epoch separation.

Let `S_i = (H q55)_i`, `A_i = sum_j |H_ij q55_j|`, and
`B_i = 117/(2^24-117) * A_i`. Exact sign-negation gives `H(-q55) = -H(q55)` and
the same `A_i` and `B_i`. These identities were recomputed from the actual
matrix and both input signs; the positive results also match the frozen oracle.

The two acceptance intervals are `[S_i-B_i, S_i+B_i]` and
`[-S_i-B_i, -S_i+B_i]`. They are strictly disjoint exactly when `|S_i| > B_i`.
Disjointness proves that **any output accepted for one sign cannot be accepted
for the opposite sign**, not merely that a rounded exact reference fails when
swapped. One such row suffices to reject whole-epoch swap/reuse under the
all-output acceptance gate.

| Exact local check | Result |
| --- | ---: |
| Rows with strictly disjoint sign-pair intervals | 3,000 / 3,000 |
| Minimum `|S_i| / B_i` | 1,602.3353, original row 1928 |
| Maximum `|S_i| / B_i` | 4,400.1403 |
| Exact-zero or non-separated rows in this matrix/vector | 0 |
| Rounded correct output words accepted | 6,000 / 6,000 |
| Rows rejecting synthetic whole-output swap/reuse | 3,000 / 3,000 |
| Current q55/q48 rows with disjoint intervals | 0 / 3,000 |

This does not assume that every possible row separates. The unit tests include
an exactly cancelling row and a nonzero row with `S=2^-24` and an absolute-product
sum near 2; neither separates at gamma117. Their sign changes alone would not
identify an epoch. The strong separation above is specific to these actual
3,000 rows and q55.

## FP32 handling and scope

Negation flips the FP32 sign bit and canonicalizes either zero sign to +0,
matching current input handling. The actual q55 contains no zero or negative-zero
words. All proposed inputs remain finite normal values; magnitudes are unchanged.
The minimum exact product grid is `2^-99`, safely above the subnormal boundary.
The enlarged absolute-product bound remains strictly below FP32 maximum finite
on every row. Correct synthetic rounded positive/negative references pass the
same gamma117 quality rule.

A copied first output would fail the second sign's bound. Simple unreset
accumulation producing approximately zero would also fail here. Passing this
future test would still provide only one stronger lifecycle observation. It
would not prove arbitrary-input repeated-call correctness, expose every possible
state bug, or independently certify the native arithmetic implementation.
Source sequencing, exact input/transpose histories, counters, clocks and actual
execution custody remain mandatory.

Negated q55 is an operator input, not a claim about a physically meaningful QEq
charge solution or a real adjacent solver iterate. Both this diagnostic and the
unchanged q55/q48 workload serve different purposes. Today's close-iterate test
keeps its frozen numerical gate and explicitly does not establish numerical
epoch identity.

## Required future bindings

The current runtime protocol rejects changed fixtures. A later operation would
need, prospectively and in a fresh namespace:

1. A new input archive containing q55 and canonical -q55, mapped from original
   index space to the same seed-0 ownership. New manifest/oracle identities,
   all-6,000 independent dyadic checks and normal/overflow certificates must be
   bound. The analysis JSON here is not such an executable fixture.
2. A new harness/contract/audit binding to those exact input and oracle hashes.
   The current driver, contract, `FREEZE.json` and admission remain untouched.
   Both epoch histories, 14 collective counts, two native calls, prefixes and
   clock scopes stay required; the quality rule itself need not change.
3. An explicit reviewed source/compiled-build reuse proof, if compilation is to
   be avoided: identical CSL and all helper/initializer bytes, identical compiler
   parameters, complete compiled inventory and initialized-ELF proof. Runtime
   inputs are host-supplied, so input substitution need not alter kernel code,
   but this is not permission to assume byte equivalence.
4. A fresh admission/custody policy explicitly joining the new fixture to that
   authenticated reused build (or a fresh compile). The old candidate manifest
   binds the old fixture and cannot be relabelled as a new compile receipt.
   New controller/harness pins, complete runtime package and new actual receipt
   and ACK would be necessary.

Nothing in this feasibility result authorizes or launches that future operation.
