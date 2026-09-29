# QEq research update, 10 September 2026

The reviewed PDF is [final-v1/report.pdf](final-v1/report.pdf). It contains
three main pages and one appendix. The editable LaTeX sources are report.tex
and solver-results.tex; evidence provenance and exact hashes are in SOURCE_NOTES.md.

This is a fresh version. All earlier professor reports, presentation versions,
failed experiments and drafts remain preserved. Nothing has been sent externally.

The main new result favors the SDK-derived conventional 2-D SpMV implementation
over the current custom row-halo component on the 192-row simulator slice,
with input redistribution paid by the native arm. Separate full-source CPU
controls compare solver work at the same charge-quality gates. These findings
do not establish a new algorithm, a full resident QEq speedup or chemical validity.

QA: separate factual review; all final tables checked against independent actual
audits; primary references verified; two LaTeX passes; text extraction; all four
final pages visually checked. Final compiler log has no layout warnings.
The validation/report/visualization/PDF workflows guided the evidence boundaries,
ownership diagram, numerical tables and render checks. The user's LaTeX/PDF
preference takes precedence over an HTML report default.

PDF SHA-256: 50b8435083fe7c4ba013a3f608077166e61a724ba2fd652e2bb94589ec81a7ce.

Later overnight experiments, if any, need a fresh addendum or report version;
they must not silently alter this frozen PDF or its claimed evidence state.
