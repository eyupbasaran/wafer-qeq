# Morning research update: reporting plan

Audience: technical, for the user and supervisors. Question: what did the
overnight experiments establish, what changed in our research direction, and
which uncertainties still prevent a complete QEq performance or paper claim?

Primary artifact: fresh LaTeX source and rendered PDF, following the user's
explicit earlier preference for a simple LaTeX/PDF supervisor report. This
user-selected primary format overrides the report skill's default HTML
delivery. No existing report or presentation will be edited or replaced.
No external sharing, publication or upload. Keep all drafts and render files.

The build-report technical specification and visualize-data chart contract
guide structure and evidence; the PDF skill guides rendered-page inspection.
These instructions have been read fully by the root. The active heartbeat
requires quiet progress, so skill commentary is deferred to its meaningful
notification/handoff rather than generating routine status messages.

## Reading path and specification mapping

Target: three main pages, with a short evidence/limitations appendix if useful.
Title remains QEq (Charge equilibration) on Cerebras; subtitle research update,
10 September 2026. No generic chip introduction or unrelated BiCGStab study.

1. Technical summary; scope and elementary QEq model; exact meanings of H,
   chi, q and total-charge constraint. Distinguish the full3000-atom source
   used for CPU numerical studies from the192-row principal matrix used for
   device component tests. State that the latter is not a separate physical
   molecule or fullwater solve. Explain whole-row versus2D matrix ownership.
2. Qualified row-interface scalar SpMV measurements with a clear numerical
   chart, common timestamp boundary, included redistribution and differing
   arithmetic/protocol caveats. Evidence establishes a faster conventional
   baseline implementation than our current custom path on this slice.
3. Fullsource numerical quality and conventional preconditioner controls;
   quality-matched dual results only after their independent audit. Define
   thresholds before counts. Explain FP64CPU versus residentFP32 and all
   certification work. Research implications and next falsifiable question.

Methods/experimental design appears next to findings. Robustness and limitations
are adjacent to each comparison. Recommended next steps and further questions
can share the final section because both concern the remaining resident solver,
held-out workloads and chemical acceptance. Evidence hashes/custody paths belong
in a supporting source note, not in the main reader-facing narrative.

Historical CHO105 full-loop profiling is already available in the preserved
report_20260909_latex_v7. The new native/water backend has no complete resident
solver profile. State this distinction explicitly; do not describe all previous
profiling as absent and do not splice old percentages into newmatrix timings.

## Chart contracts

- Ownership diagram: static native TikZ, schematic two-dimensional matrix
  blocks and exact actual owner formulas. One PE highlighted, rows/columns
  labelled. It explains what is resident and which input/output moves; no
  invented measured traffic or physical topology claim. Mark any simplified
  mesh illustrative. Prefer actual8x8 layout formulas and one concrete PE
  example instead of an overly dense network drawing.
- Scalar component comparison: horizontal zero-based bar/dot comparison,
  two implementations and all four A,B,A,B synthetic-input call observations. Exact values
  164859,161770,161770,161770 versus34564 repeated. No statistical intervals,
  no warmup exclusion or no-op subtraction. The four observations are a fixed
  repeatability sequence, not independent hardware samples. Two categories
  are the entire prespecified comparison, so do not invent more bars. Plot
  individual call dots or a range plus exact all-call table; the displayed
  range is observed min/max only. One blue root plus neutral control, direct
  labels and marker shape/open-fill redundancy, no redundant legend.
- Numerical controls: compact exact table or grouped bars for four saved
  conventional maps at the two prespecified joint thresholds. A table is
  justified because iteration counts and halo/packet counts are different
  units and exact row lookup is required. Include primary/sensitivity and
  explicitly distinguish updates from totalHwork. Any dual/projected visual
  must be added from an authenticated actual result, never a forecast.

Final QA: compile with existing local MiKTeX only, no package downloads;
inspect compiler warnings, extract text, render every page with installed
Poppler and visually inspect at readable scale. Verify all values against
independent actual audits and run the user's natural-English style pass.
No automatic cleanup and no replacement of earlier versions.

## Evidence currently frozen

- Native rowowned audit c26d00b7c79b98c781b65ad297d382484ae6eabef6e9872cb176cefdc4fc1bd2.
- Custom scalar audit cf9a31776a2aa18878b0a036ec4f0db3ab94823d30c8cbfaf6e582b9d700814f.
- Native resident audit4a0ba607107dea6d1f49175e7e90ce059ee075b1548bf6cc5604c934e2bda2d5.
- Savedcontrols audit8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef.
- Partitionpartial audit1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2.
- Dual_quality_matched_fp64_v1 actualaudit ab59fb7a2e2b6329864cd84007f9e6070b2562b0cb4eb4b2ba2ce6c533a70780.

Read source metadata for detailed chemistry terms before adding cutoff/unit
claims. No new scientific computation is required by report assembly.
