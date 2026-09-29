# All saved centered checkpoints: result

The one saved-only evaluation and independent receipt/raw-array/work join passed for **all eight checkpoints**, including the four original online failures. No solver, factorization, native run, tolerance change or new accepted outcome was introduced. These are four previously used CHO development frames.

Each trajectory saved exactly two checked charge vectors. The first failed the original online gate; the second passed. There is no per-iteration charge-error curve between them.

| Frame | Paid H products, initial → final | Paid SUM values | Modelled paired H traversals | Modelled paired SUM phases | Fixed-charge force-component RMSE, eV/Å |
|---|---:|---:|---:|---:|---:|
| 0 | 73 → 97 | 161 → 218 | 38 → 51 | 88 → 121 | 4.690e-7 → 4.134e-8 |
| 1 | 72 → 94 | 159 → 212 | 37 → 50 | 86 → 119 | 4.927e-7 → 6.694e-8 |
| 7 | 73 → 97 | 161 → 218 | 38 → 51 | 88 → 121 | 6.103e-7 → 4.813e-8 |
| 15 | 72 → 97 | 159 → 218 | 38 → 51 | 88 → 121 | 6.822e-7 → 5.369e-8 |

The observed refinement interval costs 95 additional vector H products and 226 SUM values across the four trajectories. Under the retained legal paired schedule, it costs 52 additional matrix traversals and 132 SUM phases. These comprise 24.7%, 26.1%, 25.6% and 27.4% of the respective final totals. Pairing counts exclude native guards and imply no cycle or latency improvement. Force-component RMSE falls by 7.4–12.7×.

## What the diagnostic guides show

All four initial checks lie below the predeclared 1e-6 eV/Å force-component RMSE guide and above 1e-7; all four final checks lie below 1e-7 and above 1e-8. All eight lie below 1e-5. These guides have no asserted physical-acceptance meaning. Initial **maximum atom-vector** force errors remain 3.12e-6–4.42e-6 eV/Å; component RMS must not be read as a bound on every atom.

The initial online residuals are 2.14e-6–3.31e-6. Both a 1e-6 gate and the actual 5e-7 gate would reject every initial check. Therefore this two-point evidence **cannot isolate the extra cost caused by 5e-7 rather than 1e-6**, establish an adequate looser stopping policy, or identify the cheapest acceptable iteration. The four failures remain failures.

## Energy, reference and scope

The source-H64 quadratic charge-error energy falls from 7.88e-11–1.67e-10 eV to 6.80e-13–1.76e-12 eV. Raw signed energy gaps are dominated by small neutrality defects and can become larger after refinement. They change by `c * sum(q-qref)` under the constant electronegativity shift `chi + c`, so they are not gauge-invariant chemical-accuracy benchmarks. Raw q was never changed. The saved outputs preserve raw energy, quadratic, neutrality and reference-roundoff terms separately.

Represented-H32 reference charges evaluated with the source-H64 model have force-component RMSE 1.04e-8–1.70e-8 eV/Å, retained as the four quantization controls. The observable is the coordinate partial derivative of the exported QEq objective **at fixed q and cell**. It excludes full ReaxFF forces, charge-response derivatives and MD stability. These numbers support investigating an application-calibrated accuracy target; they do not provide that target.

## Evidence

- Frozen plan: `ae8052747188756e7e1c61256acf81bb1783c3c618ddbf19ba24227ee5144668`.
- Evaluation result: `f585f3a66bf9f3146c6a8ae372b05b2cf55811ef39a2e60398dd5778f787f853`.
- Full raw observations: `evaluation-v1/vectors.npz`; independent Horner/explicit-edge/`fsum` formula replay is recorded per observation.
- Independent command/termination, source/receipt, original-q bits, saved-force metrics, gauge decomposition and prefix-count joins: `audit-result-v1.json`.
- Seven source/selection tests and three receipt tests passed. The preserved first source-test failure was a transcribed prior-audit status literal; no observable evaluation had run then.
