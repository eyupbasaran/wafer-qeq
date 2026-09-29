# QEq (Charge equilibration) on Cerebras

This is version 8 of the 9 September 2026 adviser report, edited on 10 September:
three main pages followed by five appendix pages. The only report change from
version 7 is removal of "The next experiments should resolve three questions"
and its three numbered items immediately before Appendix A. All other report
text, figures, results, appendices and user edits are unchanged. Version 7 and
all earlier versions remain preserved.

The new profiling figure is native LaTeX/TikZ. Its source comments record exact
region totals and the hashes of the independently checked analysis. Macro-stage
and local-SpMV measurements use separate instrumented images and are reported
separately. The signed effects of instrumentation and the earlier failed
calibration are disclosed. No new solver speedup, external-runtime advantage,
large-system result or physical-hardware result is claimed by the profiling.

## Contents

- `report.tex`: complete report source.
- `figures/`: three native figure-source files, including the measured SpMV composition.
- `output/pdf/QEq_on_Cerebras_LaTeX.pdf`: final PDF in the working directory.
- `QEq_on_Cerebras_LaTeX_Source.zip`: portable source package in the working directory.

The portable source ZIP contains this README, the report source and the figures.
It excludes experimental raw data, local build logs and internal review notes.

## Build

Run twice from the source directory with a standard TeX installation:

```sh
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape report.tex
```

The delivered version has been compiled twice, rendered page by page and checked
for numerical consistency, missing references, overflow and drafting text.
All earlier report versions remain preserved. The report has not been sent
externally.
