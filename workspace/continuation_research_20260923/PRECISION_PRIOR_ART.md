# Precision and mapping: additional prior-art check

Primary sources checked on 23 September 2026. These observations constrain novelty; they do not provide directly comparable Cerebras simulator timings.

| Work | Verified scope | Consequence for this project |
|---|---|---|
| Tezcan, Torun, Kosar, Kaya and Unat, SBAC-PAD 2022 | Row-wise precision selection, mixed-precision CSR and row permutation, GPU load balancing, Jacobi and cardiac-model evaluation. Repository abstract inspected; full text unavailable there. | Selecting accuracy per row or adding a mixed-precision solver application is established work. Didem Unat is a coauthor. |
| Graillat, Jezequel, Mary and Molina, SISC 2024 | Magnitude-based precision buckets, explicit rounding-error control and integration with Krylov solvers. Publisher abstract and bibliography inspected. | Accuracy-budgeted SpMV and Krylov convergence preservation are established research questions. |
| Liu, Wang, Gao and Ji, pSpMV, 2024 | Lossless coefficient partition into representable lower-precision formats, GPU kernels and evaluation across 2,554 sparse matrices. Open full text inspected, particularly sections 4–6. | Storage precision and arithmetic precision must be distinguished. Exact coefficient representation alone does not certify an identical floating-point product or accumulation. |
| Xu, He and Jin, 2025 | Hierarchical row/element precision selection, CSR-Vector improvements and GMRES integration. Publisher abstract inspected; full text access limited. | Hierarchical precision selection and solver-level evaluation are also prior art. |
| Leven and Head-Gordon, 2019 | Extended-Lagrangian auxiliary charges supply initial guesses for QEq; reported reductions in SCF iterations cover multiple chemical systems. Abstract inspected in this check. | A cold-start-only result is insufficient for a claim about repeated molecular-dynamics charge solves. Warm starts are a necessary baseline. |

Sources:

- [SBAC-PAD 2022 author repository](https://research.sabanciuniv.edu/id/eprint/45359/)
- [Adaptive Precision Sparse Matrix–Vector Product and Its Application to Krylov Solvers](https://epubs.siam.org/doi/10.1137/22M1522619)
- [pSpMV](https://link.springer.com/article/10.1007/s42514-024-00195-x)
- [Hierarchical precision selection](https://link.springer.com/article/10.1007/s42514-024-00202-1)
- [Extended-Lagrangian QEq](https://arxiv.org/abs/1905.10872)

## Current research inference

The current implementation retains FP32 coefficients and uses compensated FP32 accumulation. It is different from changing coefficient storage formats, but compensation itself is established. No new numerical algorithm is demonstrated.

The potentially useful question is which combination of ownership, communication and accumulation reaches an independently accepted solution at lowest total cost under per-PE memory limits. A credible answer requires a strong complete-row baseline, actual native convergence, matched measurement intervals, relevant starting guesses and more than one correlated trajectory. Our present data establish a saved-input accuracy/cost tradeoff and a host-model convergence difference. They do not yet establish this broader result.

The objective diagnostic also limits the application claim: ordinary endpoint charges already satisfy the current maximum-charge error bound. Their stricter residual failure must not be described as a demonstrated force, energy-conservation or molecular-dynamics failure.
