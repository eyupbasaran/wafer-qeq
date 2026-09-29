#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run and quantify the WaferQEq exporter non-perturbation regression.

The same LAMMPS input is run once with the pinned upstream ``qeq/reaxff`` fix
and once with ``qeq/reaxff/export``.  The input writes sorted charge dumps at
``max_digits10`` precision.  This driver checks both byte identity and numeric
charge differences, and records a machine-readable provenance manifest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


PINNED_COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "experiments" / "002_nonperturbation" / "in.compare"


@dataclass(frozen=True)
class ChargeFrame:
    timestep: int
    ids: tuple[int, ...]
    charge_tokens: tuple[str, ...]
    charges: tuple[float, ...]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_charge_dump(path: Path) -> tuple[ChargeFrame, ...]:
    """Parse the deliberately narrow ``id q`` LAMMPS custom-dump contract."""

    lines = path.read_text(encoding="ascii").splitlines()
    frames: list[ChargeFrame] = []
    cursor = 0

    def take(context: str) -> str:
        nonlocal cursor
        if cursor >= len(lines):
            raise ValueError(f"{path}: unexpected EOF while reading {context}")
        value = lines[cursor]
        cursor += 1
        return value

    while cursor < len(lines):
        if take("timestep header") != "ITEM: TIMESTEP":
            raise ValueError(f"{path}: expected ITEM: TIMESTEP")
        try:
            timestep = int(take("timestep"))
        except ValueError as exc:
            raise ValueError(f"{path}: invalid timestep") from exc

        if take("atom-count header") != "ITEM: NUMBER OF ATOMS":
            raise ValueError(f"{path}: expected ITEM: NUMBER OF ATOMS")
        try:
            atom_count = int(take("atom count"))
        except ValueError as exc:
            raise ValueError(f"{path}: invalid atom count") from exc
        if atom_count <= 0:
            raise ValueError(f"{path}: atom count must be positive")

        box_header = take("box header")
        if not box_header.startswith("ITEM: BOX BOUNDS"):
            raise ValueError(f"{path}: expected ITEM: BOX BOUNDS")
        for axis in "xyz":
            bounds = take(f"{axis} bounds").split()
            if len(bounds) not in (2, 3):
                raise ValueError(f"{path}: malformed {axis} bounds")
            try:
                tuple(float(value) for value in bounds)
            except ValueError as exc:
                raise ValueError(f"{path}: non-numeric {axis} bounds") from exc

        if take("atom header") != "ITEM: ATOMS id q":
            raise ValueError(f"{path}: expected exactly ITEM: ATOMS id q")

        ids: list[int] = []
        charge_tokens: list[str] = []
        charges: list[float] = []
        for row_number in range(atom_count):
            fields = take(f"atom row {row_number + 1}").split()
            if len(fields) != 2:
                raise ValueError(f"{path}: atom rows must contain exactly id and q")
            try:
                atom_id = int(fields[0])
                charge = float(fields[1])
            except ValueError as exc:
                raise ValueError(f"{path}: malformed atom row {row_number + 1}") from exc
            if not math.isfinite(charge):
                raise ValueError(f"{path}: non-finite charge for atom {atom_id}")
            ids.append(atom_id)
            charge_tokens.append(fields[1])
            charges.append(charge)

        if ids != sorted(ids) or len(set(ids)) != atom_count:
            raise ValueError(f"{path}: atom IDs are not strictly sorted and unique")
        frames.append(
            ChargeFrame(timestep, tuple(ids), tuple(charge_tokens), tuple(charges))
        )

    if not frames:
        raise ValueError(f"{path}: dump contains no frames")
    timesteps = [frame.timestep for frame in frames]
    if timesteps != sorted(timesteps) or len(set(timesteps)) != len(timesteps):
        raise ValueError(f"{path}: timesteps are not strictly increasing")
    return tuple(frames)


def compare_charge_dumps(base_path: Path, export_path: Path) -> dict[str, object]:
    base_frames = parse_charge_dump(base_path)
    export_frames = parse_charge_dump(export_path)
    if len(base_frames) != len(export_frames):
        raise ValueError(
            f"frame-count mismatch: base={len(base_frames)}, export={len(export_frames)}"
        )

    differences: list[float] = []
    token_mismatches = 0
    per_frame: list[dict[str, object]] = []
    first_mismatch: dict[str, object] | None = None
    for base, export in zip(base_frames, export_frames):
        if base.timestep != export.timestep:
            raise ValueError(
                f"timestep mismatch: base={base.timestep}, export={export.timestep}"
            )
        if base.ids != export.ids:
            raise ValueError(f"atom-ID mismatch at timestep {base.timestep}")

        frame_differences: list[float] = []
        for atom_id, base_token, export_token, base_q, export_q in zip(
            base.ids,
            base.charge_tokens,
            export.charge_tokens,
            base.charges,
            export.charges,
        ):
            difference = abs(base_q - export_q)
            differences.append(difference)
            frame_differences.append(difference)
            if base_token != export_token:
                token_mismatches += 1
                if first_mismatch is None:
                    first_mismatch = {
                        "timestep": base.timestep,
                        "atom_id": atom_id,
                        "base_token": base_token,
                        "export_token": export_token,
                        "absolute_difference": difference,
                    }
        per_frame.append(
            {
                "timestep": base.timestep,
                "atoms": len(base.ids),
                "max_abs_charge_difference": max(frame_differences),
            }
        )

    max_abs = max(differences)
    rms = math.sqrt(math.fsum(value * value for value in differences) / len(differences))
    return {
        "base_sha256": sha256_file(base_path),
        "export_sha256": sha256_file(export_path),
        "byte_identical": base_path.read_bytes() == export_path.read_bytes(),
        "numeric_exact": max_abs == 0.0,
        "frames": len(base_frames),
        "charge_values_compared": len(differences),
        "textual_charge_mismatches": token_mismatches,
        "max_abs_charge_difference": max_abs,
        "rms_charge_difference": rms,
        "first_textual_mismatch": first_mismatch,
        "per_frame": per_frame,
    }


def git_head(tree: Path) -> str:
    completed = subprocess.run(
        ["git", "-C", str(tree), "rev-parse", "HEAD"],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ValueError(f"cannot identify Git revision for {tree}: {detail}")
    return completed.stdout.strip()


def validate_tree(tree: Path, label: str) -> str:
    if not tree.is_dir():
        raise ValueError(f"{label} tree is not a directory: {tree}")
    commit = git_head(tree)
    if commit != PINNED_COMMIT:
        raise ValueError(
            f"{label} tree is at {commit}, expected pinned {PINNED_COMMIT}"
        )
    return commit


def validate_overlay_separation(base_tree: Path, export_tree: Path) -> None:
    overlay_name = "fix_qeq_reaxff_export.cpp"
    base_candidates = (
        base_tree / "src" / "REAXFF" / overlay_name,
        base_tree / "src" / overlay_name,
    )
    unexpected = [path for path in base_candidates if path.exists()]
    if unexpected:
        raise ValueError(
            "base tree is not uninstrumented; exporter source exists at "
            + ", ".join(str(path) for path in unexpected)
        )
    export_source = export_tree / "src" / "REAXFF" / overlay_name
    require_file(export_source, "export-tree overlay source")


def build_command(
    binary: Path,
    input_path: Path,
    cho_dir: Path,
    qeq_style: str,
    charge_dump: Path,
    log_path: Path,
) -> list[str]:
    return [
        str(binary),
        "-screen",
        "none",
        "-log",
        str(log_path),
        "-var",
        "cho_dir",
        str(cho_dir),
        "-var",
        "qeq_style",
        qeq_style,
        "-var",
        "charge_dump",
        str(charge_dump),
        "-in",
        str(input_path),
    ]


def run_lammps(
    command: Sequence[str], run_dir: Path, export_dir: Path | None
) -> dict[str, object]:
    environment = os.environ.copy()
    environment.pop("WAFERQEQ_EXPORT_DIR", None)
    if export_dir is not None:
        environment["WAFERQEQ_EXPORT_DIR"] = str(export_dir)
    completed = subprocess.run(
        list(command),
        cwd=run_dir,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    (run_dir / "driver.stdout").write_text(completed.stdout, encoding="utf-8")
    (run_dir / "driver.stderr").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"LAMMPS failed with exit code {completed.returncode}: "
            f"{shlex.join(command)}; see {run_dir}"
        )
    return {"argv": list(command), "returncode": completed.returncode}


def require_file(path: Path, description: str) -> None:
    if not path.is_file():
        raise ValueError(f"{description} does not exist: {path}")


def require_lammps_safe_paths(paths: Sequence[Path]) -> None:
    """Reject whitespace that the pinned input-variable syntax cannot quote."""

    unsafe = [path for path in paths if any(character.isspace() for character in str(path))]
    if unsafe:
        raise ValueError(
            "pinned LAMMPS variable paths must not contain whitespace: "
            + ", ".join(str(path) for path in unsafe)
        )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-tree", required=True, type=Path)
    parser.add_argument("--export-tree", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--base-bin",
        type=Path,
        help="upstream binary (default: BASE_TREE/src/lmp_serial)",
    )
    parser.add_argument(
        "--export-bin",
        type=Path,
        help="instrumented binary (default: EXPORT_TREE/src/lmp_serial)",
    )
    parser.add_argument(
        "--cho-dir",
        type=Path,
        help="official CHO directory (default: BASE_TREE/examples/reaxff/CHO)",
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument(
        "--atol",
        type=float,
        default=0.0,
        help="maximum permitted absolute charge difference (default: exact)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if not math.isfinite(args.atol) or args.atol < 0.0:
        raise ValueError("--atol must be finite and non-negative")

    base_tree = args.base_tree.resolve()
    export_tree = args.export_tree.resolve()
    base_commit = validate_tree(base_tree, "base")
    export_commit = validate_tree(export_tree, "export")
    validate_overlay_separation(base_tree, export_tree)

    base_binary = (args.base_bin or base_tree / "src" / "lmp_serial").resolve()
    export_binary = (args.export_bin or export_tree / "src" / "lmp_serial").resolve()
    cho_dir = (args.cho_dir or base_tree / "examples" / "reaxff" / "CHO").resolve()
    input_path = args.input.resolve()
    output_dir = args.output_dir.resolve()
    require_lammps_safe_paths(
        (base_tree, export_tree, base_binary, export_binary, cho_dir, input_path, output_dir)
    )
    require_file(base_binary, "base binary")
    require_file(export_binary, "export binary")
    if base_binary == export_binary:
        raise ValueError("base and export binaries must be distinct files")
    require_file(input_path, "regression input")
    for filename in ("data.CHO", "ffield.reax.cho", "lmp_control"):
        require_file(cho_dir / filename, f"official CHO {filename}")

    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError(f"output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    base_run = output_dir / "base"
    export_run = output_dir / "export"
    raw_exports = export_run / "wqeq"
    base_run.mkdir()
    export_run.mkdir()
    raw_exports.mkdir()
    base_dump = base_run / "charges.dump"
    export_dump = export_run / "charges.dump"

    base_command = build_command(
        base_binary,
        input_path,
        cho_dir,
        "qeq/reaxff",
        base_dump,
        base_run / "log.lammps",
    )
    export_command = build_command(
        export_binary,
        input_path,
        cho_dir,
        "qeq/reaxff/export",
        export_dump,
        export_run / "log.lammps",
    )
    base_process = run_lammps(base_command, base_run, None)
    export_process = run_lammps(export_command, export_run, raw_exports)
    generated_exports = sorted(raw_exports.glob("*.wqeq"))
    if not generated_exports:
        raise RuntimeError(f"instrumented run produced no .wqeq frames in {raw_exports}")

    comparison = compare_charge_dumps(base_dump, export_dump)
    if len(generated_exports) != int(comparison["frames"]):
        raise RuntimeError(
            "export-frame count differs from charge-dump frame count: "
            f"wqeq={len(generated_exports)}, charges={comparison['frames']}"
        )
    passed = float(comparison["max_abs_charge_difference"]) <= args.atol
    manifest = {
        "schema": "waferqeq-nonperturbation-v1",
        "pinned_commit": PINNED_COMMIT,
        "base_tree_commit": base_commit,
        "export_tree_commit": export_commit,
        "input": str(input_path),
        "input_sha256": sha256_file(input_path),
        "cho_dir": str(cho_dir),
        "base_binary": str(base_binary),
        "base_binary_sha256": sha256_file(base_binary),
        "export_binary": str(export_binary),
        "export_binary_sha256": sha256_file(export_binary),
        "base_process": base_process,
        "export_process": export_process,
        "generated_wqeq_frames": [path.name for path in generated_exports],
        "absolute_tolerance": args.atol,
        "passed": passed,
        "comparison": comparison,
    }
    result_path = output_dir / "result.json"
    result_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print(f"frames: {comparison['frames']}")
    print(f"charge values: {comparison['charge_values_compared']}")
    print(f"byte identical: {comparison['byte_identical']}")
    print(f"max |dq|: {comparison['max_abs_charge_difference']:.17g}")
    print(f"RMS |dq|: {comparison['rms_charge_difference']:.17g}")
    print(f"tolerance: {args.atol:.17g}")
    print(f"result: {'PASS' if passed else 'FAIL'}")
    print(f"evidence: {result_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
