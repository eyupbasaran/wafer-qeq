#!/usr/bin/env python3
"""Generate a small chemistry-derived QEq trajectory with pinned LAMMPS."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from waferqeq.chemistry import (  # noqa: E402
    CANONICAL_UNITS,
    deterministic_savez,
    load_chemistry_trajectory,
    sha256_file,
    validate_chemistry_trajectory,
)
from waferqeq.reaxff_qeq import (  # noqa: E402
    read_lammps_qeq_parameters,
    reconstruct_reaxff_qeq_problem,
)

DATASET_ID = "lammps-reaxff-cho-pentane-17-v1"
LAMMPS_COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
SOURCE_DATA = "examples/reaxff/CHO/data.CHO"
SOURCE_FORCE_FIELD = "examples/reaxff/CHO/ffield.reax.cho"
SOURCE_PARAMETERS = "examples/reaxff/CHO/param.qeq"
PENTANE_ATOM_IDS = tuple(range(1, 18))


def read_git_commit(checkout: Path) -> str:
    """Return HEAD without requiring git in minimal/container runtimes."""
    git = shutil.which("git")
    if git is not None:
        return subprocess.run(
            [git, "rev-parse", "HEAD"],
            cwd=checkout,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    git_dir = checkout / ".git"
    head = (git_dir / "HEAD").read_text(encoding="ascii").strip()
    if not head.startswith("ref: "):
        return head
    reference = head.removeprefix("ref: ")
    loose_reference = git_dir / reference
    if loose_reference.is_file():
        return loose_reference.read_text(encoding="ascii").strip()
    packed_refs = git_dir / "packed-refs"
    if packed_refs.is_file():
        suffix = f" {reference}"
        for line in packed_refs.read_text(encoding="ascii").splitlines():
            if not line.startswith(("#", "^")) and line.endswith(suffix):
                return line.split(" ", maxsplit=1)[0]
    raise ValueError(f"cannot resolve {reference} in {git_dir}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lammps-root", type=Path, required=True)
    parser.add_argument("--lmp", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--equilibration-steps", type=int, default=100)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--temperature", type=float, default=500.0)
    parser.add_argument("--timestep", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=20260719)
    parser.add_argument("--qeq-tolerance", type=float, default=1e-12)
    parser.add_argument("--qeq-max-iterations", type=int, default=1000)
    parser.add_argument("--max-source-charge-error", type=float, default=2e-9)
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    if args.output.exists():
        raise ValueError("--output already exists; refusing to overwrite it")
    if not args.lmp.is_file():
        raise ValueError("--lmp does not name a file")
    if args.frames < 2 or args.equilibration_steps < 0:
        raise ValueError("require at least two frames and nonnegative equilibration")
    if args.temperature <= 0.0 or args.timestep <= 0.0:
        raise ValueError("temperature and timestep must be positive")
    actual_commit = read_git_commit(args.lammps_root)
    if actual_commit != LAMMPS_COMMIT:
        raise ValueError(
            f"LAMMPS checkout is {actual_commit}, expected pinned {LAMMPS_COMMIT}"
        )
    for relative in (SOURCE_DATA, SOURCE_FORCE_FIELD, SOURCE_PARAMETERS):
        if not (args.lammps_root / relative).is_file():
            raise ValueError(f"LAMMPS checkout is missing {relative}")


def extract_pentane(source: Path, destination: Path) -> None:
    lines = source.read_text(encoding="utf-8").splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == "Atoms")
    except StopIteration as exc:
        raise ValueError("official CHO data file has no Atoms section") from exc
    atoms: list[tuple[int, int, float, float, float, float]] = []
    for raw in lines[start + 1 :]:
        fields = raw.split()
        if not fields:
            continue
        if len(fields) < 6:
            if atoms:
                break
            continue
        try:
            atom_id = int(fields[0])
            atom_type = int(fields[1])
            charge, x, y, z = (float(value) for value in fields[2:6])
        except ValueError:
            if atoms:
                break
            continue
        if atom_id in PENTANE_ATOM_IDS:
            atoms.append((atom_id, atom_type, charge, x, y, z))
    if tuple(atom[0] for atom in atoms) != PENTANE_ATOM_IDS:
        raise ValueError("failed to extract the expected first 17 CHO atoms")
    if sum(atom[1] == 2 for atom in atoms) != 5 or sum(
        atom[1] == 1 for atom in atoms
    ) != 12:
        raise ValueError("selected atoms are not the expected C5H12 molecule")

    output = [
        "Pentane extracted from official LAMMPS CHO example by WaferQEq",
        "",
        "17 atoms",
        "2 atom types",
        "",
        "0.0 25.0 xlo xhi",
        "0.0 25.0 ylo yhi",
        "0.0 25.0 zlo zhi",
        "",
        "Masses",
        "",
        "1 1.0080",
        "2 12.0107",
        "",
        "Atoms # charge",
        "",
    ]
    output.extend(
        f"{atom_id} {atom_type} {charge:.17g} {x:.17g} {y:.17g} {z:.17g}"
        for atom_id, atom_type, charge, x, y, z in atoms
    )
    destination.write_text("\n".join(output) + "\n", encoding="utf-8")


def write_input(args: argparse.Namespace, path: Path) -> None:
    lines = [
        "units real",
        "atom_style charge",
        "boundary p p p",
        "read_data pentane.data",
        "pair_style reaxff NULL safezone 1.6 mincap 100",
        "pair_coeff * * ffield.reax.cho H C",
        "neighbor 2.0 bin",
        "neigh_modify every 1 delay 0 check yes",
        "fix integrate all nve",
        (
            "fix thermostat all langevin "
            f"{args.temperature:.17g} {args.temperature:.17g} 25.0 {args.seed} "
            "zero yes"
        ),
        (
            "fix qeq all qeq/reaxff 1 0.0 10.0 "
            f"{args.qeq_tolerance:.17g} param.qeq maxiter "
            f"{args.qeq_max_iterations}"
        ),
        f"timestep {args.timestep:.17g}",
        (
            f"velocity all create {args.temperature:.17g} {args.seed} "
            "mom yes rot yes dist gaussian"
        ),
        "thermo_style custom step temp pe etotal f_qeq",
        "thermo_modify format float %.17g",
        "thermo 10",
        f"run {args.equilibration_steps}",
        "reset_timestep 0",
        "dump trajectory all custom 1 trajectory.lammpstrj id type q x y z",
        (
            'dump_modify trajectory sort id format line '
            '"%d %d %.17g %.17g %.17g %.17g"'
        ),
        "thermo 1",
        f"run {args.frames - 1}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_dump(path: Path) -> dict[str, np.ndarray]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cursor = 0
    timesteps: list[int] = []
    positions: list[np.ndarray] = []
    charges: list[np.ndarray] = []
    atom_ids: np.ndarray | None = None
    atom_types: np.ndarray | None = None
    cells: list[np.ndarray] = []
    pbcs: list[np.ndarray] = []
    while cursor < len(lines):
        if lines[cursor] != "ITEM: TIMESTEP":
            raise ValueError(f"unexpected dump content at line {cursor + 1}")
        timestep = int(lines[cursor + 1])
        if lines[cursor + 2] != "ITEM: NUMBER OF ATOMS":
            raise ValueError("dump is missing NUMBER OF ATOMS")
        n_atoms = int(lines[cursor + 3])
        bounds_header = lines[cursor + 4]
        if not bounds_header.startswith("ITEM: BOX BOUNDS"):
            raise ValueError("dump is missing BOX BOUNDS")
        bounds = np.array(
            [[float(value) for value in lines[cursor + 5 + axis].split()[:2]] for axis in range(3)]
        )
        atom_header = lines[cursor + 8]
        if atom_header != "ITEM: ATOMS id type q x y z":
            raise ValueError(f"unexpected atom columns: {atom_header}")
        rows = np.array(
            [
                [float(value) for value in lines[cursor + 9 + row].split()]
                for row in range(n_atoms)
            ],
            dtype=np.float64,
        )
        order = np.argsort(rows[:, 0].astype(np.int64))
        rows = rows[order]
        ids = rows[:, 0].astype(np.int64)
        types = rows[:, 1].astype(np.int64)
        if atom_ids is None:
            atom_ids = ids
            atom_types = types
        elif not np.array_equal(ids, atom_ids) or not np.array_equal(types, atom_types):
            raise ValueError("atom identity or type changed across frames")
        timesteps.append(timestep)
        charges.append(rows[:, 2])
        positions.append(rows[:, 3:6])
        cells.append(np.diag(bounds[:, 1] - bounds[:, 0]))
        flags = bounds_header.split()[3:6]
        pbcs.append(np.array([flag == "pp" for flag in flags], dtype=np.bool_))
        cursor += 9 + n_atoms
    if atom_ids is None or atom_types is None:
        raise ValueError("trajectory dump contains no frames")
    return {
        "atom_ids": atom_ids,
        "atom_types": atom_types,
        "source_timestep": np.array(timesteps, dtype=np.int64),
        "positions": np.array(positions, dtype=np.float64),
        "source_charges": np.array(charges, dtype=np.float64),
        "cell": np.array(cells, dtype=np.float64),
        "pbc": np.array(pbcs, dtype=np.bool_),
    }


def generate(args: argparse.Namespace) -> dict[str, object]:
    validate_args(args)
    args.output.mkdir(parents=True)
    raw = args.output / "raw"
    raw.mkdir()
    source_data = args.lammps_root / SOURCE_DATA
    source_force_field = args.lammps_root / SOURCE_FORCE_FIELD
    source_parameters = args.lammps_root / SOURCE_PARAMETERS
    extract_pentane(source_data, raw / "pentane.data")
    shutil.copyfile(source_force_field, raw / "ffield.reax.cho")
    shutil.copyfile(source_parameters, raw / "param.qeq")
    write_input(args, raw / "in.pentane")

    completed = subprocess.run(
        [str(args.lmp.resolve()), "-in", "in.pentane", "-log", "log.lammps"],
        cwd=raw,
        capture_output=True,
        text=True,
        check=False,
    )
    (raw / "stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (raw / "stderr.txt").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"LAMMPS failed with exit code {completed.returncode}; see raw logs"
        )
    if "convergence failed" in (completed.stdout + completed.stderr).lower():
        raise RuntimeError("LAMMPS reported QEq convergence failure")

    dump = parse_dump(raw / "trajectory.lammpstrj")
    if dump["positions"].shape[0] != args.frames:
        raise ValueError(
            f"LAMMPS wrote {dump['positions'].shape[0]} frames, expected {args.frames}"
        )
    parameters = read_lammps_qeq_parameters(raw / "param.qeq")
    hessians: list[np.ndarray] = []
    electronegativities: list[np.ndarray] = []
    for frame in range(args.frames):
        problem = reconstruct_reaxff_qeq_problem(
            dump["positions"][frame],
            dump["atom_types"],
            parameters,
            cutlo=0.0,
            cuthi=10.0,
            total_charge=0.0,
            cell=dump["cell"][frame],
            pbc=dump["pbc"][frame],
            label=f"{DATASET_ID}-frame-{frame}",
        )
        hessians.append(problem.hessian)
        electronegativities.append(problem.electronegativity)

    arrays = {
        "atom_ids": dump["atom_ids"].astype(np.int64),
        "atomic_numbers": np.where(dump["atom_types"] == 1, 1, 6).astype(np.int64),
        "atom_types": dump["atom_types"].astype(np.int64),
        "frame_index": np.arange(args.frames, dtype=np.int64),
        "source_timestep": dump["source_timestep"].astype(np.int64),
        "positions": dump["positions"].astype(np.float64),
        "electronegativity": np.array(electronegativities, dtype=np.float64),
        "hessian": np.array(hessians, dtype=np.float64),
        "total_charge": np.zeros(args.frames, dtype=np.float64),
        "source_charges": dump["source_charges"].astype(np.float64),
        "source_converged": np.ones(args.frames, dtype=np.bool_),
        "cell": dump["cell"].astype(np.float64),
        "pbc": dump["pbc"].astype(np.bool_),
    }
    payload = args.output / "arrays.npz"
    deterministic_savez(payload, arrays)
    manifest = {
        "schema": "waferqeq.chemistry-trajectory",
        "schema_version": 1,
        "dataset_id": DATASET_ID,
        "payload": payload.name,
        "payload_sha256": sha256_file(payload),
        "units": CANONICAL_UNITS,
        "objective": "chi^T q + 0.5 q^T H q",
        "operator": "dense",
        "atom_count": int(dump["atom_ids"].size),
        "frame_count": args.frames,
        "frames_consecutive": True,
        "source": {
            "engine": {
                "name": "LAMMPS",
                "commit": LAMMPS_COMMIT,
                "build": "traditional-make serial with REAXFF package",
            },
            "exporter": {
                "name": "WaferQEq analytical LAMMPS QEq reconstruction",
                "version": 1,
                "script_sha256": sha256_file(Path(__file__)),
            },
            "force_field": {
                "name": "official LAMMPS ffield.reax.cho",
                "sha256": sha256_file(source_force_field),
                "source_path": SOURCE_FORCE_FIELD,
                "citation": "Chenoweth, van Duin, Goddard, JPC A 112 (2008)",
            },
            "qeq": {
                "style": "qeq/reaxff",
                "parameter_file_sha256": sha256_file(source_parameters),
                "cutlo_angstrom": 0.0,
                "cuthi_angstrom": 10.0,
                "tolerance": args.qeq_tolerance,
                "max_iterations": args.qeq_max_iterations,
            },
            "input": {
                "official_data_path": SOURCE_DATA,
                "official_data_sha256": sha256_file(source_data),
                "selected_atom_ids": list(PENTANE_ATOM_IDS),
                "equilibration_steps": args.equilibration_steps,
                "timestep_femtosecond": args.timestep,
                "temperature_kelvin": args.temperature,
                "seed": args.seed,
                "raw_input_sha256": sha256_file(raw / "in.pentane"),
                "raw_log_sha256": sha256_file(raw / "log.lammps"),
            },
        },
        "license": {
            "source_artifacts_spdx": "GPL-2.0-only",
            "generated_dataset_redistribution_status": "local-only-pending-review",
        },
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    trajectory = load_chemistry_trajectory(args.output)
    report = validate_chemistry_trajectory(
        trajectory,
        max_charge_residual=args.max_source_charge_error,
        max_scaled_kkt_error=args.max_source_charge_error,
        max_charge_error_vs_kkt=args.max_source_charge_error,
    )
    summary: dict[str, object] = {
        "dataset_id": DATASET_ID,
        "payload_sha256": trajectory.payload_sha256,
        "frames": len(trajectory.frames),
        "atoms": trajectory.n_atoms,
        "max_source_charge_residual": report.max_charge_residual,
        "max_source_scaled_kkt_backward_error": (
            report.max_scaled_kkt_backward_error
        ),
        "max_source_charge_error_vs_kkt": report.max_charge_error_vs_kkt,
        "minimum_hessian_eigenvalue": min(
            float(np.linalg.eigvalsh(frame.problem.hessian)[0])
            for frame in trajectory.frames
        ),
        "maximum_hessian_condition_number": max(
            float(np.linalg.cond(frame.problem.hessian))
            for frame in trajectory.frames
        ),
    }
    (args.output / "validation.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    summary = generate(parse_args())
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
