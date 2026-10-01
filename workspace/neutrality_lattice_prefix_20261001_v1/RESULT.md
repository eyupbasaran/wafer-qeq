# Monotone distributed charge steps repair the four exposed AuO gates

A distinct, frozen saved-vector probe repairs all four exposed AuO neutrality rejections, including the frame13 two-pass projection fixed point. Each changed charge moves by at most one adjacent FP32 step, and the accurate absolute total charge strictly decreases at every kept step. All four proposed vectors pass the unchanged full online gate and independent original-equation quality tests. This is a qualification lead, not a newly completed solver or performance result.

The rule visits each coordinate once in storage order and keeps only steps that reduce accurate total charge. It stops at the first prefix passing both accurate neutrality and the original FP32 sum/L1 gate. Exactly one extra full original Kahan-H evaluation then decides acceptance. The corrected vector is not uniformly projected again; the original residual projection, reduction order and thresholds remain unchanged. No reference enters candidate selection.

| Exposed frame | Charges changed | Maximum absolute change | Full online residual | Online neutrality |
|---|---:|---:|---:|---:|
| 6 | 40 | 5.96046448e-8 | 4.94927349e-7 | 0 |
| 11 | 54 | 5.96046448e-8 | 4.81285213e-7 | 3.60576422e-8 |
| 12 | 4 | 5.96046448e-8 | 4.34610087e-7 | 3.60608254e-8 |
| 13 | 253 | 5.96046448e-8 | 4.82343523e-7 | 3.60639270e-8 |

The residual threshold is float32(5e-7), so the observed margins are small. Success on these vectors does not guarantee success with another method's return or after a corrected charge changes the next frame's predictor. The rule also has a sequential, potentially quadratic host scan cost; it is not a qualified wafer-scale algorithm.

All fourteen original vectors are retained, including ten already accepted returns left unchanged. All 18 original/proposed full H products independently match a row-major Kahan implementation bit-for-bit. Residual arrays and gate scalars are independently reconstructed; exact rational arithmetic verifies the final true-charge decrease and neutrality. Separate reference checks occur only after all proposals. The 16.828-second probe duration includes validation and storage, not a method timing.

The [protocol](PROTOCOL.json), [complete records](evidence-v1/RESULT.json), [arrays](evidence-v1/arrays.npz) and [bounded capture](probe-capture-v1/result.json) preserve all outcomes. The prior single-coordinate failure and every original solver rejection remain unchanged. Any subsequent live qualification requires its own freeze and must retain all five cases and five controls; this exposed probe does not establish novelty or publication readiness.
