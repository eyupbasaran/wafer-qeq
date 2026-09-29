# Data policy

No external chemistry payload is distributed in Git. The implemented,
versioned contract is documented in
[`docs/chemistry-snapshot-v1.md`](../docs/chemistry-snapshot-v1.md).

Generated QEq-shaped numerical fixtures live in Python code and are not
presented as production force-field parameterizations. Experiment 005 can
produce a local chemistry-derived LAMMPS ReaxFF/QEq trajectory under
`data/generated/`; that artifact remains local-only pending redistribution and
license review.

The version 1 directory layout is:

```text
dataset/
  manifest.json    schema, canonical units, provenance, license status,
                   dimensions, and the payload SHA-256
  arrays.npz       fixed-atom, multi-frame f64 dense QEq inputs and distinct
                   source-solver charges
  source-evidence.npz  optional separately versioned producer evidence; it is
                       referenced and checksummed by manifest metadata
```

Source charges are not oracle charges. Dataset validation independently solves
the saved FP64 KKT system; f32-rounded or device results are produced only by a
consuming experiment.

Large, restricted, or not-yet-reviewed datasets belong outside Git. Preserve a
pinned generation or retrieval recipe, source identities, convergence settings,
license status, and cryptographic checksums. Do not bypass the checksum gate in
a reported run.

The release-critical CHO105 closure is registered in
[`evidence/artifact-index-v1.json`](../evidence/artifact-index-v1.json) and
verified by `waferqeq_artifacts`. See the
[artifact-index guide](../docs/artifacts/ARTIFACT_INDEX_V1.md) for the exact
three-file inventory, local installation command, semantic checks, and
redistribution gate. Its empty source arrays are intentional: no public
retrieval location has been approved.
