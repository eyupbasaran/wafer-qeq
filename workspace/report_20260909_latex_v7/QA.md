# Final report QA

Status: passed. Three main pages plus five appendix pages. The report is ready
for the user's review/sharing as a scoped technical progress report. It is not
a publication-readiness verdict or a claim that every research question is closed.

Final report source SHA-256: `330a5fd012899ca8407ccf8bbf4af60c26bc32d87ab68587b1e464aeb893e397`.
Final PDF SHA-256: `24abc7f68331f40d07fab227729930719e7a435fbea43a2de7e001fd6776229a`.
Source ZIP SHA-256: `71bc8aa011448d5ee538b26acdef6bfca65f167a69b26ccca6821532bb0aeb96`.
All five ZIP entries were checked byte-for-byte against the final source files.

## Content and numbers

A separate reviewer recomputed Figure D1's three regions from canonical v3
per-PE records and raw gather timestamps. Exact sums, percentage boundaries,
rounded labels, mean durations, negative timing changes and the 0.592-point
calibration shift match. All raw numerical and repeated-capture checks passed.
The older v2 calibration failure is retained, separately from qualified macro
and v3 results. The content review found no unresolved blocker.

The macro-stage label was clarified: product/update includes local Hp, solution
and residual updates, checks and two scalar collectives. The direction stage's
90 collectives comprise 45 r-transpose-z reductions and 45 error-flag reductions.
X stages include preparation, gathering, local Hx and scalar/check work.

## Layout and style

- Two final LaTeX passes; no unresolved references or overfull/underfull boxes.
- Only the expected disabled-shell-escape epstopdf warning remains; no EPS input
  or shell escape is needed. The MiKTeX update notice is unrelated to the output.
- All eight final pages rendered at 120 dpi. Final pages 3 and 8 were inspected;
  the other six are byte-identical to the individually inspected earlier renders.
- All page ink stays inside the page bounds. Equations, legends, tables, source
  links and footers are legible. No blank or overflow page was introduced.
- No visible drafting placeholder. The remaining 'pending' wording accurately
  refers to the unqualified external SDK runtime baseline.
- Original title, user edits, model section, ownership explanation and original
  figures remain intact. No deleted subtitle or BiCG material was restored.
- New copy uses direct claims and explicit measurement scope. Genuine limits
  are retained without slogans, marketing language or manufactured contrasts.

The validation/report/PDF/visualization workflows informed source preservation,
explicit denominators, current-context figure checking and separation of
measured observations from causal or application-level claims. No external
message, upload or report sending was performed.
