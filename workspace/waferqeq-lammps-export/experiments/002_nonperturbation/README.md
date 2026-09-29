# Exporter non-perturbation regression

This regression asks one narrow question: does deriving
`qeq/reaxff/export` from the pinned upstream fix alter the charges that LAMMPS
computes? The harness runs the same deterministic official 105-atom CHO input
against two separately built trees at the same pinned commit:

1. the untouched tree uses `qeq/reaxff`;
2. the overlay tree uses `qeq/reaxff/export`.

The fix style is the only input variable that differs. Both runs use the same
force field, initial coordinates, deterministic velocity seed, timestep,
neighbor settings, QEq tolerance, and four-step integration. At timesteps 0
through 4, LAMMPS writes `id q` in sorted tag order with `%.17g`, the C++
`double` `max_digits10` precision.

## Run

No network access is used. The two tree paths are required arguments, so the
harness does not depend on a particular machine layout. For the current EC2
layout, an invocation is:

```sh
python3 tools/run_nonperturbation_regression.py \
  --base-tree /home/ubuntu/waferqeq-tools/lammps-c4fe7a5b \
  --export-tree /home/ubuntu/waferqeq-tools/lammps-export-c4fe \
  --output-dir /home/ubuntu/waferqeq-tools/nonperturbation-001
```

By default each binary is `<tree>/src/lmp_serial`, and the official CHO files
come from `<base-tree>/examples/reaxff/CHO`. Override these independently with
`--base-bin`, `--export-bin`, and `--cho-dir`. The driver refuses non-empty
output directories and rejects either tree unless `git rev-parse HEAD` is the
repository's pinned LAMMPS commit.

The pinned LAMMPS input parser does not expand the `${cho_dir}` expression
inside a quoted `read_data` token, so the selected tree, CHO, input, output,
and binary paths must not contain whitespace. The driver rejects such paths
before launching either run.

## Acceptance and evidence

The default acceptance threshold is exact numeric equality (`--atol 0`). The
comparison also reports:

- whether the complete charge dumps are byte-identical;
- the number of textual charge mismatches;
- maximum absolute and RMS charge difference;
- maximum absolute difference for each timestep.

`result.json` records those metrics, the exact subprocess argument vectors,
tree commits, input hash, binary hashes, and generated `.wqeq` frame names.
The two charge dumps, LAMMPS logs, and captured driver output remain beside the
manifest. A nonzero tolerance may be stated explicitly with `--atol`, but any
such result should be reported as a quantified platform/compiler comparison,
not as bitwise non-perturbation.

Passing this test demonstrates non-perturbation for this pinned serial CHO
trajectory and build pair. It does not by itself prove equivalence for other
LAMMPS versions, compilers, MPI decompositions, or chemistry systems.
