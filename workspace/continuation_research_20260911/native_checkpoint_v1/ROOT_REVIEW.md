# Root pre-invocation review

11 September 2026. Scope: local-only source bookkeeping, structural scan and
one frozen native192 host carry qualification. No VM/SDK/compiler invocation.

Root read the complete projected core and Kahan model, prior reduction result,
new host decoder/carry/qualifier, and the exact integer arithmetic primitives.
An independent reviewer verified native compressed-row mapping, canonical
column/block order, five primitive Kahan operations, final-sum-only semantics,
and independent canonical row traversal. No algorithmic/row-map blocker remains.

Before the first actual replay, review caught and corrected a transcription
error in the new source archive hash. The original archive and old evidence were
unchanged; no failed actual fixture replay was launched. The corrected pin has a
dedicated test. Candidate and oracle states are now persisted before comparisons;
the first mismatch is recorded on failure. The inner between-vector check is
only cooperative; actual invocation uses the previously reviewed local_once.py
with a60-second outer child wall/CPU cap and bounded kill/reap, no retries.

Nine tiny synthetic groups pass after final changes (host/tests-v2, one child,
exit0,0.3073804wall/0.28125CPU seconds). Earlier eight-group PASS is retained.
Tests distinguish correction-reset, reversed block order, incorrect final s+c,
compressed-row confusion, empty-block changes and nonfinite/underflow handling.

Frozen local invocation identities:

- carry_model.py: `f4db1c8cc59d416069a022fbb002a4cd47bac7e4efa5973e77fe444643973d24`
- qualify_carry.py: `573c53e6fbd2d8beef41c44400e136049132a1140d0c3cf02679559eada121ec`
- PLAN.md: `d1f9cee9825e76948eb82085c4f3a45615a533b2d5245def6742363ed190a83c`
- Integer oracle: `9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574`

Invoke qualify_carry.py once in fresh host/evidence-v1 under host/launch-v1.
Exactly3 candidate and3 independent audit H applications use the preserved
s/t/q vectors; zero solves, references, MD, native runtimes or performance
comparisons. Full checkpoint arithmetic, data movement and native fit remain
unqualified even if all host states match.
