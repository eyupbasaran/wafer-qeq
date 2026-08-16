"""Versioned, provenance-checked chemistry trajectory input."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .direct import solve_kkt
from .observables import compare_to_oracle, evaluate_solution
from .problem import QEqProblem
from .solution import QEqSolution

SCHEMA = "waferqeq.chemistry-trajectory"
SCHEMA_VERSION = 1
CANONICAL_UNITS = {
    "position": "angstrom",
    "cell": "angstrom",
    "charge": "elementary_charge",
    "energy": "eV",
    "electronegativity": "eV_per_elementary_charge",
    "hessian": "eV_per_elementary_charge_squared",
    "time": "femtosecond",
}
REQUIRED_ARRAYS = {
    "atom_ids",
    "atomic_numbers",
    "atom_types",
    "frame_index",
    "source_timestep",
    "positions",
    "electronegativity",
    "hessian",
    "total_charge",
    "source_charges",
    "source_converged",
}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def deterministic_savez(path: str | Path, arrays: dict[str, np.ndarray]) -> None:
    """Write an uncompressed, byte-deterministic, pickle-free NPZ archive."""

    with zipfile.ZipFile(
        Path(path), mode="w", compression=zipfile.ZIP_STORED
    ) as archive:
        for name in sorted(arrays):
            if not name or "/" in name or "\\" in name:
                raise ValueError(f"invalid NPZ member name: {name!r}")
            buffer = io.BytesIO()
            np.lib.format.write_array(
                buffer, np.asarray(arrays[name]), allow_pickle=False
            )
            info = zipfile.ZipInfo(
                f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0)
            )
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o600 << 16
            archive.writestr(info, buffer.getvalue())


@dataclass(frozen=True, slots=True)
class ChemistryFrame:
    frame_index: int
    source_timestep: int
    atom_ids: NDArray[np.int64]
    atomic_numbers: NDArray[np.int64]
    atom_types: NDArray[np.int64]
    problem: QEqProblem
    source_charges: NDArray[np.float64]
    source_converged: bool


@dataclass(frozen=True, slots=True)
class ChemistryTrajectory:
    dataset_id: str
    payload_sha256: str
    metadata: dict[str, Any]
    frames: tuple[ChemistryFrame, ...]

    @property
    def n_atoms(self) -> int:
        return self.frames[0].problem.n_atoms


@dataclass(frozen=True, slots=True)
class ChemistryFrameValidation:
    frame_index: int
    source_timestep: int
    charge_residual: float
    stationarity_inf: float
    scaled_kkt_backward_error: float
    charge_max_error_vs_kkt: float
    charge_rmse_vs_kkt: float
    condition_number: float


@dataclass(frozen=True, slots=True)
class ChemistryValidationReport:
    dataset_id: str
    frames: tuple[ChemistryFrameValidation, ...]
    max_charge_residual: float
    max_scaled_kkt_backward_error: float
    max_charge_error_vs_kkt: float


def _require_manifest(manifest: dict[str, Any]) -> None:
    required = {
        "schema",
        "schema_version",
        "dataset_id",
        "payload",
        "payload_sha256",
        "units",
        "objective",
        "operator",
        "atom_count",
        "frame_count",
        "frames_consecutive",
        "source",
        "license",
    }
    missing = required - manifest.keys()
    if missing:
        raise ValueError(f"manifest is missing fields: {sorted(missing)}")
    if manifest["schema"] != SCHEMA or manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported chemistry trajectory schema or version")
    if manifest["units"] != CANONICAL_UNITS:
        raise ValueError("trajectory must use the canonical WaferQEq units")
    if manifest["objective"] != "chi^T q + 0.5 q^T H q":
        raise ValueError("unsupported objective convention")
    if manifest["operator"] != "dense":
        raise ValueError("schema version 1 supports only a dense operator")
    if manifest["frames_consecutive"] is not True:
        raise ValueError("trajectory frames must be declared consecutive")
    if not isinstance(manifest["source"], dict) or not isinstance(
        manifest["license"], dict
    ):
        raise ValueError("source and license provenance must be objects")
    source_required = {"engine", "exporter", "force_field", "qeq"}
    if source_required - manifest["source"].keys():
        raise ValueError("source provenance is incomplete")


def _payload_path(root: Path, relative: Any) -> Path:
    if not isinstance(relative, str) or not relative:
        raise ValueError("payload must be a nonempty relative path")
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("payload path escapes the dataset directory") from exc
    if not candidate.is_file():
        raise ValueError("payload file does not exist")
    return candidate


def _read_payload(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        names = set(archive.files)
        missing = REQUIRED_ARRAYS - names
        unexpected = names - (REQUIRED_ARRAYS | {"cell", "pbc", "source_iterations"})
        if missing or unexpected:
            raise ValueError(
                f"payload fields differ from schema: missing={sorted(missing)}, "
                f"unexpected={sorted(unexpected)}"
            )
        try:
            return {name: np.array(archive[name], copy=True) for name in names}
        except ValueError as exc:
            raise ValueError("payload contains an unsafe or unsupported array") from exc


def load_chemistry_trajectory(
    directory: str | Path, *, verify_checksum: bool = True
) -> ChemistryTrajectory:
    root = Path(directory)
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("manifest.json does not exist")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("manifest root must be an object")
    _require_manifest(manifest)
    payload_path = _payload_path(root, manifest["payload"])
    payload_digest = sha256_file(payload_path)
    if verify_checksum and payload_digest != manifest["payload_sha256"]:
        raise ValueError("payload SHA-256 does not match the manifest")
    arrays = _read_payload(payload_path)

    n_atoms = int(manifest["atom_count"])
    n_frames = int(manifest["frame_count"])
    if n_atoms < 1 or n_frames < 2:
        raise ValueError("trajectory requires positive atoms and at least two frames")

    integer_shapes = {
        "atom_ids": (n_atoms,),
        "atomic_numbers": (n_atoms,),
        "atom_types": (n_atoms,),
        "frame_index": (n_frames,),
        "source_timestep": (n_frames,),
    }
    for name, shape in integer_shapes.items():
        if arrays[name].shape != shape or not np.issubdtype(
            arrays[name].dtype, np.integer
        ):
            raise ValueError(f"{name} must be an integer array with shape {shape}")
    float_shapes = {
        "positions": (n_frames, n_atoms, 3),
        "electronegativity": (n_frames, n_atoms),
        "hessian": (n_frames, n_atoms, n_atoms),
        "total_charge": (n_frames,),
        "source_charges": (n_frames, n_atoms),
    }
    for name, shape in float_shapes.items():
        if arrays[name].shape != shape or arrays[name].dtype != np.float64:
            raise ValueError(f"{name} must be f64 with shape {shape}")
        if not np.all(np.isfinite(arrays[name])):
            raise ValueError(f"{name} contains a non-finite value")
    if arrays["source_converged"].shape != (n_frames,) or arrays[
        "source_converged"
    ].dtype != np.bool_:
        raise ValueError("source_converged must be bool with shape (T,)")
    if len(np.unique(arrays["atom_ids"])) != n_atoms or np.any(
        arrays["atom_ids"] <= 0
    ):
        raise ValueError("atom IDs must be positive and unique")
    if not np.array_equal(arrays["frame_index"], np.arange(n_frames)):
        raise ValueError("frame_index must be contiguous and zero-based")
    if np.any(np.diff(arrays["source_timestep"]) <= 0):
        raise ValueError("source timesteps must be strictly increasing")

    has_cell = "cell" in arrays or "pbc" in arrays
    if has_cell and not {"cell", "pbc"}.issubset(arrays):
        raise ValueError("cell and pbc must be stored together")
    if has_cell:
        if arrays["cell"].shape != (n_frames, 3, 3) or arrays[
            "cell"
        ].dtype != np.float64:
            raise ValueError("cell must be f64 with shape (T,3,3)")
        if arrays["pbc"].shape != (n_frames, 3) or arrays["pbc"].dtype != np.bool_:
            raise ValueError("pbc must be bool with shape (T,3)")
        if np.any(np.abs(np.linalg.det(arrays["cell"])) <= 1e-12):
            raise ValueError("every cell must be nonsingular")

    atom_ids = arrays["atom_ids"].astype(np.int64)
    atomic_numbers = arrays["atomic_numbers"].astype(np.int64)
    atom_types = arrays["atom_types"].astype(np.int64)
    for array in (atom_ids, atomic_numbers, atom_types):
        array.flags.writeable = False
    frames: list[ChemistryFrame] = []
    for index in range(n_frames):
        problem = QEqProblem(
            hessian=arrays["hessian"][index],
            electronegativity=arrays["electronegativity"][index],
            total_charge=float(arrays["total_charge"][index]),
            positions=arrays["positions"][index],
            label=f"{manifest['dataset_id']}-frame-{index}",
        )
        source_charges = arrays["source_charges"][index].copy()
        source_charges.flags.writeable = False
        frames.append(
            ChemistryFrame(
                frame_index=index,
                source_timestep=int(arrays["source_timestep"][index]),
                atom_ids=atom_ids,
                atomic_numbers=atomic_numbers,
                atom_types=atom_types,
                problem=problem,
                source_charges=source_charges,
                source_converged=bool(arrays["source_converged"][index]),
            )
        )
    return ChemistryTrajectory(
        dataset_id=str(manifest["dataset_id"]),
        payload_sha256=payload_digest,
        metadata=manifest,
        frames=tuple(frames),
    )


def validate_chemistry_trajectory(
    trajectory: ChemistryTrajectory,
    *,
    max_charge_residual: float = 1e-8,
    max_scaled_kkt_error: float = 1e-8,
    max_charge_error_vs_kkt: float = 1e-8,
) -> ChemistryValidationReport:
    results: list[ChemistryFrameValidation] = []
    for frame in trajectory.frames:
        if not frame.source_converged:
            raise ValueError(f"source frame {frame.frame_index} is marked unconverged")
        problem = frame.problem
        stationarity_without_lambda = (
            problem.hessian @ frame.source_charges + problem.electronegativity
        )
        lagrange = -float(np.mean(stationarity_without_lambda))
        source_solution = QEqSolution(
            charges=frame.source_charges,
            lagrange_multiplier=lagrange,
            method="external-source-charges",
        )
        oracle = solve_kkt(problem)
        metrics = evaluate_solution(problem, source_solution)
        comparison = compare_to_oracle(problem, source_solution, oracle)
        result = ChemistryFrameValidation(
            frame_index=frame.frame_index,
            source_timestep=frame.source_timestep,
            charge_residual=metrics.charge_residual,
            stationarity_inf=metrics.stationarity_inf,
            scaled_kkt_backward_error=metrics.scaled_kkt_backward_error,
            charge_max_error_vs_kkt=comparison.charge_max_error,
            charge_rmse_vs_kkt=comparison.charge_rmse,
            condition_number=comparison.condition_number,
        )
        if result.charge_residual > max_charge_residual:
            raise ValueError(f"source charge constraint failed at frame {frame.frame_index}")
        if result.scaled_kkt_backward_error > max_scaled_kkt_error:
            raise ValueError(f"source KKT residual failed at frame {frame.frame_index}")
        if result.charge_max_error_vs_kkt > max_charge_error_vs_kkt:
            raise ValueError(f"source charges disagree with KKT at frame {frame.frame_index}")
        results.append(result)
    return ChemistryValidationReport(
        dataset_id=trajectory.dataset_id,
        frames=tuple(results),
        max_charge_residual=max(result.charge_residual for result in results),
        max_scaled_kkt_backward_error=max(
            result.scaled_kkt_backward_error for result in results
        ),
        max_charge_error_vs_kkt=max(
            result.charge_max_error_vs_kkt for result in results
        ),
    )
