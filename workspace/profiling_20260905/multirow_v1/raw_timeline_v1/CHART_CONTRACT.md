# Raw timeline result figures

These are static scientific figures for the existing LaTeX-report workflow.
They do not modify any report or presentation version. All plots require a
completed locally revalidated analysis and a passing independent raw-number
check. The files will be created in a fresh figures directory.

## 1. Instrumentation and whole-solve duration

- Question: how much do the OFF and ON images change the same-geometry control?
- Takeaway: determined from the completed measurements, never assumed in advance.
- Family: comparison, grouped bars; six bars for original/OFF/ON in R1/R3.
- Grain: one image/geometry arm; two identical repeats required by the analyzer.
- Metric: synchronized cross-PE whole-solve envelope, cycles, zero-based axis.
- Context: CHO105 frame zero; 46 updates; simulator; R1=105 PEs, R3=35 PEs.
- Visuals: blue and gold roots plus grey original; hatching distinguishes ON.
- Thresholds: label the measured ON/OFF percentages and gate status explicitly.

## 2. Instrumented macro-region costs

- Question: where does PE-local time occur in the instrumented R1/R3 solves?
- Takeaway: descriptive macro-region comparison only; local work and waiting
  remain mixed. The numbers do not reconstruct a causal critical path.
- Family: grouped horizontal bars, seven categories and two geometries.
- Grain: category/geometry; arithmetic mean of physical-PE local cycle totals.
- Categories: setup, initial x, P gather, remaining P update, refreshed x,
  direction update, final x. P gather is subtracted from its enclosing P-update
  interval on the same capture and PE. All seven categories sum to mean local
  duration. The remainder is never labelled pure computation.
- Data sufficiency: 105 and 35 physical PEs, not 105 logical rows in both cases.
  Both repetitions must agree; use the first capture of each arm for display.
- Metric: mean PE-local cycles, zero-based axis. Preserve min/max/mean and
  summed-duration shares in exported data; do not put cross-PE maxima in a stack.
- Palette: hard two-root cap, blue R1 and gold R3, hatch R3 as non-colour cue.
- Caveat: print attribution-gate failures prominently; failed gates allow a
  diagnostic display only, not quantitative attribution to the original image.

## Delivery and QA

Use Matplotlib, PNG plus SVG, white background, DejaVu Sans, neutral descriptive
titles, readable labels and exact source hashes. Export chart-data JSON alongside
the figures. Inspect the PNGs at final size. No invented samples, fitted timing
distribution, constant timer-cost correction, or cross-profiler 100% chart.
The report is an external academic document, so no OpenAI branding is added.
