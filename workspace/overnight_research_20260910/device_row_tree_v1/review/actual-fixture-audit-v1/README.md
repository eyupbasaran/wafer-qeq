# Independent frozen fixture audit

The fixed fixture passed one independent source-and-arithmetic audit. No source solver or fixture builder was rerun. The audit reconstructed temporary expectations directly from authenticated H32 and the audited pairwise solver's first returned post-checkpoint charge vector at update 58.

| PE owner | Source row | Stored entries | Tree width | Tree/sequential endpoint bit distance |
|---|---:|---:|---:|---:|
| 0 | 0 | 430 | 512 | 1 |
| 1 | 1499 | 426 | 512 | 6 |
| 2 | 2999 | 433 | 512 | 4 |
| 3 | 1431 | 445 | 512 | 11 |

Row 1431 is the lowest-index maximum-nonzero row after excluding the three fixed endpoint/midpoint rows. Selection follows the frozen structural rule, not observed error outcomes. Every tree root equals that row's saved checkpoint Hq bit pattern. The separately declared sequential prefix matches SciPy's CSR endpoint for these four inputs; the audit did not assume that equivalence in advance.

Each four-PE epoch executes 2,048 products, including 1,734 active terms and 314 padded zero terms. The audit checked 8,192 arithmetic output words plus 48 status words per epoch. Both configurations and all 4,096 coefficient/q input words, including positive-zero padding, were independently checked. Column indices retain the exact canonical source order and use -1 only for host-side padding.

All fixed input, product, tree and prefix values are normal or positive zero. No subnormal or negative-zero device coverage is available. All four actual row widths are 512, so shorter trees and unused tree-array tails are covered by synthetic host tests only. The eventual device result must retain these scope limits.

Manifest SHA-256: `dfeeab260e882b1aa431fab548a47a1b8072d2092bd6579d6c362e1b139a4259`.
Arrays SHA-256: `7b3f3e2d3c19f8a35ddf8e3473f96890f1c6fdcac72ac66333b84d645ee9bb23`.
Fixture auditor SHA-256: `fa657cf2e7d932b453b42714a0ff508ad806d5a7b9eced9b94df8eb128cac27d`.
Independent rational oracle SHA-256: `567c89c0dc491d150b37f27509b812ca44f8bb1ddf5618333ae183f492cc9586`.

The actual fixture audit used 0.4375 s full process CPU and 0.620854 s outer process wall. It qualifies four complete-row arithmetic examples, not native 2-D association, global stopping, full Hq, a solver or performance.
