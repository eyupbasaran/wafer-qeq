# Independent device row-tree audit

The four fixed rows reproduced the successful host checkpoint's explicit FP32 tree arithmetic in the Cerebras simulator. Every exported product, tree node and sequential prefix matched the independent exact-rational binary32 oracle in both poison-reset epochs. The two epochs had zero arithmetic bit differences.

The actual rows were 0, 1499, 2999 and 1431, with 430, 426, 433 and 445 stored entries. Each tree width was 512. The tree roots matched the corresponding saved Hq values from the audited CPU solver's first returned post-checkpoint charge vector at update 58. All four sequential endpoints matched SciPy's CSR endpoints for these inputs and differed from the tree endpoints; neither equivalence nor a performance benefit was assumed.

## Verified coverage

- One compile, one simulator session and exactly two `fmain` calls.
- 24 authenticated raw records containing 41,120 u32 words: 16,480 arithmetic/status words and 24,640 input-echo words.
- All 4,096 executed products across the two epochs, including 628 padded zero products.
- All 8,184 tree nodes, 4,104 sequential-prefix entries and 96 status words.
- Exact row/epoch/cumulative-call identities, immutable input echoes, positive-zero padding and ordered poison uploads.
- 38 completed host operations and 84 ordered host-stage receipts; no partial output, stop error, timeout or remaining owned descendant.
- 77 retrieved files, 791,710 bounded returned bytes, no omitted metadata-only files and no simulator trace streams.
- All 17 stored ELF images inspected independently: four compute images, ten memcpy/I/O images and three runtime-generated configuration images. The pre-runtime gate covered 14 images; the three subsequently generated files were also checked. Compute static ends were 18,624 bytes; the largest low allocated end across all images was 35,952 bytes. These are static section bounds, not measured stack use or native-kernel coallocation.

Compile and runtime host orchestration durations were 3.4224 s and 62.1255 s. No device timing was sampled or used for a performance claim.

## Scope

This result supports realizability of explicit complete-row FP32 product-then-tree arithmetic on these four fixed rows. Every exercised floating-point value was normal or positive zero. Subnormal behavior, negative-zero behavior, smaller device tree widths and unused tree-array tails were not exercised by the actual inputs; smaller widths remain synthetic host-test coverage.

The preferred native 2-D SpMV distributes row partial sums. Its association, scratch allocation, communication, full 3,000-row checkpoint, global stopping reductions and a resident solver remain separate unqualified tasks. This arithmetic replay establishes no new method, chemical generality, full-solver speedup or physical-chip execution.

## Audit correction and custody

The first local auditor stopped at an overstrict eight-file package assumption. The authenticated package contained ten files: the expected code/data plus the already reviewed `PLAN.md` and `device/SOURCE_REVIEW.md`. The original auditor and failed result were preserved. After explicit parent approval, audit v2 accepted exactly those two metadata additions and pinned the final driver. Four synthetic inventory mutation groups passed before one fresh saved-capture recheck. No source, fixture, device operation, connection or numerical acceptance criterion changed.

The corrected audit status is `PASS_INDEPENDENT_DEVICE_ROW_TREE_ACTUAL`.

- Audit result SHA-256: `ab8017076e20ddf5986b8691f987d561d73619e7f5017648c64c56eaf6c9af4a`.
- Corrected auditor SHA-256: `beebaf68ded13051ab6ce683f8ad79fa9ef9eb014ea0d6754aa8cc2c54c8c782`.
- Package SHA-256: `81ff60f6c5225d617b5cfd437527cc4481a177471618f0cf2bd6275a2635f6c4` (63,237 bytes).
- Manifest SHA-256: `dfeeab260e882b1aa431fab548a47a1b8072d2092bd6579d6c362e1b139a4259`.
- Final driver SHA-256: `63f31bb6d050aa6cb1c1db13ccfebf59efd628b879381e6a14c48f70b4c98b5c`.

The fresh actual audit used 0.6875 s full process CPU and 0.838374 s outer process wall. Its driver validator was not called; expected values came from independent source reconstruction and exact-rational arithmetic.
