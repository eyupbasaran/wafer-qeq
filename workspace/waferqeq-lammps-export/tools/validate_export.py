#!/usr/bin/env python3
"""Validate a WAFERQEQ_QEQ_SYSTEM v1 file using only the Python standard library."""

# SPDX-License-Identifier: GPL-2.0-only

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

PINNED_COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"


@dataclass(frozen=True)
class Atom:
    tag: int
    atom_type: int
    chi: float
    eta: float
    gamma: float
    x: float
    y: float
    z: float
    b_s: float
    b_t: float
    s0: float
    t0: float
    s: float
    t: float
    charge: float


@dataclass(frozen=True)
class Export:
    metadata: dict[str, str]
    atoms: tuple[Atom, ...]
    edges: tuple[tuple[int, int, float, float, float, float], ...]


def parse_export(path: Path) -> Export:
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    if not lines or lines[0] != "WAFERQEQ_QEQ_SYSTEM 1":
        raise ValueError("not a WAFERQEQ_QEQ_SYSTEM v1 file")

    metadata: dict[str, str] = {}
    cursor = 1
    while cursor < len(lines) and not lines[cursor].startswith("atoms "):
        fields = lines[cursor].split(maxsplit=1)
        if len(fields) != 2 or fields[0] in metadata:
            raise ValueError(f"invalid or duplicate metadata at line {cursor + 1}")
        metadata[fields[0]] = fields[1]
        cursor += 1

    atoms_header = "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
    if cursor >= len(lines) or lines[cursor] != atoms_header:
        raise ValueError("missing exact atoms header")
    cursor += 1

    try:
        n_atoms = int(metadata["n_atoms"])
        n_edges = int(metadata["n_offdiag_entries"])
    except (KeyError, ValueError) as exc:
        raise ValueError("missing or invalid record counts") from exc

    atoms: list[Atom] = []
    for _ in range(n_atoms):
        if cursor >= len(lines):
            raise ValueError("truncated atoms section")
        fields = lines[cursor].split()
        if len(fields) != 15:
            raise ValueError(f"invalid atom record at line {cursor + 1}")
        atoms.append(
            Atom(
                tag=int(fields[0]),
                atom_type=int(fields[1]),
                chi=float(fields[2]),
                eta=float(fields[3]),
                gamma=float(fields[4]),
                x=float(fields[5]),
                y=float(fields[6]),
                z=float(fields[7]),
                b_s=float(fields[8]),
                b_t=float(fields[9]),
                s0=float(fields[10]),
                t0=float(fields[11]),
                s=float(fields[12]),
                t=float(fields[13]),
                charge=float(fields[14]),
            )
        )
        cursor += 1

    if cursor >= len(lines) or lines[cursor] != "offdiag tag_i tag_j dx dy dz value":
        raise ValueError("missing exact offdiag header")
    cursor += 1

    edges: list[tuple[int, int, float, float, float, float]] = []
    for _ in range(n_edges):
        if cursor >= len(lines):
            raise ValueError("truncated offdiag section")
        fields = lines[cursor].split()
        if len(fields) != 6:
            raise ValueError(f"invalid offdiag record at line {cursor + 1}")
        edges.append(
            (
                int(fields[0]),
                int(fields[1]),
                float(fields[2]),
                float(fields[3]),
                float(fields[4]),
                float(fields[5]),
            )
        )
        cursor += 1

    if cursor >= len(lines) or lines[cursor] != "end":
        raise ValueError("missing end marker")
    if any(lines[cursor + 1 :]):
        raise ValueError("unexpected content after end marker")
    return Export(metadata=metadata, atoms=tuple(atoms), edges=tuple(edges))


def dense_matrix(export: Export) -> list[list[float]]:
    tags = [atom.tag for atom in export.atoms]
    if tags != sorted(tags) or len(tags) != len(set(tags)):
        raise ValueError("atom tags must be unique and sorted")
    row = {tag: index for index, tag in enumerate(tags)}
    matrix = [[0.0] * len(tags) for _ in tags]
    for index, atom in enumerate(export.atoms):
        matrix[index][index] = atom.eta
    for tag_i, tag_j, _dx, _dy, _dz, value in export.edges:
        try:
            i, j = row[tag_i], row[tag_j]
        except KeyError as exc:
            raise ValueError(f"edge references unknown atom tag {exc.args[0]}") from exc
        if i == j:
            # LAMMPS sparse_matvec updates both endpoints, even for a periodic
            # image carrying the same global tag.
            matrix[i][i] += 2.0 * value
        else:
            matrix[i][j] += value
            matrix[j][i] += value
    return matrix


def _check_positive_definite(matrix: list[list[float]]) -> None:
    size = len(matrix)
    lower = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(i + 1):
            value = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            if i == j:
                if value <= 0.0 or not math.isfinite(value):
                    raise ValueError("exported H is not positive definite")
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]


def validate(export: Export, *, charge_tolerance: float, kkt_tolerance: float) -> dict[str, float]:
    required_metadata = {
        "lammps_commit": PINNED_COMMIT,
        "qeq_length_unit": "angstrom",
        "qeq_energy_unit": "electron_volt",
        "qeq_charge_unit": "elementary_charge",
        "cell_representation": "lammps_restricted_triclinic",
        "external_field": "0",
        "dual_enabled": "0",
        "matrix_free": "0",
    }
    for key, expected in required_metadata.items():
        if export.metadata.get(key) != expected:
            raise ValueError(f"metadata {key!r} must equal {expected!r}")
    if not export.atoms:
        raise ValueError("empty QEq system")

    numeric = [
        value
        for atom in export.atoms
        for value in (
            atom.chi,
            atom.eta,
            atom.gamma,
            atom.x,
            atom.y,
            atom.z,
            atom.b_s,
            atom.b_t,
            atom.s0,
            atom.t0,
            atom.s,
            atom.t,
            atom.charge,
        )
    ] + [value for edge in export.edges for value in edge[2:]]
    if not all(math.isfinite(value) for value in numeric):
        raise ValueError("non-finite numeric value")
    if any(atom.eta <= 0.0 or atom.gamma <= 0.0 for atom in export.atoms):
        raise ValueError("eta and gamma must be positive")
    if any(atom.b_s != -atom.chi for atom in export.atoms):
        raise ValueError("this format version requires b_s = -chi exactly")
    if any(atom.b_t != -1.0 for atom in export.atoms):
        raise ValueError("this format version requires b_t = -1 exactly")

    def vector_metadata(name: str) -> tuple[float, float, float]:
        try:
            values = tuple(float(value) for value in export.metadata[name].split())
        except (KeyError, ValueError) as exc:
            raise ValueError(f"invalid {name} metadata") from exc
        if len(values) != 3 or not all(math.isfinite(value) for value in values):
            raise ValueError(f"invalid {name} metadata")
        return values  # type: ignore[return-value]

    vector_metadata("box_origin")
    cell_a = vector_metadata("cell_a")
    cell_b = vector_metadata("cell_b")
    cell_c = vector_metadata("cell_c")
    cell_volume = (
        cell_a[0] * (cell_b[1] * cell_c[2] - cell_b[2] * cell_c[1])
        - cell_a[1] * (cell_b[0] * cell_c[2] - cell_b[2] * cell_c[0])
        + cell_a[2] * (cell_b[0] * cell_c[1] - cell_b[1] * cell_c[0])
    )
    if cell_volume <= 0.0 or not math.isfinite(cell_volume):
        raise ValueError("cell must have positive finite volume")
    periodic = export.metadata.get("periodic", "").split()
    if len(periodic) != 3 or any(flag not in {"0", "1"} for flag in periodic):
        raise ValueError("periodic metadata must contain three 0/1 flags")
    integer_metadata: dict[str, int] = {}
    for name in ("max_iterations", "history_depth", "matvecs_s", "matvecs_t"):
        try:
            value = int(export.metadata[name])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"invalid {name} metadata") from exc
        if value <= 0:
            raise ValueError(f"{name} must be positive")
        integer_metadata[name] = value
    for rhs in ("s", "t"):
        matvecs = integer_metadata[f"matvecs_{rhs}"]
        if matvecs >= integer_metadata["max_iterations"]:
            raise ValueError(
                f"source CG {rhs} solve did not converge before max_iterations "
                f"({matvecs} >= {integer_metadata['max_iterations']})"
            )

    if any(edge[0] > edge[1] for edge in export.edges):
        raise ValueError("offdiag endpoint tags must be canonicalized")
    if list(export.edges) != sorted(export.edges):
        raise ValueError("offdiag records must be sorted by tags, displacement, and value")

    matrix = dense_matrix(export)
    _check_positive_definite(matrix)
    charges = [atom.charge for atom in export.atoms]
    charge_error = abs(sum(charges))
    if charge_error > charge_tolerance:
        raise ValueError(f"charge conservation error {charge_error:.6e} exceeds tolerance")

    hq = [sum(value * charge for value, charge in zip(row, charges)) for row in matrix]
    stationarity = [value - atom.b_s for value, atom in zip(hq, export.atoms)]
    lagrange = sum(stationarity) / len(stationarity)
    kkt_error = max(abs(value - lagrange) for value in stationarity)
    if kkt_error > kkt_tolerance:
        raise ValueError(f"KKT stationarity error {kkt_error:.6e} exceeds tolerance")

    def matvec(vector: list[float]) -> list[float]:
        return [sum(value * item for value, item in zip(row, vector)) for row in matrix]

    s_residual = max(
        abs(value - atom.b_s)
        for value, atom in zip(matvec([atom.s for atom in export.atoms]), export.atoms)
    )
    t_residual = max(
        abs(value - atom.b_t)
        for value, atom in zip(matvec([atom.t for atom in export.atoms]), export.atoms)
    )
    # Match upstream calculate_Q() at the algebraic level. LAMMPS defines u
    # from the two global vector sums, not by fitting q afterwards.
    t_sum = math.fsum(atom.t for atom in export.atoms)
    if t_sum == 0.0:
        raise ValueError("sum of final t is zero; upstream charge reconstruction is undefined")
    u = math.fsum(atom.s for atom in export.atoms) / t_sum
    q_reconstruction_error = max(
        abs(atom.charge - (atom.s - u * atom.t)) for atom in export.atoms
    )
    solve_limit = max(kkt_tolerance, 1.0e-12)
    if max(s_residual, t_residual, q_reconstruction_error) > solve_limit:
        raise ValueError("exported s/t/q vectors are mutually inconsistent")

    return {
        "charge_error": charge_error,
        "kkt_stationarity_error": kkt_error,
        "lagrange_multiplier_convention_hq_minus_bs": lagrange,
        "s_absolute_residual": s_residual,
        "t_absolute_residual": t_residual,
        "q_reconstruction_error": q_reconstruction_error,
        "charge_reconstruction_u": u,
        "waferqeq_lagrange_multiplier": -u,
        "source_cg_converged_by_count": 1.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("--charge-tolerance", type=float, default=1.0e-10)
    parser.add_argument("--kkt-tolerance", type=float, default=1.0e-8)
    args = parser.parse_args()
    metrics = validate(
        parse_export(args.export),
        charge_tolerance=args.charge_tolerance,
        kkt_tolerance=args.kkt_tolerance,
    )
    for name, value in metrics.items():
        print(f"{name}={value:.17g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
