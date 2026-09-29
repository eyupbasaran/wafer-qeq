# Research checkpoint, 23 September 2026, 15:15 UTC

Continue until 19:00 UTC / 22:00 Istanbul. Keep the VM on before then. No publication-ready result is established. All native operations remain serialized, bounded, and evidence-preserving.

## Closed numerical baseline

The matched, print-free CHO105 frame-zero comparison is complete. Accepted resident solve cycles are 5,868,365 for uncentered paired auxiliary, 4,963,799 for centered paired auxiliary, and 3,267,182 for projected residual-update PCG. The projected arm uses 34.18% fewer cycles than centered auxiliary on this one development case. These are simulator cycles, not hardware throughput or a general ranking. All three use the unchanged acceptance gates; achieved residuals differ.

See `CHO105_FAIR_FORMULATION_OUTCOME.md`. Comparison result SHA: `714f37ee250fbce65b340bc6c4982c78835201fa25cd3b3ebc505ac057f88a4a`.

## Fixed four-mapping screen, independently audited

The complete 3,000-row frame997 H32 matrix has 1,259,670 stored coefficients. All four fixed mappings preserve every coefficient-coordinate pair and prove the distinct global-column and compact-slot CSR representations. No solver trajectory or native execution was added by this screen.

| Mapping | One-RHS total-link-word reduction | Worst directed link words | Maximum one-RHS static proxy plus 4 KiB |
|---|---:|---:|---:|
| Retained random | 11.81% | 2,337 | 46,920 B |
| Original IDs | 28.01% | 1,992 | 46,300 B |
| RCM | 32.28% | 1,677 | 46,758 B |
| Geometric recursive bisection | 61.12% | 1,002 | 44,122 B |

The corresponding full-gather worst link is 2,880 words. These are traffic and storage models, not speedups or compiled-fit proofs. The geometric two-RHS proxy still exceeds 48,128 bytes on 16 PEs even before qualifying the larger paired solver's code/state. Standard reordering repairs a poor inherited baseline; it is not a novel partitioner.

Screen SHA: `a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d`. Independent saved audit: `454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9`.

Saved packet analysis finds geometric median/max combined contiguous copy runs of 143/197 per PE, versus 730/1,113 for random. A hypothetical six-byte descriptor payload would reach 1,182 bytes on geometric versus 6,678 on random. Those figures exclude own-band scatter, horizontal packing, phase/rank offsets, encoding support, code and execution costs. Fixed MAX_RHS2 storage with one active RHS requires strided copies; strict contiguous counts differ. No encoding or DSD implementation is qualified. Analysis SHA: `ef158f6618fcd72ea0a2245a3bf9ab18f50ff675d0fdae599df22b935add50de`.

## Two preset code-capacity hypotheses closed

Both variants change only noinline qualifiers in the same accepted centered parent. Every other source and all 35 CSR payloads match. Compiler arguments differ only in output location. The threshold was at least 6,144 bytes saved from maximum compute-PE .text of 39,316 bytes.

| Variant | Maximum compute .text | Saving | Maximum allocated low-memory end | Static gate |
|---|---:|---:|---:|---|
| A: checked helper | 34,484 B | 4,832 B | 39,552 B | fail |
| B: fp_add and fp_mul helpers | 33,016 B | 6,300 B | 38,080 B | pass |

All binaries and complete memory/initializer evidence are retrieved and acknowledged. Both acknowledgements cancelled the shutdown countdown and verified requested=false, deadline=null. A receives no runtime under this gate. B requires one full numerical runtime and observed cycle cost before adoption; dynamic stack/call behavior and numerical equivalence are not inferred from compilation.

A receipt: `80a4415dd44c0ce0f67def1a556fc17c0f93d775a756f50496bc7b5685288e19`; comparison `fbdf5a548f2c0444ddb93d444a047323f0ba8b42d286e6c0ed1416b3a16d2f05`.

B receipt: `bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289`; comparison `f6119423d534e6b4e16d941cc033121c7723d52cdbf89b392a89cbe0b5a3c6e6`.

## Work underway

1. Qualify B with the existing full centered solver driver, unchanged matrix, clocks and gates.
2. Compile the reviewed 12-PE concurrent bitset transport fixture, then execute the planned 1→2→1 active-width sequence if static checks pass. The source has no matrix or timing claim. Four-buffer lifetime and two callback-order host models pass; finite-queue native progress is not yet established.
3. Separate placement from local summation association on all five saved frame997 checkpoints and all four mappings. This adds products only, no solve or new acceptance thresholds. Original-order compact addressing requires separate native validator support.

The stronger research question remains whether a resource-feasible sparse exchange predicts a useful accepted-solve trade-off against competent full-gather and 2D alternatives. Current evidence supports engineering choices and falsifies weak claims. It does not yet demonstrate that contribution across complete independent problems.
