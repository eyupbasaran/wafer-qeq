# Portable report QA

The canonical `artifact.json` validates, and the shared builder wrote
`CG_vs_BiCGStab_SPD_report.html` as a self-contained artifact. The enhanced
reader rendered the title, narrative, grouped device-time chart, source
controls, and all report blocks in Chromium.

The builder's final browser verifier did not return `passed`: it detected a
small desktop horizontal overflow whenever the long report creates a vertical
scrollbar. Inspection isolated this to the shared portable-reader header rule
`width: 100vw`; on Windows Chromium, `100vw` includes the vertical scrollbar
while `documentElement.clientWidth` does not. Temporarily removing both report
tables did not change the failure, confirming that the data/chart content is
not its cause; the final report therefore restores the compact exact-result
tables. The narrow/mobile rule resets the header to `width: 100%`.

This is a shared-reader layout limitation, not a data-integrity failure. The
report remains readable and self-contained, but users may see a roughly
scrollbar-width horizontal range on desktop. Exact lookup is also available in
`../solver_results.csv`, `../paired_results.csv`, and `../../COMPARISON_RESULTS.md`.

The failed verifier screenshots are retained next to the report as diagnostic
evidence. No runtime CSS was patched after generation, preserving the canonical
artifact payload and shared reader.
