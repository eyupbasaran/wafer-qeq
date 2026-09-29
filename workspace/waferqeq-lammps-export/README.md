# WaferQEq LAMMPS Exporter

This GPL-separated overlay adds `fix qeq/reaxff/export` to one pinned LAMMPS
revision. It executes the upstream `FixQEqReaxFF` solver unchanged, then emits
the exact assembled sparse matrix, both right-hand sides, and final charge
vector after each QEq solve. Its purpose is to create auditable chemistry
workloads for WaferQEq without reconstructing neighbor decisions externally.

Supported upstream commit:

`c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`

The exporter is intentionally fail-closed:

- exactly one MPI rank is required;
- the fix group must contain every atom;
- assembled-matrix mode is required (`matfree` is rejected);
- external electric fields and `dual` CG are rejected in format v1;
- an unexpected/incomplete neighbor-list index set aborts the run;
- output I/O errors and attempts to overwrite an existing frame abort the run.

These constraints make v1 suitable for exact serial reference extraction.
They are not a claim of MPI or production-scale support.

## Build against the pinned source

Use a clean checkout at the exact commit. The installation script verifies the
commit before adding the two overlay files:

```sh
git clone https://github.com/lammps/lammps.git
git -C lammps checkout c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf
./tools/install-overlay.sh /absolute/path/to/lammps
```

For LAMMPS's traditional make build, refresh REAXFF after installing the
overlay and build serially:

```sh
make -C /absolute/path/to/lammps/src no-REAXFF
make -C /absolute/path/to/lammps/src yes-REAXFF
make -C /absolute/path/to/lammps/src -j4 serial
```

For CMake, configure the REAXFF package after installing the overlay:

```sh
cmake -S /absolute/path/to/lammps/cmake -B build \
  -D PKG_REAXFF=yes -D BUILD_MPI=no
cmake --build build -j4
```

## Use

Replace the ordinary fix style, leaving all upstream arguments unchanged:

```lammps
fix qeq all qeq/reaxff/export 1 0.0 10.0 1.0e-12 reaxff maxiter 1000
```

Select an existing output directory and invoke the serial binary:

```sh
mkdir -p exports
WAFERQEQ_EXPORT_DIR=$PWD/exports ./lmp_serial -in in.reaxff
python3 tools/validate_export.py exports/waferqeq_qeq_0.wqeq
python3 tools/validate_trajectory.py exports
```

The environment variable is optional; output otherwise goes to the process's
current directory. See [FORMAT.md](FORMAT.md) for the exact contract. Atom
identity is based on global tags, not local/ghost indices.

## Verification

The pure-Python parser and validator require no third-party packages:

```sh
python3 -m unittest discover -s tests -v
python3 -m py_compile tools/validate_export.py tools/validate_trajectory.py
```

The validator rebuilds dense `H`, checks positive definiteness, charge
conservation, constrained KKT stationarity, the final `s`/`t` linear solves,
and upstream `u = sum(s)/sum(t)`, `q = s - u*t`. It also requires each source
CG count to be below `max_iterations`; an export file by itself is not a
convergence claim. Predictor starts and exact per-RHS matvec counts support
direct comparison with accelerator starts.
`validate_trajectory.py` defaults to the publication sequence at timesteps
`0..15`; `--start` and `--count` select another exact contiguous range, while
`--infer-range` accepts any contiguous endpoints. It verifies stable atom
identity, chemistry parameters, cell/PBC, and the exact native four-frame
predictor recurrence, then reports aggregate residuals and CG accounting.
Compilation against the pinned LAMMPS tree is still the authoritative API
compatibility test.

The first full run is documented in
[`experiments/001_cho105_export/RESULTS.md`](experiments/001_cho105_export/RESULTS.md):
16 byte-reproducible 105-atom frames, exact native-predictor recurrence, an
independent dense KKT audit, and a byte-identical base-versus-exporter charge
regression.

## Scope and licensing boundary

All code in this repository is GPL-2.0-only; see [LICENSE](LICENSE) and
[NOTICE](NOTICE). Keep it as a sibling of the permissively licensed WaferQEq
accelerator repository. This repository does not redistribute LAMMPS itself,
force fields, or generated chemistry datasets. Numerical output and its
downstream licensing should be reviewed for the intended distribution; this
README is not legal advice.
