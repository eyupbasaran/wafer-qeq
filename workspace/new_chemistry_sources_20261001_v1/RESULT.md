# Three new QEq chemistry sources

All three prospectively prescribed source cases passed: AuO (960 atoms), FeOH3 (105 atoms), and ZnOH2 (105 atoms), with 16 consecutive frames each. Nine bounded serial LAMMPS runs completed, all evidence was retrieved and hash-verified, and all three exact receipts were acknowledged with VM shutdown unarmed. No case was discarded or replaced. No candidate solver has yet been evaluated on these inputs.

This removes one concrete limitation of the preceding host experiments: their exclusive reuse of the already exposed water3000 and CHO105 sequences. It does not establish a new algorithm, a speedup, physically validated chemistry, or a publication-ready contribution.

## Prescribed experiment

The recipes, source files, binaries, controller, qualification tests and numerical validator dependencies were frozen before the first new source run. The cases were selected from the pinned official LAMMPS examples before looking at candidate performance. Each retained its explicit type mapping, force field and `param.qeq`. Every initial atomic charge was zero. The common recipe used 500 K velocities with seed 20261001, a 0.25 timestep, 100 burn-in steps, and a new QEq fix with zero histories for production steps 0 through 15. Source QEq tolerance was 1e-12 and maximum iterations 1000.

For each case the prescribed order was stock LAMMPS, exporter A, exporter B. The two exporters were planned repeats, not retries. The entire sorted position, type and charge dump was byte-identical across all three runs; every raw exported frame was byte-identical between the two exporter runs. The nine child processes exited successfully and their process-group termination was checked. Each had a 180-second wall and 170-second CPU limit. The complete case supervisor had a 650-second bound, with separate transport, retrieval, validation and acknowledgement budgets.

| Source | Atoms and composition | Frames | Minimum eigenvalue across frames | Maximum source charge error against independent direct solve |
|---|---|---:|---:|---:|
| AuO | 960: Au384 O576 | 16 | 2.66511273796908 | 2.1949664308351657e-11 |
| FeOH3 | 105: Fe15 O45 H45 | 16 | 4.636065775942265 | 1.0632716929137587e-11 |
| ZnOH2 | 105: Zn21 O42 H42 | 16 | 4.440622554236453 | 7.636336007976752e-12 |

Eigenvalues refer to the exported double-precision QEq matrices. They are numerical properties of these represented systems, not statements about the physical validity of their force fields.

## Numerical checks

The preserved exporter parser and source-validation gates were applied to all 48 unique frames. The checks cover metadata, finiteness, stable atom identities and parameters, complete contiguous steps, canonical edge records, neutrality, positive definiteness, both source CG iteration counts, recomputed Hs and Ht residuals, charge reconstruction and KKT stationarity. Native s and t predictor histories matched exactly, including the initially zero histories. Repeated periodic contributions were accumulated, never deduplicated.

Only the cubic pure-Python Cholesky and smallest-eigenvalue numerical kernels were replaced with SciPy kernels in the local validator; the original source gates, parser and history logic were retained. Small SPD and non-SPD qualification tests precede source execution. Each source charge was also checked against a separate dense Cholesky two-RHS solution. Maximum KKT errors were 1.29318e-10, 1.19488e-10 and 9.74278e-11 for AuO, FeOH3 and ZnOH2, respectively, against the preserved 1e-8 absolute gate.

The represented FP32 matrix is the assembled double-precision dense matrix cast once to FP32; chi is separately cast to FP32. Each of these represented systems has its own independently computed FP64 reference solution. Original source charges are not silently reused as the FP32 reference. Maximum differences between that reference and source charges are 2.90169e-7 (AuO), 1.54431e-7 (FeOH3) and 1.35341e-7 (ZnOH2). These are representation differences, not candidate errors.

## What remains to be tested

The next comparison fixes the SciPy FP64 projected-CG recurrence, stopping policy, callbacks, precision and online FP32 gate while changing the preconditioner. Constrained Jacobi and fixed first-frame degree32 FSAI will share the constrained-inverse formulation. Construction, conversion, constrained initialization, every application and history management must all be charged. Existing projected Jacobi, standard MINRES and direct Cholesky provide practical controls. Candidate executables and their qualification must be frozen before performance evaluation on these new systems.

The previous library-control study still stands: stronger standard controls can beat the preserved FP32 FSAI implementation. There is no custom full-size Cerebras speedup. The new source qualification neither supersedes that negative evidence nor changes any prior acceptance result.

## Evidence and limits

- `PROTOCOL.json`, `PREPARATION.json` and `QUALIFICATION.json` bind prospective choices, source identity and 21 local harness checks.
- `SOURCE_RECEIPT.json` and `original-source/` preserve the 19 fetched upstream files and exact executable identities.
- `runs-v1/` contains each launch, all raw exports and logs, complete inventories, receipts and acknowledgement captures. Binary tar streams use the transport's historical `stdout.txt` filename; they are not plain text.
- `validation-v1/` contains the three full validation reports and 48 NPZ files holding source and separate represented-H32 references. These files must be separated into solver-only and reference-only inputs before a performance run.
- `SUMMARY.json` and `reconcile-capture-v1/` independently reconcile all cases, captures and identities.

This is one trajectory per prescribed chemistry, not a broad chemical population study. Deterministic exporter repeatability is not independent physical sampling. No candidate recurrence replay, native FSAI execution or publication novelty claim is implied. The upstream force-field warnings and licensing material are preserved; the repository remains private and no public redistribution permission is inferred. The work used the existing pinned VM, without resizing, purchasing resources, invoking Cerebras compilation or executing physical WSE.
