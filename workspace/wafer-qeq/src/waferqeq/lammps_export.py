"""Convert exact ``fix qeq/reaxff/export`` frames to chemistry schema v1.

The source exporter is GPL-separated.  This module consumes its documented
text interchange format; it does not import or embed exporter implementation
code.
"""

from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
from numpy.typing import NDArray

from .chemistry import (
    CANONICAL_UNITS,
    ChemistryTrajectory,
    deterministic_savez,
    load_chemistry_trajectory,
    sha256_file,
    validate_chemistry_trajectory,
)

SOURCE_FORMAT = "WAFERQEQ_QEQ_SYSTEM"
SOURCE_FORMAT_VERSION = 1
PINNED_LAMMPS_COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
EVIDENCE_SCHEMA = "waferqeq.lammps-qeq-source-evidence"
EVIDENCE_SCHEMA_VERSION = 1

_ATOM_HEADER = "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
_EDGE_HEADER = "offdiag tag_i tag_j dx dy dz value"
_ELEMENT_SYMBOLS = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe "
    "Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In "
    "Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf "
    "Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm "
    "Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og"
).split()
_ATOMIC_NUMBERS = {symbol: index + 1 for index, symbol in enumerate(_ELEMENT_SYMBOLS)}

EVIDENCE_ARRAYS = {
    "atom_ids",
    "frame_index",
    "source_timestep",
    "source_chi",
    "source_eta",
    "source_gamma",
    "source_b_s",
    "source_b_t",
    "source_s_start",
    "source_t_start_raw",
    "source_s_final",
    "source_t_final_raw",
    "wafer_t_start",
    "wafer_t_final",
    "source_u",
    "wafer_lambda",
    "matvecs_s",
    "matvecs_t",
    "cg_updates_s",
    "cg_updates_t",
    "max_iterations",
    "history_depth",
    "solver_tolerance",
    "cutoff_lower",
    "cutoff_upper",
    "box_origin",
    "edge_offsets",
    "edge_tag_i",
    "edge_tag_j",
    "edge_displacement",
    "edge_value",
}


@dataclass(frozen=True, slots=True)
class ExportAtom:
    tag: int
    atom_type: int
    chi: float
    eta: float
    gamma: float
    position: tuple[float, float, float]
    b_s: float
    b_t: float
    s_start: float
    t_start_raw: float
    s_final: float
    t_final_raw: float
    charge: float


@dataclass(frozen=True, slots=True)
class ExportEdge:
    tag_i: int
    tag_j: int
    displacement: tuple[float, float, float]
    value: float


@dataclass(frozen=True, slots=True)
class ExportFrame:
    path: Path
    metadata: dict[str, str]
    atoms: tuple[ExportAtom, ...]
    edges: tuple[ExportEdge, ...]

    @property
    def timestep(self) -> int:
        return int(self.metadata["timestep"])


@dataclass(frozen=True, slots=True)
class SourceEvidence:
    metadata: dict[str, Any]
    payload_sha256: str
    arrays: dict[str, NDArray[Any]]


@dataclass(frozen=True, slots=True)
class SourceEvidenceValidation:
    frame_count: int
    atom_count: int
    max_s_scaled_residual: float
    max_t_scaled_residual: float
    max_charge_reconstruction_error: float
    max_stationarity_inf: float


def _finite_float(value: str, *, label: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ValueError(f"invalid {label}") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"non-finite {label}")
    return parsed


def _integer(value: str, *, label: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"invalid {label}") from exc


def _metadata_vector(metadata: dict[str, str], name: str) -> tuple[float, float, float]:
    try:
        fields = metadata[name].split()
    except KeyError as exc:
        raise ValueError(f"missing metadata {name!r}") from exc
    if len(fields) != 3:
        raise ValueError(f"metadata {name!r} must contain three values")
    values = tuple(_finite_float(value, label=name) for value in fields)
    return values  # type: ignore[return-value]


def parse_type_mapping(entries: Sequence[str]) -> dict[int, int]:
    """Parse explicit source-type mappings such as ``1:H 2:C 3:O``."""

    if not entries:
        raise ValueError("an explicit --type-map is required")
    mapping: dict[int, int] = {}
    for entry in entries:
        fields = entry.split(":")
        if len(fields) != 2 or not fields[0] or not fields[1]:
            raise ValueError(f"invalid type mapping {entry!r}; expected TYPE:ELEMENT")
        atom_type = _integer(fields[0], label=f"type mapping {entry!r}")
        symbol = fields[1]
        if atom_type <= 0:
            raise ValueError("source atom types must be positive")
        if symbol not in _ATOMIC_NUMBERS:
            raise ValueError(f"unknown case-sensitive element symbol {symbol!r}")
        if atom_type in mapping:
            raise ValueError(f"duplicate mapping for source atom type {atom_type}")
        mapping[atom_type] = _ATOMIC_NUMBERS[symbol]
    return mapping


def collect_export_paths(inputs: Iterable[str | Path]) -> tuple[Path, ...]:
    """Expand files and non-recursive directories into a unique file list."""

    paths: list[Path] = []
    for raw in inputs:
        candidate = Path(raw)
        if candidate.is_dir():
            matches = sorted(candidate.glob("*.wqeq"), key=lambda item: item.name)
            if not matches:
                raise ValueError(f"input directory contains no .wqeq files: {candidate}")
            paths.extend(matches)
        elif candidate.is_file():
            paths.append(candidate)
        else:
            raise ValueError(f"input does not exist: {candidate}")
    if not paths:
        raise ValueError("no source export files were provided")
    resolved = [path.resolve() for path in paths]
    if len(resolved) != len(set(resolved)):
        raise ValueError("the same source export file was selected more than once")
    return tuple(paths)


def parse_qeq_export(path: str | Path) -> ExportFrame:
    source = Path(path)
    lines = source.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != f"{SOURCE_FORMAT} {SOURCE_FORMAT_VERSION}":
        raise ValueError(f"{source} is not a {SOURCE_FORMAT} v{SOURCE_FORMAT_VERSION} file")
    if any(not line.strip() for line in lines):
        raise ValueError(f"{source} contains an unexpected blank line")

    metadata: dict[str, str] = {}
    cursor = 1
    while cursor < len(lines) and lines[cursor] != _ATOM_HEADER:
        fields = lines[cursor].split(maxsplit=1)
        if len(fields) != 2 or fields[0] in metadata:
            raise ValueError(f"invalid or duplicate metadata at line {cursor + 1}")
        metadata[fields[0]] = fields[1]
        cursor += 1
    if cursor >= len(lines):
        raise ValueError("missing exact atoms header")
    cursor += 1

    required_exact = {
        "lammps_commit": PINNED_LAMMPS_COMMIT,
        "qeq_length_unit": "angstrom",
        "qeq_energy_unit": "electron_volt",
        "qeq_charge_unit": "elementary_charge",
        "cell_representation": "lammps_restricted_triclinic",
        "external_field": "0",
        "dual_enabled": "0",
        "matrix_free": "0",
        "triclinic_general": "0",
    }
    for name, expected in required_exact.items():
        if metadata.get(name) != expected:
            raise ValueError(f"metadata {name!r} must equal {expected!r}")

    required_metadata = {
        "timestep",
        "fix_id",
        "box_origin",
        "cell_a",
        "cell_b",
        "cell_c",
        "periodic",
        "triclinic",
        "cutoff_lower",
        "cutoff_upper",
        "solver_tolerance",
        "max_iterations",
        "history_depth",
        "matvecs_s",
        "matvecs_t",
        "n_atoms",
        "n_offdiag_entries",
    }
    missing = required_metadata - metadata.keys()
    if missing:
        raise ValueError(f"missing source metadata: {sorted(missing)}")
    if not metadata["fix_id"]:
        raise ValueError("fix_id must be nonempty")
    _integer(metadata["timestep"], label="timestep")
    n_atoms = _integer(metadata["n_atoms"], label="n_atoms")
    n_edges = _integer(metadata["n_offdiag_entries"], label="n_offdiag_entries")
    if n_atoms < 1 or n_edges < 0:
        raise ValueError("record counts must be nonnegative and n_atoms positive")
    for name in ("max_iterations", "history_depth", "matvecs_s", "matvecs_t"):
        if _integer(metadata[name], label=name) <= 0:
            raise ValueError(f"{name} must be positive")
    cutoff_lower = _finite_float(metadata["cutoff_lower"], label="cutoff_lower")
    cutoff_upper = _finite_float(metadata["cutoff_upper"], label="cutoff_upper")
    tolerance = _finite_float(metadata["solver_tolerance"], label="solver_tolerance")
    if cutoff_lower < 0.0 or cutoff_upper <= cutoff_lower or tolerance <= 0.0:
        raise ValueError("cutoffs and solver tolerance are invalid")
    for name in ("box_origin", "cell_a", "cell_b", "cell_c"):
        _metadata_vector(metadata, name)
    periodic = metadata["periodic"].split()
    if len(periodic) != 3 or any(value not in {"0", "1"} for value in periodic):
        raise ValueError("periodic metadata must contain three 0/1 flags")
    if metadata["triclinic"] not in {"0", "1"}:
        raise ValueError("triclinic metadata must be 0 or 1")

    atoms: list[ExportAtom] = []
    for _ in range(n_atoms):
        if cursor >= len(lines):
            raise ValueError("truncated atoms section")
        fields = lines[cursor].split()
        if len(fields) != 15:
            raise ValueError(f"invalid atom record at line {cursor + 1}")
        values = [_finite_float(value, label="atom value") for value in fields[2:]]
        atom = ExportAtom(
            tag=_integer(fields[0], label="atom tag"),
            atom_type=_integer(fields[1], label="atom type"),
            chi=values[0],
            eta=values[1],
            gamma=values[2],
            position=(values[3], values[4], values[5]),
            b_s=values[6],
            b_t=values[7],
            s_start=values[8],
            t_start_raw=values[9],
            s_final=values[10],
            t_final_raw=values[11],
            charge=values[12],
        )
        if atom.tag <= 0 or atom.atom_type <= 0:
            raise ValueError("atom tags and types must be positive")
        if atom.eta <= 0.0 or atom.gamma <= 0.0:
            raise ValueError("eta and gamma must be positive")
        if atom.b_s != -atom.chi or atom.b_t != -1.0:
            raise ValueError("v1 requires exact b_s=-chi and b_t=-1")
        atoms.append(atom)
        cursor += 1
    tags = [atom.tag for atom in atoms]
    if tags != sorted(tags) or len(tags) != len(set(tags)):
        raise ValueError("atom tags must be positive, unique, and sorted")

    if cursor >= len(lines) or lines[cursor] != _EDGE_HEADER:
        raise ValueError("missing exact offdiag header")
    cursor += 1
    edges: list[ExportEdge] = []
    for _ in range(n_edges):
        if cursor >= len(lines):
            raise ValueError("truncated offdiag section")
        fields = lines[cursor].split()
        if len(fields) != 6:
            raise ValueError(f"invalid offdiag record at line {cursor + 1}")
        edge_values = [_finite_float(value, label="edge value") for value in fields[2:]]
        edge = ExportEdge(
            tag_i=_integer(fields[0], label="edge tag_i"),
            tag_j=_integer(fields[1], label="edge tag_j"),
            displacement=(edge_values[0], edge_values[1], edge_values[2]),
            value=edge_values[3],
        )
        if edge.tag_i > edge.tag_j:
            raise ValueError("edge endpoint tags are not canonicalized")
        if edge.tag_i not in tags or edge.tag_j not in tags:
            raise ValueError("edge references an unknown atom tag")
        edges.append(edge)
        cursor += 1
    edge_keys = [
        (edge.tag_i, edge.tag_j, *edge.displacement, edge.value) for edge in edges
    ]
    if edge_keys != sorted(edge_keys):
        raise ValueError("offdiag records are not deterministically sorted")
    if cursor >= len(lines) or lines[cursor] != "end":
        raise ValueError("missing end marker")
    if cursor + 1 != len(lines):
        raise ValueError("unexpected content after end marker")

    cell = np.array(
        [_metadata_vector(metadata, name) for name in ("cell_a", "cell_b", "cell_c")],
        dtype=np.float64,
    )
    if not np.isfinite(np.linalg.det(cell)) or np.linalg.det(cell) <= 0.0:
        raise ValueError("cell must have positive finite volume")
    return ExportFrame(source, metadata, tuple(atoms), tuple(edges))


def dense_hessian(frame: ExportFrame) -> NDArray[np.float64]:
    """Rebuild exact dense H without deduplicating periodic-image records."""

    row = {atom.tag: index for index, atom in enumerate(frame.atoms)}
    matrix = np.zeros((len(row), len(row)), dtype=np.float64)
    for index, atom in enumerate(frame.atoms):
        matrix[index, index] = atom.eta
    for edge in frame.edges:
        i = row[edge.tag_i]
        j = row[edge.tag_j]
        if i == j:
            # The upstream half-edge sparse matvec updates both endpoints.
            matrix[i, i] += 2.0 * edge.value
        else:
            matrix[i, j] += edge.value
            matrix[j, i] += edge.value
    return matrix


def _frame_vectors(frame: ExportFrame) -> dict[str, NDArray[np.float64]]:
    def values(name: str) -> NDArray[np.float64]:
        return np.array([getattr(atom, name) for atom in frame.atoms], dtype=np.float64)

    return {
        "chi": values("chi"),
        "eta": values("eta"),
        "gamma": values("gamma"),
        "b_s": values("b_s"),
        "b_t": values("b_t"),
        "s_start": values("s_start"),
        "t_start_raw": values("t_start_raw"),
        "s_final": values("s_final"),
        "t_final_raw": values("t_final_raw"),
        "charge": values("charge"),
    }


def _validate_frame_algebra(frame: ExportFrame, matrix: NDArray[np.float64]) -> float:
    try:
        np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"source H is not positive definite at timestep {frame.timestep}") from exc
    vectors = _frame_vectors(frame)
    max_iterations = int(frame.metadata["max_iterations"])
    for name in ("matvecs_s", "matvecs_t"):
        if int(frame.metadata[name]) >= max_iterations:
            raise ValueError(
                f"source CG declared non-convergence for {name.removeprefix('matvecs_')} "
                f"at timestep {frame.timestep}"
            )

    tolerance = float(frame.metadata["solver_tolerance"])
    for rhs_name, solution_name in (("b_s", "s_final"), ("b_t", "t_final_raw")):
        residual = vectors[rhs_name] - matrix @ vectors[solution_name]
        scaled = math.sqrt(float(np.sum(residual * residual / vectors["eta"])))
        scaled /= float(np.linalg.norm(vectors[rhs_name]))
        if scaled > max(1.05 * tolerance, 5.0e-14):
            raise ValueError(
                f"saved {solution_name} violates the source CG tolerance at "
                f"timestep {frame.timestep}: {scaled:.6e}"
            )

    denominator = float(np.sum(vectors["t_final_raw"], dtype=np.float64))
    if denominator == 0.0:
        raise ValueError("source t vector has zero sum")
    source_u = float(np.sum(vectors["s_final"], dtype=np.float64) / denominator)
    reconstructed = vectors["s_final"] - source_u * vectors["t_final_raw"]
    error = float(np.max(np.abs(reconstructed - vectors["charge"])))
    scale = max(1.0, float(np.max(np.abs(vectors["charge"]))))
    if error > 5.0e-12 * scale:
        raise ValueError(
            f"saved q is inconsistent with source s/u/t at timestep {frame.timestep}"
        )
    return source_u


def _validate_source_sequence(frames: Sequence[ExportFrame]) -> None:
    """Require a fresh, uninterrupted pinned predictor sequence."""

    first_parameters: dict[int, tuple[float, float, float]] = {}
    for atom in frames[0].atoms:
        parameters = (atom.chi, atom.eta, atom.gamma)
        previous = first_parameters.setdefault(atom.atom_type, parameters)
        if parameters != previous:
            raise ValueError("source QEq parameters differ within an atom type")
    for frame in frames[1:]:
        for atom in frame.atoms:
            if (atom.chi, atom.eta, atom.gamma) != first_parameters[atom.atom_type]:
                raise ValueError("source QEq parameters change across frames")

    n_atoms = len(frames[0].atoms)
    history_s = [np.zeros(n_atoms, dtype=np.float64) for _ in range(4)]
    history_t = [np.zeros(n_atoms, dtype=np.float64) for _ in range(4)]
    for frame_index, frame in enumerate(frames):
        vectors = _frame_vectors(frame)
        expected_s = 4.0 * (history_s[0] + history_s[2]) - (
            6.0 * history_s[1] + history_s[3]
        )
        expected_t = history_t[2] + 3.0 * (history_t[0] - history_t[1])
        if not np.array_equal(vectors["s_start"], expected_s):
            raise ValueError(
                f"source s predictor recurrence mismatch at frame {frame_index}"
            )
        if not np.array_equal(vectors["t_start_raw"], expected_t):
            raise ValueError(
                f"source t predictor recurrence mismatch at frame {frame_index}"
            )
        history_s = [vectors["s_final"], *history_s[:3]]
        history_t = [vectors["t_final_raw"], *history_t[:3]]


def validate_source_evidence_against_trajectory(
    trajectory: ChemistryTrajectory, evidence: SourceEvidence
) -> SourceEvidenceValidation:
    """Bind producer evidence to the core payload and rerun its algebra."""

    arrays = evidence.arrays
    n_frames = len(trajectory.frames)
    n_atoms = trajectory.n_atoms
    if arrays["frame_index"].shape != (n_frames,):
        raise ValueError("source evidence frame count differs from trajectory")
    if not np.array_equal(arrays["frame_index"], np.arange(n_frames)):
        raise ValueError("source evidence frame indices differ from trajectory")
    if not np.array_equal(arrays["atom_ids"], trajectory.frames[0].atom_ids):
        raise ValueError("source evidence atom IDs differ from trajectory")
    trajectory_timesteps = np.array(
        [frame.source_timestep for frame in trajectory.frames], dtype=np.int64
    )
    if not np.array_equal(arrays["source_timestep"], trajectory_timesteps):
        raise ValueError("source evidence timesteps differ from trajectory")

    row = {int(tag): index for index, tag in enumerate(arrays["atom_ids"])}
    max_s_residual = 0.0
    max_t_residual = 0.0
    max_charge_error = 0.0
    max_stationarity = 0.0
    for frame_index, frame in enumerate(trajectory.frames):
        problem = frame.problem
        if not np.array_equal(
            arrays["source_chi"][frame_index], problem.electronegativity
        ):
            raise ValueError(
                f"source evidence electronegativity differs at frame {frame_index}"
            )

        matrix = np.diag(arrays["source_eta"][frame_index].copy())
        begin = int(arrays["edge_offsets"][frame_index])
        end = int(arrays["edge_offsets"][frame_index + 1])
        for edge_index in range(begin, end):
            i = row[int(arrays["edge_tag_i"][edge_index])]
            j = row[int(arrays["edge_tag_j"][edge_index])]
            value = float(arrays["edge_value"][edge_index])
            if i == j:
                matrix[i, i] += 2.0 * value
            else:
                matrix[i, j] += value
                matrix[j, i] += value
        if not np.array_equal(matrix, problem.hessian):
            raise ValueError(
                f"source evidence edge reconstruction differs at frame {frame_index}"
            )

        tolerance = float(arrays["solver_tolerance"][frame_index])
        eta = arrays["source_eta"][frame_index]
        rhs_s = arrays["source_b_s"][frame_index]
        rhs_t = arrays["source_b_t"][frame_index]
        solution_s = arrays["source_s_final"][frame_index]
        solution_t = arrays["source_t_final_raw"][frame_index]
        residual_s = rhs_s - matrix @ solution_s
        residual_t = rhs_t - matrix @ solution_t
        scaled_s = math.sqrt(float(np.sum(residual_s * residual_s / eta)))
        scaled_s /= float(np.linalg.norm(rhs_s))
        scaled_t = math.sqrt(float(np.sum(residual_t * residual_t / eta)))
        scaled_t /= float(np.linalg.norm(rhs_t))
        limit = max(1.05 * tolerance, 5.0e-14)
        if scaled_s > limit or scaled_t > limit:
            raise ValueError(
                f"source evidence residual violates tolerance at frame {frame_index}"
            )
        max_s_residual = max(max_s_residual, scaled_s)
        max_t_residual = max(max_t_residual, scaled_t)

        source_u = float(arrays["source_u"][frame_index])
        reconstructed = solution_s - source_u * solution_t
        charge_error = float(
            np.max(np.abs(reconstructed - frame.source_charges))
        )
        charge_scale = max(1.0, float(np.max(np.abs(frame.source_charges))))
        if charge_error > 5.0e-12 * charge_scale:
            raise ValueError(
                f"source evidence charge reconstruction differs at frame {frame_index}"
            )
        max_charge_error = max(max_charge_error, charge_error)
        if not frame.source_converged:
            raise ValueError(f"trajectory frame {frame_index} is marked unconverged")
        stationarity = (
            matrix @ frame.source_charges
            + problem.electronegativity
            + float(arrays["wafer_lambda"][frame_index])
        )
        max_stationarity = max(
            max_stationarity, float(np.linalg.norm(stationarity, ord=np.inf))
        )

    return SourceEvidenceValidation(
        frame_count=n_frames,
        atom_count=n_atoms,
        max_s_scaled_residual=max_s_residual,
        max_t_scaled_residual=max_t_residual,
        max_charge_reconstruction_error=max_charge_error,
        max_stationarity_inf=max_stationarity,
    )


def _common_metadata(frames: Sequence[ExportFrame], name: str) -> str:
    values = {frame.metadata[name] for frame in frames}
    if len(values) != 1:
        raise ValueError(f"source metadata {name!r} changes across frames")
    return values.pop()


def _json_write(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def convert_qeq_exports(
    inputs: Iterable[str | Path],
    output: str | Path,
    *,
    dataset_id: str,
    type_mapping: dict[int, int],
    force_field: str | Path,
    force_field_name: str | None = None,
    redistribution_status: str = "local-only-pending-review",
) -> dict[str, Any]:
    """Convert two or more exact source frames into schema-v1 + evidence."""

    if not dataset_id:
        raise ValueError("dataset_id must be nonempty")
    if not redistribution_status:
        raise ValueError("redistribution_status must be nonempty")
    destination = Path(output)
    staging = destination.with_name(f".{destination.name}.tmp")
    if destination.exists() or staging.exists():
        raise ValueError("output or deterministic staging path already exists; refusing overwrite")
    force_field_path = Path(force_field)
    if not force_field_path.is_file():
        raise ValueError("force_field must name the exact source force-field file")

    frames = [parse_qeq_export(path) for path in collect_export_paths(inputs)]
    frames.sort(key=lambda frame: (frame.timestep, frame.path.name))
    if len(frames) < 2:
        raise ValueError("chemistry trajectory schema v1 requires at least two frames")
    timesteps = np.array([frame.timestep for frame in frames], dtype=np.int64)
    if np.any(np.diff(timesteps) <= 0):
        raise ValueError("source timesteps must be unique and strictly increasing")
    timestep_stride = int(timesteps[1] - timesteps[0])
    if len(frames) > 2 and not np.all(np.diff(timesteps) == timestep_stride):
        raise ValueError("source frame cadence must be constant")

    common_names = (
        "lammps_commit",
        "fix_id",
        "qeq_length_unit",
        "qeq_energy_unit",
        "qeq_charge_unit",
        "cell_representation",
        "periodic",
        "triclinic_general",
        "cutoff_lower",
        "cutoff_upper",
        "solver_tolerance",
        "external_field",
        "dual_enabled",
        "matrix_free",
        "max_iterations",
        "history_depth",
        "n_atoms",
    )
    common = {name: _common_metadata(frames, name) for name in common_names}
    first_tags = tuple(atom.tag for atom in frames[0].atoms)
    first_types = tuple(atom.atom_type for atom in frames[0].atoms)
    for frame in frames[1:]:
        if tuple(atom.tag for atom in frame.atoms) != first_tags:
            raise ValueError("atom identity changes across source frames")
        if tuple(atom.atom_type for atom in frame.atoms) != first_types:
            raise ValueError("atom type changes across source frames")
    present_types = set(first_types)
    if set(type_mapping) != present_types:
        raise ValueError(
            "type mapping must cover exactly the source atom types: "
            f"expected={sorted(present_types)}, got={sorted(type_mapping)}"
        )
    if any(value < 1 or value > len(_ELEMENT_SYMBOLS) for value in type_mapping.values()):
        raise ValueError("type mapping contains an invalid atomic number")
    _validate_source_sequence(frames)

    n_frames = len(frames)
    n_atoms = len(first_tags)
    matrices: list[NDArray[np.float64]] = []
    vectors: list[dict[str, NDArray[np.float64]]] = []
    source_u: list[float] = []
    cells: list[NDArray[np.float64]] = []
    origins: list[tuple[float, float, float]] = []
    pbcs: list[tuple[bool, bool, bool]] = []
    edge_offsets = [0]
    edge_tag_i: list[int] = []
    edge_tag_j: list[int] = []
    edge_displacement: list[tuple[float, float, float]] = []
    edge_value: list[float] = []
    for frame in frames:
        matrix = dense_hessian(frame)
        matrices.append(matrix)
        vectors.append(_frame_vectors(frame))
        source_u.append(_validate_frame_algebra(frame, matrix))
        cells.append(
            np.array(
                [
                    _metadata_vector(frame.metadata, "cell_a"),
                    _metadata_vector(frame.metadata, "cell_b"),
                    _metadata_vector(frame.metadata, "cell_c"),
                ],
                dtype=np.float64,
            )
        )
        origins.append(_metadata_vector(frame.metadata, "box_origin"))
        pbcs.append(tuple(value == "1" for value in frame.metadata["periodic"].split()))
        for edge in frame.edges:
            edge_tag_i.append(edge.tag_i)
            edge_tag_j.append(edge.tag_j)
            edge_displacement.append(edge.displacement)
            edge_value.append(edge.value)
        edge_offsets.append(len(edge_value))

    arrays = {
        "atom_ids": np.array(first_tags, dtype=np.int64),
        "atomic_numbers": np.array(
            [type_mapping[atom_type] for atom_type in first_types], dtype=np.int64
        ),
        "atom_types": np.array(first_types, dtype=np.int64),
        "frame_index": np.arange(n_frames, dtype=np.int64),
        "source_timestep": timesteps,
        "positions": np.array(
            [[atom.position for atom in frame.atoms] for frame in frames],
            dtype=np.float64,
        ),
        # Use the exported RHS identity, not a force-field reconstruction.
        "electronegativity": -np.array([item["b_s"] for item in vectors]),
        "hessian": np.array(matrices, dtype=np.float64),
        "total_charge": np.zeros(n_frames, dtype=np.float64),
        "source_charges": np.array([item["charge"] for item in vectors]),
        "source_converged": np.ones(n_frames, dtype=np.bool_),
        "cell": np.array(cells, dtype=np.float64),
        "pbc": np.array(pbcs, dtype=np.bool_),
    }
    source_u_array = np.array(source_u, dtype=np.float64)
    evidence = {
        "atom_ids": np.array(first_tags, dtype=np.int64),
        "frame_index": np.arange(n_frames, dtype=np.int64),
        "source_timestep": timesteps,
        "source_chi": np.array([item["chi"] for item in vectors]),
        "source_eta": np.array([item["eta"] for item in vectors]),
        "source_gamma": np.array([item["gamma"] for item in vectors]),
        "source_b_s": np.array([item["b_s"] for item in vectors]),
        "source_b_t": np.array([item["b_t"] for item in vectors]),
        "source_s_start": np.array([item["s_start"] for item in vectors]),
        "source_t_start_raw": np.array([item["t_start_raw"] for item in vectors]),
        "source_s_final": np.array([item["s_final"] for item in vectors]),
        "source_t_final_raw": np.array([item["t_final_raw"] for item in vectors]),
        "wafer_t_start": -np.array([item["t_start_raw"] for item in vectors]),
        "wafer_t_final": -np.array([item["t_final_raw"] for item in vectors]),
        "source_u": source_u_array,
        # With H t_wafer = +1 and q = s + u t_wafer, Wafer's KKT
        # multiplier convention Hq + chi + lambda*1 = 0 gives lambda=-u.
        "wafer_lambda": -source_u_array,
        "matvecs_s": np.array(
            [int(frame.metadata["matvecs_s"]) for frame in frames], dtype=np.int64
        ),
        "matvecs_t": np.array(
            [int(frame.metadata["matvecs_t"]) for frame in frames], dtype=np.int64
        ),
        "cg_updates_s": np.array(
            [int(frame.metadata["matvecs_s"]) - 1 for frame in frames], dtype=np.int64
        ),
        "cg_updates_t": np.array(
            [int(frame.metadata["matvecs_t"]) - 1 for frame in frames], dtype=np.int64
        ),
        "max_iterations": np.array(
            [int(frame.metadata["max_iterations"]) for frame in frames], dtype=np.int64
        ),
        "history_depth": np.array(
            [int(frame.metadata["history_depth"]) for frame in frames], dtype=np.int64
        ),
        "solver_tolerance": np.array(
            [float(frame.metadata["solver_tolerance"]) for frame in frames],
            dtype=np.float64,
        ),
        "cutoff_lower": np.array(
            [float(frame.metadata["cutoff_lower"]) for frame in frames], dtype=np.float64
        ),
        "cutoff_upper": np.array(
            [float(frame.metadata["cutoff_upper"]) for frame in frames], dtype=np.float64
        ),
        "box_origin": np.array(origins, dtype=np.float64),
        "edge_offsets": np.array(edge_offsets, dtype=np.int64),
        "edge_tag_i": np.array(edge_tag_i, dtype=np.int64),
        "edge_tag_j": np.array(edge_tag_j, dtype=np.int64),
        "edge_displacement": np.array(edge_displacement, dtype=np.float64).reshape(-1, 3),
        "edge_value": np.array(edge_value, dtype=np.float64),
    }

    type_metadata = {
        str(atom_type): _ELEMENT_SYMBOLS[atomic_number - 1]
        for atom_type, atomic_number in sorted(type_mapping.items())
    }
    frame_sources = [
        {
            "file": frame.path.name,
            "sha256": sha256_file(frame.path),
            "timestep": frame.timestep,
        }
        for frame in frames
    ]
    if len({item["file"] for item in frame_sources}) != len(frame_sources):
        raise ValueError("source frame basenames must be unique for deterministic provenance")

    staging.mkdir(parents=True)
    try:
        payload = staging / "arrays.npz"
        evidence_payload = staging / "source-evidence.npz"
        deterministic_savez(payload, arrays)
        deterministic_savez(evidence_payload, evidence)
        evidence_metadata = {
            "schema": EVIDENCE_SCHEMA,
            "schema_version": EVIDENCE_SCHEMA_VERSION,
            "payload": evidence_payload.name,
            "payload_sha256": sha256_file(evidence_payload),
            "source_format": SOURCE_FORMAT,
            "source_format_version": SOURCE_FORMAT_VERSION,
            "arrays": sorted(EVIDENCE_ARRAYS),
            "t_sign_convention": {
                "source_equation": "H t_raw = -1",
                "normalization": "t_wafer = -t_raw",
                "wafer_equation": "H t_wafer = +1",
                "source_charge_reconstruction": "q = s - u t_raw",
                "source_u": "sum(s) / sum(t_raw)",
                "wafer_kkt_multiplier": "lambda = -u",
            },
            "cg_count_convention": {
                "matvecs": "upstream CG return, including initial residual matvec",
                "updates": "matvecs - 1",
                "converged": "matvecs < max_iterations",
            },
            "dense_reconstruction": {
                "diagonal": "eta plus twice every tag_i==tag_j edge value",
                "distinct_tags": "accumulate each edge symmetrically",
                "periodic_images": "never deduplicate edge records",
            },
        }
        manifest = {
            "schema": "waferqeq.chemistry-trajectory",
            "schema_version": 1,
            "dataset_id": dataset_id,
            "payload": payload.name,
            "payload_sha256": sha256_file(payload),
            "units": CANONICAL_UNITS,
            "objective": "chi^T q + 0.5 q^T H q",
            "operator": "dense",
            "atom_count": n_atoms,
            "frame_count": n_frames,
            "source_timestep_stride": timestep_stride,
            # Consecutive means consecutive exporter invocations. The explicit
            # source stride above preserves the engine-timestep cadence.
            "frames_consecutive": True,
            "source": {
                "engine": {
                    "name": "LAMMPS",
                    "commit": common["lammps_commit"],
                    "execution": "serial fix qeq/reaxff/export",
                },
                "exporter": {
                    "name": "fix qeq/reaxff/export",
                    "format": SOURCE_FORMAT,
                    "format_version": SOURCE_FORMAT_VERSION,
                    "converter": "waferqeq.lammps_export",
                    "converter_version": EVIDENCE_SCHEMA_VERSION,
                    "converter_sha256": sha256_file(Path(__file__)),
                },
                "force_field": {
                    "name": force_field_name or force_field_path.name,
                    "sha256": sha256_file(force_field_path),
                },
                "qeq": {
                    "style": "qeq/reaxff/export",
                    "fix_id": common["fix_id"],
                    "cutlo_angstrom": float(common["cutoff_lower"]),
                    "cuthi_angstrom": float(common["cutoff_upper"]),
                    "tolerance": float(common["solver_tolerance"]),
                    "max_iterations": int(common["max_iterations"]),
                    "history_depth": int(common["history_depth"]),
                    "total_charge": 0.0,
                },
                "input": {
                    "type_mapping": type_metadata,
                    "frames": frame_sources,
                    "source_timestep_stride": timestep_stride,
                    "fresh_predictor_history": True,
                },
            },
            "license": {
                "source_exporter_spdx": "GPL-2.0-only",
                "generated_dataset_redistribution_status": redistribution_status,
            },
            "source_evidence": evidence_metadata,
        }
        _json_write(staging / "manifest.json", manifest)
        trajectory = load_chemistry_trajectory(staging)
        report = validate_chemistry_trajectory(trajectory)
        loaded_evidence = load_source_evidence(staging)
        evidence_report = validate_source_evidence_against_trajectory(
            trajectory, loaded_evidence
        )
        evidence_metadata["validation_summary"] = {
            "atom_count": evidence_report.atom_count,
            "frame_count": evidence_report.frame_count,
            "max_charge_reconstruction_error": (
                evidence_report.max_charge_reconstruction_error
            ),
            "max_s_scaled_residual": evidence_report.max_s_scaled_residual,
            "max_source_charge_error_vs_kkt": report.max_charge_error_vs_kkt,
            "max_source_scaled_kkt_backward_error": (
                report.max_scaled_kkt_backward_error
            ),
            "max_stationarity_inf": evidence_report.max_stationarity_inf,
            "max_t_scaled_residual": evidence_report.max_t_scaled_residual,
            "source_timestep_stride": timestep_stride,
        }
        _json_write(staging / "manifest.json", manifest)
        final_trajectory = load_chemistry_trajectory(staging)
        final_evidence = load_source_evidence(staging)
        validate_source_evidence_against_trajectory(final_trajectory, final_evidence)
        staging.rename(destination)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    return {
        "dataset_id": dataset_id,
        "atom_count": n_atoms,
        "frame_count": n_frames,
        "payload_sha256": manifest["payload_sha256"],
        "source_evidence_sha256": evidence_metadata["payload_sha256"],
        "max_source_charge_error_vs_kkt": report.max_charge_error_vs_kkt,
        "max_source_scaled_kkt_backward_error": report.max_scaled_kkt_backward_error,
    }


def load_source_evidence(
    directory: str | Path, *, verify_checksum: bool = True
) -> SourceEvidence:
    """Load and validate the optional, separately versioned source evidence."""

    root = Path(directory).resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    metadata = manifest.get("source_evidence")
    if not isinstance(metadata, dict):
        raise ValueError("manifest has no source_evidence object")
    if metadata.get("schema") != EVIDENCE_SCHEMA or metadata.get(
        "schema_version"
    ) != EVIDENCE_SCHEMA_VERSION:
        raise ValueError("unsupported source evidence schema or version")
    if metadata.get("arrays") != sorted(EVIDENCE_ARRAYS):
        raise ValueError("source evidence array declaration is not exact")
    relative = metadata.get("payload")
    if not isinstance(relative, str) or not relative:
        raise ValueError("source evidence payload must be a nonempty relative path")
    payload = (root / relative).resolve()
    try:
        payload.relative_to(root)
    except ValueError as exc:
        raise ValueError("source evidence payload escapes the dataset directory") from exc
    if not payload.is_file():
        raise ValueError("source evidence payload does not exist")
    digest = sha256_file(payload)
    if verify_checksum and digest != metadata.get("payload_sha256"):
        raise ValueError("source evidence SHA-256 does not match the manifest")
    with np.load(payload, allow_pickle=False) as archive:
        if set(archive.files) != EVIDENCE_ARRAYS:
            raise ValueError("source evidence payload fields are not exact")
        arrays = {name: np.array(archive[name], copy=True) for name in archive.files}

    n_frames = int(manifest["frame_count"])
    n_atoms = int(manifest["atom_count"])
    atom_fields = {
        "source_chi",
        "source_eta",
        "source_gamma",
        "source_b_s",
        "source_b_t",
        "source_s_start",
        "source_t_start_raw",
        "source_s_final",
        "source_t_final_raw",
        "wafer_t_start",
        "wafer_t_final",
    }
    for name in atom_fields:
        if arrays[name].shape != (n_frames, n_atoms) or arrays[name].dtype != np.float64:
            raise ValueError(f"source evidence {name} must be f64 with shape (T,N)")
        if not np.all(np.isfinite(arrays[name])):
            raise ValueError(f"source evidence {name} contains non-finite data")
    for name in ("source_u", "wafer_lambda", "solver_tolerance", "cutoff_lower", "cutoff_upper"):
        if arrays[name].shape != (n_frames,) or arrays[name].dtype != np.float64:
            raise ValueError(f"source evidence {name} must be f64 with shape (T,)")
        if not np.all(np.isfinite(arrays[name])):
            raise ValueError(f"source evidence {name} contains non-finite data")
    for name in (
        "frame_index",
        "source_timestep",
        "matvecs_s",
        "matvecs_t",
        "cg_updates_s",
        "cg_updates_t",
        "max_iterations",
        "history_depth",
    ):
        if arrays[name].shape != (n_frames,) or not np.issubdtype(
            arrays[name].dtype, np.integer
        ):
            raise ValueError(f"source evidence {name} must be integer with shape (T,)")
    if arrays["atom_ids"].shape != (n_atoms,) or not np.issubdtype(
        arrays["atom_ids"].dtype, np.integer
    ):
        raise ValueError("source evidence atom_ids must be integer with shape (N,)")
    if arrays["box_origin"].shape != (n_frames, 3) or arrays["box_origin"].dtype != np.float64:
        raise ValueError("source evidence box_origin must be f64 with shape (T,3)")
    if not np.all(np.isfinite(arrays["box_origin"])):
        raise ValueError("source evidence box_origin contains non-finite data")
    offsets = arrays["edge_offsets"]
    if offsets.shape != (n_frames + 1,) or not np.issubdtype(offsets.dtype, np.integer):
        raise ValueError("source evidence edge_offsets must be integer with shape (T+1,)")
    if offsets[0] != 0 or np.any(np.diff(offsets) < 0):
        raise ValueError("source evidence edge_offsets are invalid")
    n_edges = int(offsets[-1])
    for name in ("edge_tag_i", "edge_tag_j"):
        if arrays[name].shape != (n_edges,) or not np.issubdtype(
            arrays[name].dtype, np.integer
        ):
            raise ValueError(f"source evidence {name} has invalid shape or dtype")
    if arrays["edge_value"].shape != (n_edges,) or arrays["edge_value"].dtype != np.float64:
        raise ValueError("source evidence edge_value has invalid shape or dtype")
    if arrays["edge_displacement"].shape != (n_edges, 3) or arrays[
        "edge_displacement"
    ].dtype != np.float64:
        raise ValueError("source evidence edge_displacement has invalid shape or dtype")
    if not np.all(np.isfinite(arrays["edge_value"])) or not np.all(
        np.isfinite(arrays["edge_displacement"])
    ):
        raise ValueError("source evidence edge data contains non-finite values")
    if not np.array_equal(arrays["frame_index"], np.arange(n_frames)):
        raise ValueError("source evidence frame_index is not contiguous and zero-based")
    if np.any(np.diff(arrays["source_timestep"]) <= 0):
        raise ValueError("source evidence timesteps are not strictly increasing")
    if not np.array_equal(arrays["atom_ids"], np.sort(arrays["atom_ids"])) or len(
        np.unique(arrays["atom_ids"])
    ) != n_atoms:
        raise ValueError("source evidence atom_ids are not unique and sorted")
    if np.any(arrays["atom_ids"] <= 0):
        raise ValueError("source evidence atom_ids must be positive")
    if not np.array_equal(arrays["source_b_s"], -arrays["source_chi"]):
        raise ValueError("source evidence b_s=-chi identity is inconsistent")
    if np.any(arrays["source_b_t"] != -1.0):
        raise ValueError("source evidence b_t must be exactly -1")
    if np.any(arrays["source_eta"] <= 0.0) or np.any(arrays["source_gamma"] <= 0.0):
        raise ValueError("source evidence eta and gamma must be positive")
    if not np.array_equal(arrays["wafer_t_start"], -arrays["source_t_start_raw"]):
        raise ValueError("source evidence predictor t sign normalization is inconsistent")
    if not np.array_equal(arrays["wafer_t_final"], -arrays["source_t_final_raw"]):
        raise ValueError("source evidence final t sign normalization is inconsistent")
    if not np.array_equal(arrays["wafer_lambda"], -arrays["source_u"]):
        raise ValueError("source evidence lambda=-u convention is inconsistent")
    t_denominator = np.sum(arrays["source_t_final_raw"], axis=1, dtype=np.float64)
    t_scale = np.sum(
        np.abs(arrays["source_t_final_raw"]), axis=1, dtype=np.float64
    )
    if np.any(
        np.abs(t_denominator)
        <= np.finfo(np.float64).eps * np.maximum(1.0, t_scale)
    ):
        raise ValueError("source evidence t denominator is too small")
    recomputed_u = np.sum(
        arrays["source_s_final"], axis=1, dtype=np.float64
    ) / t_denominator
    if not np.array_equal(arrays["source_u"], recomputed_u):
        raise ValueError("source evidence source_u=sum(s)/sum(t_raw) is inconsistent")
    if not np.array_equal(arrays["cg_updates_s"], arrays["matvecs_s"] - 1) or not np.array_equal(
        arrays["cg_updates_t"], arrays["matvecs_t"] - 1
    ):
        raise ValueError("source evidence CG update counts are inconsistent")
    if np.any(arrays["matvecs_s"] <= 0) or np.any(arrays["matvecs_t"] <= 0):
        raise ValueError("source evidence matvec counts must be positive")
    if np.any(arrays["max_iterations"] <= 0) or np.any(arrays["history_depth"] <= 0):
        raise ValueError("source evidence iteration and history limits must be positive")
    if np.any(arrays["solver_tolerance"] <= 0.0):
        raise ValueError("source evidence solver tolerance must be positive")
    if np.any(arrays["cutoff_lower"] < 0.0) or np.any(
        arrays["cutoff_upper"] <= arrays["cutoff_lower"]
    ):
        raise ValueError("source evidence cutoffs are invalid")
    if np.any(arrays["matvecs_s"] >= arrays["max_iterations"]) or np.any(
        arrays["matvecs_t"] >= arrays["max_iterations"]
    ):
        raise ValueError("source evidence records a non-converged CG solve")
    known_tags = set(int(tag) for tag in arrays["atom_ids"])
    for frame_index in range(n_frames):
        begin = int(offsets[frame_index])
        end = int(offsets[frame_index + 1])
        records: list[tuple[int, int, float, float, float, float]] = []
        for edge_index in range(begin, end):
            tag_i = int(arrays["edge_tag_i"][edge_index])
            tag_j = int(arrays["edge_tag_j"][edge_index])
            if tag_i not in known_tags or tag_j not in known_tags:
                raise ValueError("source evidence edge references an unknown atom tag")
            if tag_i > tag_j:
                raise ValueError("source evidence edge endpoint tags are not canonicalized")
            displacement = arrays["edge_displacement"][edge_index]
            records.append(
                (
                    tag_i,
                    tag_j,
                    float(displacement[0]),
                    float(displacement[1]),
                    float(displacement[2]),
                    float(arrays["edge_value"][edge_index]),
                )
            )
        if records != sorted(records):
            raise ValueError(
                f"source evidence edges are not sorted in frame {frame_index}"
            )
    for array in arrays.values():
        array.flags.writeable = False
    return SourceEvidence(metadata, digest, arrays)
