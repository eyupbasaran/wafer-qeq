# Packaging status

The source research note and numerical evidence remain unchanged. The canonical report payload is complete, but the HTML/PDF publication workflow has unresolved rendering failures. Do not describe the PDF as share-ready or the packaged interactive delivery as verified.

## Completed

- `artifact.json` retains all source Markdown sections in order, with one native grouped-bar chart specification for nine configurations and eighteen right-hand-side iteration observations.
- Every selected numerical record passed its original independent true-residual threshold. The actual SQLite JSON1 chart extraction reads the two original result documents and exactly matches a separately coded Python extraction.
- The full literature and local evidence inventory is retained. Source metadata uses project-relative source identities, with no private absolute paths.
- `build_portable_artifact.mjs` created `Research_Direction.html` from the canonical artifact after validation.
- `verifyPortableArtifactStructure` passed exact canonical-payload equality and required structure checks: thirteen blocks and one native chart.
- Chrome headless printed the same semantic HTML to `pdf/Research_Direction.pdf`: ten letter-size pages, tagged and selectable text, 229,370 bytes at first creation.
- All ten PDF pages were rendered with Poppler. Representative pages 1, 3, 4, 8 and 10 were visually inspected; full extracted text was inspected.
- PDF authoring marker ran successfully exactly once before the first PDF creation command.

## Failures and limitations

1. The packaged delivery command with installed Chromium headless-shell failed during static-chart extraction with `reader_timeout`, reporting reader state `fallback`.
2. A targeted retry using the installed full Chromium executable failed with `browser_environment_mismatch`. Browser QA and native static chart extraction have not passed. No browser was downloaded and no plugin code was changed.
3. The documented portable chart provenance contract accepts source code/file provenance, but this installed validator requires actual SQL. The chart now uses genuine SQLite JSON1 extraction directly from the original files; this is not fabricated SQL or a synthetic replacement dataset.
4. The semantic fallback prints the three original Markdown pipe tables as plain text rather than formatted tables.
5. The PDF has the native chart's readable data-summary table, but no grouped-bar visual because static-chart extraction failed. Its nearby prose refers to bars, so this mismatch prevents treating the PDF as final.

The full Markdown note and separately prepared evidence workbook are the reliable deliverables while these rendering problems remain. The files here are preserved drafts and reproducible inputs, not substitutes for passing visual QA. No scientific experiment was rerun during packaging, and no remote connection was made.

## Reproduction

Run `build_research_artifact.py` from the research directory to regenerate the canonical input from the latest preserved Markdown and true JSON records. Then invoke the Data Analytics plugin's `skills/build-report/scripts/deliver_portable_artifact.mjs` with that input and desired HTML output. The successful fallback used the same package's `build_portable_artifact.mjs` and `verifyPortableArtifactStructure`, followed by Chrome headless print-to-PDF. This fallback does not imply that the full delivery command succeeded.

The source note SHA-256 at packaging was `620fdb9fcc2faea36f4e2e9f50b7db5296ff031a058e192d2e6b52086aaaa7ee`.
