# Final packaging status

The final readable report is `Research_Direction_Final.html`, with its matching PDF at `pdf/Research_Direction_Final.pdf`. The first draft files and their failure record are preserved.

## Final checks

- Canonical payload: `artifact_readable.json`, nineteen ordered blocks, three native tables, one native chart specification, eighteen chart observations. All original narrative and bibliography content is preserved; the source Markdown was not edited.
- All three original pipe tables were promoted to native tables with exact original cells and row order. A narrow print-only stylesheet wraps wide table cells, preserves all columns, and hides the generic renderer label and generated-date chrome. It does not replace the report renderer or alter the embedded payload.
- Canonical validation and exact embedded-payload structural verification passed after this repair.
- Final PDF: eleven letter-size pages; 272,383 bytes after the final print-only metadata cleanup; tagged, searchable/selectable text; no JavaScript or forms.
- All eleven final pages were rendered with Poppler and visually reviewed. Table pages 3, 4 and 7 retain their complete columns without horizontal clipping. The source bibliography and local evidence inventory are readable. Exact values including 484,112 and 25,638 survive extraction. No pipe-table separators, source SQL, generic renderer kicker, or app controls are printed.
- Source Markdown SHA-256 remains `620fdb9fcc2faea36f4e2e9f50b7db5296ff031a058e192d2e6b52086aaaa7ee`.
- Last cleanup hides implementation-only table-name metadata in PDF print while keeping the human-readable Source labels and bibliography. Page 4 was re-rendered and inspected. Full-PDF text extraction confirms no `main.original_` metadata remains, while exact numeric evidence and the final literature entry remain present. Canonical-payload structural verification still passes.

## Remaining disclosed limitation

The packaged interactive delivery/browser QA did not pass: the installed headless-shell timed out at reader state `fallback`; installed full Chromium failed the requested-environment check. No further browser debugging was performed. The same packaged canonical builder and structural checker were used for the final file, followed by the documented Chrome headless print workflow.

Consequently, the printed chart appears as its exact eighteen-row data table, explicitly labeled as the print fallback, rather than grouped bars. The native chart definition and reviewed snapshot remain in the HTML. Do not claim that interactive rendering or static chart SVG extraction passed. The report is readable with this disclosed table fallback, and the separately prepared workbook provides the accompanying numerical evidence.

No science, source prose, or remote state changed during these packaging repairs. PDF authoring was marked exactly once before the first PDF creation; later files are repair iterations of the same requested output.
