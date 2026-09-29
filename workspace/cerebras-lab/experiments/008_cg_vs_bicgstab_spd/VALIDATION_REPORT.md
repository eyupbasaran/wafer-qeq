# Validation report: matched SPD solver comparison

## Overall assessment: Share with caveats

The numerical conclusion is ready to share within its stated scope: on the two
frozen SDK 2.10.0 WSE-3 simulator cases, CG used less total implementation work
and about 23.35% less measured device time than BiCGStab. This supports choosing
CG first for these SPD systems; it is not a general hardware-performance or
statistical claim.

## Question and evidence

Question: How do SDK f32 CG and BiCGStab compare when they solve the same SPD
systems with the same initial guess, tolerance, iteration cap, PE layout, and
timing pattern?

Evidence as of July 20, 2026:

- CG runs `20260720T120537Z` and `20260720T120556Z`;
- BiCGStab runs `20260720T093009Z` and `20260720T093031Z`;
- raw summaries in experiments 008 and 007;
- exact CG A/b/x0 fingerprints and independent baseline reconstruction;
- raw logs, metadata, simulator statistics, and result validators.

## Methodology review

The comparison controls f32 precision, SDK version, WSE-3 simulation, matrix
generator, `b`, zero `x0`, tolerance, maximum iterations, PE rectangle, local
z length, stencil, allreduce, and host-driven timing pattern. The generated CG
driver is source-hash guarded and changes only the two stock host inputs needed
for equivalence; official CSL kernels are unchanged.

The legacy BiCGStab summaries do not store exact fingerprints. Machine-readable
comparison rows therefore leave `problem_fingerprint_sha256` null for
BiCGStab and store the independently reconstructed value separately in
`reconstructed_problem_fingerprint_sha256`.

## Calculation spot-checks

| Claim | Result | Independent check |
|---|---|---|
| CG/BiCGStab iterations | 9 / 6 in both cases | Verified from raw logs and summaries |
| Total SpMVs | 10 / 13 | Verified from `1+k` and `1+2k` |
| Full-grid reductions | 19 / 31 | Verified from `1+2k` and `1+5k` |
| Square device reduction | 23.341953% | Verified from `1 - 53065/69223` |
| Rectangle device reduction | 23.368988% | Verified from `1 - 59176/77222` |
| Recursive residual comparison | Both below `1e-3` relative L2 | Verified; BiCGStab L2 is recursive, not fresh |
| Fresh/recomputed checks | Linf residual and backward error valid | Verified from host recomputation fields |
| Archive SHA-256 | `f0334426...aec3a1` | Verified locally |

Both solver-specific validators pass for both cases. A separate agent audit
recomputed the headline ratios and checked every number in the technical
record, report artifact, and teaching lesson.

## Visualization review

The grouped bar chart uses a zero baseline, one common microsecond scale, clear
case and solver labels, exact bar values, and a subtitle stating that each cell
is one simulator observation. The source dataset retains iterations, work
counts, cycles, residuals, errors, configuration, and sample count.

The canonical artifact validates and the self-contained HTML reader renders
the report. The final Chromium check flags a small desktop horizontal range
caused by the shared reader header's `width: 100vw` rule when a vertical
scrollbar is present. It is not caused by the chart or data tables. See
[`comparison/report/QA.md`](comparison/report/QA.md).

## Issues and disposition

1. **Medium — single observation per solver/case.** No variability or
   physical-wafer performance claim is made. Required follow-up: scale and
   repeat before deployment decisions.
2. **Low — legacy fingerprint absence.** Explicitly separated from the
   reconstructed fingerprint in machine-readable output and narrative.
3. **Low — wall-field partition mismatch.** Wall values are preserved but not
   used to rank solvers.
4. **Low — shared-reader desktop overflow.** Disclosed in QA notes; Markdown
   and CSV alternatives provide exact lookup.

No material numerical error or unsupported causal claim remains.

## Required caveats for readers

- These are single WSE-3 simulator observations.
- Device microseconds and cycles are the same underlying measurement.
- The timed region is host driven, not isolated kernel throughput.
- BiCGStab has no freshly recomputed L2 in the legacy record.
- The conclusion applies to the matched SPD systems and implementations, not
  nonsymmetric matrices or all possible problem scales.
