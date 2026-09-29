# Range-level bitmap validation review

26 September 2026. Independent host-only review. No kernel modification, SDK,
compiler, simulator, SSH or VM operation was performed by this review.

## Recommendation

The proposed bitmap transformation preserves successful store acceptance under
the conditions below. It is suitable for a new explicitly prevalidated executor
candidate. It is not evidence of native correctness, compiled fit or speedup.

Use `range_helpers.csl` as the reviewed algorithm, not a compiler-qualified
module. `range_model.py` and `test_ranges.py` are independent host tests of its
range arithmetic and acceptance conditions. The parent must inspect the actual
candidate integration before compilation or launch.

## Algorithm and necessary conditions

For the half-open interval `[start, start + count)`, process at most five bitmap
words when `count <= 120`. At each word, take `min(left, 32 - offset)` bits.
When take is 32, use `0xffffffff`; otherwise form `(1u32 << take) - 1`, then shift
by offset. Thus no evaluated shift is 32. Check every segment for overlap before
modifying either data or bitmap. After the existing synchronous `copy_run`, OR
the same masks and increment `status[28]` once by count.

Required integration conditions:

- Keep all existing positive-count, maximum-count, source, destination and
  descriptor-offset bounds. Check `count <= VECTOR_SIZE` before evaluating
  `VECTOR_SIZE - count`.
- An `is_store` destination is specifically `compact_bits`, with
  `destination_base == 0` and `destination_words == VECTOR_SIZE`. The latter two
  guards alone do not prove pointer identity; inspect all store call sites.
- `copy_run` remains synchronous. No other bitmap or destination writer may
  interleave range preflight, payload copy and bitmap commit.
- Reset bitmap and store count once per H, retain sticky errors, and retain the
  complete compact coverage and regularity scan before local row computation.
- Keep packet headers, stage/copy counts, source/destination bounds, numerical
  regularity checks inside Neumaier, final all-owner agreement, and all 6,000
  output checks unchanged.

## Why success acceptance is preserved

Each segment mask contains exactly the corresponding interval bits. Disjoint
segment masks cover the complete interval once, so a zero bitmap intersection
is equivalent to checking every destination bit separately. A collision in a
later segment leaves the complete range unchanged. After the synchronous copy,
OR commits precisely those bits and adding count gives the same successful
store total as one increment per element. Tail bits outside `VECTOR_SIZE` are
never set.

With no overwrites and stable memory, each successfully received element remains
in its final slot until the complete scan. An invalid element is therefore still
rejected before that PE computes rows when its regularity check moves from copy
time to the final scan. Missing coverage is rejected independently by the bitmap
and total count. Repeated writes produce a sticky error and cannot repair an
earlier invalid payload. These arguments concern terminal acceptance; they do
not make the two execution traces identical.

## Explicit fault-model differences

The new path can copy and forward NaN, infinity or subnormal payloads before
rejecting them. Error timing, error count, partial output/bitmap state and which
downstream PEs encounter the bad value can differ. It does not retain debug
first-failure behavior or identical transient-memory-fault detection. A transient
bad source observation that later changes is outside the stable-memory argument.

Offline proof replacing runtime CSR/descriptor reconstruction also excludes
arbitrary post-admission mutation or memory corruption of those arrays. It must
be an explicit new production fault model, matched across both arms. Runtime
prefix readbacks do not prove unchanged unread tails. Full initialized ELF and
fixture proofs remain mandatory; no metadata or matrix uploads/stores are
permitted. The bounded copy safety argument depends on those authenticated
metadata and serialized-writer assumptions, not only on numerical test outputs.

## Observed host test results

One bounded process completed in 4.965 wall seconds (4.859 CPU seconds), exit 0.
Nine tests passed:

- 475,345 legal ranges: every start/count for sizes 1 through 65, 681 and 3,000,
  with descriptor length capped at 120; each compared against a per-bit oracle.
- 583,680 overlap/disjoint cases: all 32 starting offsets, lengths 1 through 120,
  and every potential single occupied bit in a 152-bit buffer.
- 720 boundary input cases, including invalid ranges, partial last words and
  the u16 upper boundary.
- Overlap in a later segment, repeated writes, adjacent full coverage, and
  omission of each of 97 positions.
- Positive/negative zero, normal endpoints, infinities, NaNs and subnormals;
  deferred failure at each of 65 payload positions, with overwrite rejection.
- 4,000 deterministic serialized copy histories comparing old/new terminal
  acceptance; accepted payload, bitmap and count remain identical.
- Actual frozen store descriptors for all 1,000 owners: exactly 523,380 compact
  words covered by 76,250 descriptors, requiring 89,866 bitmap segments per pass.

The last count is an implementation opportunity, not a native cycle estimate:
two passes use 179,732 segment iterations instead of 1,046,760 per-word bitmap
iterations, and successful count updates fall from 523,380 to 76,250 per H across
all owners. Segment-mask arithmetic itself costs instructions; small runs may
benefit less. The final 523,380-word compact scan and all row arithmetic remain.

## Evidence identities

- `range_helpers.csl` SHA-256:
  `8d3adcfd40ab9f405cc5b7ca4c79b3a89135165fa69b73150666c1a19a941e41`
- `range_model.py` SHA-256:
  `afeabfe420ee6b6c38b31892f7fcd89d53a87e8b9c3da17dcf77588beb246f2c`
- `test_ranges.py` SHA-256:
  `379f930e54033a9ea68413785f4c6fa14aebcf46e074d95a979a3382ef6804df`
- `tests-capture-v1/result.json` SHA-256:
  `41bcbf355a553e56eb9f79f961491f0e48d2a2328fd0639638cfe4717a65f3a6`

Raw stdout/stderr, launch intent and bounded-process result are retained in
`tests-capture-v1`. The test pins and reads the original initialization archive;
it does not alter it or rerun the scientific computation.
