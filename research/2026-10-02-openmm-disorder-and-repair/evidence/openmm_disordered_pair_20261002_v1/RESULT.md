# Disordered electrode prediction was not confirmed

The registered identical-charge prediction failed for all three new seeded geometries. All nine groups completed normally, producing 15 official OpenMM 8.6.1 Reference charge vectors in nine Contexts and zero integration steps. The same-vector witness applies to none of the three PCG pairs. These are inconclusive acceptance results, not certified valid solves.

Each electrode coordinate was displaced by up to 3% of the 0.288 nm spacing, with all represented coordinates frozen before any solve. Widths differed by 1%. This removed exact lattice translational symmetry and produced within-sheet charge ranges of 0.0123–0.0140 e, rather than uniform plate charges. No seed was rejected, replaced or retuned.

| Seed | PCG maximum charge change in e | First-point PCG versus CG difference | Second cold PCG versus warm CG difference |
| --- | ---: | ---: | ---: |
| 20261002 | 4.6154008966e-7 | 1.2335772778e-8 | 1.4954318057e-7 |
| 91357 | 4.7170090871e-7 | 1.0068175389e-7 | 1.4986081016e-7 |
| 271828 | 4.6234924098e-7 | 1.0345529092e-7 | 2.6945950377e-7 |

Comparison differences use the registered maximum scaled charge metric. Five of six comparisons exceed the unchanged 1e-7 gate; only the first-point comparison for seed 20261002 passes. These failed controls prevent treating either method as a qualified charge baseline in this cohort. They do not by themselves prove a violation of the potential-residual contract.

The three warm CG pairs also change charge words. Native residual evaluation was not performed at these altered positions, so no individual endpoint is labelled a residual pass or failure. These 15 endpoints are not added to the 504 native-response cohort.

The result limits the positive narrative: the small-perturbation identical-vector witness has not been demonstrated beyond the ideal lattice fixtures. It does not show that exact symmetry is necessary for every possible false convergence, or that the normalized-preconditioner mechanism disappears. Those broader questions remain open. No follow-up amplitude or seed search was used to erase the failed prediction.

The driver completed in 776.329 seconds with a 435,761,152-byte peak committed-memory record. `protocol.json`, `GEOMETRIES_FROZEN.json`, all geometry files, raw outputs, guarded process receipts and `RESULTS.json` retain the complete run. `audit.py` separately checks stored word identities, geometry reconstruction and exact represented-value comparison gates without importing OpenMM or running science.
