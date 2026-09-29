# QEq (Charge equilibration) on Cerebras — LaTeX source

This is the 9 September 2026 revision of the report. The previous
PDF and all research inputs are preserved unchanged.

## Build

The portable source requires a standard TeX Live or MiKTeX installation. Run
the following twice from this directory:

```sh
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape report.tex
```

`report.tex` contains the prose, equations, tables and TikZ illustrations.
`figures/matrix-pattern.tex` contains the actual matrix's nonzero coordinates.
`figures/communication-paths.tex` contains the source-derived mesh diagrams.
The source bundle requires no data download, Python, bibliography service,
external graphics, shell escape, or network connection. It also works as an
Overleaf project by uploading the source ZIP and choosing pdfLaTeX.

The main report is three pages, followed by three appendix pages. Public references are
clickable. The figures remain vector graphics in the compiled PDF.

## Scope

This is a document revision using preserved Fabric Simulator evidence, not a
new experiment. No hardware, CPU performance or general speedup claim is made.
The actual matrix figure shows sparsity only; it is distinct from the
explicitly illustrative six-row ownership example.
