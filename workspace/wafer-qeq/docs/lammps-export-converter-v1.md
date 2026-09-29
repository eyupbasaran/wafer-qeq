# Exact LAMMPS QEq conversion and source evidence v1

`tools/convert_lammps_qeq_exports.py` consumes the GPL-separated exporter's
documented `WAFERQEQ_QEQ_SYSTEM 1` text files. It writes the ordinary
`waferqeq.chemistry-trajectory` version 1 dataset without extending
`arrays.npz`:

```text
dataset/
  manifest.json
  arrays.npz
  source-evidence.npz
```

The manifest references `source-evidence.npz` through a top-level
`source_evidence` object with schema
`waferqeq.lammps-qeq-source-evidence`, version 1, an exact array-name list,
and a SHA-256 digest. Predictor vectors, final auxiliary vectors, sparse edge
records, and CG counts live only in this separately versioned payload. A
consumer that only understands chemistry trajectory v1 can continue to load
`manifest.json` and `arrays.npz` unchanged.

## Conversion command

The source atom-type to element mapping is deliberately explicit. For the
official CHO example, use:

```bash
python3 tools/convert_lammps_qeq_exports.py /path/to/exports \
  --output data/generated/lammps-reaxff-cho105-exact-v1 \
  --dataset-id lammps-reaxff-cho105-exact-v1 \
  --type-map 1:H 2:C 3:O \
  --force-field /path/to/ffield.reax.cho \
  --force-field-name "official LAMMPS ffield.reax.cho"
```

The converter hashes but does not copy the force-field file. It refuses to
overwrite an existing output, requires at least two frames, sorts frames by
their numeric source timestep, checks a constant positive cadence, and
requires fixed atom identity and type. The mapping must cover exactly the
types present in the source frames; no type-to-element guess is made.
The cadence is stored explicitly as `source_timestep_stride`; the required
`frames_consecutive` flag means consecutive exporter invocations, not
necessarily unit-stride engine timesteps.

Version 1 conversion also requires a fresh predictor history: the first raw
`s0` and `t0` are exactly zero, every later start follows the pinned four-slot
LAMMPS recurrence, and per-type `chi`, `eta`, and `gamma` remain fixed. This
prevents silently stitching frames from unrelated runs.

## Dense operator reconstruction

The exported `eta` is the implicit diagonal. Every exported half-edge record
is accumulated independently. For distinct tags, value `v` contributes
`H[i,j] += v` and `H[j,i] += v`. When `tag_i == tag_j`, the record contributes
`H[i,i] += 2v`, matching the two endpoint updates in LAMMPS's sparse matvec.
Distinct periodic images are never deduplicated, even when their endpoint tags
are equal. The standard chemistry payload stores the resulting dense matrix.

The standard electronegativity array is built as `chi = -b_s`. Format v1 is
fail-closed and the converter also verifies that the separately exported
per-type `chi` agrees exactly, that `b_t == -1`, that the saved auxiliary
solutions meet the source CG tolerance, and that the source reports
convergence (`matvecs < max_iterations`).

## Auxiliary and multiplier signs

LAMMPS exports its raw second system as

```text
H t_raw = -1
q = s - u t_raw
u = sum(s) / sum(t_raw).
```

WaferQEq uses `H t_wafer = +1`, so the evidence payload explicitly stores

```text
t_wafer = -t_raw.
```

Both raw and normalized predictor/final `t` vectors are retained under names
that state their convention. The `s` sign does not change. With WaferQEq's KKT
stationarity convention `Hq + chi + lambda 1 = 0`, the corresponding
multiplier is

```text
lambda = -u.
```

The evidence stores both `source_u` and `wafer_lambda` and validates this
identity. Upstream `matvecs_s` and `matvecs_t` include the initial residual
matvec; `cg_updates_s` and `cg_updates_t` are stored separately as
`matvecs - 1`.

`validate_source_evidence_against_trajectory()` binds the two checksummed
payloads by atom IDs, frame indices, timesteps, electronegativity, source
charges, and the edge-reconstructed Hessian. It also reruns both auxiliary
residual checks and the `u`, charge, multiplier, and convergence algebra. A
concise result is persisted under `source_evidence.validation_summary` in the
manifest.

## Publication boundary

The conversion preserves raw frame and force-field SHA-256 identities in the
manifest. It does not redistribute the exporter, LAMMPS, or the force field.
The default generated-data status is `local-only-pending-review`; change that
label only after the intended artifact's licensing has been reviewed.
