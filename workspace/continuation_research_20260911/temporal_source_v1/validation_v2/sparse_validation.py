"""Temporal gates with explicit raw-zero/CSR-storage equivalence revision2.

Imported only by the fresh window driver. No dense certificate or reference solve.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import time
from pathlib import Path
from typing import TextIO

import numpy as np
from scipy import sparse
from source_history import validate_frame as validate_history_frame

COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
ATOM_HEADER = "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
EDGE_HEADER = "offdiag tag_i tag_j dx dy dz value"
EXACT_META = {
    "lammps_commit": COMMIT, "qeq_length_unit": "angstrom",
    "qeq_energy_unit": "electron_volt", "qeq_charge_unit": "elementary_charge",
    "cell_representation": "lammps_restricted_triclinic", "external_field": "0",
    "dual_enabled": "0", "matrix_free": "0", "triclinic_general": "0",
}
OTHER_META = {
    "timestep", "fix_id", "box_origin", "cell_a", "cell_b", "cell_c",
    "periodic", "triclinic", "cutoff_lower", "cutoff_upper", "solver_tolerance",
    "max_iterations", "history_depth", "matvecs_s", "matvecs_t", "n_atoms",
    "n_offdiag_entries",
}
GEOMETRY_ATOL = 2e-12
MATRIX_ATOL = 2e-12
Q_ALGEBRA_RTOL = 5e-12
Q_SUM_ATOL = 1e-10

def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def same_bytes(left: Path, right: Path) -> bool:
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open("rb") as a, right.open("rb") as b:
        while True:
            aa, bb = a.read(1024 * 1024), b.read(1024 * 1024)
            if aa != bb:
                return False
            if not aa:
                return True


class Reader:
    def __init__(self, stream: TextIO):
        self.stream, self.line = stream, 0

    def take(self, label: str) -> str:
        value = self.stream.readline()
        self.line += 1
        if value == "":
            raise ValueError(f"truncated {label} at line {self.line}")
        value = value.rstrip("\r\n")
        if not value.strip():
            raise ValueError(f"blank line in {label} at line {self.line}")
        return value

    def expect(self, text: str) -> None:
        if self.take(text) != text:
            raise ValueError(f"expected exact header/marker {text!r} at line {self.line}")

    def eof(self) -> None:
        if self.stream.read(1) != "":
            raise ValueError("unexpected content after final record")


def integer(token: str, label: str, minimum: int = 0) -> int:
    try:
        value = int(token)
    except ValueError as exc:
        raise ValueError(f"invalid integer {label}") from exc
    if value < minimum or value > np.iinfo(np.int64).max:
        raise ValueError(f"out-of-range integer {label}")
    return value


def floats(tokens: list[str], count: int, label: str) -> np.ndarray:
    if len(tokens) != count:
        raise ValueError(f"wrong field count in {label}: {len(tokens)}, expected {count}")
    try:
        values = np.asarray([float(x) for x in tokens], dtype=np.float64)
    except ValueError as exc:
        raise ValueError(f"non-numeric {label}") from exc
    if not np.isfinite(values).all():
        raise ValueError(f"non-finite {label}")
    return values


@dataclass
class Frame:
    metadata: dict[str, str]
    ids: np.ndarray
    types: np.ndarray
    values: np.ndarray  # chi eta gamma x y z b_s b_t s0 t0 s t charge
    cell: np.ndarray
    origin: np.ndarray
    periodic: np.ndarray
    edge_rows: np.ndarray
    edge_displacements: np.ndarray
    edge_values: np.ndarray
    repeated_pair_records: int
    identical_edge_records: int


def parse_export(path: Path) -> Frame:
    with path.open("r", encoding="ascii", newline=None) as stream:
        r = Reader(stream)
        r.expect("WAFERQEQ_QEQ_SYSTEM 1")
        meta: dict[str, str] = {}
        while True:
            line = r.take("metadata or atom header")
            if line == ATOM_HEADER:
                break
            fields = line.split(maxsplit=1)
            if len(fields) != 2 or fields[0] in meta:
                raise ValueError("invalid or duplicate metadata")
            if fields[0] not in EXACT_META and fields[0] not in OTHER_META:
                raise ValueError(f"unknown metadata/header {fields[0]!r}")
            meta[fields[0]] = fields[1]
        if set(meta) != set(EXACT_META) | OTHER_META:
            raise ValueError("missing metadata fields")
        for key, expected in EXACT_META.items():
            if meta[key] != expected:
                raise ValueError(f"metadata {key} must equal {expected!r}")
        n = integer(meta["n_atoms"], "n_atoms", 1)
        ne = integer(meta["n_offdiag_entries"], "n_offdiag_entries")
        # A narrow source qualification, not an unbounded general file reader.
        if n > 100000 or ne > 10000000:
            raise ValueError("source frame exceeds qualification parser size guard")
        integer(meta["timestep"], "timestep")
        for key in ("max_iterations", "history_depth", "matvecs_s", "matvecs_t"):
            integer(meta[key], key, 1)
        cuts = floats([meta["cutoff_lower"], meta["cutoff_upper"], meta["solver_tolerance"]], 3, "cutoffs/tolerance")
        if cuts[0] < 0 or cuts[1] <= cuts[0] or cuts[2] <= 0:
            raise ValueError("invalid cutoffs/tolerance")
        if meta["triclinic"] not in {"0", "1"}:
            raise ValueError("invalid triclinic flag")
        periodic_tokens = meta["periodic"].split()
        if len(periodic_tokens) != 3 or any(x not in {"0", "1"} for x in periodic_tokens):
            raise ValueError("invalid periodic flags")
        periodic = np.asarray([int(x) for x in periodic_tokens], dtype=np.int64)
        cell = np.vstack([floats(meta[key].split(), 3, key) for key in ("cell_a", "cell_b", "cell_c")])
        origin = floats(meta["box_origin"].split(), 3, "box_origin")
        if not math.isfinite(float(np.linalg.det(cell))) or np.linalg.det(cell) <= 0:
            raise ValueError("cell volume must be finite and positive")
        ids, types = np.empty(n, dtype=np.int64), np.empty(n, dtype=np.int64)
        values = np.empty((n, 13), dtype=np.float64)
        lookup: dict[int, int] = {}
        previous_tag = 0
        for k in range(n):
            fields = r.take("atom record").split()
            if len(fields) != 15:
                raise ValueError("wrong atom field count")
            tag = integer(fields[0], "atom tag", 1)
            if tag <= previous_tag:
                raise ValueError("atom IDs must be strictly sorted and unique")
            previous_tag = tag
            ids[k], types[k] = tag, integer(fields[1], "atom type", 1)
            values[k] = floats(fields[2:], 13, "atom values")
            if values[k, 1] <= 0 or values[k, 2] <= 0:
                raise ValueError("eta and gamma must be positive")
            if values[k, 6] != -values[k, 0] or values[k, 7] != -1.:
                raise ValueError("source requires exact b_s=-chi and b_t=-1")
            lookup[tag] = k
        r.expect(EDGE_HEADER)
        edge_rows = np.empty((ne, 2), dtype=np.int64)
        displacements = np.empty((ne, 3), dtype=np.float64)
        edge_values = np.empty(ne, dtype=np.float64)
        previous = None
        repeated_pairs = identical = 0
        for k in range(ne):
            fields = r.take("edge record").split()
            if len(fields) != 6:
                raise ValueError("wrong edge field count")
            ti, tj = integer(fields[0], "edge tag", 1), integer(fields[1], "edge tag", 1)
            if ti > tj or ti not in lookup or tj not in lookup:
                raise ValueError("noncanonical or unknown edge atom ID")
            data = floats(fields[2:], 4, "edge values")
            key = (ti, tj, *data.tolist())
            if previous is not None:
                if key < previous:
                    raise ValueError("edge records must be canonically sorted")
                repeated_pairs += int(key[:2] == previous[:2])
                identical += int(key == previous)
            previous = key
            edge_rows[k] = lookup[ti], lookup[tj]
            displacements[k], edge_values[k] = data[:3], data[3]
        r.expect("end")
        r.eof()
    return Frame(meta, ids, types, values, cell, origin, periodic,
                 edge_rows, displacements, edge_values, repeated_pairs, identical)


def assemble_csr(frame: Frame) -> sparse.csr_matrix:
    n = len(frame.ids)
    i, j = frame.edge_rows[:, 0], frame.edge_rows[:, 1]
    # Both endpoints are updated, also for i==j. COO sums contributions;
    # repeated images are never dropped as duplicate records.
    matrix = sparse.coo_matrix((np.concatenate((frame.values[:, 1], frame.edge_values, frame.edge_values)),
                               (np.concatenate((np.arange(n), i, j)),
                                np.concatenate((np.arange(n), j, i)))), shape=(n, n)).tocsr()
    matrix.sum_duplicates()
    matrix.sort_indices()
    matrix.eliminate_zeros()
    if not np.isfinite(matrix.data).all():
        raise ValueError("non-finite assembled sparse matrix")
    return matrix


@dataclass
class Dump:
    timestep: int
    ids: np.ndarray
    types: np.ndarray
    values: np.ndarray  # x y z q
    origin: np.ndarray
    cell: np.ndarray


def parse_dump(path: Path) -> Dump:
    with path.open("r", encoding="ascii", newline=None) as stream:
        r = Reader(stream)
        r.expect("ITEM: TIMESTEP")
        timestep = integer(r.take("dump timestep"), "dump timestep")
        r.expect("ITEM: NUMBER OF ATOMS")
        n = integer(r.take("dump atom count"), "dump atom count", 1)
        if n > 100000:
            raise ValueError("dump exceeds qualification parser size guard")
        r.expect("ITEM: BOX BOUNDS pp pp pp")
        bounds = np.vstack([floats(r.take("box bounds").split(), 2, "box bounds") for _ in range(3)])
        if np.any(bounds[:, 1] <= bounds[:, 0]):
            raise ValueError("invalid box bounds")
        r.expect("ITEM: ATOMS id type x y z q")
        ids, types = np.empty(n, dtype=np.int64), np.empty(n, dtype=np.int64)
        values = np.empty((n, 4), dtype=np.float64)
        previous = 0
        for k in range(n):
            fields = r.take("dump atom record").split()
            if len(fields) != 6:
                raise ValueError("wrong dump atom field count")
            tag = integer(fields[0], "dump atom ID", 1)
            if tag <= previous:
                raise ValueError("dump IDs must be strictly sorted and unique")
            previous = tag
            ids[k], types[k] = tag, integer(fields[1], "dump type", 1)
            values[k] = floats(fields[2:], 4, "dump atom values")
        r.eof()  # Reject multiple frames, including a second timestep-zero dump.
    return Dump(timestep, ids, types, values, bounds[:, 0], np.diag(bounds[:, 1] - bounds[:, 0]))


def maximum(values: np.ndarray) -> float:
    return float(np.max(np.abs(values))) if values.size else 0.


def periodic_position_error(a: np.ndarray, b: np.ndarray, cell: np.ndarray) -> float:
    # Used only after exact orthorhombic periodic water metadata checks.
    lengths = np.diag(cell)
    if np.any(lengths <= 0) or np.any(cell != np.diag(lengths)):
        raise ValueError("position comparison requires orthorhombic cell")
    delta = a - b
    delta -= np.rint(delta / lengths) * lengths
    return maximum(delta)


def residual_metrics(matrix: sparse.csr_matrix, b: np.ndarray, x: np.ndarray, eta: np.ndarray) -> dict[str, float]:
    residual = b - matrix @ x
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0:
        raise ValueError("zero RHS outside this qualification contract")
    metrics = {"absolute_linf": maximum(residual), "absolute_l2": float(np.linalg.norm(residual)),
               "relative_l2": float(np.linalg.norm(residual) / bnorm),
               "source_preconditioned_relative": math.sqrt(float(np.sum(residual * residual / eta))) / bnorm}
    if not all(math.isfinite(v) for v in metrics.values()):
        raise ValueError("non-finite recomputed residual")
    return metrics


def edge_geometry_metrics(frame: Frame) -> dict[str, float | bool]:
    """Check canonical tag-low to tag-high displacement against periodic positions."""
    lengths = np.diag(frame.cell)
    if np.any(lengths <= 0) or np.any(frame.cell != np.diag(lengths)):
        raise ValueError("edge geometry requires orthorhombic cell")
    position = frame.values[:, 3:6]
    congruence, max_distance = 0., 0.
    min_distance = math.inf
    for begin in range(0, len(frame.edge_values), 65536):
        rows = frame.edge_rows[begin:begin + 65536]
        dx = frame.edge_displacements[begin:begin + 65536]
        # Overlay starts with x[j]-x[i], and flips dx if it swaps the tags.
        expected = position[rows[:, 1]] - position[rows[:, 0]]
        delta = dx - expected
        delta -= np.rint(delta / lengths) * lengths
        congruence = max(congruence, maximum(delta))
        distance = np.linalg.norm(dx, axis=1)
        max_distance = max(max_distance, float(distance.max()))
        min_distance = min(min_distance, float(distance.min()))
    if not len(frame.edge_values):
        min_distance = 0.
    return {"maximum_periodic_displacement_error": congruence,
            "minimum_raw_edge_distance": min_distance, "maximum_raw_edge_distance": max_distance,
            "congruent": congruence <= GEOMETRY_ATOL,
            "inside_cutoff": max_distance <= float(frame.metadata["cutoff_upper"]) + GEOMETRY_ATOL,
            "positive_distances": not len(frame.edge_values) or min_distance > 0.}


def zero_storage_equivalence(frame: Frame, matrix: sparse.csr_matrix,
                             candidate: sparse.csr_matrix, pairs: dict) -> dict:
    """Explain every support difference solely by matched raw zero masks.

    The caller must first pass the complete raw interaction inventory gates.
    No coefficient is pruned or changed. A floating-point zero versus nonzero
    difference is admissible only under the already fixed coefficient tolerance.
    """
    exact = np.array_equal(matrix.indptr, candidate.indptr) and np.array_equal(matrix.indices, candidate.indices)
    source_values, independent_values = frame.edge_values, pairs["values"]
    differing = (source_values == 0.) != (independent_values == 0.)
    chosen = np.flatnonzero(differing)
    i, j = frame.edge_rows[chosen].T
    signs = (source_values[chosen] != 0.).astype(np.int8) - (independent_values[chosen] != 0.).astype(np.int8)
    expected = sparse.coo_matrix((np.concatenate((signs, signs)),
        (np.concatenate((i, j)), np.concatenate((j, i)))), shape=matrix.shape).tocsr()
    expected.sum_duplicates(); expected.eliminate_zeros(); expected.sort_indices()
    left, right = matrix.copy(), candidate.copy()
    left.data = np.ones(left.nnz, dtype=np.int8)
    right.data = np.ones(right.nnz, dtype=np.int8)
    actual = left - right
    actual.eliminate_zeros(); actual.sort_indices()
    explained = (np.array_equal(actual.indptr, expected.indptr) and
                 np.array_equal(actual.indices, expected.indices) and
                 np.array_equal(actual.data, expected.data))
    magnitude = maximum(np.maximum(np.abs(source_values[chosen]), np.abs(independent_values[chosen])))
    raw_to_csr_exact = all(np.array_equal(np.asarray(a[x, y]).ravel(), values[chosen])
        for a, values in ((matrix, source_values), (candidate, independent_values))
        for x, y in ((i, j), (j, i))) if len(chosen) else True
    offdiagonal = bool(np.all(i < j))
    return {"exact_pattern": bool(exact),
        "equivalent": bool(explained and raw_to_csr_exact and offdiagonal and magnitude <= MATRIX_ATOL),
        "raw_zero_mask_mismatch_pairs": int(len(chosen)),
        "observed_csr_support_mismatch_entries": int(actual.nnz),
        "expected_csr_support_mismatch_entries": int(expected.nnz),
        "support_difference_exactly_explained": bool(explained),
        "mismatching_raw_coefficients_preserved_in_csr": bool(raw_to_csr_exact),
        "mismatches_are_offdiagonal": offdiagonal,
        "maximum_zero_storage_coefficient_abs": magnitude,
        "unchanged_coefficient_tolerance": MATRIX_ATOL,
        "first_mismatching_atom_id_pairs": frame.ids[frame.edge_rows[chosen[:16]]].tolist(),
        "mismatch_examples_truncated": bool(len(chosen) > 16)}


def evaluate(frame: Frame, matrix: sparse.csr_matrix, stock: Dump, exported: Dump,
             candidate: sparse.csr_matrix, cv: dict[str, np.ndarray], pairs: dict[str, np.ndarray], *, byte_identical: bool,
             history, state, expected_step: int, previous_history=None,
             expected_tolerance: float = 1e-6, expected_maxiter: int = 400) -> dict:
    gates: dict[str, bool] = {}
    metrics: dict = {}
    history_result = validate_history_frame(frame, history, state, previous_history)
    metrics["genuine_history"] = history_result
    def gate(name: str, passed: bool) -> None:
        gates[name] = bool(passed)
    n = len(frame.ids)
    gate("water3000_atom_count", n == 3000)
    gate("temporal_timestep_alignment", expected_step in range(997, 1017) and
         int(frame.metadata["timestep"]) == stock.timestep == exported.timestep == expected_step)
    gate("water_composition", np.count_nonzero(frame.types == 1) == 1000 and np.count_nonzero(frame.types == 2) == 2000)
    gate("stock_export_bytes_identical", byte_identical)
    gate("stock_export_parsed_identical", stock.timestep == exported.timestep and all(np.array_equal(getattr(stock, key), getattr(exported, key)) for key in ("ids", "types", "values", "origin", "cell")))
    for label, dump in (("stock", stock), ("export", exported)):
        if len(dump.ids) != n:
            raise ValueError(f"{label} dump atom count differs from export")
        gate(f"{label}_ids_types", np.array_equal(frame.ids, dump.ids) and np.array_equal(frame.types, dump.types))
        metrics[f"{label}_cell_max_abs"] = maximum(frame.cell - dump.cell)
        metrics[f"{label}_origin_max_abs"] = maximum(frame.origin - dump.origin)
        gate(f"{label}_cell_origin", max(metrics[f"{label}_cell_max_abs"], metrics[f"{label}_origin_max_abs"]) <= GEOMETRY_ATOL)
        metrics[f"{label}_position_periodic_max_abs"] = periodic_position_error(frame.values[:, 3:6], dump.values[:, :3], frame.cell)
        gate(f"{label}_positions", metrics[f"{label}_position_periodic_max_abs"] <= GEOMETRY_ATOL)
        metrics[f"{label}_charge_max_abs"] = maximum(frame.values[:, 12] - dump.values[:, 3])
        gate(f"{label}_charges_exact", np.array_equal(frame.values[:, 12], dump.values[:, 3]))
    gate("orthorhombic_periodic_water", frame.metadata["triclinic"] == "0" and np.all(frame.periodic == 1) and np.array_equal(frame.cell, np.diag(np.diag(frame.cell))))
    gate("source_solver_settings", float(frame.metadata["solver_tolerance"]) == expected_tolerance and int(frame.metadata["max_iterations"]) == expected_maxiter and int(frame.metadata["history_depth"]) == 4)
    gate("source_fix_id", frame.metadata["fix_id"] == "1")
    gate("source_cutoffs", float(frame.metadata["cutoff_lower"]) == 0. and float(frame.metadata["cutoff_upper"]) == 10.)
    gate("genuine_history_predictors", history_result["timestep"] == expected_step)
    gate("source_count_convergence", all(1 <= int(frame.metadata[k]) < int(frame.metadata["max_iterations"]) for k in ("matvecs_s", "matvecs_t")))
    metrics["source_counts"] = {name: {"matvecs_including_initial_residual": int(frame.metadata[f"matvecs_{name}"]), "cg_updates": int(frame.metadata[f"matvecs_{name}"]) - 1} for name in ("s", "t")}
    inventory_gates, inventory_metrics = compare_raw_inventory(frame, pairs)
    gates.update(inventory_gates)
    metrics["raw_pair_inventory"] = inventory_metrics
    if not all(inventory_gates.values()):
        return {"status": "FAIL", "gates": gates,
                "failed_gates": [k for k, v in gates.items() if not v],
                "metrics": metrics, "matrix_numerical_match_attempted": False}
    if candidate.shape != matrix.shape:
        raise ValueError("candidate matrix shape mismatch")
    candidate = candidate.tocsr(copy=True)
    candidate.sum_duplicates(); candidate.sort_indices(); candidate.eliminate_zeros()
    if not np.isfinite(candidate.data).all():
        raise ValueError("candidate has non-finite matrix values")
    gate("candidate_ids_types", np.array_equal(frame.ids, cv["atom_ids"]) and np.array_equal(frame.types, cv["atom_types"]))
    metrics["candidate_cell_max_abs"] = maximum(frame.cell - cv["cell"])
    metrics["candidate_origin_max_abs"] = maximum(frame.origin - cv["origin"])
    metrics["candidate_position_periodic_max_abs"] = periodic_position_error(frame.values[:, 3:6], cv["positions"], frame.cell)
    gate("candidate_geometry", max(metrics["candidate_cell_max_abs"], metrics["candidate_origin_max_abs"], metrics["candidate_position_periodic_max_abs"]) <= GEOMETRY_ATOL)
    for label, actual, expected in (("chi", frame.values[:, 0], cv["chi"]), ("eta", frame.values[:, 1], cv["diagonal"]), ("b_s", frame.values[:, 6], cv["b_s"]), ("normalized_b_t", -frame.values[:, 7], cv["b_t"])):
        gate(f"candidate_{label}_exact", np.array_equal(actual, expected))
    gate("source_gamma_exact", np.array_equal(frame.values[:, 2], cv["gamma"]) and np.array_equal(frame.values[:, 2], np.where(frame.types == 1, 1.0898, .8203)))
    gate("candidate_source_b_t_exact", np.array_equal(frame.values[:, 7], cv["source_b_t"]))
    gate("candidate_neutral_charge", cv["total_charge"].size == 1 and float(cv["total_charge"].item()) == 0.)
    pattern = zero_storage_equivalence(frame, matrix, candidate, pairs)
    metrics["candidate_exact_pattern"] = pattern["exact_pattern"]
    metrics["zero_storage_equivalence"] = pattern
    gate("candidate_zero_storage_equivalent", pattern["equivalent"])
    difference = matrix - candidate
    metrics["matrix_max_abs_difference"] = maximum(difference.data)
    metrics["matrix_difference_linf"] = float(np.max(np.asarray(abs(difference).sum(axis=1)).ravel()))
    metrics["matrix_difference_frobenius"] = float(np.linalg.norm(difference.data))
    gate("candidate_matrix_values", metrics["matrix_max_abs_difference"] <= MATRIX_ATOL)
    gate("matrix_symmetric", (matrix - matrix.T).nnz == 0)
    self_edges = int(np.count_nonzero(frame.edge_rows[:, 0] == frame.edge_rows[:, 1]))
    metrics["matrix_structure"] = {"rows": n, "raw_half_edge_records": len(frame.edge_values), "self_image_records": self_edges, "repeated_tag_pair_records": frame.repeated_pair_records, "identical_edge_records": frame.identical_edge_records, "csr_nnz_after_summing_and_exact_zero_removal": int(matrix.nnz)}
    metrics["edge_geometry"] = edge_geometry_metrics(frame)
    gate("edge_displacement_congruence", metrics["edge_geometry"]["congruent"])
    gate("edge_distances_within_cutoff", metrics["edge_geometry"]["inside_cutoff"] and metrics["edge_geometry"]["positive_distances"])
    gate("water_unique_image_geometry", np.all(np.diag(frame.cell) > 2 * float(frame.metadata["cutoff_upper"])))
    gate("water_unique_image_records", self_edges == 0 and frame.repeated_pair_records == 0)
    metrics["independent_reconstruction_nnz"] = int(candidate.nnz)
    # The source preconditioner uses eta, not H.diagonal() in the presence of self images.
    eta, s, traw, q = frame.values[:, 1], frame.values[:, 10], frame.values[:, 11], frame.values[:, 12]
    source_limit = max(1.05 * float(frame.metadata["solver_tolerance"]), 5e-14)
    metrics["source_residual_limit"] = source_limit
    for label, b, x in (("s", frame.values[:, 6], s), ("t_raw", frame.values[:, 7], traw)):
        rm = residual_metrics(matrix, b, x, eta)
        metrics[f"residual_{label}"] = rm
        gate(f"fresh_source_residual_{label}", rm["source_preconditioned_relative"] <= source_limit)
    tsum = math.fsum(traw.tolist())
    if abs(tsum) <= np.finfo(np.float64).eps * max(1., math.fsum(np.abs(traw).tolist())):
        raise ValueError("source raw t denominator is numerically singular")
    u = math.fsum(s.tolist()) / tsum
    q_rebuilt = s - u * traw
    q_error = maximum(q - q_rebuilt)
    q_limit = Q_ALGEBRA_RTOL * max(1., maximum(q))
    metrics.update({"source_u_recomputed_fsum": u, "wafer_lambda": -u,
                    "source_t_sum": tsum, "q_reconstruction_max_abs": q_error,
                    "q_reconstruction_limit": q_limit, "charge_sum_abs": abs(math.fsum(q.tolist()))})
    gate("source_charge_algebra", q_error <= q_limit)
    gate("neutral_charge_conservation", metrics["charge_sum_abs"] <= Q_SUM_ATOL)
    stationarity = matrix @ q + frame.values[:, 0] - u
    hnorm = float(np.max(np.asarray(abs(matrix).sum(axis=1)).ravel()))
    stationarity_scale = hnorm * maximum(q) + maximum(frame.values[:, 0]) + abs(u)
    metrics["stationarity_linf_with_lambda_minus_u"] = maximum(stationarity)
    metrics["scaled_kkt_stationarity_backward_error"] = maximum(stationarity) / max(stationarity_scale, np.finfo(np.float64).tiny)
    rs = frame.values[:, 6] - matrix @ s
    rt = frame.values[:, 7] - matrix @ traw
    metrics["stationarity_bound_from_fresh_auxiliary_residuals"] = maximum(rs) + abs(u) * maximum(rt) + hnorm * q_error
    # No fixed 1e-8 KKT gate: a source tolerance of 1e-6 is a different norm.
    return {"status": "PASS_SOURCE_FRAME" if all(gates.values()) else "FAIL",
            "gates": gates, "failed_gates": [key for key, value in gates.items() if not value],
            "metrics": metrics, "matrix_numerical_match_attempted": True,
            "completed_validator_H_applications": 5}



def _array(z: dict, key: str, dtype: str, shape: tuple[int, ...]) -> np.ndarray:
    a = z[key]
    if a.dtype != np.dtype(dtype) or a.shape != shape:
        raise ValueError(f"wrong dtype/shape for {key}: {a.dtype}, {a.shape}")
    if np.issubdtype(a.dtype, np.floating) and not np.isfinite(a).all():
        raise ValueError(f"non-finite independent array {key}")
    return a


def validate_reconstruction_arrays(candidate: sparse.csr_matrix, cv: dict,
                                   pairs: dict) -> None:
    if not sparse.isspmatrix_csr(candidate) or candidate.dtype != np.float64:
        raise ValueError("independent matrix must be FP64 CSR")
    n = candidate.shape[0]
    if candidate.shape != (n, n) or not candidate.has_canonical_format:
        raise ValueError("independent matrix must be square canonical CSR")
    if not np.isfinite(candidate.data).all() or np.any(candidate.data == 0):
        raise ValueError("independent CSR must be finite and exact-zero eliminated")
    ids = _array(cv, "atom_ids", "int64", (n,))
    if np.any(ids <= 0) or np.any(ids[1:] <= ids[:-1]):
        raise ValueError("independent atom IDs must be sorted positive and unique")
    _array(cv, "atom_types", "int64", (n,))
    for key in ("chi", "diagonal", "gamma", "b_s", "b_t", "source_b_t", "md_charges"):
        _array(cv, key, "float64", (n,))
    for key in ("positions", "original_positions"):
        _array(cv, key, "float64", (n, 3))
    _array(cv, "cell", "float64", (3, 3))
    _array(cv, "origin", "float64", (3,))
    if cv["total_charge"].dtype != np.float64 or cv["total_charge"].size != 1:
        raise ValueError("independent total charge must be one FP64 scalar")
    if not np.array_equal(cv["b_s"], -cv["chi"]) or not np.all(cv["b_t"] == 1.) or not np.all(cv["source_b_t"] == -1.):
        raise ValueError("independent raw and normalized RHS conventions mismatch")
    ne = len(pairs["values"])
    rows = _array(pairs, "edge_rows", "int64", (ne, 2))
    atom_pairs = _array(pairs, "atom_id_pairs", "int64", (ne, 2))
    _array(pairs, "displacements", "float64", (ne, 3))
    for key in ("distance_squared", "distances", "values"):
        _array(pairs, key, "float64", (ne,))
    if np.any(rows < 0) or np.any(rows >= n) or np.any(rows[:, 0] >= rows[:, 1]):
        raise ValueError("independent pairs must be distinct in-range low-to-high rows")
    if ne > 1 and np.any((rows[1:, 0] < rows[:-1, 0]) |
                         ((rows[1:, 0] == rows[:-1, 0]) & (rows[1:, 1] <= rows[:-1, 1]))):
        raise ValueError("independent pairs must be lexicographically unique")
    if not np.array_equal(atom_pairs, ids[rows]):
        raise ValueError("independent atom ID pairs disagree with row pairs")
    if np.any(pairs["distance_squared"] <= 0.) or np.any(pairs["distance_squared"] > 100.):
        raise ValueError("independent pairs must use the closed 10-Angstrom cutoff")


def compare_raw_inventory(frame: Frame, pairs: dict) -> tuple[dict, dict]:
    """Compare the complete raw inventory BEFORE numerical CSR comparison.

    A zero-valued pair remains an interaction-list record; CSR equality alone
    cannot detect its omission. Unique images follow from the fixed >2rcut cell,
    not from a general prohibition on periodic self/duplicate contributions.
    """
    expected_rows = pairs["edge_rows"]
    same_count = len(frame.edge_values) == len(expected_rows)
    same_rows = same_count and np.array_equal(frame.edge_rows, expected_rows)
    same_ids = same_count and np.array_equal(frame.ids[frame.edge_rows], pairs["atom_id_pairs"])
    geometry_error = maximum(frame.edge_displacements - pairs["displacements"]) if same_rows else None
    value_error = maximum(frame.edge_values - pairs["values"]) if same_rows else None
    gates = {
        "complete_raw_pair_count": same_count,
        "complete_raw_pair_rows": same_rows,
        "complete_raw_pair_atom_ids": same_ids,
        "complete_raw_pair_displacements": geometry_error is not None and geometry_error <= GEOMETRY_ATOL,
        "complete_raw_pair_values": value_error is not None and value_error <= MATRIX_ATOL,
    }
    return gates, {
        "source_records": len(frame.edge_values), "independent_records": len(expected_rows),
        "source_exact_zero_records": int(np.count_nonzero(frame.edge_values == 0.)),
        "independent_exact_zero_records": int(np.count_nonzero(pairs["values"] == 0.)),
        "displacement_max_abs": geometry_error, "raw_value_max_abs": value_error,
        "cutoff_rule": "dx*dx+dy*dy+dz*dz <= 100; raw zero values retained",
    }
