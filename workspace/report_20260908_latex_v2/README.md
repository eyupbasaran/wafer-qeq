# Charge equilibration on Cerebras — LaTeX source

This is a reviewed LaTeX revision of the 8 September 2026 report. The previous
PDF and all research inputs are preserved unchanged.

## Build

The portable source requires a standard TeX Live or MiKTeX installation. Run
the following twice from this directory:

```sh
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape report.tex
```

`report.tex` contains the prose, equations, tables and TikZ illustrations.
`figures/matrix-pattern.tex` contains the actual matrix's nonzero coordinates.
The source bundle requires no data download, Python, bibliography service,
external graphics, shell escape, or network connection. It also works as an
Overleaf project by uploading the source ZIP and choosing pdfLaTeX.

The main report is three pages, followed by appendices. Public references are
clickable. The figures remain vector graphics in the compiled PDF.

## Scope

This is a document revision using preserved Fabric Simulator evidence, not a
new experiment. No hardware, CPU performance or general speedup claim is made.
The actual matrix figure shows sparsity only; it is distinct from the
explicitly illustrative six-row ownership example.
