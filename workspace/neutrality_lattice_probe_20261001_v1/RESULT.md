# A single adjacent charge change does not repair every exposed AuO rejection

The fixed, reference-free one-coordinate probe repairs three of the four exposed AuO neutrality rejections, but finds no qualifying change among all 960 allowed neighbors at frame 13. This policy is not sufficient for the subsequent full-coverage experiment.

All fourteen saved first library-return vectors are included, not just the failures. Passing original returns are untouched. For a residual-passing but neutrality-failing vector, the proposal scans storage indices and changes one charge by a single adjacent FP32 step in the direction reducing accurate total charge. The first proposal must strictly decrease that error and satisfy both accurate neutrality and the unchanged original FP32 neutrality gate. It then receives one complete original Kahan-H residual gate. No reduction ordering, tolerance or reference is used to select a proposal.

| Exposed frame | Coordinates inspected | Selected index | Full and independent gates |
|---|---:|---:|---|
| 6 | 80 | 79 | Pass |
| 11 | 314 | 313 | Pass |
| 12 | 4 | 3 | Pass |
| 13 | 960 | None | Remains rejected |

The three changes are each +5.960464477539063e-8. Exact rational arithmetic confirms decreased absolute total charge and unchanged independent acceptance. All 17 original/proposed full H products have a separate CSR row-major Kahan replay that matches bit-for-bit; the residual arrays and gate scalars also match. The probe takes 17.484 seconds including independent replay and artifact work. This is not solver or method-comparison timing.

This is development evidence on exposed vectors, with zero solver runs. It does not reclassify any original rejection, prove impossibility of multiple-coordinate corrections, establish unseen effectiveness or supply a novel/native speedup. See the [frozen protocol](PROTOCOL.json), [complete records](evidence-v1/RESULT.json), [all arrays](evidence-v1/arrays.npz) and [bounded capture](probe-capture-v1/result.json).
