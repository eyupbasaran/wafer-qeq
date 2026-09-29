# Streaming implementation of the fixed padded pair tree

This source-only preview derives from pairwise_exact_full_source_v1/review-v1,
manifest2b4315a876c61632ec2136fded588a2bd27fe4b8cf59a6d66b32d24fd1aec48b.
The parent already uses online1e-6. This preview makes no further policy change:
naive Hp, P2 recurrence, exact gather, period16, update/H caps and offline
residual/charge1e-6 plus neutrality2^-24 are unchanged.

The512-word checkpoint scratch becomes a10-word FP32 stack (40 payload bytes).
The reusable stack holds completed adjacent subtrees of sizes1,2,...,512.
Ascending CSR products are individually rounded by the unchanged fp_mul helper.
For leaf j, each trailing one in j indicates an earlier stored left subtree.
The carry combines that left subtree with its incoming right subtree through
the unchanged fp_add helper, then occupies the first empty level. After all real
terms, the algorithm feeds exactly the parent's positive-zero padding to the next
power of two. The surviving root occupies level log2(leaves), at most9.

Inductively, every stored node is the canonical adjacent subtree ending at the
last processed leaf. Each carry combines equal-size adjacent children in the same
left/right orientation. Padding to a power of two therefore produces the identical
root expression, including every explicit zero leaf. Intermediate node evaluation
order changes, but no node's operands or FP32 operation changes for valid inputs.
The empty-row convention is one positive-zero leaf, matching the parent.

First-stage tests compare every length0..512 using distinct symbolic leaf tokens
and cancellation-heavy FP32 arrays against the retained512-word model. Additional
tests cover signed zeros, powers/nonpowers, multiplication-rounding separation,
mixed magnitudes, repeated scratch reuse, invalid inputs/intermediates, and the
eight frozen microprobe cases (including two real q55 row/block snippets).
These are small operator-level host tests, not a production matrix or solver run.

The source changes only the Hq function and scratch declaration/comment. All
other functions, matrix/layout inventory, mode guards and solver arithmetic stay
byte-identical. Each row checks terms<=512 before processing; every stack access
is bounded, the ten entries reset per row, products/adds retain their regularity
checks, and successful row/term counters are unchanged. With invalid arithmetic,
checks may occur in a different order. Identical invalid-path counters are not
claimed; existing error state still prevents a successful numerical qualification.

The payload reduction is2008 bytes relative to the512-word preview, or40 new
payload bytes relative to the selective-Neumaier source. Stack temporaries,
instructions, code/alignment and fit remain unmeasured. Binary-carry control may
cost more scalar work than a level-wise array reduction. No speed prediction,
native equivalence or novelty is claimed; this is a standard lower-memory
implementation of the same prescribed tree. No complete candidate, controller,
compiler, simulator, production solve or network action is produced here.
