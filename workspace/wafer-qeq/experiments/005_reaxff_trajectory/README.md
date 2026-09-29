# Experiment 005: chemistry-derived ReaxFF/QEq trajectory

Schema and numerical conventions are normative in
[`docs/chemistry-snapshot-v1.md`](../../docs/chemistry-snapshot-v1.md).

## Goal

Replace generated QEq-shaped matrices with consecutive frames produced by the
official LAMMPS ReaxFF implementation, while retaining an independently
reconstructed dense operator and FP64 KKT oracle.

The first fixture selects atom IDs 1-17 from LAMMPS's official CHO example.
Those atoms form one C5H12 molecule, which fits the current single-PE dense
kernel. LAMMPS performs the MD and source QEq solve; WaferQEq reconstructs the
exact serial `fix qeq/reaxff` operator from positions, atom types, and the
official `chi/eta/gamma` parameter table.

## Pinned source

- LAMMPS commit: `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`
- Official source configuration: `examples/reaxff/CHO/data.CHO`
- Force field: `examples/reaxff/CHO/ffield.reax.cho`
- QEq parameters: `examples/reaxff/CHO/param.qeq`
- Source license: GPL-2.0-only
- Force-field provenance: Chenoweth, van Duin, and Goddard, J. Phys. Chem. A
  112, 1040-1053 (2008)

Raw source files and generated arrays remain ignored until redistribution and
project licensing are resolved. The generated manifest declares
`local-only-pending-review` and records their identities and hashes; do not
force-add those artifacts before review.

## Generate

```bash
python3 experiments/005_reaxff_trajectory/generate.py \
  --lammps-root /path/to/lammps \
  --lmp /path/to/lammps/src/lmp_serial \
  --output data/generated/lammps-reaxff-cho-pentane-17-v1
```

The generator refuses an unpinned LAMMPS checkout or an existing output path.
It produces a deterministic NPZ payload, provenance manifest, raw logs, and a
validation summary. Source charges must agree with the independent dense KKT
oracle before the dataset is accepted.

Validate an existing local fixture independently with:

```bash
python3 tools/validate_chemistry_trajectory.py \
  data/generated/lammps-reaxff-cho-pentane-17-v1 \
  --tolerance 2e-9
```

The source charges, original FP64 KKT oracle, f32-rounded KKT oracle, and
Fabric Simulator result are four separately labeled quantities. The first two
are checked during generation. Simulator execution is a subsequent consuming
experiment and no WSE-3 result is implied by successful dataset generation.

For a simulator run, compile the shared single-PE dense kernel with `N=17`, then
pass the dataset directory to Experiment 004's host with `--trajectory`. Do not
use `--require-previous-benefit` for this first chemistry workload: whether a
predictor helps is a measured outcome, not an acceptance condition.

With the SDK environment loaded, the complete validation, compile, and run
sequence is also available as:

```bash
bash experiments/005_reaxff_trajectory/commands.sh
```

## Reproducibility limits

The generator checks the exact LAMMPS `HEAD`, pins the MD seed and input
settings, and uses deterministic NPZ serialization. It records the source,
force-field, QEq-parameter, input, log, exporter-script, and payload hashes. It
does not yet reject a dirty LAMMPS checkout or record the compiler and LAMMPS
binary hash, so cross-platform byte identity is not claimed.

## Result

Both layers are now reported separately in [`RESULTS.md`](RESULTS.md):

1. source-versus-independent-FP64-KKT validation of the local fixture; and
2. cold, previous-frame, and extrapolated f32 solver measurements on the WSE-3
   Fabric Simulator, including the rounded-input oracle and device-versus-source
   errors.

Two byte-identical Fabric Simulator runs found a 1.81x steady on-PE cycle
speedup for previous-frame reuse and 2.57x for linear extrapolation versus cold
starts. These are simulator cycle ratios for this 17-atom, one-PE kernel, not
WSE-3 hardware timing or a chemistry-general performance claim.
