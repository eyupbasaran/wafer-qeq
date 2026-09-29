# Experiment 009 report notes

## Reporting job

- Question: how do matched f32 CG and BiCGStab device cycles change as local z
  grows on a fixed 4×6 PE rectangle, and which algorithm is preferable on the
  tested SPD family?
- Audience: technical.
- Scope: four z values, eight fresh SDK 2.10.0 WSE-3 simulator records, one
  observation per solver/case.
- Baseline: exact matched A/b/x0 within every pair; fixed PE grid and runtime
  configuration across the sweep.
- Decision-useful standard: identify the faster solver, explain the work-count
  mechanism, prove numerical validity, and bound what the evidence supports.

## Report spine

- Answer: CG used 15.7–23.4% fewer device cycles in every pair.
- Mechanism: CG performs fewer SpMVs, solver-region full-grid dot-product
  reductions, and vector passes, despite using more iterations. One separate
  pre-timer `f_sync` allreduce is excluded from both solvers' listed totals.
- Scaling observation: an eightfold N increase produced 2.98× CG and 2.72×
  BiCGStab cycle growth; fixed overhead is being amortized.
- Validation: 8/8 runs passed source, fingerprint, SPD, convergence, fresh
  residual, backward-error, timing, and host/WSE checks.
- Limitation: one simulator observation per cell; no uncertainty estimate,
  physical-wafer claim, or PE-count scaling claim.
- Next action: repeat run-only cells, then sweep PE count, aspect ratio, and
  conditioning in separate controlled panels.

## Required-structure mapping

| Technical specification role | Visible report section |
|---|---|
| Title | Fixed-Grid Scaling of CG and BiCGStab on WSE-3 |
| Technical summary | Technical summary |
| Key findings with visual evidence | CG stayed faster…; Fixed costs…; Work counts… |
| Scope, data, and metric definitions | What was held fixed—and what z changes |
| Methodology | Paired hashes and unchanged kernels… |
| Limitations, uncertainty, robustness | All numerical checks…; Validation…; What this study does not establish |
| Recommended next steps | Recommended next experiments |
| Further questions | Further questions |

## Chart map

| Section | Question | Family/type | Fields | Supported claim | Palette | Surface |
|---|---|---|---|---|---|---|
| CG stayed faster… | How do cycles change by solver and z? | Comparison / grouped bar | z label, device cycles, solver | CG is lower in all four matched pairs; margin steps down at z≥16 | Hard two-root cap plus direct numeric labels | Canonical portable HTML report |

The grouped bar is used because four z values are discrete experimental cells,
not enough observations for an honest trend fit. A second savings chart was
omitted because it would repeat the same four comparisons; the paired table
provides exact savings and work counts. Device microseconds are omitted as a
chart because they are exactly cycles/850. Wall time is omitted because dense
host diagnostics outside the device timer grow with N.

## Evidence inventory

- Final locally revalidated solver and paired CSVs.
- Eight raw run logs, commands, metadata files, exit codes, and timing fields.
- Per-pair manifests with matched fingerprints.
- Source and generated-driver manifests plus byte-identical official CSL
  solver/allreduce/stencil sources.
- `VALIDATION_RECORD.md`, which persists the exact local validator result,
  archive checksum, and report-verification scope.
- Compact evidence archive SHA-256:
  `81d3578dbf6f93e7241c74d4c22d2c160456afa02f15ca8141a2303624c8972a`.
- Multi-GiB raw `stream0` traces remain on the remote host and are intentionally
  excluded from the compact archive.

## Delivery decision and QA

The default desktop MCP report renderer was not callable in this environment,
so the report uses the prescribed canonical self-contained HTML fallback. The
portable builder must validate `artifact.json`, embed the exact payload, retain
semantic table fallbacks, and return either browser `passed` or documented
`structural_only` verification. No separate hand-authored chart runtime is
used.

## Final verification status

The canonical artifact, static chart, and self-contained reader were packaged
successfully. The bundled Chromium verifier passed at 1440 px and 390 px,
including the source dialog and keyboard/menu interaction. The receipt is in
`verification_receipt.json`.

On Windows, classic scrollbars reserve 15 px while the packaged reader's
full-bleed header uses `100vw`. A scoped compatibility rule in
`build_verified_report.mjs` sizes only that header to the padded shell; it does
not change the canonical payload, report content, chart data, or source
metadata. Verification passed after this compatibility rule was applied.

The canonical generator reads the validator-approved CSVs with Python's
standard `csv` module. `scaling_source.sql` is embedded and labeled as a
reproducible DuckDB reference query; it is not marked as executed. Artifact
and snapshot `generatedAt` values are set to the actual UTC generation time on
each build.
