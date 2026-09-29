"""Convert manifest-backed CHO105 chemistry into a 15x7 sparse WSE layout.

Runtime input is the converted WaferQEq dataset, never the GPL-separated raw
export. Both the chemistry and source-evidence loaders verify manifest hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Iterable

import numpy as np

# Keep the standalone experiment commands usable from an uninstalled checkout.
_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_ROOT = _REPO_ROOT / "src"
if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

from waferqeq.chemistry import (  # noqa: E402
    ChemistryTrajectory,
    load_chemistry_trajectory,
)
from waferqeq.lammps_export import SourceEvidence, load_source_evidence  # noqa: E402


WIDTH = 15
HEIGHT = 7
N_ATOMS = WIDTH * HEIGHT
FRAME_COUNT = 16
MAX_DEGREE = 66
DATASET_ID = "lammps-reaxff-cho105-exact-v1"


@dataclass(frozen=True)
class PreparedFrame:
    dataset_dir: Path
    trajectory: ChemistryTrajectory
    evidence: SourceEvidence
    frame_index: int
    source_timestep: int
    source_frame_hashes: tuple[str, ...]
    frame_edge_count: int
    diag: np.ndarray
    row_length: np.ndarray
    columns: np.ndarray
    values: np.ndarray
    p_local: np.ndarray
    expected_ap: np.ndarray
    expected_rhs: np.ndarray
    union_edge_count: int
    intersection_edge_count: int
    max_degree: int


def default_dataset_dir() -> Path:
    return _REPO_ROOT / "data" / "generated" / DATASET_ID


def _source_frame_hashes(trajectory: ChemistryTrajectory) -> tuple[str, ...]:
    try:
        frames = trajectory.metadata["source"]["input"]["frames"]
        hashes = tuple(str(frame["sha256"]) for frame in frames)
    except (KeyError, TypeError) as exc:
        raise ValueError("manifest does not pin per-frame source hashes") from exc
    if len(hashes) != len(trajectory.frames) or any(len(value) != 64 for value in hashes):
        raise ValueError("manifest per-frame source hash list is malformed")
    return hashes


def _frame_edges(evidence: SourceEvidence, index: int) -> range:
    offsets = evidence.arrays["edge_offsets"]
    return range(int(offsets[index]), int(offsets[index + 1]))


def _edge_pairs(evidence: SourceEvidence, index: int) -> set[tuple[int, int]]:
    arrays = evidence.arrays
    return {
        (int(arrays["edge_tag_i"][edge]), int(arrays["edge_tag_j"][edge]))
        for edge in _frame_edges(evidence, index)
        if arrays["edge_tag_i"][edge] != arrays["edge_tag_j"][edge]
    }


def _f32_row_product(
    diag: np.float32,
    own: np.float32,
    columns: Iterable[int],
    values: Iterable[np.float32],
    vector: np.ndarray,
) -> np.float32:
    total = np.float32(diag * own)
    for column, value in zip(columns, values):
        total = np.float32(total + np.float32(value * vector[column]))
    return total


def prepare_frame(
    dataset_dir: Path | str | None = None,
    *,
    timestep: int = 0,
    width: int = WIDTH,
    height: int = HEIGHT,
    max_degree: int = MAX_DEGREE,
    require_exact_cho105: bool = True,
) -> PreparedFrame:
    """Build fixed-union ELL rows and the final-s/t dual-SpMV oracle."""

    root = Path(dataset_dir) if dataset_dir is not None else default_dataset_dir()
    trajectory = load_chemistry_trajectory(root, verify_checksum=True)
    evidence = load_source_evidence(root, verify_checksum=True)
    arrays = evidence.arrays

    source_timesteps = arrays["source_timestep"].astype(np.int64)
    matches = np.flatnonzero(source_timesteps == timestep)
    if matches.size != 1:
        raise ValueError(f"source timestep {timestep} is absent or ambiguous")
    frame_index = int(matches[0])
    frame = trajectory.frames[frame_index]
    n_atoms = trajectory.n_atoms

    if width * height != n_atoms:
        raise ValueError(f"rectangle {width}x{height} does not match {n_atoms} atoms")
    if require_exact_cho105:
        if trajectory.dataset_id != DATASET_ID:
            raise ValueError(f"expected dataset {DATASET_ID!r}")
        if len(trajectory.frames) != FRAME_COUNT or n_atoms != N_ATOMS:
            raise ValueError("exact CHO105 replay requires 16 frames and 105 atoms")
        if not np.array_equal(source_timesteps, np.arange(FRAME_COUNT)):
            raise ValueError("exact CHO105 replay requires source timesteps 0 through 15")
        if not np.array_equal(frame.atom_ids, np.arange(1, N_ATOMS + 1)):
            raise ValueError("exact CHO105 replay requires sorted atom IDs 1 through 105")
        type_counts = {
            int(kind): int(np.count_nonzero(frame.atom_types == kind))
            for kind in np.unique(frame.atom_types)
        }
        if type_counts != {1: 60, 2: 25, 3: 20}:
            raise ValueError(f"unexpected CHO atom-type counts: {type_counts}")

    if not np.array_equal(arrays["atom_ids"], frame.atom_ids):
        raise ValueError("chemistry payload and source evidence atom IDs differ")
    if not np.array_equal(arrays["frame_index"], np.arange(len(trajectory.frames))):
        raise ValueError("source evidence frame indices are not contiguous")
    if not np.array_equal(source_timesteps, [item.source_timestep for item in trajectory.frames]):
        raise ValueError("chemistry payload and source evidence timesteps differ")

    frame_pairs = [_edge_pairs(evidence, index) for index in range(len(trajectory.frames))]
    union_pairs = set().union(*frame_pairs)
    intersection_pairs = set.intersection(*frame_pairs)
    tag_to_rank = {int(tag): rank for rank, tag in enumerate(frame.atom_ids)}
    union_neighbors: list[set[int]] = [set() for _ in range(n_atoms)]
    for tag_i, tag_j in union_pairs:
        i = tag_to_rank[tag_i]
        j = tag_to_rank[tag_j]
        union_neighbors[i].add(j)
        union_neighbors[j].add(i)
    observed_max = max(len(row) for row in union_neighbors)
    if observed_max > max_degree:
        raise ValueError(f"MAX_DEGREE={max_degree} is below observed union degree {observed_max}")

    shape_scalar = (height, width, 1)
    diag = np.zeros(shape_scalar, dtype=np.float32)
    row_length = np.zeros(shape_scalar, dtype=np.uint32)
    columns = np.zeros((height, width, max_degree), dtype=np.uint32)
    values = np.zeros((height, width, max_degree), dtype=np.float32)
    p_local = np.zeros((height, width, 2), dtype=np.float32)
    expected_ap = np.zeros((height, width, 2), dtype=np.float32)
    expected_rhs = np.zeros((height, width, 2), dtype=np.float32)

    frame_values: dict[tuple[int, int], float] = {}
    self_diagonal: dict[int, float] = {}
    for edge in _frame_edges(evidence, frame_index):
        tag_i = int(arrays["edge_tag_i"][edge])
        tag_j = int(arrays["edge_tag_j"][edge])
        value = float(arrays["edge_value"][edge])
        if tag_i == tag_j:
            self_diagonal[tag_i] = self_diagonal.get(tag_i, 0.0) + 2.0 * value
        else:
            pair = (tag_i, tag_j)
            frame_values[pair] = frame_values.get(pair, 0.0) + value

    global_s = arrays["source_s_final"][frame_index].astype(np.float32)
    # The checked loader guarantees wafer_t_final == -source_t_final_raw.
    global_t = arrays["wafer_t_final"][frame_index].astype(np.float32)
    for rank, tag_value in enumerate(frame.atom_ids):
        tag = int(tag_value)
        py, px = divmod(rank, width)
        diag[py, px, 0] = np.float32(
            arrays["source_eta"][frame_index, rank] + self_diagonal.get(tag, 0.0)
        )
        p_local[py, px, 0] = global_s[rank]
        p_local[py, px, 1] = global_t[rank]
        expected_rhs[py, px, 0] = np.float32(arrays["source_b_s"][frame_index, rank])
        expected_rhs[py, px, 1] = np.float32(-arrays["source_b_t"][frame_index, rank])
        ordered_columns = sorted(union_neighbors[rank])
        row_length[py, px, 0] = len(ordered_columns)
        for slot, column in enumerate(ordered_columns):
            columns[py, px, slot] = column
            pair = tuple(sorted((tag, int(frame.atom_ids[column]))))
            values[py, px, slot] = np.float32(frame_values.get(pair, 0.0))
        active_values = values[py, px, : len(ordered_columns)]
        expected_ap[py, px, 0] = _f32_row_product(
            diag[py, px, 0], global_s[rank], ordered_columns, active_values, global_s
        )
        expected_ap[py, px, 1] = _f32_row_product(
            diag[py, px, 0], global_t[rank], ordered_columns, active_values, global_t
        )

    # The sparse evidence reconstruction must agree with the chemistry payload.
    hessian = frame.problem.hessian
    reconstructed = np.zeros_like(hessian)
    for rank in range(n_atoms):
        py, px = divmod(rank, width)
        reconstructed[rank, rank] = float(diag[py, px, 0])
        for slot in range(int(row_length[py, px, 0])):
            reconstructed[rank, int(columns[py, px, slot])] = float(values[py, px, slot])
    np.testing.assert_allclose(reconstructed, hessian, rtol=5.0e-8, atol=5.0e-7)

    return PreparedFrame(
        dataset_dir=root.resolve(),
        trajectory=trajectory,
        evidence=evidence,
        frame_index=frame_index,
        source_timestep=int(source_timesteps[frame_index]),
        source_frame_hashes=_source_frame_hashes(trajectory),
        frame_edge_count=len(_frame_edges(evidence, frame_index)),
        diag=diag,
        row_length=row_length,
        columns=columns,
        values=values,
        p_local=p_local,
        expected_ap=expected_ap,
        expected_rhs=expected_rhs,
        union_edge_count=len(union_pairs),
        intersection_edge_count=len(intersection_pairs),
        max_degree=observed_max,
    )


def flatten_colmajor(array: np.ndarray) -> np.ndarray:
    """Flatten [height,width,local_length] for SdkRuntime COL_MAJOR memcpy."""

    if array.ndim != 3:
        raise ValueError("expected a rank-3 [height,width,local_length] tensor")
    return np.ascontiguousarray(array.reshape(-1, order="F"))


def unflatten_colmajor(
    array: np.ndarray, *, height: int, width: int, local_length: int, dtype: np.dtype
) -> np.ndarray:
    expected = height * width * local_length
    if array.size != expected:
        raise ValueError(f"expected {expected} elements, found {array.size}")
    return np.asarray(array, dtype=dtype).reshape((height, width, local_length), order="F")
