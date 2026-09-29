# Chemistry trajectory schema v1

## Status and scope

`waferqeq.chemistry-trajectory` version 1 is the on-disk contract between a
chemistry producer and WaferQEq's host validation and simulator experiments.
It stores a fixed set of atoms over at least two ordered frames, one dense QEq
operator per frame, and charges produced by the source chemistry code.

The schema is a numerical interchange format. It does not assert that the
force field is chemically accurate, that the source charges are an exact
solution, or that any result was measured on Cerebras hardware. Those are
separate provenance, validation, and execution claims.

The implementation is
[`src/waferqeq/chemistry.py`](../src/waferqeq/chemistry.py). The independent
ReaxFF/QEq reconstruction used by the first fixture is
[`src/waferqeq/reaxff_qeq.py`](../src/waferqeq/reaxff_qeq.py).

## Dataset layout

A dataset is a directory with two required files:

```text
dataset-directory/
  manifest.json       UTF-8 JSON metadata and payload identity
  arrays.npz          NumPy arrays; the name comes from manifest.payload
  source-evidence.npz Optional, separately versioned producer evidence
```

`validation.json` and `raw/` are outputs of the Experiment 005 generator, not
part of the core schema. The loader rejects a missing manifest or payload. The
payload name must be a nonempty path relative to the dataset directory, and
path traversal outside that directory is rejected.

NPZ members are loaded with `allow_pickle=False`. Object arrays and other
payloads that require pickle are therefore not accepted.

Producer-specific predictor and iteration data must not be added to
`arrays.npz`; unknown members are rejected. The exact LAMMPS exporter converter
instead references a separately checksummed and versioned
`source-evidence.npz` from an otherwise optional top-level manifest member.
See [`lammps-export-converter-v1.md`](lammps-export-converter-v1.md). The core
trajectory loader retains that metadata but does not require producer evidence.

Let `N = atom_count` and `T = frame_count`. Version 1 requires `N >= 1` and
`T >= 2`.

## Manifest contract

The following top-level members are required.

| Member | Version 1 requirement |
| --- | --- |
| `schema` | Exact string `waferqeq.chemistry-trajectory`. |
| `schema_version` | Integer `1`. |
| `dataset_id` | Stable dataset identifier. The current loader converts the value to a string but producers should write a nonempty string. |
| `payload` | Nonempty relative path to the NPZ payload. |
| `payload_sha256` | Lowercase SHA-256 hex digest of the payload bytes. |
| `units` | Exact canonical-units object shown below. |
| `objective` | Exact string `chi^T q + 0.5 q^T H q`. |
| `operator` | Exact string `dense`. |
| `atom_count` | `N`, consistent with every atom dimension in the payload. |
| `frame_count` | `T`, consistent with every frame dimension in the payload. |
| `frames_consecutive` | The JSON Boolean `true`. |
| `source` | Provenance object containing at least `engine`, `exporter`, `force_field`, and `qeq`. |
| `license` | Object describing source and generated-data redistribution status. |

The canonical `units` object is:

```json
{
  "position": "angstrom",
  "cell": "angstrom",
  "charge": "elementary_charge",
  "energy": "eV",
  "electronegativity": "eV_per_elementary_charge",
  "hessian": "eV_per_elementary_charge_squared",
  "time": "femtosecond"
}
```

The object must compare exactly with this mapping. Version 1 performs no unit
conversion.

`frames_consecutive: true` is a producer assertion about consecutive producer
frames or exporter invocations. The loader verifies that `source_timestep` is
strictly increasing, but it does not require adjacent values to differ by
exactly one. The exact LAMMPS converter records its constant engine-timestep
cadence separately as `source_timestep_stride`.

The loader requires the four named `source` children to exist but does not
standardize all of their inner keys. A publishable producer should record, at
minimum, the source engine version or commit, exporter identity, force-field
identity and checksum, QEq style and convergence settings, input identity, and
all random seeds. Experiment 005 writes this richer provenance profile.

Unknown top-level manifest members are retained as metadata. Unknown NPZ
members are rejected.

## Array contract

All dimensions use the fixed atom order defined by `atom_ids`. Atom identity,
atomic number, and source atom type are stored once and therefore cannot vary
between frames in version 1.

| NPZ member | Shape | Accepted dtype | Meaning and checks |
| --- | ---: | --- | --- |
| `atom_ids` | `(N,)` | Any NumPy integer dtype | Positive and unique source atom IDs. Exposed by the loader as immutable `int64`. |
| `atomic_numbers` | `(N,)` | Any NumPy integer dtype | Element atomic numbers in atom order. Exposed as immutable `int64`. |
| `atom_types` | `(N,)` | Any NumPy integer dtype | Source force-field/QEq type IDs in atom order. Exposed as immutable `int64`. |
| `frame_index` | `(T,)` | Any NumPy integer dtype | Must equal `0, 1, ..., T-1` exactly. |
| `source_timestep` | `(T,)` | Any NumPy integer dtype | Source-engine timestep; values must be strictly increasing. |
| `positions` | `(T,N,3)` | Exactly `float64` | Finite Cartesian coordinates in angstrom. |
| `electronegativity` | `(T,N)` | Exactly `float64` | Finite `chi` vector in eV/e. |
| `hessian` | `(T,N,N)` | Exactly `float64` | Finite dense `H` in eV/e^2. Each frame must be symmetric and positive definite. |
| `total_charge` | `(T,)` | Exactly `float64` | Finite constraint target `Q` in elementary charge. |
| `source_charges` | `(T,N)` | Exactly `float64` | Finite charges exported by the source solver. They are not the WaferQEq oracle. |
| `source_converged` | `(T,)` | Exactly `bool` | Source solver's convergence declaration for each frame. |

Symmetry is checked with `rtol=1e-12` and `atol=1e-12`. Positive definiteness
is checked by an FP64 Cholesky factorization when each `QEqProblem` is created.
This is deliberately stricter than positive definiteness only on the
charge-conserving subspace.

Two periodic members are optional, but they must occur together:

| NPZ member | Shape | Dtype | Meaning |
| --- | ---: | --- | --- |
| `cell` | `(T,3,3)` | Exactly `float64` | Per-frame cell matrix in angstrom; each matrix must be nonsingular. |
| `pbc` | `(T,3)` | Exactly `bool` | Periodicity flag for each lattice coordinate. |

The dense `hessian` is authoritative after loading. Version 1 validates
`cell`/`pbc` but does not expose them on `ChemistryFrame` or reconstruct `H`
from them. They remain evidence for reproducing the exported operator.

`source_iterations` is a reserved optional NPZ member. The current loader
permits it but neither validates its shape or dtype nor exposes it. Producers
should omit it until a later schema revision defines its semantics.

## Objective, constraint, and sign convention

For every frame WaferQEq defines

```text
minimize    chi^T q + 0.5 q^T H q
subject to  1^T q = Q.
```

The Lagrangian is

```text
L(q, lambda) = chi^T q + 0.5 q^T H q + lambda (1^T q - Q),
```

so stationarity and the independent KKT system are

```text
H q + chi + lambda 1 = 0

[ H   1 ] [ q      ]   [ -chi ]
[ 1^T 0 ] [ lambda ] = [  Q   ].
```

The minus sign belongs on `chi` in the KKT right-hand side. A dataset using a
different QEq energy or multiplier sign is not version 1, even if its arrays
have the same shapes.

## Periodic and ReaxFF reconstruction convention

The standalone reconstruction treats each **row** of `cell` as a lattice
vector. For a Cartesian displacement `d`, it computes

```text
f = d @ inverse(cell)
f[k] = f[k] - round(f[k])  for each periodic lattice coordinate k
d_minimum_image = f @ cell.
```

This convention supports a finite nonsingular 3-by-3 cell in the reconstruction
routine. The Experiment 005 LAMMPS dump parser is narrower: it creates a
diagonal cell from orthorhombic box bounds and is not a triclinic dump parser.

For LAMMPS QEq parameters `chi`, `eta`, and `gamma`, the reconstructed operator
uses

```text
H_ii = eta[type_i]

shield_ij = (gamma[type_i] gamma[type_j])^(-3/2)
H_ij = Tap(r_ij) 14.4 / (r_ij^3 + shield_ij)^(1/3),  r_ij <= cuthi
H_ij = 0,                                             r_ij > cuthi.
```

`r_ij` is the minimum-image distance in angstrom. The Coulomb factor is the
exact `14.4` value used by LAMMPS's `fix qeq/reaxff` implementation. `Tap` is
the same seventh-degree polynomial, evaluated in the same Horner ordering, as
constructed by `taper_coefficients(cutlo, cuthi)` in the reconstruction code.
A distance at or below `1e-12` angstrom between distinct atoms is rejected.

The `eta` value in a LAMMPS `itype chi eta gamma` parameter file is already the
doubled raw ReaxFF hardness used on the diagonal of `H`; WaferQEq applies no
additional factor of two. Parameter type IDs must be positive and contiguous
from one.

## Three distinct numerical references

The following results must not be conflated:

1. **Source charges** are the FP64 values serialized in `source_charges`, such
   as the charges dumped after LAMMPS `fix qeq/reaxff`. `source_converged` is a
   source-engine claim.
2. **Original FP64 oracle** is an independent dense solve of the saved
   `(H, chi, Q)` KKT system. It tests whether the source result and the
   independently reconstructed operator describe the same numerical problem.
   It is not chemical ground truth.
3. **f32-rounded oracle and device result** belong to a simulator or WSE
   experiment, not to this dataset. The experiment rounds `H`, `chi`, and `Q`
   to f32, promotes those rounded values to FP64 for a second KKT reference,
   and compares the f32 device solve with that rounded-input oracle. A direct
   device-versus-source difference contains both input-rounding and iterative
   solver effects.

No oracle charges or f32/device charges are stored in the version 1 payload.
They must be computed and labeled by the consuming experiment.

`validate_chemistry_trajectory` fits the source result's scalar multiplier as
`-mean(H @ source_charges + chi)`, then records the charge residual,
stationarity infinity norm, scaled KKT backward error, charge maximum and RMS
error versus the original FP64 KKT solve, and the condition number of `H`.
Validation rejects any frame marked unconverged. Its default gates are `1e-8`
for charge residual, scaled KKT backward error, and maximum charge error versus
the oracle. The Experiment 005 generator uses its stricter default of `2e-9`
for all three gates.

## Experiment 005 pinned fixture

The first producer profile is `lammps-reaxff-cho-pentane-17-v1`:

- LAMMPS commit `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`;
- source `examples/reaxff/CHO/data.CHO`;
- source atoms 1 through 17, interpreted as one C5H12 molecule with 12 type-1
  hydrogen atoms and 5 type-2 carbon atoms;
- `examples/reaxff/CHO/ffield.reax.cho`, mapped as `H C`;
- `examples/reaxff/CHO/param.qeq` for the explicit QEq parameter table;
- serial traditional-make LAMMPS build with the REAXFF package;
- periodic 25-angstrom orthorhombic box and total charge zero;
- default 100-step equilibration, 500 K Langevin thermostat, 0.25 fs timestep,
  seed `20260719`, then 16 frames dumped every timestep;
- `fix qeq/reaxff` every step with `cutlo=0`, `cuthi=10` angstrom, tolerance
  `1e-12`, and at most 1000 iterations.

The generator verifies that the checkout's `HEAD` equals the pinned commit and
records source-file, parameter-file, input, log, exporter-script, and payload
hashes. It does not verify that the checkout is clean and does not currently
record the LAMMPS executable, compiler, or linked-library hashes. Those are
known reproducibility limits that should be closed before a definitive
cross-platform artifact release.

Given identical arrays, NPZ serialization is deterministic: member names are
sorted, member timestamps are fixed, and the archive is stored without
compression. Pinned source, input, and random seed improve trajectory
reproducibility, but byte-identical MD arrays across compilers or platforms are
not promised.

A minimal source build and generation sequence is:

```bash
git clone https://github.com/lammps/lammps.git /path/to/lammps
git -C /path/to/lammps checkout c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf
make -C /path/to/lammps/src yes-REAXFF
make -C /path/to/lammps/src -j4 serial

python3 experiments/005_reaxff_trajectory/generate.py \
  --lammps-root /path/to/lammps \
  --lmp /path/to/lammps/src/lmp_serial \
  --output data/generated/lammps-reaxff-cho-pentane-17-v1

python3 tools/validate_chemistry_trajectory.py \
  data/generated/lammps-reaxff-cho-pentane-17-v1 \
  --tolerance 2e-9
```

The output directory must not already exist; the generator refuses to
overwrite it.

## Unsupported in version 1

Version 1 does not represent or validate:

- sparse or matrix-free operators;
- an operator that is indefinite or only subspace-positive-definite;
- a single isolated snapshot;
- changing atom count, identity, element, or atom type across frames;
- per-frame forces, velocities, bonds, energies, or source residual histories;
- a triclinic LAMMPS custom-dump import;
- arbitrary objective, sign, or unit conventions;
- source chemical accuracy; or
- WSE-3 hardware execution.

Nonzero `total_charge` is representable by the general schema and KKT oracle,
but the pinned LAMMPS `fix qeq/reaxff` fixture is neutral and does not establish
a nonzero-charge source workflow.

## Checksums, licensing, and publication boundary

`load_chemistry_trajectory` verifies `payload_sha256` by default. Passing
`verify_checksum=False` is available for debugging and is not acceptable for a
reported experiment. Nested provenance hashes are recorded but are not fetched
or revalidated by the loader; artifact preparation must audit them separately.

The pinned fixture declares copied LAMMPS source artifacts as
`GPL-2.0-only` and declares generated-dataset redistribution status as
`local-only-pending-review`. Consequently, `data/raw/`, `data/generated/`, and
all NPZ files are ignored by Git. Do not publish or force-add the copied force
field, parameter file, extracted input, raw trajectory, or generated payload
until their redistribution and project-license treatment has been reviewed.

The manifest, generation recipe, validation method, and checksums can be
reviewed without claiming that the local payload itself is redistributable.
