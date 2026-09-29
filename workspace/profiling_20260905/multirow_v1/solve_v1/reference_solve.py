"""Versioned host-only gates for the unchanged multirow control image.

The full solve uses the declared common 5e-6 relative tolerance. The image's
one_update_control entry remains a one-update diagnostic (rtol=0, atol=1e-10).
An authenticated private import adapts the old validator's RTOL in memory;
the old source and all chemistry limits remain unchanged.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
BASE_SHA256 = "90e73ef943d58913d31264661f6aba34fee23508256b3a5c51980b1f7399be9b"
BASE_PATH = HERE / "reference.py"
if not BASE_PATH.is_file():
    BASE_PATH = HERE.parent / "device_v1/reference.py"
if hashlib.sha256(BASE_PATH.read_bytes()).hexdigest() != BASE_SHA256:
    raise ValueError("Frozen multirow reference identity changed")
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("multirow_solve_private_base", BASE_PATH)
_base = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _base
_spec.loader.exec_module(_base)

RTOL, ATOL, MAX_ITERATIONS, REPLACE_INTERVAL, TOTAL_CHARGE = 5e-6, 1e-7, 128, 8, 0.0
ONE_UPDATE_RTOL, ONE_UPDATE_ATOL, ONE_UPDATE_MAX_ITERATIONS = 0.0, 1e-10, 1
_base.RTOL = RTOL
require, sha, array_sha = _base.require, _base.sha, _base.array_sha
ONE_ROW, THREE_ROWS, Layout = _base.ONE_ROW, _base.THREE_ROWS, _base.Layout
load_frozen_inputs = _base.load_frozen_inputs
validate_input_echo = _base.validate_input_echo
INPUT_HASHES = _base.INPUT_HASHES
FULL_SETTINGS = {"rtol": RTOL, "atol": ATOL, "max_iterations": MAX_ITERATIONS,
                 "replace_interval": REPLACE_INTERVAL, "total_charge": TOTAL_CHARGE}
ONE_UPDATE_SETTINGS = {"rtol": ONE_UPDATE_RTOL, "atol": ONE_UPDATE_ATOL,
                       "max_iterations": ONE_UPDATE_MAX_ITERATIONS,
                       "replace_interval": REPLACE_INTERVAL, "total_charge": TOTAL_CHARGE}


def _private_m1(frozen, layout, label):
    _base._layout(layout)
    path = frozen.package_root / _base.EXP / "m1_reference.py"
    require(sha(path) == _base.SOURCE_PINS[_base.EXP + "m1_reference.py"], "Frozen M1 identity changed")
    module = _base._module(path, f"multirow_solve_{label}_m1_r{layout.rows_per_pe}")
    module._mesh_sum = lambda rows: np.float32(_base.row_sum(np.asarray(rows, np.float32), layout))
    return module


def _physical(value, layout):
    value = np.asarray(value)
    return np.broadcast_to(value, (layout.npe, *value.shape)).copy()


def _status_expected(frozen, layout, completion):
    return np.column_stack((np.full(layout.npe, completion, np.uint32),
        np.arange(layout.npe, dtype=np.uint32),
        frozen.inputs["row_length"].reshape(layout.npe, layout.rows_per_pe).sum(axis=1, dtype=np.uint32),
        np.full(layout.npe, 15, np.uint32)))


def one_update_reference(frozen, layout):
    """Return the ordered one-step oracle and every non-timing output array.

    No convergence or charge/KKT gate is appropriate for this entry. The
    original one-update oracle is used directly, with only mesh grouping
    replaced; solve_ordered_f32(max_iterations=1) is a different code path.
    """
    module = _private_m1(frozen, layout, "one_update")
    result = module.one_update_ordered_f32(frozen.prepared)
    inv = np.divide(np.float32(1), frozen.inputs["diag"], dtype=np.float32)
    initial_ap = _base.ordered_spmv(frozen.inputs, frozen.inputs["initial_x"])
    initial_r = np.subtract(frozen.inputs["rhs"], initial_ap, dtype=np.float32)
    p0 = np.multiply(inv[:, None], initial_r, dtype=np.float32)
    z = np.multiply(inv[:, None], result.residual, dtype=np.float32)
    # Check the reconstructed states against the frozen first-update anchors.
    _base._bits(_base.dot(initial_r, p0, layout), result.diagnostics[:2].copy(), "one-step initial rho")
    _base._bits(_base.ordered_spmv(frozen.inputs, p0), result.ap, "one-step ordered Ap")
    _base._bits(_base.dot(result.residual, z, layout), result.diagnostics[8:10].copy(), "one-step new rho")
    metrics = np.zeros(16, np.float32)
    metrics[1:3] = result.diagnostics[6:8]
    metrics[5:7] = _base.dot(frozen.inputs["rhs"], frozen.inputs["rhs"], layout)
    metrics[7:9] = np.float32(np.float32(ONE_UPDATE_ATOL) * np.float32(ONE_UPDATE_ATOL))
    expected = {
        "x": result.x.copy(), "residual": result.residual.copy(), "z": z,
        "p": result.p_next.copy(), "ap": result.ap.copy(),
        "fresh_residual": np.zeros((105, 2), np.float32), "q": np.zeros(105, np.float32),
        "gathered_p": _base.gather_expected(p0, layout),
        "diagnostics": _physical(result.diagnostics, layout),
        "metrics": _physical(metrics, layout),
        "stats": _physical(np.asarray([1, 1, 1, 7, 7, 5, 0, 0], np.uint32), layout),
        "path_audit": _physical(np.asarray([0, 1, 1, 0, 0], np.uint32), layout),
        "status_words": _status_expected(frozen, layout, 1),
        "row_ids": np.arange(105, dtype=np.uint32),
        "active_trace": np.zeros((layout.npe, 128), np.uint32),
        "p_trace": np.zeros((105, 128, 2), np.float32),
        "ap_trace": np.zeros((105, 128, 2), np.float32),
    }
    expected["active_trace"][:, 0] = 3
    expected["p_trace"][:, 0] = p0
    expected["ap_trace"][:, 0] = result.ap
    return {"result": result, "expected": expected, "settings": dict(ONE_UPDATE_SETTINGS),
            "rows_per_pe": layout.rows_per_pe, "base_reference_sha256": BASE_SHA256,
            "scope": "one-update diagnostic only; no convergence or chemistry claim"}


def validate_one_update(capture, frozen, layout, *, input_echo, oracle=None):
    validate_input_echo(input_echo, frozen, layout)
    _base._status(capture, frozen, layout, completion=1, phase=15)
    oracle = one_update_reference(frozen, layout) if oracle is None else oracle
    require(oracle["settings"] == ONE_UPDATE_SETTINGS and oracle["rows_per_pe"] == layout.rows_per_pe,
            "Wrong one-update oracle settings or geometry")
    for key, expected in oracle["expected"].items():
        actual = np.asarray(capture[key])
        if key == "row_ids":
            actual = actual.reshape(105)  # Shape/dtype already checked by _status.
        actual = _base._array(actual, expected.shape, expected.dtype, key)
        _base._bits(actual, expected, "one-update " + key)
    # Independent uploaded-matrix FP64 product retains the original SpMV gate.
    fp64_error = _base._close(capture["ap"], _base.spmv_fp64(frozen.inputs, oracle["expected"]["p_trace"][:, 0]),
                              "one-step Ap versus uploaded matrix in FP64")
    return {"status": "validated", "stage": "one_update", "settings": dict(ONE_UPDATE_SETTINGS),
            "rows_per_pe": layout.rows_per_pe, "physical_pes": layout.npe,
            "stats": oracle["expected"]["stats"][0].tolist(),
            "diagnostics": oracle["result"].diagnostics.tolist(),
            "metrics": oracle["expected"]["metrics"][0].tolist(),
            "all_non_timing_outputs_bitwise_host_equal": True,
            "array_sha256": {key: array_sha(value) for key, value in oracle["expected"].items()},
            "six_input_hashes": frozen.input_hashes, "fp64_spmv_max_abs_error": fp64_error,
            "convergence_claim": False, "chemistry_claim": False,
            "signed_zero_canonicalization": False, "timing_validated": False,
            "base_reference_sha256": BASE_SHA256}


def _solve_reference_at(frozen, layout, rtol):
    """Private helper: same frozen solver plus read-only trace/diagnostic snapshots.

    The public entry fixes rtol=5e-6. Tests use 1e-5 only to qualify the snapshot
    interpretation against preserved R1 full-solve device evidence.
    """
    module = _private_m1(frozen, layout, "full")
    original_spmv = module._spmv
    x_identity, directions, products, direction_locals, refresh_locals = [], [], [], [], []
    final_state = {}
    def traced_spmv(prepared, vectors):
        product = original_spmv(prepared, vectors)
        caller = sys._getframe(1).f_locals
        if not x_identity:
            x_identity.append(vectors)
        elif vectors is not x_identity[0]:
            directions.append(vectors.copy())
            products.append(product.copy())
            snapshot = {key: caller[key].copy() for key in ("rho", "rho_new") if key in caller}
            direction_locals.append(snapshot)
        else:
            if all(key in caller for key in ("residual", "z", "direction")):
                final_state.update({"residual": caller["residual"].copy(), "z": caller["z"].copy(),
                                    "p": caller["direction"].copy(), "ap": product.copy()})
            # Distinguish fresh_ax refresh from final_ax by the authenticated
            # source statement at the call site, not mutable loop variables.
            source_line = module.__file__
            statement = Path(source_line).read_text().splitlines()[sys._getframe(1).f_lineno - 1].strip()
            if statement == "fresh_ax = _spmv(prepared, x)":
                refresh_locals.append({"iteration": int(caller["iteration"]),
                    **{key: caller[key].copy() for key in ("curvature", "alpha", "recursive2")}})
        return product
    module._spmv = traced_spmv
    result = module.solve_ordered_f32(frozen.prepared, rtol=float(np.float32(rtol)), atol=float(np.float32(ATOL)),
        max_iterations=MAX_ITERATIONS, replace_interval=REPLACE_INTERVAL, total_charge=TOTAL_CHARGE)
    count = result.synchronized_iterations
    require(len(directions) == count and count >= 2, "Unexpected full-solve diagnostic schedule")
    require(refresh_locals and refresh_locals[-1]["iteration"] == count,
            "Full diagnostic oracle requires the declared final convergence refresh")
    last = refresh_locals[-1]
    prior_new = direction_locals[-1]["rho_new"]
    prior_rho = direction_locals[-2]["rho"]
    # CSL computes beta even on a direction restart; frozen host PCG records
    # beta=0 on restart because it is unused. Reconstruct the exported scalar.
    exported_beta = np.zeros(2, np.float32)
    for rhs in range(2):
        if prior_new[rhs] != np.float32(0):
            exported_beta[rhs] = np.float32(prior_new[rhs] / prior_rho[rhs])
    diagnostics = np.concatenate((np.asarray(result.first_update.rho, np.float32),
        last["curvature"], last["alpha"], last["recursive2"], prior_new, exported_beta)).astype(np.float32)
    return {"result": result, "p_trace": np.stack(directions, axis=1), "ap_trace": np.stack(products, axis=1),
            "final_state": final_state, "expected_diagnostics": diagnostics,
            "settings": {**FULL_SETTINGS, "rtol": rtol}, "rows_per_pe": layout.rows_per_pe,
            "base_reference_sha256": BASE_SHA256,
            "scope": "frozen host full PCG; declared tolerance and local/mesh scalar grouping; no device execution"}


def solve_reference(frozen, layout):
    return _solve_reference_at(frozen, layout, RTOL)


def validate_full(capture, frozen, layout, *, input_echo, oracle=None):
    oracle = solve_reference(frozen, layout) if oracle is None else oracle
    require(oracle["settings"] == FULL_SETTINGS and oracle["rows_per_pe"] == layout.rows_per_pe,
            "Wrong full-solve oracle settings or geometry")
    result = _base.validate_full(capture, frozen, layout, input_echo=input_echo, oracle=oracle)
    expected = _physical(oracle["expected_diagnostics"], layout)
    _base._bits(np.asarray(capture["diagnostics"]), expected, "full exported diagnostics")
    gather = _base.gather_expected(np.asarray(capture["x"]), layout)
    _base._bits(_base._array(capture["gathered_p"], gather.shape, np.float32, "final gathered x"),
                gather, "final gathered x words")
    result.update({"stage": "solve", "settings": dict(FULL_SETTINGS),
                   "diagnostics_oracle_compared": True, "final_gather_bitwise_host_equal": True,
                   "base_reference_sha256": BASE_SHA256})
    return result


def qualify_historical_r1_one_update(frozen, oracle=None):
    """Read authenticated historical device records; do not reuse old host hashes.

    The July record used an earlier host source. Its actual device diagnostics
    and captured-array hash ledger are the compatibility anchors here. Raw
    one-update NPZ files are not present locally, so this is a ledger check.
    """
    root = frozen.package_root / _base.EXP
    pins = {"M1_ONE_UPDATE_RESULT.json": "eed6833603bc5c701c0c7f41cc67f4dfc029a0fb995d0c4bc85e4f92a31fb820",
            "M3_PCG_ONE_UPDATE_RESULT.json": "6814c2c27839f8c84756c9c29f07077813eccf19acced6d98a6b9afb85673e73"}
    for name, expected in pins.items():
        require(sha(root / name) == expected, "Historical device record changed: " + name)
    old = json.loads((root / "M1_ONE_UPDATE_RESULT.json").read_text())
    oracle = one_update_reference(frozen, ONE_ROW) if oracle is None else oracle
    _base._bits(oracle["result"].diagnostics, np.asarray(old["diagnostics"], np.float32), "historical device diagnostics")
    _base._bits(oracle["expected"]["stats"][0], np.asarray(old["stats"], np.uint32), "historical device stats")
    require(old["status"] == "passed" and old["final_phase"] == 15, "Historical one-step record failed")
    return {"status": "validated", "historical_records_sha256": pins,
            "device_diagnostics_and_stats_bitwise_equal": True,
            "raw_historical_one_update_npz_available": False,
            "historical_host_hashes_used": False}
