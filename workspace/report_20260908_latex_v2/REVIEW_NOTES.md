# Review record — LaTeX revision

## Purpose and preservation

Convert the existing English report to a simpler, readable LaTeX report for
Didem Unat and Daniele De Sensi. Main objective: clearly expose the chemistry,
matrix rows, PE ownership, necessary inputs, actual exchanges and result scope.
The prior report and all user-edited presentations remain untouched.

Original PDF SHA-256:
55E04C2AC56C75FE0DBEAE13BF8AABFD084816166798F16E894FE999C1FEE97F

The prior `report_20260908_v1/SOURCE_NOTES.md` identifies the transcript
comments and controlling local sources. This revision preserves those sources
and the previous quantitative figure contracts.

## Review corrections

- Explain the example for one RHS with p_j and v_i; introduce paired payload
  only after the ownership example. Remove unnecessary uppercase P/V notation.
- Separate initial ownership, minimum remote demand, available inputs after
  exchange, and locally computed output entries.
- State that only the custom gather_p path changes. gather_x and scalar
  reductions retain SDK AllReduce. Source: pe_m3_dual_rhs_batching.csl.
- State that the 16-frame union uses known later frames, and therefore is
  offline structural preparation rather than evidence for unseen online frames.
- Define zero-based indices, the all-ones vector, and the constraint multiplier.
- Correct the chemistry sentence: electrostatic cross terms couple charges;
  individual terms need not penalize charge transfer.
- State the complete fresh-residual norm test, zero guesses, update cap and
  replacement frequency from the multirow control.
- Give the stationarity norm's physical units (energy per unit charge).
- Preserve distinction between measured full replication and proposed halo,
  standard optimization and research novelty, graph-only RCM and timing, and
  focused PE-local profiling and whole-solver critical-path attribution.
- Maintain separate baselines; do not compound the improvement percentages.
- Shorten the separate BiCGStab scope note without mixing its measurements.

## Design

Single-column article, Latin Modern text and mathematics, restrained section
headings, booktabs tables without vertical grids. Blue/gold marks local/remote
structure in the illustrative figure. The real sparsity figure and performance
chart use exact preserved data. All graphics are vector TikZ.

## Validation status

- Final pdfLaTeX build: five pages, with three main pages and two appendices.
- All five final page layouts inspected as 1550-pixel PNGs. The final content
  correction affected page 2 only, and that page was re-rendered and inspected.
- No overfull/underfull box warnings or undefined references in the final log.
  MiKTeX emits its existing update-check notice; no update was performed.
- Corrected toy-axis spacing, split the toy legend into two readable lines,
  widened the histogram labels, and equalized the pipeline boxes.
- Source SHA and actual sparsity counts verified in tmp/pdfs/evidence_checks.json.
- Independent scientific review found no remaining substantive math, units,
  comparison, or caveat errors after the payload wording correction. A logical
  pair is distinguished from an on-wire index word or interleaved packet ABI.
- The source ZIP contains only report.tex, README.md, and figures/matrix-pattern.tex.
  It was extracted to a fresh directory and compiled twice without access to
  research inputs. Extracted PDF text and page count match the reviewed build.
- Four distinct public reference URLs are embedded in the final PDF.
- Original PDF hash verified unchanged against the hash above.
- The style pass preserves only distinctions needed for scientific accuracy;
  no slogans, inflated novelty claims or artificial contrasts were added.
- No VM connection, new experiment, existing presentation edit, cleanup or
  external sending occurred.
