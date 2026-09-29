# Centering strengthens the auxiliary baseline on all three development frames

All three fixed cold cases passed the unchanged original-problem residual,
charge-error and neutrality gates. Each ran once, with no policy tuning or best
iterate selection. The independent auditor replayed every saved H product,
recurrence event and work counter. References were reused only by the auditor.

| Frame | Method | Useful H products | Prospective matrix traversals | SUM values | Mathematical SUM phases |
|---|---|---:|---:|---:|---:|
| 1 | Uncentered paired auxiliary | 116 | 62 | 264 | 149 |
| 1 | Centered paired auxiliary | 94 | 50 | 212 | 119 |
| 1 | Residual-update projected | 55 | 55 | 248 | 193 |
| 7 | Uncentered paired auxiliary | 114 | 61 | 260 | 147 |
| 7 | Centered paired auxiliary | 97 | 51 | 218 | 121 |
| 7 | Residual-update projected | 55 | 55 | 248 | 193 |
| 15 | Uncentered paired auxiliary | 116 | 61 | 264 | 147 |
| 15 | Centered paired auxiliary | 97 | 51 | 218 | 121 |
| 15 | Residual-update projected | 58 | 58 | 266 | 208 |

Centering reduced auxiliary refinement rounds from two to one in every case.
The centering SUM, division and 105 FP32 subtractions are included. Paired
schedules include every product and all single-lane tails; the centered width
counts are 44 double / 6 single, 46 / 5, and 46 / 5 traversals respectively.
Mathematical SUM phases exclude native lifecycle guard collectives.

| Frame | True represented residual | Maximum charge error | Scaled neutrality |
|---|---:|---:|---:|
| 1 | 3.5171e-7 | 5.5956e-7 | 1.2065e-8 |
| 7 | 2.6902e-7 | 3.8080e-7 | 1.2653e-8 |
| 15 | 2.6374e-7 | 4.2018e-7 | 3.2336e-9 |

The limits remain 1e-6, 1e-6 and 2^-24. Source-H64 endpoint checks also passed,
and remain a separate diagnostic rather than a replacement acceptance target.

## Research implication

The centered paired auxiliary baseline has fewer prospective traversals and
mathematical SUM phases than residual-update projected CG on these frames.
A claim that the projected formulation is preferable based on its smaller
scalar H count is therefore unsupported. A paired traversal performs up to two
products and needs additional vector storage; these counts do not establish
which implementation is faster. The decisive comparison still needs accepted
native solves with the centered paired baseline and matched timing boundaries.

This is a useful baseline-strengthening result using a known invariance of QEq,
not a new centering method. Frames 1, 7 and 15 come from the existing development
trajectory and do not establish independent generalization.

Evidence: `audit-result-v1.json` SHA
`d2c82b62657b5baf94fb21064db09dfc03ccc9cd04dc922cd48265c6a7c74002`;
prospective plan `98e3b1165654195328ad7d1838433ce1c0fa4da00670c28d64625302411be509`.
All 3/3 outcomes are included. Three production cases took approximately
0.93/0.88/0.88 seconds; the saved audit took 13.61 seconds. These wall times
describe local analysis overhead, not native performance.
