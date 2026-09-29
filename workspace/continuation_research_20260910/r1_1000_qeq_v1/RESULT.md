# R1_1000: new QEq source and represented-matrix reference

The fresh-fix source operator for the first preselected evolved water3000
geometry passed complete numerical qualification. This closes the source-data
gap for testing the three unchanged FP32 policies on a second geometry.

## What was checked

The geometry is the accepted R1 step1000 snapshot (0.5ps), with3000atoms,
1000oxygen and2000hydrogen, in the original periodic31.0430456Angstrom cube.
Four coordinates were wrapped into the original cell with zero measured periodic
equivalence error. Atom IDs/types and the force field were unchanged.
Fresh QEq starts with zero auxiliary predictors; MD warm-history charges are
kept as provenance and are not required to equal fresh-fix charges.

One SSH connection ran exactly one stock run0 and one exporter run0. Both
terminated normally, and all31files were retrieved in that connection.
The stock/exporter full-precision state dumps are byte-identical.
No integration, candidate solver, compiler, simulator or hardware ran remotely.

Independent coordinate/force-field reconstruction examined all4,498,500unordered
atom pairs without consulting the exported edge list. The628,301retained raw
pairs match the source inventory exactly. The canonical symmetric matrix has
1,259,602nonzeros and a maximum449entries per row. Maximum entry disagreement
is2.413686255344843e-14, below the fixed2e-12absolute tolerance.

Both source auxiliary solves meet the unchanged source-weighted residual gate:
7.93237e-7 and8.24144e-7 against1.05e-6. They used39and31matvecs including
their initial residual products (38and30CG updates). Charge reconstruction
differs by at most1.11e-16 e; absolute total charge is9.51e-14 e.
These source stopping and work definitions differ from the candidate policies.

## New reference

The qualified coefficients and electronegativities were cast once to FP32.
Reference computations interpret these stored values in FP64. One auxiliary
factorization and a separate augmented KKT factorization produced charge vectors
agreeing within4.663e-15 e. Both pass the frozen residual and neutrality gates.
This is a new reference for this geometry, not the development-frame reference.

The solver-only bundle contains just H32 and chi32/B32/w32. It contains no H64,
reference charges, saved trajectories or reference paths. The vector file's hash
matches the earlier geometry because atom types and Jacobi diagonal data are
unchanged; it was regenerated and verified from this newly qualified source.
The matrix and reference have new identities.

The independent saved-reference audit passed on its sole actual invocation
(0.973wall/0.921875whole-childCPU seconds). It checked exact coefficient/vector
construction, saved auxiliary and KKT equations, metadata and complete reference
isolation without another factorization or solve. All source/reference gates
for the subsequent policy comparison are complete.

## Limits and preserved failure

An initial local custody audit rejected equivalent JSON metadata because its
expected nested key order differed from the producer's sorted order. The source
and retrieved files were correct and unchanged. A separate reviewed v2 checker
compares exact LF bytes from the authenticated payload after semantic agreement;
seven synthetic test groups and its actual audit passed. The failed v1 audit,
its source and all captured evidence remain preserved. No SSH or science retry
was used for this correction; numerical thresholds were unchanged.

This result establishes data/reference readiness, not candidate reliability,
chemical accuracy, equilibrium, positive definiteness, speedup or publication
readiness. The six-snapshot plan is unchanged; the other five cases remain pending.

## Evidence

- Source-pair custody: custody/actual-v2/result.json
- Full periodic reconstruction: reconstruction/evidence-v1/reconstruction_manifest.json
- Numerical source validation: validation/evidence-v1/validation.json
- New represented-H32 reference: reference/evidence-v1/result.json
- Independent reference audit: reference/review/actual-v1/result.json
- Reviewed plans: PLAN.md, REFERENCE_PLAN.md and ROOT_REFERENCE_GATE.md
- Whole-process receipts: transport-capture/capture.json, reconstruction-run-v1,
  custody-run-v1/v2, validation-run-v1 and reference-run-v1
