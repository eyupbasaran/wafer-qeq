# All five chemistry cases pass the common endpoint correction qualification

All 420 prescribed endpoints passed both the unchanged online gate and independent original-equation checks. This completes one repetition of all five methods on water3000, CHO105, AuO960, FeOH3-105 and ZnOH2-105. It is a correctness qualification, not a balanced performance study or a native result.

| Case | Frames per method | Independently accepted endpoints | Extra full checks for correction |
|---|---:|---:|---:|
| Water3000 | 20 | 100 | 0 |
| CHO105 | 16 | 80 | 0 |
| AuO960 | 16 | 80 | 20 |
| FeOH3-105 | 16 | 80 | 0 |
| ZnOH2-105 | 16 | 80 | 0 |

The methods are projected Jacobi CG, constrained Jacobi CG, constrained FSAI CG, MINRES KKT and direct Cholesky. Each retains only its own last four accepted charges for prediction. The FSAI factor is fixed from the first frame and its construction, conversion, constraint initialization and applications are charged. The common correction triggers only at a residual-passing, neutrality-failing final return; every kept one-ULP step reduces accurate total charge. Its first qualifying prefix receives exactly one full original Kahan-H gate, without another uniform charge projection. All residual operations, thresholds and independent accuracy requirements remain unchanged.

The six disjoint audits cover the exact 420-endpoint union and 860 scalar checkpoint reconstructions, plus complete saved history, factor/inverse-call accounting, twelve paid cost components and exact rational reconstruction of every successful prefix scan. All passes are reconciled in [SUMMARY.json](SUMMARY.json). Audits do not claim replay of every H product or the entire library recurrence; the separate exposed-vector probes have narrower complete H replay. Single-repetition times are retained for accounting only, with performance comparisons deliberately disabled.

The source preparation occurrence assertion and a CRLF-versus-LF qualification check each failed before chemistry science. Both originals, bounded failure capture where applicable, explicit repairs and successful qualification are preserved. Numerical source logic and thresholds were not changed by those repairs. The frozen code and reference identities are in [FREEZE.json](FREEZE.json); the [protocol](PROTOCOL.json) predates this run.

Water/CHO and the first fourteen AuO projected-Jacobi returns had already been exposed. The other AuO methods and later frames, and FeOH3/ZnOH2 candidate outputs, were previously unobserved. This is not a wholly held-out test, a physical-chemistry validation, a new-theory claim or publication readiness. The full balanced-cost comparison is a separate experiment with another freeze; this qualification does not establish that FSAI beats the strongest control.
