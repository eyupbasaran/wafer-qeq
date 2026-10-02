# Source validation correction

The first source-validation script stopped at its hard-coded expectation of ten bibliography entries. The manuscript actually contains nine bibliography items, all cited: API, solver, theory, platforms, validation, foundational metamorphic testing, the ocean-software study, upstream discussion and PETSc. The LaTeX `thebibliography` argument `10` is a label-width hint, not an item count.

The preserved first script remains unchanged. `verify_manuscript_v2.py` changes only the expected bibliography count from ten to nine. No manuscript claim, dataset, numerical acceptance threshold or executed experiment is modified by this correction. The first validation wrote no success artifact. PDF compilation remains unverified for the separately recorded infrastructure failure.
