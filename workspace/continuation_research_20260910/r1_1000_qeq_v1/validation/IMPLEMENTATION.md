# R1_1000 source-qualification adapter

Prepared only; no actual source-frame evaluation has run through this component.

The original validator remains untouched at
`water3000_source_qualification_20260909/v1/sparse_validation.py`
(SHA-256 `ebc32972794a51f8c9c729adb05c4cb6a48ad7615f2e9013eb6c25aa6b9c86e3`).
The new parser, sparse assembly, dump parser, periodic displacement checks and
residual formulas are AST-identical to that preserved implementation.

The adapter replaces only initial-frame reconstruction hashes and exact edge/nnz
counts with an independently built, caller-pinned R1_1000 reconstruction manifest.
Its three artifacts are authenticated before loading and rehashed after validation.
The manifest must also bind the frozen source snapshot, its accepted audit, the
unchanged force field, and the caller-pinned prepared-input provenance.

All raw pair rows, IDs, minimum-image displacements and values are compared before
any CSR numerical comparison. A missing zero-valued pair fails even if both CSR
matrices are identical. The original parser still sums duplicate/self-image
contributions correctly; this particular qualified cell separately requires unique
images and no self pairs. Matrix and geometry tolerances remain2e-12 absolute.

The source gate still requires raw b_s=-chi, b_t=-1, exact zero predictors,
timestep0/fix1, tolerance1e-6/maxiter400/history4, the unchanged weighted-residual
limit, 5e-12-scaled charge reconstruction, and1e-10 absolute charge neutrality.
There is no CLI tolerance override. Stock/exporter dumps must match both bytes
and parsed fields. Fresh-fix charges are not compared to MD predictor-history
charges. A completed evaluation makes five host sparse H applications, distinct
from the captured source counts; early inventory rejection makes none.

CLI: `sparse_validation.py --export PATH --stock-dump PATH --export-dump PATH
--reconstruction-manifest PATH --reconstruction-sha256 SHA
--input-provenance-sha256 SHA --output-dir NEW_DIRECTORY`.

Use a parent-owned120-second hard process bound, single-thread numerical libraries
and `-B`. Internal phase guards and final receipts supplement that bound; they are
not a hard asynchronous timeout. Failed/partial new output is preserved.

`tests-v1/receipt.json`:41 focused tests passed on the sole test invocation,
0.4220 seconds active wall and0.421875 seconds process CPU; parent-observed whole
process wall0.64115 seconds. Tests include malformed/truncated records, duplicate
and self-image assembly, raw signs, exact byte comparison, missing zero pairs,
fixed tolerances, inventory-before-matrix ordering, manifest/content mutations,
no-clobber failure capture, and unchanged-function AST comparison.
No source matrix, reference solution, candidate trajectory, SSH or device was run.

Frozen validator SHA-256:
`d80bfadeee649b4a6d0b0a02f55fff97415c9be1efd1b9329949dc5767c6f731`.
Frozen test SHA-256:
`67d0e25e185c90c9f7f160d5ae5756f52a5a8b015f7410f17d7f878a4bf1f672`.

Validation/data-quality workflow influenced the raw-inventory-before-CSR gate and
the explicit separation of source qualification from physical or solver claims.
