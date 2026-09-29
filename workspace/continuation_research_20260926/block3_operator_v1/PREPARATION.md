# Three-word transfer grouping: prepared, uncompiled

This is a conditional follow-on to the running word-level dense/sparse pair.
The matrix, geometric ownership, two input vectors, arithmetic order, timing
bracket, checks and communication kernel are preserved. The kernel, layout and
collective library files are byte-identical to the sparse word-level control.
Compiled initializers and per-PE compact-buffer extents change.

Whenever a PE needs one word from another owner, this policy also requests the
other two words belonging to that owner. These are ownership blocks; they need
not correspond to water molecules. All 1,259,670 original matrix references
still resolve to the same global vector entries in the same order.

The host construction reduces copy descriptors from 139,830 to 96,109, while
raising total link words per H from 1,165,210 to 1,349,690 (headers included).
Compact storage grows. Unlike the earlier structural screen's resized array,
this candidate deliberately retains the control's 203-triple descriptor
allocation. The maximum same-owner increase in declared compact/bitmap storage
is 664 bytes, not the earlier screen's 280-byte estimate. Neither number proves
linked fit or total memory consumption.

## Local evidence

Five tests pass. They check unchanged inputs/matrix/ownership, closed source and
initializer inventories, every compact-to-global CSR reference, and a separate
descriptor-driven replay of all 24,000 directed vertical edges. That replay
delivers each requested compact word exactly once. It does not execute the CSL
scheduler or prove native liveness.

Nine synthetic SDK-boundary tests pass for the new fixed fixture. Native driver
bytes and readback extents are unchanged; fixture pins and the expected sparse
link-word census are updated. Mock artifacts are retained under `harness-v1`
with `synthetic-runtime-` names. They are unit tests, never experimental results.
No scientific check was removed. A fresh all-image compile, complete ELF
initializer audit, actual admission, runtime receipt and numerical audit are
still required before any speedup can be reported.

- Candidate: `candidate-v1/sparse/manifest.json`, SHA-256
  `16e21f94b11f3a8a59f6db6b7035681b4e955594b347182567ec36a18318c1ae`.
- Fixture manifest SHA-256:
  `c2cf85aaf22cabd0d7cb4d085bdf3fcc4d2ab412a4f50f9f4f47eb35605e17b8`.
- Initialization SHA-256:
  `6a8a76558324727b75b198bc8a10ec2c469741f169e060b62b12f9b749e57175`.
- Harness pins: `harness-v1/FREEZE.json`.

## Admission decision

Finish and audit the currently running word-level sparse experiment first.
Consider this candidate if distribution/packing remains substantial enough to
justify testing the descriptor/traffic tradeoff. Keep the common cold-plus-two-H
bracket primary and report cold setup separately. A faster local copy loop or
lower descriptor count alone is insufficient. Do not compare the old dense
arm through the new fixture admission: join separately qualified results with
explicit invariant checks if a three-arm comparison is later made.

This is conventional communication grouping, with no novelty or publication
claim. One improved operator case would still need an integrated solver result,
broader matrices and a credible baseline before supporting a paper.
