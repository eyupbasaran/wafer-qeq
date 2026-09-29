# Report v4: response to the communication review

## Reporting job and format

Audience: technical, Didem Unat and Daniele De Sensi. Answer the professors'
questions about ownership, required inputs, actual physical communication,
comparison identity, profiling scope, and relation to established SpMV work.
User-selected LaTeX/PDF overrides the report skill's generic HTML/MCP surface.
No publication or external sending is authorized. Preserve all earlier versions.

Technical-report roles remain mapped as follows: title and summary on page 1;
definitions and methodology on pages 1-2; findings, caveats and next questions
on page 3; matrix/partition detail in A; validation in B; route mechanics and
related-method comparison in C. Method-first order serves the explicit request
to understand the implementation before judging the results. This is an
extension of v3, not a replacement of unrelated report sections.

## Changes and sources

- Main-page communication sequence plus Appendix C phase diagrams distinguish
  SDK-derived ADD control from custom owner copying, with both full-replication
  results retained. A 3x3 illustration is labeled as such; actual R1 is 15x7.
- Source: wafer-qeq/experiments/006_cho105_sparse_wse/third_party/
  cerebras_allreduce/pe.csl, state entry at 437, endpoint addition at 616,
  row/column configuration at 847/870 and broadcast routing at 930.
- Custom source: pe_m3_dual_rhs_batching.csl, copies at 371, forwarding at
  587, split/co-packed vertical sends at 611, stage transitions at 747.
  M3_DUAL_RHS_BATCHING_ABI.md records planar s-then-t packing.
- R1/R3/unrolled chart now explicitly identifies ADD-AllReduce-based controls.
- 5.26% negative result is identified as legacy split exact, not the later
  co-packed implementation. Source: profiling_20260905/matched_paths_v1/README.md.
- R1/R3 5,921 -> 3,372 gather cycles, -43.05%, and +18.73% whole-solve
  change: profiling_20260905/multirow_v1/solve_v1/README.md. These are 46
  cross-PE envelopes from earliest launch to latest callback; no additive
  decomposition, per-PE duration or pure network-time claim.
- Related-work table: pinned SDK hypersparse source at commit
  06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1; PETSc MatMult_MPIAIJ official
  source; Luczynski et al. Near-Optimal Wafer-Scale Reduce, HPDC 2024,
  arxiv.org/html/2404.15888v4, sections 1.3, 1.5, 2.1, 6 and 7.
- No new remote operations, scientific execution, dataset changes or results.

## Visual contracts

Existing v3 chart contracts and data remain. Figure 3 is the same zero-based
whole-solver bar chart, with explicit communication identity. Three categories
are the complete supported matched set; no extra category is manufactured.
The newly cited gather interval is exact narrative lookup for two variants,
not a new time series or an additive phase chart.

New sequence diagram: compare ordered phases of two measured implementations;
static TikZ, two color roots (blue control, gold custom), direct labels. No
numerical speed encoding. Final verification occurs in the PDF page render.

New mesh diagrams: 3x3 row-major ranks, source-derived direction/endpoint
relationships. Control reduction paths end at east then south endpoints;
column phase occurs in all columns; single north/west broadcast. Custom
memory store-and-forward, horizontal then vertical. Plus symbols distinguish
addition; text distinguishes copying, so color is not the sole encoding.
Figures show phase connectivity, not simultaneous barriers or exact traffic.

Related-work table: exact comparison of ownership, movement and applicability;
qualitative cells do not imply measured rankings or speedup against literature.

## Preservation checks

v3 report.tex SHA-256: 5D360F38703063AE2B0DAB5AB407E395561E6E66B98CCF954F712DC3B347C875
v3 PDF SHA-256: EE46908794E5BEC01E8BCE8132EC8F492812A39F1486955DC988F3694A1EDA88

## Final verification

- Compiled six pages: three main pages and Appendices A-C. All six rendered
  pages were visually reviewed; the final Appendix C revision was rechecked.
- Independent source review passed for the control and custom route diagrams.
  Final independent visual review found no blocking clipping or overlap.
- Timing review corrected the gather metric to earliest-launch/latest-callback
  cross-PE envelopes. Comparison identities and split/co-packed limits passed.
- No overfull/underfull boxes or undefined references remain in the final log.
- Fresh source ZIP was extracted and compiled twice. Its six-page extracted
  text matches the reviewed PDF; all four public reference links are present.
- Required result labels are present; BiCGStab is absent. Quoted percentage
  changes were recomputed. Prior v3 source and PDF hashes still match above.
- Final PDF and source ZIP were created without overwriting existing files.
  No VM connection, experiment, external sharing or preserved-evidence change
  was performed.
