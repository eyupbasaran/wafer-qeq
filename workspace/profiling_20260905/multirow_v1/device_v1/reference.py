"""Host-only R1/R3 numerical reference and fail-closed device-capture gates.

Canonical row state always has 105 rows. PE metadata has 105 or 35 rows.
Global gather lanes retain the frozen RHS-major [s0..s104,t0..t104] ABI.
No SDK runtime is imported or invoked. The full-PCG oracle loads a private
copy of the frozen M1 reference and adapts only its scalar reduction grouping.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Mapping

import numpy as np

HERE = Path(__file__).resolve().parent
_PACKING = HERE / "packing.py"
if not _PACKING.is_file():
    _PACKING = HERE.parent / "packing.py"
PACKING_SHA256 = "f95c16f76869894df5811392e97f8d676b179dea269df4a458ccc12a3cc144a7"
EXP = "repo/experiments/006_cho105_sparse_wse/"
DATA = "repo/data/generated/lammps-reaxff-cho105-exact-v1/"
SOURCE_PINS = {
    EXP + "m1_reference.py": "52cec33835a1c6c6b7ebe6104579e2e7be3506b684a8f0926ab1205bba2181dc",
    EXP + "preprocess.py": "88c9d4178134f383194f70e7e80e939ba6d100bed5ae808507924f45eb6431f0",
    EXP + "third_party/cerebras_allreduce/pe.csl": "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb",
    DATA + "manifest.json": "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
    DATA + "arrays.npz": "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
    DATA + "source-evidence.npz": "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74",
}
INPUT_HASHES = {
    "diag_sha256": "1df950b42fccab13482adbeba3904aeb991c7b4a12b6efd987d2ed389d508a09",
    "row_length_sha256": "857ad7ecda253b86bbd935bce95ac2a2f8fb8e02f14ab1fc4df1f939f0b73a51",
    "columns_sha256": "042309ba231b3ea6bbfe5717d2ad56864fd497f3bcc5d65d4df0c129bcf3ced6",
    "values_sha256": "60a6aaa557e7c1ac414fd36cdb685013f3178cf01ce70207cc32d97fdb0e1f36",
    "rhs_sha256": "7ff3fbb8dffa5df67f9bae8e0beba1e9f47fd567890f11ae58777ef5ccb6f9a8",
    "initial_x_sha256": "5e7cd42fa86234be61338cad64e891c172824ddca62501f29d11df04b6ef03aa",
}
SOURCE_FRAME_SHA256 = "7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2"
RTOL, ATOL, MAX_ITERATIONS, REPLACE_INTERVAL = 1.0e-5, 1.0e-7, 128, 8
SPMV_RTOL, SPMV_ATOL = 5.0e-5, 2.0e-5


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _module(path, name):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


require(sha(_PACKING) == PACKING_SHA256, "Packing source identity changed")
packing = _module(_PACKING, "multirow_frozen_packing")
Layout, ONE_ROW, THREE_ROWS = packing.Layout, packing.ONE_ROW, packing.THREE_ROWS


@dataclass(frozen=True)
class FrozenInputs:
    package_root: Path
    prepared: object
    m1: object
    inputs: dict
    input_hashes: dict


def _layout(layout):
    require((layout.nrows, layout.rows_per_pe, layout.width, layout.height)
            in ((105, 1, 15, 7), (105, 3, 7, 5)), "Only declared R1 and R3 layouts are qualified")


def _array(value, shape, dtype, name):
    array = np.asarray(value)
    require(array.shape == tuple(shape) and array.dtype == np.dtype(dtype), f"{name}: wrong shape/dtype")
    require(np.all(np.isfinite(array)), f"{name}: nonfinite values")
    return array


def _bits(actual, expected, name):
    require(actual.shape == expected.shape and actual.dtype == expected.dtype
            and actual.tobytes() == expected.tobytes(), f"{name}: bitwise mismatch")


def load_frozen_inputs(package_root=None):
    if package_root is None:
        package_root = HERE if (HERE / "repo").is_dir() else HERE.parents[1] / "package-v1"
    root = Path(package_root).resolve(strict=True)
    for relative, expected in SOURCE_PINS.items():
        require(sha(root / relative) == expected, f"Frozen source/data identity differs: {relative}")
    experiment = root / EXP
    sys.path.insert(0, str(experiment))
    sys.path.insert(0, str(root / "repo/src"))
    if "preprocess" in sys.modules:
        require(Path(sys.modules["preprocess"].__file__).resolve() == (experiment / "preprocess.py").resolve(),
                "A different preprocess module is already loaded")
    m1 = _module(experiment / "m1_reference.py", "multirow_frozen_m1")
    preprocess = sys.modules["preprocess"]
    prepared = preprocess.prepare_frame(root / DATA, timestep=0)
    initial, rhs = m1.frame0_initial_and_rhs(prepared)
    inputs = {"diag": prepared.diag.reshape(105).copy(),
              "row_length": prepared.row_length.reshape(105).copy(),
              "columns": prepared.columns.reshape(105, 66).copy(),
              "values": prepared.values.reshape(105, 66).copy(),
              "rhs": rhs.copy(), "initial_x": initial.copy()}
    packing.validate_ell_inputs(inputs, ONE_ROW)
    hashes = {name + "_sha256": array_sha(value) for name, value in inputs.items()}
    require(hashes == INPUT_HASHES, "Six canonical inputs differ from the qualified campaign")
    require(prepared.source_frame_hashes[prepared.frame_index] == SOURCE_FRAME_SHA256,
            "Frame-zero source identity differs")
    return FrozenInputs(root, prepared, m1, inputs, hashes)


def mesh_sum(per_pe_values, layout):
    """Vendored ADD order: east accumulator first; bottom accumulator first.

    Input [PE,...], return [...]. Each lane addition rounds once to FP32.
    Source: vendored pe.csl f_send_data (616-629), row/column switch setup;
    original m1_reference._mesh_sum (131-147).
    """
    _layout(layout)
    values = np.asarray(per_pe_values)
    require(values.dtype == np.float32 and values.ndim >= 1 and values.shape[0] == layout.npe,
            "mesh_sum needs FP32 [physical_PE,...]")
    require(np.all(np.isfinite(values)), "Nonfinite mesh input")
    grid = values.reshape(layout.height, layout.width, *values.shape[1:])
    rows = []
    for y in range(layout.height):
        partial = grid[y, -1].copy()
        for x in range(layout.width - 1):
            partial = np.add(partial, grid[y, x], dtype=np.float32)
            require(np.all(np.isfinite(partial)), "Nonfinite row running sum")
        rows.append(partial)
    total = rows[-1].copy()
    for y in range(layout.height - 1):
        total = np.add(total, rows[y], dtype=np.float32)
        require(np.all(np.isfinite(total)), "Nonfinite column running sum")
    return np.asarray(total, dtype=np.float32)


def local_row_sum(row_values, layout):
    """Canonical [105,...] -> [PE,...], row0 seed then row1..R-1; no extra +0."""
    _layout(layout)
    values = np.asarray(row_values)
    require(values.dtype == np.float32 and values.ndim >= 1 and values.shape[0] == 105,
            "Local fold needs FP32 canonical row values")
    require(np.all(np.isfinite(values)), "Nonfinite local input")
    grouped = values.reshape(layout.npe, layout.rows_per_pe, *values.shape[1:])
    total = grouped[:, 0].copy()
    for local_row in range(1, layout.rows_per_pe):
        total = np.add(total, grouped[:, local_row], dtype=np.float32)
        require(np.all(np.isfinite(total)), "Nonfinite local running sum")
    return total


def row_sum(row_values, layout):
    return mesh_sum(local_row_sum(row_values, layout), layout)


def dot(left, right, layout):
    left, right = np.asarray(left), np.asarray(right)
    require(left.dtype == right.dtype == np.float32 and left.shape == right.shape
            and left.ndim >= 1 and left.shape[0] == 105, "Dot operands must be matching FP32 canonical rows")
    return row_sum(np.multiply(left, right, dtype=np.float32), layout)


def probe_vectors():
    tags = np.arange(1, 106, dtype=np.float32)
    return np.column_stack((tags, -tags * np.float32(0.5))).astype(np.float32)


def gather_expected(p, layout):
    """Return physical [PE,210] planar gather, including actual ADD zero-sign effects."""
    _layout(layout)
    p = _array(p, (105, 2), np.float32, "gather owners")
    contributions = np.zeros((layout.npe, 210), np.float32)
    for row in range(105):
        owner = row // layout.rows_per_pe
        contributions[owner, row] = p[row, 0]
        contributions[owner, 105 + row] = p[row, 1]
    result = mesh_sum(contributions, layout)
    return np.broadcast_to(result, (layout.npe, 210)).copy()


def ordered_spmv(inputs, p):
    packing.validate_ell_inputs(inputs, ONE_ROW)
    p = _array(p, (105, 2), np.float32, "SpMV input")
    result = np.empty((105, 2), np.float32)
    for row in range(105):
        for rhs in range(2):
            total = np.float32(inputs["diag"][row] * p[row, rhs])
            for slot in range(int(inputs["row_length"][row])):
                product = np.float32(inputs["values"][row, slot] * p[int(inputs["columns"][row, slot]), rhs])
                total = np.float32(total + product)
            result[row, rhs] = total
    require(np.all(np.isfinite(result)), "Nonfinite ordered SpMV output")
    return result


def spmv_fp64(inputs, p):
    """FP64 product of the uploaded FP32 ELL matrix; retain every active slot."""
    p = _array(p, (105, 2), np.float32, "FP64 SpMV input").astype(np.float64)
    result = inputs["diag"].astype(np.float64)[:, None] * p
    for row in range(105):
        for slot in range(int(inputs["row_length"][row])):
            result[row] += float(inputs["values"][row, slot]) * p[int(inputs["columns"][row, slot])]
    return result


def _close(actual, expected, name, *, rtol=SPMV_RTOL, atol=SPMV_ATOL):
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    return float(np.max(np.abs(actual.astype(np.float64) - expected.astype(np.float64))))


def validate_input_echo(echo: Mapping, frozen, layout):
    _layout(layout)
    for key, expected in frozen.inputs.items():
        capture_key = "x" if key == "initial_x" and "x" in echo else key
        require(capture_key in echo, f"Missing input echo: {capture_key}")
        _bits(np.asarray(echo[capture_key]), expected, f"input echo {key}")
    return {"status": "validated", "six_input_hashes": frozen.input_hashes,
            "initial_negative_zero_count": int(np.count_nonzero(frozen.inputs["initial_x"].view(np.uint32) == 0x80000000))}


def _status(capture, frozen, layout, completion, phase):
    status = _array(capture["status_words"], (layout.npe, 4), np.uint32, "physical PE status")
    require(np.all(status[:, 0] == completion) and np.all(status[:, 3] == phase), "Wrong completion/phase")
    _bits(status[:, 1].copy(), np.arange(layout.npe, dtype=np.uint32), "physical PE rank")
    lengths = frozen.inputs["row_length"].reshape(layout.npe, layout.rows_per_pe).sum(axis=1, dtype=np.uint32)
    _bits(status[:, 2].copy(), lengths, "local ELL-slot sum")
    ids = np.asarray(capture["row_ids"])
    require(ids.dtype == np.uint32 and ids.shape in ((105,), (layout.npe, layout.rows_per_pe)), "Malformed row IDs")
    _bits(ids.reshape(105), np.arange(105, dtype=np.uint32), "identity row ownership")


def validate_probe(capture, frozen, layout, probe_p=None):
    """Qualify echoes, planar gather, ordered SpMV, and local+mesh p^T Ap."""
    _layout(layout)
    p = probe_vectors() if probe_p is None else _array(probe_p, (105, 2), np.float32, "probe p")
    validate_input_echo(capture, frozen, layout)
    _bits(_array(capture["p"], (105, 2), np.float32, "captured p"), p, "probe p echo")
    _status(capture, frozen, layout, completion=2, phase=100)
    gather = gather_expected(p, layout)
    _bits(_array(capture["gathered_p"], (layout.npe, 210), np.float32, "gathered p"), gather, "planar gathered owner words")
    effective = np.column_stack((gather[0, :105], gather[0, 105:]))
    ordered = ordered_spmv(frozen.inputs, effective)
    ap = _array(capture["ap"], (105, 2), np.float32, "probe Ap")
    error = _close(ap, ordered, "probe Ap versus ordered FP32")
    fp64_error = _close(ap, spmv_fp64(frozen.inputs, effective), "probe Ap versus uploaded matrix in FP64")
    # The exported dot uses the actual captured Ap. Separately qualify Ap above.
    expected_dot = dot(p, ap, layout)
    observed_dot = _array(capture["probe_dot"], (layout.npe, 2), np.float32, "probe dot")
    _bits(observed_dot, np.broadcast_to(expected_dot, observed_dot.shape).copy(), "ordered probe dot")
    return {"status": "validated", "rows_per_pe": layout.rows_per_pe, "physical_pes": layout.npe,
            "gather_layout": "RHS-major: [s0..s104,t0..t104]", "probe_p_sha256": array_sha(p),
            "gather_sha256": array_sha(gather), "ordered_spmv_max_abs_error": error,
            "fp64_spmv_max_abs_error": fp64_error, "probe_dot": expected_dot.tolist(),
            "dot_uses_captured_qualified_ap": True, "six_input_hashes": frozen.input_hashes,
            "signed_zero_canonicalization": False}


def solve_reference(frozen, layout):
    """Frozen host PCG with only R-row/local and mesh scalar grouping adapted.

    A read-only wrapper records direction SpMVs; the first argument object is
    the persistent x array, and later distinct arrays are search directions.
    This follows the pinned solve_ordered_f32 implementation. No source file
    or shared M1 module is patched.
    """
    _layout(layout)
    module = _module(frozen.package_root / EXP / "m1_reference.py", f"multirow_private_m1_r{layout.rows_per_pe}")
    module._mesh_sum = lambda rows: np.float32(row_sum(np.asarray(rows, np.float32), layout))
    original_spmv = module._spmv
    x_identity, directions, products, final_state = [], [], [], {}
    def traced_spmv(prepared, vectors):
        result = original_spmv(prepared, vectors)
        if not x_identity:
            x_identity.append(vectors)
        elif vectors is not x_identity[0]:
            directions.append(vectors.copy())
            products.append(result.copy())
        else:
            # The last x SpMV is the mandatory final residual recomputation.
            # Read the frozen solver's locals without changing their values.
            caller = sys._getframe(1).f_locals
            if all(key in caller for key in ("residual", "z", "direction")):
                final_state.update({"residual": caller["residual"].copy(), "z": caller["z"].copy(),
                                    "p": caller["direction"].copy(), "ap": result.copy()})
        return result
    module._spmv = traced_spmv
    result = module.solve_ordered_f32(frozen.prepared, rtol=float(np.float32(RTOL)), atol=float(np.float32(ATOL)),
                                    max_iterations=MAX_ITERATIONS, replace_interval=REPLACE_INTERVAL, total_charge=0.0)
    require(len(directions) == result.synchronized_iterations, "Host direction trace count differs from dynamic updates")
    return {"result": result, "p_trace": np.stack(directions, axis=1), "ap_trace": np.stack(products, axis=1),
            "final_state": final_state,
            "scope": "frozen host PCG; only local+mesh scalar grouping adapted; no device execution"}


def _replicated(value, npe, width, dtype, name):
    array = _array(value, (npe, width), dtype, name)
    _bits(array, np.broadcast_to(array[0], array.shape).copy(), name + " replication")
    return array[0].copy()


def validate_full(capture, frozen, layout, *, input_echo, oracle=None):
    """Dynamic full-solve gate; does not call the frozen 105-PE chemistry wrapper.

    Row fields are canonical; stats/metrics/diagnostics/active masks/status are
    physical-PE arrays. Existing charge/KKT limits remain unchanged.
    """
    _layout(layout)
    validate_input_echo(input_echo, frozen, layout)
    _status(capture, frozen, layout, completion=2, phase=15)
    oracle = solve_reference(frozen, layout) if oracle is None else oracle
    reference = oracle["result"]
    stats = _replicated(capture["stats"], layout.npe, 8, np.uint32, "stats")
    metrics = _replicated(capture["metrics"], layout.npe, 16, np.float32, "metrics")
    diagnostics = _replicated(capture["diagnostics"], layout.npe, 12, np.float32, "diagnostics")
    _bits(stats, reference.stats, "dynamic host stats")
    _bits(metrics, reference.metrics, "dynamic host metrics")
    count = int(stats[0])
    require(0 < count <= MAX_ITERATIONS, "Invalid dynamic iteration count")
    audit = _replicated(capture["path_audit"], layout.npe, 5, np.uint32, "path audit")
    _bits(audit, np.asarray([0, count, count, 0, 0], np.uint32), "full control audit")
    for key in ("x", "residual", "z", "p", "ap", "fresh_residual"):
        _array(capture[key], (105, 2), np.float32, key)
    q = _array(capture["q"], (105,), np.float32, "q")
    _bits(capture["x"], reference.auxiliary, "dynamic host auxiliary solution")
    _bits(q, reference.charges, "dynamic host charges")
    for key in ("residual", "z"):
        _bits(capture[key], oracle["final_state"][key], "dynamic host final " + key)
    masks = _replicated(capture["active_trace"], layout.npe, 128, np.uint32, "physical active trace")
    expected_masks = np.zeros(128, np.uint32)
    for rhs, bit in enumerate((1, 2)):
        expected_masks[:int(stats[1 + rhs])] |= np.uint32(bit)
    _bits(masks, expected_masks, "dynamic active masks")
    p_trace = _array(capture["p_trace"], (105, 128, 2), np.float32, "p trace")
    ap_trace = _array(capture["ap_trace"], (105, 128, 2), np.float32, "Ap trace")
    for name, array in (("p", p_trace), ("Ap", ap_trace)):
        _bits(array[:, count:].copy(), np.zeros_like(array[:, count:]), "unused " + name + " trace")
    _bits(p_trace[:, :count].copy(), oracle["p_trace"], "ordered host direction trace")
    # The device retains the final launched direction when both RHSs finish;
    # the host loop clears it before returning. Compare the declared device ABI.
    _bits(capture["p"], p_trace[:, count - 1].copy(), "final launched direction")
    max_error, negative_zeros = 0.0, []
    for event in range(count):
        p = p_trace[:, event].copy()
        for rhs, bit in enumerate((1, 2)):
            if not int(masks[event]) & bit:
                _bits(p[:, rhs].copy(), np.zeros(105, np.float32), "inactive p must be positive zero")
            else:
                negative_zeros.extend([int(row), event, rhs] for row in np.flatnonzero(p[:, rhs].copy().view(np.uint32) == 0x80000000))
        gathered = gather_expected(p, layout)[0]
        effective = np.column_stack((gathered[:105], gathered[105:]))
        max_error = max(max_error, _close(ap_trace[:, event], ordered_spmv(frozen.inputs, effective), f"Ap trace {event}"))
    final_ap = ordered_spmv(frozen.inputs, capture["x"])
    fresh = np.subtract(frozen.inputs["rhs"], final_ap, dtype=np.float32)
    _close(capture["ap"], final_ap, "final Ap")
    _close(capture["fresh_residual"], fresh, "final fresh residual")
    fresh2 = dot(fresh, fresh, layout)
    rhs2 = dot(frozen.inputs["rhs"], frozen.inputs["rhs"], layout)
    threshold = np.add(np.float32(ATOL), np.multiply(np.float32(RTOL), np.sqrt(rhs2, dtype=np.float32), dtype=np.float32), dtype=np.float32)
    threshold2 = np.multiply(threshold, threshold, dtype=np.float32)
    require(np.all(fresh2 <= threshold2), "Independent fresh residual exceeds unchanged tolerance")
    _bits(metrics[3:5].copy(), fresh2, "fresh residual metric")
    _bits(metrics[5:7].copy(), rhs2, "RHS norm metric")
    _bits(metrics[7:9].copy(), threshold2, "threshold metric")
    chemistry = frozen.m1.validate_candidate(frozen.prepared, q, float(metrics[0]), total_charge=0.0)
    return {"status": "validated", "rows_per_pe": layout.rows_per_pe, "physical_pes": layout.npe,
            "dynamic_stats": stats.tolist(), "dynamic_iterations": count, "metrics": metrics.tolist(),
            "chemistry": asdict(chemistry), "fresh_residual2": fresh2.tolist(), "threshold2": threshold2.tolist(),
            "active_negative_zero_locations": negative_zeros, "maximum_Ap_trace_error": max_error,
            "p_trace_bitwise_host_equal": True, "x_q_metrics_stats_bitwise_host_equal": True,
            "metadata_not_expanded_to_atoms": True, "six_input_hashes": frozen.input_hashes,
            "signed_zero_canonicalization": False, "diagnostics_sha256": array_sha(diagnostics),
            "diagnostics_oracle_compared": False,
            "timing_validated": False}
