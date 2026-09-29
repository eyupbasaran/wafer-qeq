#!/usr/bin/env python3
"""Validate a contiguous trajectory of exact LAMMPS QEq exports.

This module intentionally uses only the Python standard library.  In addition
to applying ``validate_export.validate`` to every frame, it checks the stateful
native LAMMPS predictor.  The history convention is newest-first and starts at
zero when ``fix qeq/reaxff`` is constructed:

    t0 = h[2] + 3 * (h[0] - h[1])
    s0 = 4 * (h[0] + h[2]) - (6 * h[1] + h[3])

After each solve attempt, the final vector is inserted at ``h[0]`` and older
entries shift right.  These expressions and their evaluation order match the
pinned upstream LAMMPS source.
"""

# SPDX-License-Identifier: GPL-2.0-only

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

# Make the sibling validator importable both when this file is executed and
# when it is loaded directly by a test or another research script.
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from validate_export import Export, dense_matrix, parse_export, validate  # noqa: E402


@dataclass(frozen=True)
class FrameResult:
    """Validated metrics and exact CG accounting for one frame."""

    path: Path
    timestep: int
    matvecs_s: int
    matvecs_t: int
    minimum_cholesky_pivot: float
    minimum_eigenvalue_estimate: float
    minimum_eigenvalue_residual: float
    metrics: dict[str, float]

    @property
    def updates_s(self) -> int:
        # Upstream CG() counts its initial residual matvec.
        return self.matvecs_s - 1

    @property
    def updates_t(self) -> int:
        return self.matvecs_t - 1


@dataclass(frozen=True)
class TrajectoryResult:
    """A fully validated trajectory and its aggregate metrics."""

    frames: tuple[FrameResult, ...]
    aggregate: dict[str, int | float]

    def as_dict(self) -> dict[str, Any]:
        return {
            "aggregate": self.aggregate,
            "frames": [
                {
                    "path": str(frame.path),
                    "timestep": frame.timestep,
                    "matvecs_s": frame.matvecs_s,
                    "matvecs_t": frame.matvecs_t,
                    "updates_s": frame.updates_s,
                    "updates_t": frame.updates_t,
                    "minimum_cholesky_pivot": frame.minimum_cholesky_pivot,
                    "minimum_eigenvalue_estimate": frame.minimum_eigenvalue_estimate,
                    "minimum_eigenvalue_residual": frame.minimum_eigenvalue_residual,
                    **frame.metrics,
                }
                for frame in self.frames
            ],
        }


def _parse_timestep(export: Export, path: Path) -> int:
    raw = export.metadata.get("timestep")
    if raw is None or re.fullmatch(r"-?(?:0|[1-9][0-9]*)", raw) is None:
        raise ValueError(f"{path}: timestep metadata must be a canonical integer")
    return int(raw)


def load_frames(directory: Path) -> tuple[tuple[Path, int, Export], ...]:
    """Parse all immediate ``*.wqeq`` children and sort by numeric timestep."""

    if not directory.is_dir():
        raise ValueError(f"trajectory path is not a directory: {directory}")
    paths = sorted(path for path in directory.glob("*.wqeq") if path.is_file())
    if not paths:
        raise ValueError(f"no .wqeq frames found in {directory}")

    loaded: list[tuple[Path, int, Export]] = []
    seen: dict[int, Path] = {}
    for path in paths:
        export = parse_export(path)
        timestep = _parse_timestep(export, path)
        if timestep in seen:
            raise ValueError(
                f"duplicate timestep {timestep} in {seen[timestep].name} and {path.name}"
            )
        seen[timestep] = path
        loaded.append((path, timestep, export))
    loaded.sort(key=lambda item: item[1])
    return tuple(loaded)


def _metadata_vector(export: Export, name: str) -> tuple[float, float, float]:
    try:
        result = tuple(float(item) for item in export.metadata[name].split())
    except (KeyError, ValueError) as exc:
        raise ValueError(f"invalid {name} metadata") from exc
    if len(result) != 3:
        raise ValueError(f"invalid {name} metadata")
    return result  # type: ignore[return-value]


def _cell_signature(export: Export) -> tuple[Any, ...]:
    return (
        export.metadata.get("cell_representation"),
        _metadata_vector(export, "box_origin"),
        _metadata_vector(export, "cell_a"),
        _metadata_vector(export, "cell_b"),
        _metadata_vector(export, "cell_c"),
        tuple(export.metadata.get("periodic", "").split()),
        export.metadata.get("triclinic"),
        export.metadata.get("triclinic_general"),
    )


def _static_qeq_signature(export: Export) -> tuple[Any, ...]:
    metadata_names = (
        "lammps_commit",
        "fix_id",
        "qeq_length_unit",
        "qeq_energy_unit",
        "qeq_charge_unit",
        "cutoff_lower",
        "cutoff_upper",
        "solver_tolerance",
        "external_field",
        "dual_enabled",
        "matrix_free",
        "max_iterations",
        "history_depth",
    )
    per_atom_parameters = tuple(
        (atom.tag, atom.atom_type, atom.chi, atom.eta, atom.gamma, atom.b_s, atom.b_t)
        for atom in export.atoms
    )
    return tuple(export.metadata.get(name) for name in metadata_names) + (
        per_atom_parameters,
    )


def _check_stable_system(
    reference: Export, candidate: Export, *, timestep: int
) -> None:
    reference_tags_types = tuple(
        (atom.tag, atom.atom_type) for atom in reference.atoms
    )
    candidate_tags_types = tuple(
        (atom.tag, atom.atom_type) for atom in candidate.atoms
    )
    if candidate_tags_types != reference_tags_types:
        raise ValueError(f"timestep {timestep}: atom tags/types changed")
    if _cell_signature(candidate) != _cell_signature(reference):
        raise ValueError(f"timestep {timestep}: cell or PBC changed")
    if _static_qeq_signature(candidate) != _static_qeq_signature(reference):
        raise ValueError(f"timestep {timestep}: static QEq configuration changed")


def _cholesky(matrix: list[list[float]]) -> tuple[list[list[float]], float]:
    """Return a Cholesky factor and the smallest ordering-dependent pivot."""

    size = len(matrix)
    lower = [[0.0] * size for _ in range(size)]
    minimum_pivot = math.inf
    for i in range(size):
        for j in range(i + 1):
            value = matrix[i][j] - math.fsum(
                lower[i][k] * lower[j][k] for k in range(j)
            )
            if i == j:
                if value <= 0.0 or not math.isfinite(value):
                    raise ValueError("exported H is not positive definite")
                minimum_pivot = min(minimum_pivot, value)
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]
    return lower, minimum_pivot


def _solve_cholesky(lower: list[list[float]], rhs: list[float]) -> list[float]:
    size = len(lower)
    intermediate = [0.0] * size
    for i in range(size):
        intermediate[i] = (
            rhs[i]
            - math.fsum(lower[i][j] * intermediate[j] for j in range(i))
        ) / lower[i][i]
    result = [0.0] * size
    for i in range(size - 1, -1, -1):
        result[i] = (
            intermediate[i]
            - math.fsum(lower[j][i] * result[j] for j in range(i + 1, size))
        ) / lower[i][i]
    return result


def _matvec(matrix: list[list[float]], vector: list[float]) -> list[float]:
    return [math.fsum(value * item for value, item in zip(row, vector)) for row in matrix]


def estimate_minimum_eigenvalue(
    matrix: list[list[float]],
    lower: list[list[float]],
    *,
    max_iterations: int = 100,
    relative_residual_tolerance: float = 1.0e-12,
) -> tuple[float, float]:
    """Estimate ``lambda_min(H)`` by deterministic inverse iteration.

    The returned residual is ``||H x - lambda x||_2`` for the normalized
    approximate eigenvector.  It makes the accuracy of this estimate explicit;
    positive definiteness itself is certified separately by Cholesky.
    """

    size = len(matrix)
    if size == 0:
        raise ValueError("cannot estimate an eigenvalue of an empty matrix")
    # A deliberately asymmetric seed avoids the all-ones symmetry trap for
    # simple two-site matrices while remaining deterministic.
    vector = [1.0 / (index + 1.0) + 0.01 * (index + 1.0) for index in range(size)]
    norm = math.sqrt(math.fsum(value * value for value in vector))
    vector = [value / norm for value in vector]

    eigenvalue = math.nan
    residual = math.inf
    for _ in range(max_iterations):
        inverse_vector = _solve_cholesky(lower, vector)
        norm = math.sqrt(math.fsum(value * value for value in inverse_vector))
        if norm == 0.0 or not math.isfinite(norm):
            raise ValueError("inverse iteration failed for exported H")
        vector = [value / norm for value in inverse_vector]
        product = _matvec(matrix, vector)
        eigenvalue = math.fsum(x * y for x, y in zip(vector, product))
        residual = math.sqrt(
            math.fsum(
                (product[index] - eigenvalue * vector[index]) ** 2
                for index in range(size)
            )
        )
        if residual <= relative_residual_tolerance * max(1.0, abs(eigenvalue)):
            break
    return eigenvalue, residual


def _gershgorin_lower_bound(matrix: list[list[float]]) -> float:
    return min(
        row[index]
        - math.fsum(abs(value) for column, value in enumerate(row) if column != index)
        for index, row in enumerate(matrix)
    )


def _mean(values: Iterable[int]) -> float:
    materialized = tuple(values)
    return math.fsum(materialized) / len(materialized)


def validate_trajectory(
    directory: Path,
    *,
    expected_start: int | None = 0,
    expected_count: int | None = 16,
    charge_tolerance: float = 1.0e-10,
    kkt_tolerance: float = 1.0e-8,
    predictor_absolute_tolerance: float = 1.0e-13,
    predictor_relative_tolerance: float = 1.0e-13,
) -> TrajectoryResult:
    """Validate a trajectory, including stateful predictor history.

    Defaults require the publication trajectory's exact timesteps ``0..15``.
    Set both ``expected_start`` and ``expected_count`` to ``None`` to infer the
    endpoints while still requiring every adjacent timestep to differ by one.
    """

    if (expected_start is None) != (expected_count is None):
        raise ValueError("expected_start and expected_count must both be set or both be None")
    if expected_count is not None and expected_count <= 0:
        raise ValueError("expected_count must be positive")
    if predictor_absolute_tolerance < 0.0 or predictor_relative_tolerance < 0.0:
        raise ValueError("predictor tolerances must be nonnegative")

    loaded = load_frames(directory)
    timesteps = [item[1] for item in loaded]
    if any(right != left + 1 for left, right in zip(timesteps, timesteps[1:])):
        raise ValueError(f"trajectory timesteps are not contiguous: {timesteps}")
    if expected_start is not None and expected_count is not None:
        expected = list(range(expected_start, expected_start + expected_count))
        if timesteps != expected:
            raise ValueError(f"expected timesteps {expected}, found {timesteps}")

    reference = loaded[0][2]
    if reference.metadata.get("history_depth") != "4":
        raise ValueError("native predictor validation requires history_depth = 4")

    history_s: dict[int, list[float]] = {
        atom.tag: [0.0, 0.0, 0.0, 0.0] for atom in reference.atoms
    }
    history_t: dict[int, list[float]] = {
        atom.tag: [0.0, 0.0, 0.0, 0.0] for atom in reference.atoms
    }
    maximum_predictor_s_error = 0.0
    maximum_predictor_t_error = 0.0
    first_frame_s0_max_abs = 0.0
    first_frame_t0_max_abs = 0.0
    frame_results: list[FrameResult] = []
    gershgorin_bounds: list[float] = []

    for frame_index, (path, timestep, export) in enumerate(loaded):
        _check_stable_system(reference, export, timestep=timestep)
        metrics = validate(
            export,
            charge_tolerance=charge_tolerance,
            kkt_tolerance=kkt_tolerance,
        )

        for atom in export.atoms:
            hs = history_s[atom.tag]
            ht = history_t[atom.tag]
            expected_t0 = ht[2] + 3.0 * (ht[0] - ht[1])
            expected_s0 = 4.0 * (hs[0] + hs[2]) - (6.0 * hs[1] + hs[3])
            s_error = abs(atom.s0 - expected_s0)
            t_error = abs(atom.t0 - expected_t0)
            maximum_predictor_s_error = max(maximum_predictor_s_error, s_error)
            maximum_predictor_t_error = max(maximum_predictor_t_error, t_error)
            if frame_index == 0:
                first_frame_s0_max_abs = max(first_frame_s0_max_abs, abs(atom.s0))
                first_frame_t0_max_abs = max(first_frame_t0_max_abs, abs(atom.t0))
                if atom.s0 != 0.0 or atom.t0 != 0.0:
                    raise ValueError(
                        f"timestep {timestep}, tag {atom.tag}: first-frame raw s0/t0 "
                        "must be exactly zero"
                    )
            s_limit = predictor_absolute_tolerance + predictor_relative_tolerance * max(
                abs(atom.s0), abs(expected_s0)
            )
            t_limit = predictor_absolute_tolerance + predictor_relative_tolerance * max(
                abs(atom.t0), abs(expected_t0)
            )
            if s_error > s_limit:
                raise ValueError(
                    f"timestep {timestep}, tag {atom.tag}: native s predictor mismatch: "
                    f"actual={atom.s0:.17g}, expected={expected_s0:.17g}, "
                    f"abs_error={s_error:.6e}, limit={s_limit:.6e}"
                )
            if t_error > t_limit:
                raise ValueError(
                    f"timestep {timestep}, tag {atom.tag}: native t predictor mismatch: "
                    f"actual={atom.t0:.17g}, expected={expected_t0:.17g}, "
                    f"abs_error={t_error:.6e}, limit={t_limit:.6e}"
                )

        # calculate_Q() shifts history only after the final s/t have been used
        # to form q, so update histories after checking this frame's starts.
        for atom in export.atoms:
            history_s[atom.tag] = [atom.s, *history_s[atom.tag][:3]]
            history_t[atom.tag] = [atom.t, *history_t[atom.tag][:3]]

        matrix = dense_matrix(export)
        lower, minimum_pivot = _cholesky(matrix)
        eigenvalue, eigen_residual = estimate_minimum_eigenvalue(matrix, lower)
        gershgorin_bounds.append(_gershgorin_lower_bound(matrix))
        frame_results.append(
            FrameResult(
                path=path,
                timestep=timestep,
                matvecs_s=int(export.metadata["matvecs_s"]),
                matvecs_t=int(export.metadata["matvecs_t"]),
                minimum_cholesky_pivot=minimum_pivot,
                minimum_eigenvalue_estimate=eigenvalue,
                minimum_eigenvalue_residual=eigen_residual,
                metrics=metrics,
            )
        )

    matvecs_s = [frame.matvecs_s for frame in frame_results]
    matvecs_t = [frame.matvecs_t for frame in frame_results]
    aggregate: dict[str, int | float] = {
        "n_frames": len(frame_results),
        "n_atoms": len(reference.atoms),
        "timestep_start": timesteps[0],
        "timestep_end": timesteps[-1],
        "max_charge_error": max(frame.metrics["charge_error"] for frame in frame_results),
        "max_kkt_stationarity_error": max(
            frame.metrics["kkt_stationarity_error"] for frame in frame_results
        ),
        "max_hs_absolute_residual": max(
            frame.metrics["s_absolute_residual"] for frame in frame_results
        ),
        "max_ht_absolute_residual": max(
            frame.metrics["t_absolute_residual"] for frame in frame_results
        ),
        "max_q_reconstruction_error": max(
            frame.metrics["q_reconstruction_error"] for frame in frame_results
        ),
        "max_native_s_predictor_abs_error": maximum_predictor_s_error,
        "max_native_t_predictor_abs_error": maximum_predictor_t_error,
        "first_frame_s0_max_abs": first_frame_s0_max_abs,
        "first_frame_t0_max_abs": first_frame_t0_max_abs,
        "minimum_cholesky_pivot": min(
            frame.minimum_cholesky_pivot for frame in frame_results
        ),
        "minimum_eigenvalue_estimate": min(
            frame.minimum_eigenvalue_estimate for frame in frame_results
        ),
        "max_minimum_eigenvalue_residual": max(
            frame.minimum_eigenvalue_residual for frame in frame_results
        ),
        "minimum_gershgorin_lower_bound": min(gershgorin_bounds),
        "spd_frames_validated": len(frame_results),
        "matvecs_s_total": sum(matvecs_s),
        "matvecs_s_min": min(matvecs_s),
        "matvecs_s_max": max(matvecs_s),
        "matvecs_s_mean": _mean(matvecs_s),
        "matvecs_t_total": sum(matvecs_t),
        "matvecs_t_min": min(matvecs_t),
        "matvecs_t_max": max(matvecs_t),
        "matvecs_t_mean": _mean(matvecs_t),
        "updates_s_total": sum(value - 1 for value in matvecs_s),
        "updates_t_total": sum(value - 1 for value in matvecs_t),
    }
    return TrajectoryResult(frames=tuple(frame_results), aggregate=aggregate)


def _format_value(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    return f"{value:.17g}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a contiguous directory of WAFERQEQ_QEQ_SYSTEM v1 frames"
    )
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--start", type=int, default=0, help="expected first timestep (default: 0)"
    )
    parser.add_argument(
        "--count", type=int, default=16, help="expected frame count (default: 16)"
    )
    parser.add_argument(
        "--infer-range",
        action="store_true",
        help="accept any endpoints but still require consecutive integer timesteps",
    )
    parser.add_argument("--charge-tolerance", type=float, default=1.0e-10)
    parser.add_argument("--kkt-tolerance", type=float, default=1.0e-8)
    parser.add_argument("--predictor-atol", type=float, default=1.0e-13)
    parser.add_argument("--predictor-rtol", type=float, default=1.0e-13)
    parser.add_argument("--json", action="store_true", help="emit structured JSON")
    args = parser.parse_args()

    expected_start = None if args.infer_range else args.start
    expected_count = None if args.infer_range else args.count
    result = validate_trajectory(
        args.directory,
        expected_start=expected_start,
        expected_count=expected_count,
        charge_tolerance=args.charge_tolerance,
        kkt_tolerance=args.kkt_tolerance,
        predictor_absolute_tolerance=args.predictor_atol,
        predictor_relative_tolerance=args.predictor_rtol,
    )
    if args.json:
        print(json.dumps(result.as_dict(), indent=2, sort_keys=True))
        return 0

    for name, value in result.aggregate.items():
        print(f"{name}={_format_value(value)}")
    for frame in result.frames:
        print(
            "frame "
            f"timestep={frame.timestep} "
            f"matvecs_s={frame.matvecs_s} updates_s={frame.updates_s} "
            f"matvecs_t={frame.matvecs_t} updates_t={frame.updates_t} "
            f"min_eigenvalue_estimate={frame.minimum_eigenvalue_estimate:.17g} "
            f"eigen_residual={frame.minimum_eigenvalue_residual:.6e} "
            f"file={frame.path.name}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
