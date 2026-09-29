#!/usr/bin/env cs_python
"""Run M3 Gate B: exact exchange integrated into one ordered PCG update.

Every paired run launches the control and exact-exchange entry points through
separate fresh SDK runtime processes on the same compiled binary and identical
frame-zero inputs.  Every scientific and status array must agree bit for bit.
The additive ``gathered_p``, ``z_local``, and nested gather timestamps close
the exchange, preconditioned-residual, and timing gates without changing the
PCG arithmetic path.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path

import numpy as np

import m1_reference as M1
from preprocess import (
    DATASET_ID,
    HEIGHT,
    MAX_DEGREE,
    N_ATOMS,
    WIDTH,
    PreparedFrame,
    default_dataset_dir,
    prepare_frame,
)
from run_m1 import _copy_d2h, _copy_h2d, _reshape, timing_envelope
import run_m3_allgather as EXACT

REPLACE_INTERVAL = 8
VECTOR_SLOTS = 2 * N_ATOMS
FINAL_PHASE = 15
EXPECTED_STATS = np.asarray([1, 1, 1, 7, 7, 5, 0, 0], dtype=np.uint32)
FROZEN_RESULT_PATH = Path(__file__).resolve().with_name("M1_ONE_UPDATE_RESULT.json")
AUDITED_F32_SLOTS_PER_ARM = (
    N_ATOMS * VECTOR_SLOTS
    + 5 * N_ATOMS * 2
    + N_ATOMS
    + N_ATOMS * 12
    + N_ATOMS * 16
)
AUDITED_U32_SLOTS_PER_ARM = N_ATOMS * 8 + N_ATOMS * 4

BASE_SYMBOLS = (
    "diag",
    "row_length",
    "columns",
    "values",
    "rhs_local",
    "x_local",
    "r_local",
    "p_local",
    "ap_local",
    "q_local",
    "diagnostics",
    "metrics",
    "stats",
    "status",
    "time_words",
    "time_ref",
)
GATE_B_SYMBOLS = ("z_local", "gathered_p", "gather_time_words")
COMMON_ENTRY_POINTS = ("enable_timer", "sync", "reference_timestamps")
ARM_ENTRY_POINTS = {
    "control": "one_update_control",
    "exact": "one_update_exact",
}


@dataclass(frozen=True, slots=True)
class DeviceCapture:
    """Host-decoded state from one blocking one-update launch."""

    x: np.ndarray
    residual: np.ndarray
    p_next: np.ndarray
    ap: np.ndarray
    q: np.ndarray
    z: np.ndarray
    gathered_p: np.ndarray
    diagnostics: np.ndarray
    metrics: np.ndarray
    stats: np.ndarray
    status_words: np.ndarray
    cycles: int
    gather_cycles: int
    time_words: np.ndarray
    gather_time_words: np.ndarray
    time_ref: np.ndarray


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="compiled M3 Gate B output")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        help=(
            "existing result root containing fresh control/ and exact/ "
            "directories for simulator artifacts"
        ),
    )
    parser.add_argument(
        "--host-only",
        action="store_true",
        help="emit the host and historical-device oracle without loading a device",
    )
    parser.add_argument(
        "--keep-simfab-trace",
        action="store_true",
        help="retain large simulator traces; suppressed by default",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="optional new path for the pretty machine-readable result",
    )
    parser.add_argument("--arm", choices=tuple(ARM_ENTRY_POINTS), help=argparse.SUPPRESS)
    parser.add_argument("--capture", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--aggregate", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--sdk-artifact-path-label", help=argparse.SUPPRESS)
    parser.add_argument("--sdk-artifact-sha256", help=argparse.SUPPRESS)
    parser.add_argument("--invocation-id", help=argparse.SUPPRESS)
    for pair in ("a", "b"):
        for arm in ARM_ENTRY_POINTS:
            parser.add_argument(
                f"--pair-{pair}-{arm}-capture",
                type=Path,
                help=argparse.SUPPRESS,
            )
    return parser.parse_args()


def runtime_options(*, keep_simfab_trace: bool) -> dict[str, bool]:
    return {"suppress_simfab_trace": not keep_simfab_trace}


def _sha256_array(array: np.ndarray, dtype) -> str:
    contiguous = np.ascontiguousarray(array, dtype=dtype)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_bitwise_equal(name: str, observed: np.ndarray, expected: np.ndarray) -> None:
    left = np.ascontiguousarray(observed)
    right = np.ascontiguousarray(expected)
    if left.shape != right.shape or left.dtype != right.dtype:
        raise AssertionError(
            f"{name} shape/dtype mismatch: {left.shape}/{left.dtype} != "
            f"{right.shape}/{right.dtype}"
        )
    if left.dtype == np.float32:
        left_bits = left.view(np.uint32)
        right_bits = right.view(np.uint32)
    elif left.dtype == np.uint32:
        left_bits = left
        right_bits = right
    else:
        raise TypeError(f"unsupported bitwise comparison dtype for {name}: {left.dtype}")
    mismatch = np.argwhere(left_bits != right_bits)
    if mismatch.size:
        index = tuple(int(value) for value in mismatch[0])
        if left.shape[:2] == (HEIGHT, WIDTH):
            rank = index[0] * WIDTH + index[1]
            suffix = f"rank={rank}, PE=({index[1]},{index[0]})"
            if len(index) > 2:
                suffix += f", slot={index[2]}"
        elif left.ndim >= 1 and left.shape[0] == N_ATOMS:
            suffix = f"rank={index[0]}"
            if len(index) > 1:
                suffix += f", slot={index[1]}"
        else:
            suffix = f"index={index}"
        raise AssertionError(
            f"{name} bitwise mismatch at {suffix}: "
            f"observed=0x{int(left_bits[index]):08x}, "
            f"expected=0x{int(right_bits[index]):08x}"
        )


def _assert_replicated(name: str, array: np.ndarray) -> np.ndarray:
    if array.ndim == 3:
        first = array[0, 0].copy()
    elif array.ndim == 2:
        first = array[0].copy()
    else:
        raise AssertionError(f"{name} replication shape is invalid: {array.shape}")
    expected = np.broadcast_to(first, array.shape)
    _assert_bitwise_equal(name, array, expected)
    return first


def expected_status(prepared: PreparedFrame) -> np.ndarray:
    result = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint32)
    result[:, :, 0] = 1
    result[:, :, 1] = np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    result[:, :, 2] = prepared.row_length[:, :, 0]
    result[:, :, 3] = FINAL_PHASE
    return result


def validate_status(prepared: PreparedFrame, status: np.ndarray) -> None:
    """Reject an incomplete device before any scientific payload D2H."""

    observed = np.asarray(status, dtype=np.uint32)
    expected = expected_status(prepared)
    _assert_bitwise_equal("one-update status", observed, expected)


def validate_stats(stats: np.ndarray) -> np.ndarray:
    observed = np.asarray(stats, dtype=np.uint32)
    if observed.shape != (HEIGHT, WIDTH, 8):
        raise AssertionError(f"stats shape is invalid: {observed.shape}")
    global_stats = _assert_replicated("one-update stats", observed)
    _assert_bitwise_equal("one-update global stats", global_stats, EXPECTED_STATS)
    return global_stats


def expected_z(prepared: PreparedFrame, residual: np.ndarray) -> np.ndarray:
    """Reconstruct the device's Jacobi state with explicit binary32 steps."""

    values = np.asarray(residual, dtype=np.float32)
    if values.shape != (N_ATOMS, 2):
        raise ValueError(f"residual must have shape ({N_ATOMS},2)")
    diagonal = prepared.diag.reshape(N_ATOMS).astype(np.float32, copy=False)
    result = np.empty_like(values)
    for rank in range(N_ATOMS):
        inverse = np.float32(np.float32(1.0) / diagonal[rank])
        for rhs_index in range(2):
            result[rank, rhs_index] = np.float32(
                inverse * values[rank, rhs_index]
            )
    return result


def expected_metrics(prepared: PreparedFrame, oracle: M1.OneUpdateReference) -> np.ndarray:
    """Return the ordered-host interpretation of the diagnostic metric ABI."""

    _, rhs = M1.frame0_initial_and_rhs(prepared)
    result = np.zeros(16, dtype=np.float32)
    result[1:3] = oracle.diagnostics[6:8]
    result[5] = M1._mesh_dot(rhs[:, 0], rhs[:, 0])
    result[6] = M1._mesh_dot(rhs[:, 1], rhs[:, 1])
    threshold = np.float32(1.0e-10)
    result[7] = np.float32(threshold * threshold)
    result[8] = np.float32(threshold * threshold)
    return result


def _decode_u48(words: np.ndarray) -> np.ndarray:
    values = np.asarray(words, dtype=np.uint16)
    if values.ndim != 2 or values.shape[1] != 3:
        raise ValueError(f"u48 words must have shape (n,3), found {values.shape}")
    return (
        values[:, 0].astype(np.int64)
        + (values[:, 1].astype(np.int64) << 16)
        + (values[:, 2].astype(np.int64) << 32)
    )


def validate_timestamps(capture: DeviceCapture) -> dict[str, object]:
    """Check every PE's nested interval after the common reference correction."""

    expected_shapes = {
        "time_words": (N_ATOMS, 6),
        "gather_time_words": (N_ATOMS, 6),
        "time_ref": (N_ATOMS, 3),
    }
    timestamp_arrays = {
        "time_words": capture.time_words,
        "gather_time_words": capture.gather_time_words,
        "time_ref": capture.time_ref,
    }
    for name, array in timestamp_arrays.items():
        if array.dtype != np.uint16 or array.shape != expected_shapes[name]:
            raise AssertionError(
                f"{name} must be uint16{expected_shapes[name]}, "
                f"found {array.dtype}{array.shape}"
            )

    rank = np.arange(N_ATOMS, dtype=np.int64)
    px = rank % WIDTH
    py = rank // WIDTH
    reference = _decode_u48(capture.time_ref)
    reference -= (WIDTH + HEIGHT - 2) - (px + py)
    total_start = _decode_u48(capture.time_words[:, :3]) - reference
    total_end = _decode_u48(capture.time_words[:, 3:]) - reference
    gather_start = _decode_u48(capture.gather_time_words[:, :3]) - reference
    gather_end = _decode_u48(capture.gather_time_words[:, 3:]) - reference
    valid = (
        (total_start <= gather_start)
        & (gather_start <= gather_end)
        & (gather_end <= total_end)
    )
    if not np.all(valid):
        bad = int(np.flatnonzero(~valid)[0])
        raise AssertionError(
            "timestamp containment failed at rank "
            f"{bad}: total=[{int(total_start[bad])},{int(total_end[bad])}], "
            f"gather=[{int(gather_start[bad])},{int(gather_end[bad])}]"
        )
    total_envelope = int(total_end.max() - total_start.min())
    gather_envelope = int(gather_end.max() - gather_start.min())
    if total_envelope != capture.cycles or gather_envelope != capture.gather_cycles:
        raise AssertionError(
            "decoded timestamp envelopes disagree with recorded cycles: "
            f"total={total_envelope}/{capture.cycles}, "
            f"gather={gather_envelope}/{capture.gather_cycles}"
        )
    return {
        "arrays": {
            name: {
                "dtype": array.dtype.name,
                "shape": list(array.shape),
                "sha256": _sha256_array(array, np.uint16),
            }
            for name, array in timestamp_arrays.items()
        },
        "corrected_extrema": {
            "total_start_min": int(total_start.min()),
            "total_start_max": int(total_start.max()),
            "total_end_min": int(total_end.min()),
            "total_end_max": int(total_end.max()),
            "gather_start_min": int(gather_start.min()),
            "gather_start_max": int(gather_start.max()),
            "gather_end_min": int(gather_end.min()),
            "gather_end_max": int(gather_end.max()),
        },
        "per_pe_containment": True,
        "total_envelope_cycles": total_envelope,
        "gather_envelope_cycles": gather_envelope,
    }


def validate_metrics(
    prepared: PreparedFrame, metrics: np.ndarray
) -> np.ndarray:
    observed = np.asarray(metrics, dtype=np.float32)
    if observed.shape != (HEIGHT, WIDTH, 16):
        raise AssertionError(f"metrics shape is invalid: {observed.shape}")
    if not np.all(np.isfinite(observed)):
        raise AssertionError("one-update metrics contain nonfinite values")
    global_metrics = _assert_replicated("one-update metrics", observed)
    reserved = np.asarray([0, 3, 4, 9, 10, 11, 12, 13, 14, 15])
    _assert_bitwise_equal(
        "one-update reserved metrics",
        global_metrics[reserved],
        np.zeros(reserved.size, dtype=np.float32),
    )
    oracle = M1.one_update_ordered_f32(prepared)
    host_metrics = expected_metrics(prepared, oracle)
    np.testing.assert_allclose(
        global_metrics[1:9], host_metrics[1:9], rtol=5.0e-5, atol=2.0e-4
    )
    return global_metrics


def load_frozen_m1_record() -> dict[str, object]:
    record = json.loads(FROZEN_RESULT_PATH.read_text(encoding="utf-8"))
    if (
        record.get("status") != "passed"
        or record.get("experiment") != "006_cho105_sparse_wse_m1_one_update"
        or record.get("dataset_id") != DATASET_ID
        or int(record.get("source_timestep", -1)) != 0
    ):
        raise AssertionError("frozen M1 one-update record is not an accepted frame-0 run")
    return record


def host_record(prepared: PreparedFrame) -> dict[str, object]:
    if prepared.source_timestep != 0:
        raise ValueError("M3 Gate B is pinned to source timestep zero")
    oracle = M1.one_update_ordered_f32(prepared)
    gathered = EXACT.expected_global_vector(EXACT.frame_zero_direction(prepared))
    z = expected_z(prepared, oracle.residual)
    metrics = expected_metrics(prepared, oracle)
    frozen = load_frozen_m1_record()
    return {
        "experiment": "006_cho105_sparse_wse_m3_exact_exchange_one_update",
        "target": "host-and-frozen-device-oracle",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "oracle_hashes": {
            "gathered_p_sha256": _sha256_array(gathered, np.float32),
            "x_sha256": _sha256_array(oracle.x, np.float32),
            "r_sha256": _sha256_array(oracle.residual, np.float32),
            "z_sha256": _sha256_array(z, np.float32),
            "p_next_sha256": _sha256_array(oracle.p_next, np.float32),
            "ap_sha256": _sha256_array(oracle.ap, np.float32),
            "q_sha256": _sha256_array(
                np.zeros(N_ATOMS, dtype=np.float32), np.float32
            ),
            "diagnostics_sha256": _sha256_array(oracle.diagnostics, np.float32),
            "metrics_sha256": _sha256_array(metrics, np.float32),
            "stats_sha256": _sha256_array(EXPECTED_STATS, np.uint32),
            "status_sha256": _sha256_array(expected_status(prepared), np.uint32),
        },
        "frozen_m1_device": {
            "record_sha256": _sha256_file(FROZEN_RESULT_PATH),
            "recorded_cycles": int(frozen["simulator_cycles"]),
            "diagnostics": frozen["diagnostics"],
            "stats": frozen["stats"],
            "final_phase": int(frozen["final_phase"]),
            "unrecorded_vectors": ["gathered_p", "x", "r", "z", "p_next", "Ap", "q"],
            "role": "external historical anchor; not the paired control capture",
        },
        "validation_contract": {
            "control_exact_bitwise": [
                "gathered_p",
                "x",
                "r",
                "z",
                "p_next",
                "Ap",
                "q",
                "diagnostics",
                "metrics",
                "stats",
                "status",
            ],
            "gathered_p_host_gate": "uint32-bitwise equality over 105*210 slots per arm",
            "z": "uint32-bitwise equality to f32(diag^-1*r)",
            "ordered_host": "independent finite/allclose numerical oracle",
            "speedup_inferred": False,
        },
        "runtime": {"suppress_simfab_trace": True},
        "status": "oracle-ready",
    }


def _validate_compile_params(path: Path) -> None:
    with (path / "out.json").open(encoding="utf-8") as handle:
        params = json.load(handle)["params"]
    expected_params = {
        "width": WIDTH,
        "height": HEIGHT,
        "N": N_ATOMS,
        "MAX_DEGREE": MAX_DEGREE,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": REPLACE_INTERVAL,
    }
    for key, expected in expected_params.items():
        if int(params[key]) != expected:
            raise ValueError(
                f"compiled {key}={params[key]} does not match expected {expected}"
            )


def _run_binary(
    compile_path: Path,
    runtime_dir: Path,
    prepared: PreparedFrame,
    *,
    arm: str,
    cmaddr: str | None,
    trace_options: dict[str, bool],
) -> DeviceCapture:
    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    _validate_compile_params(compile_path)
    if not runtime_dir.is_dir():
        raise NotADirectoryError(runtime_dir)
    os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_path), cmaddr=cmaddr, **trace_options)
    if arm not in ARM_ENTRY_POINTS:
        raise ValueError(f"unknown Gate B arm: {arm}")
    names = BASE_SYMBOLS + GATE_B_SYMBOLS
    symbols = {name: runner.get_id(name) for name in names}
    order = MemcpyOrder.COL_MAJOR
    word32 = MemcpyDataType.MEMCPY_32BIT
    starts, rhs = M1.frame0_initial_and_rhs(prepared)

    runner.load()
    runner.run()
    try:
        _copy_h2d(runner, symbols["diag"], prepared.diag, 1, word32, order)
        _copy_h2d(
            runner, symbols["row_length"], prepared.row_length, 1, word32, order
        )
        _copy_h2d(
            runner, symbols["columns"], prepared.columns, MAX_DEGREE, word32, order
        )
        _copy_h2d(
            runner, symbols["values"], prepared.values, MAX_DEGREE, word32, order
        )
        _copy_h2d(
            runner,
            symbols["rhs_local"],
            rhs.reshape(HEIGHT, WIDTH, 2),
            2,
            word32,
            order,
        )
        _copy_h2d(
            runner,
            symbols["x_local"],
            starts.reshape(HEIGHT, WIDTH, 2),
            2,
            word32,
            order,
        )

        for entry_point in COMMON_ENTRY_POINTS:
            runner.launch(entry_point, nonblock=False)
        runner.launch(ARM_ENTRY_POINTS[arm], nonblock=False)

        # Completion and replicated control metadata are copied and validated
        # before any numerical state or gathered vector leaves the device.
        raw_status = _copy_d2h(
            runner, symbols["status"], 4, np.uint32, word32, order
        )
        status = _reshape(raw_status, 4, np.uint32)
        validate_status(prepared, status)
        raw_stats = _copy_d2h(
            runner, symbols["stats"], 8, np.uint32, word32, order
        )
        stats = _reshape(raw_stats, 8, np.uint32)
        validate_stats(stats)
        raw_metrics = _copy_d2h(
            runner, symbols["metrics"], 16, np.float32, word32, order
        )
        metrics = _reshape(raw_metrics, 16, np.float32)
        validate_metrics(prepared, metrics)

        raw_x = _copy_d2h(
            runner, symbols["x_local"], 2, np.float32, word32, order
        )
        raw_r = _copy_d2h(
            runner, symbols["r_local"], 2, np.float32, word32, order
        )
        raw_p = _copy_d2h(
            runner, symbols["p_local"], 2, np.float32, word32, order
        )
        raw_ap = _copy_d2h(
            runner, symbols["ap_local"], 2, np.float32, word32, order
        )
        raw_q = _copy_d2h(
            runner, symbols["q_local"], 1, np.float32, word32, order
        )
        raw_diagnostics = _copy_d2h(
            runner, symbols["diagnostics"], 12, np.float32, word32, order
        )
        raw_z = _copy_d2h(
            runner, symbols["z_local"], 2, np.float32, word32, order
        )
        raw_gathered = _copy_d2h(
            runner,
            symbols["gathered_p"],
            VECTOR_SLOTS,
            np.float32,
            word32,
            order,
        )
        raw_time = _copy_d2h(
            runner,
            symbols["time_words"],
            6,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
        raw_ref = _copy_d2h(
            runner,
            symbols["time_ref"],
            3,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
        raw_gather_time = _copy_d2h(
            runner,
            symbols["gather_time_words"],
            6,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
    finally:
        runner.stop()

    diagnostics = _reshape(raw_diagnostics, 12, np.float32)
    if not np.all(np.isfinite(diagnostics)):
        raise AssertionError("one-update diagnostics contain nonfinite values")
    global_diagnostics = _assert_replicated("one-update diagnostics", diagnostics)
    global_metrics = _assert_replicated("one-update metrics", metrics)
    _assert_bitwise_equal(
        "metric residual2 versus diagnostics",
        global_metrics[1:3],
        global_diagnostics[6:8],
    )
    time_words = _reshape(raw_time, 6, np.uint16)
    time_ref = _reshape(raw_ref, 3, np.uint16)
    cycles = timing_envelope(time_words, time_ref)
    if cycles <= 0:
        raise AssertionError("one-update timing envelope is not positive")
    gather_time_words = _reshape(raw_gather_time, 6, np.uint16)
    gather_cycles = timing_envelope(gather_time_words, time_ref)
    if gather_cycles <= 0 or gather_cycles > cycles:
        raise AssertionError(
            f"{arm} gather timing must be positive and nested in one update: "
            f"gather={gather_cycles}, update={cycles}"
        )

    def state(raw: np.ndarray) -> np.ndarray:
        return _reshape(raw, 2, np.float32).reshape(N_ATOMS, 2)

    z = state(raw_z)
    gathered = _reshape(raw_gathered, VECTOR_SLOTS, np.float32).reshape(
        N_ATOMS, VECTOR_SLOTS
    )
    capture = DeviceCapture(
        x=state(raw_x),
        residual=state(raw_r),
        p_next=state(raw_p),
        ap=state(raw_ap),
        q=_reshape(raw_q, 1, np.float32).reshape(N_ATOMS),
        z=z,
        gathered_p=gathered,
        diagnostics=diagnostics.reshape(N_ATOMS, 12),
        metrics=metrics.reshape(N_ATOMS, 16),
        stats=stats.reshape(N_ATOMS, 8),
        status_words=status.reshape(N_ATOMS, 4),
        cycles=cycles,
        gather_cycles=gather_cycles,
        time_words=time_words.reshape(N_ATOMS, 6),
        gather_time_words=gather_time_words.reshape(N_ATOMS, 6),
        time_ref=time_ref.reshape(N_ATOMS, 3),
    )
    validate_timestamps(capture)
    return capture


def _validate_against_host(
    name: str, capture: DeviceCapture, prepared: PreparedFrame
) -> None:
    oracle = M1.one_update_ordered_f32(prepared)
    for field, observed, expected in (
        ("x", capture.x, oracle.x),
        ("r", capture.residual, oracle.residual),
        ("z", capture.z, expected_z(prepared, oracle.residual)),
        ("p_next", capture.p_next, oracle.p_next),
        ("Ap", capture.ap, oracle.ap),
    ):
        if not np.all(np.isfinite(observed)):
            raise AssertionError(f"{name} {field} contains nonfinite values")
        np.testing.assert_allclose(
            observed, expected, rtol=5.0e-5, atol=2.0e-5,
            err_msg=f"{name} {field} disagrees with ordered-f32 oracle",
        )
    global_diagnostics = _assert_replicated(
        f"{name} diagnostics", capture.diagnostics
    )
    np.testing.assert_allclose(
        global_diagnostics,
        oracle.diagnostics,
        rtol=5.0e-5,
        atol=2.0e-4,
        err_msg=f"{name} diagnostics disagree with ordered-f32 oracle",
    )
    _assert_bitwise_equal(
        f"{name} diagnostic q",
        capture.q,
        np.zeros(N_ATOMS, dtype=np.float32),
    )


def _capture_arrays(capture: DeviceCapture) -> dict[str, np.ndarray]:
    return {
        "gathered_p": capture.gathered_p,
        "x": capture.x,
        "r": capture.residual,
        "z": capture.z,
        "p_next": capture.p_next,
        "Ap": capture.ap,
        "q": capture.q,
        "diagnostics": capture.diagnostics,
        "metrics": capture.metrics,
        "stats": capture.stats,
        "status": capture.status_words,
    }


def _capture_manifest(capture: DeviceCapture) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for name, array in _capture_arrays(capture).items():
        result[name] = {
            "dtype": array.dtype.name,
            "shape": list(array.shape),
            "sha256": _sha256_array(array, array.dtype),
        }
    return result


def _validate_capture_shapes(capture: DeviceCapture) -> None:
    expected = {
        "gathered_p": (np.dtype(np.float32), (N_ATOMS, VECTOR_SLOTS)),
        "x": (np.dtype(np.float32), (N_ATOMS, 2)),
        "r": (np.dtype(np.float32), (N_ATOMS, 2)),
        "z": (np.dtype(np.float32), (N_ATOMS, 2)),
        "p_next": (np.dtype(np.float32), (N_ATOMS, 2)),
        "Ap": (np.dtype(np.float32), (N_ATOMS, 2)),
        "q": (np.dtype(np.float32), (N_ATOMS,)),
        "diagnostics": (np.dtype(np.float32), (N_ATOMS, 12)),
        "metrics": (np.dtype(np.float32), (N_ATOMS, 16)),
        "stats": (np.dtype(np.uint32), (N_ATOMS, 8)),
        "status": (np.dtype(np.uint32), (N_ATOMS, 4)),
    }
    for name, array in _capture_arrays(capture).items():
        dtype, shape = expected[name]
        if array.dtype != dtype or array.shape != shape:
            raise AssertionError(
                f"capture {name} must be {dtype.name}{shape}, "
                f"found {array.dtype.name}{array.shape}"
            )


def validate_single_capture(
    name: str, capture: DeviceCapture, prepared: PreparedFrame
) -> dict[str, object]:
    """Validate one arm independently before its lossless capture is written."""

    _validate_capture_shapes(capture)
    validate_status(
        prepared, capture.status_words.reshape(HEIGHT, WIDTH, 4)
    )
    validate_stats(capture.stats.reshape(HEIGHT, WIDTH, 8))
    validate_metrics(prepared, capture.metrics.reshape(HEIGHT, WIDTH, 16))
    _validate_against_host(name, capture, prepared)
    expected_gathered = EXACT.expected_global_vector(
        EXACT.frame_zero_direction(prepared)
    )
    EXACT.validate_global_vector(
        capture.gathered_p.reshape(HEIGHT, WIDTH, VECTOR_SLOTS),
        expected_gathered,
    )
    reconstructed_z = expected_z(prepared, capture.residual)
    _assert_bitwise_equal(
        f"{name} z versus reconstructed z", capture.z, reconstructed_z
    )

    frozen = load_frozen_m1_record()
    global_diagnostics = _assert_replicated(
        f"{name} diagnostics", capture.diagnostics
    )
    global_stats = _assert_replicated(f"{name} stats", capture.stats)
    _assert_bitwise_equal(
        f"{name} versus recorded diagnostics",
        global_diagnostics,
        np.asarray(frozen["diagnostics"], dtype=np.float32),
    )
    _assert_bitwise_equal(
        f"{name} versus recorded stats",
        global_stats,
        np.asarray(frozen["stats"], dtype=np.uint32),
    )
    if int(capture.status_words[0, 3]) != int(frozen["final_phase"]):
        raise AssertionError(f"{name} final phase differs from frozen record")
    timestamp_validation = validate_timestamps(capture)
    return {
        "arrays": _capture_manifest(capture),
        "timestamps": timestamp_validation,
        "one_update_cycles": capture.cycles,
        "gather_cycles": capture.gather_cycles,
        "verified_gathered_p_f32_slots": N_ATOMS * VECTOR_SLOTS,
        "audited_f32_slots": AUDITED_F32_SLOTS_PER_ARM,
        "audited_u32_slots": AUDITED_U32_SLOTS_PER_ARM,
        "historical_record_diagnostics_stats_phase_bitwise": True,
    }


def validate_control_and_exact(
    control: DeviceCapture,
    exact: DeviceCapture,
    prepared: PreparedFrame,
) -> dict[str, object]:
    control_single = validate_single_capture("control", control, prepared)
    exact_single = validate_single_capture("exact", exact, prepared)
    control_arrays = _capture_arrays(control)
    exact_arrays = _capture_arrays(exact)
    for field in control_arrays:
        _assert_bitwise_equal(
            f"control versus exact {field}",
            control_arrays[field],
            exact_arrays[field],
        )

    control_manifest = control_single["arrays"]
    exact_manifest = exact_single["arrays"]
    if control_manifest != exact_manifest:
        raise AssertionError("bitwise comparison passed but array manifests differ")
    return {
        "control_arrays": control_manifest,
        "exact_arrays": exact_manifest,
        "control_exact_bitwise_equal": True,
        "first_mismatch": None,
        "compared_arrays": list(control_arrays),
        "verified_gathered_p_f32_slots_per_arm": N_ATOMS * VECTOR_SLOTS,
        "audited_f32_slots_per_arm": AUDITED_F32_SLOTS_PER_ARM,
        "audited_u32_slots_per_arm": AUDITED_U32_SLOTS_PER_ARM,
        "gathered_p_validation": "uint32-bitwise-equality",
        "z_validation": "uint32-bitwise-equality-to-reconstructed-Jacobi-state",
        "historical_record_diagnostics_stats_phase_bitwise": True,
    }


CAPTURE_SCHEMA = "waferqeq-m3-pcg-one-update-capture-v1"


def _input_hashes(prepared: PreparedFrame) -> dict[str, str]:
    starts, rhs = M1.frame0_initial_and_rhs(prepared)
    return {
        "source_frame_sha256": prepared.source_frame_hashes[prepared.frame_index],
        "diag_sha256": _sha256_array(prepared.diag, np.float32),
        "row_length_sha256": _sha256_array(prepared.row_length, np.uint32),
        "columns_sha256": _sha256_array(prepared.columns, np.uint32),
        "values_sha256": _sha256_array(prepared.values, np.float32),
        "rhs_sha256": _sha256_array(rhs, np.float32),
        "initial_x_sha256": _sha256_array(starts, np.float32),
    }


def _source_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parent
    paths = {
        "layout_sha256": root / "layout_m3_pcg_one_update.csl",
        "pe_sha256": root / "pe_m3_pcg_one_update.csl",
        "abi_sha256": root / "M3_PCG_ONE_UPDATE_ABI.md",
        "runner_sha256": Path(__file__).resolve(),
        "commands_sha256": root / "commands_m3_pcg_one_update.sh",
        "m1_reference_sha256": root / "m1_reference.py",
        "preprocess_sha256": root / "preprocess.py",
        "run_m1_sha256": root / "run_m1.py",
        "run_m3_allgather_sha256": root / "run_m3_allgather.py",
        "m1_one_update_result_sha256": FROZEN_RESULT_PATH,
        "vendored_allreduce_layout_sha256": (
            root / "third_party" / "cerebras_allreduce" / "layout.csl"
        ),
        "vendored_allreduce_pe_sha256": (
            root / "third_party" / "cerebras_allreduce" / "pe.csl"
        ),
    }
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Gate B provenance sources are missing: {missing}")
    return {name: _sha256_file(path) for name, path in paths.items()}


def _compiled_tree_sha256(root: Path) -> str:
    """Mirror the documented GNU sha256sum-over-sorted-file-hashes method."""

    lines = bytearray()
    files = sorted(
        (path for path in root.rglob("*") if path.is_file() and not path.is_symlink()),
        key=lambda path: path.relative_to(root).as_posix(),
    )
    if not files:
        raise AssertionError(f"compiled tree contains no files: {root}")
    for path in files:
        relative = path.relative_to(root).as_posix()
        lines.extend(f"{_sha256_file(path)}  ./{relative}\n".encode("utf-8"))
    return hashlib.sha256(lines).hexdigest()


def _runtime_artifact_hashes(runtime_dir: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for name in ("simconfig.json", "sim_stats.json", "sim.log"):
        path = runtime_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"simulator artifact is missing: {path}")
        result[f"{name}_sha256"] = _sha256_file(path)
    return result


def _build_artifact_hashes(runtime_dir: Path) -> dict[str, str]:
    results_root = runtime_dir.parents[1]
    result: dict[str, str] = {}
    for name in ("compile.log", "sdk-artifact.sha256"):
        path = results_root / "logs" / name
        if not path.is_file():
            raise FileNotFoundError(f"build artifact is missing: {path}")
        result[f"{name}_sha256"] = _sha256_file(path)
    return result


def _compile_parameters(compile_path: Path) -> dict[str, object]:
    with (compile_path / "out.json").open(encoding="utf-8") as handle:
        params = json.load(handle)["params"]
    return {str(key): value for key, value in sorted(params.items())}


def _require_sha256(name: str, value: object) -> str:
    text = str(value) if value is not None else ""
    if len(text) != 64 or any(character not in "0123456789abcdef" for character in text):
        raise AssertionError(f"{name} must be a lowercase 64-hex SHA256")
    return text


def _sdk_cli_provenance(args: argparse.Namespace) -> tuple[str, str]:
    label = str(args.sdk_artifact_path_label or "").strip()
    if not label:
        raise AssertionError("--sdk-artifact-path-label is required")
    digest = _require_sha256(
        "--sdk-artifact-sha256", args.sdk_artifact_sha256
    )
    return label, digest


def save_capture(
    path: Path,
    capture: DeviceCapture,
    metadata: dict[str, object],
) -> str:
    """Write a lossless, exclusive NPZ capture suitable for cross-process audit."""

    payload = dict(_capture_arrays(capture))
    payload.update(
        {
            "time_words": capture.time_words,
            "gather_time_words": capture.gather_time_words,
            "time_ref": capture.time_ref,
            "cycles": np.asarray([capture.cycles], dtype=np.int64),
            "gather_cycles": np.asarray([capture.gather_cycles], dtype=np.int64),
            "metadata_json_utf8": np.frombuffer(
                json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode(
                    "utf-8"
                ),
                dtype=np.uint8,
            ),
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        np.savez_compressed(handle, **payload)
    return _sha256_file(path)


def load_capture(path: Path) -> tuple[DeviceCapture, dict[str, object]]:
    required = {
        "gathered_p",
        "x",
        "r",
        "z",
        "p_next",
        "Ap",
        "q",
        "diagnostics",
        "metrics",
        "stats",
        "status",
        "time_words",
        "gather_time_words",
        "time_ref",
        "cycles",
        "gather_cycles",
        "metadata_json_utf8",
    }
    with np.load(path, allow_pickle=False) as archive:
        if set(archive.files) != required:
            raise AssertionError(
                f"capture schema keys differ for {path}: {sorted(archive.files)}"
            )
        arrays = {name: np.array(archive[name], copy=True) for name in required}
    metadata = json.loads(bytes(arrays.pop("metadata_json_utf8")).decode("utf-8"))
    if metadata.get("schema") != CAPTURE_SCHEMA:
        raise AssertionError(f"unsupported capture schema in {path}")
    cycles = arrays.pop("cycles")
    gather_cycles = arrays.pop("gather_cycles")
    if cycles.shape != (1,) or cycles.dtype != np.int64:
        raise AssertionError(f"invalid cycles scalar in {path}")
    if gather_cycles.shape != (1,) or gather_cycles.dtype != np.int64:
        raise AssertionError(f"invalid gather_cycles scalar in {path}")
    capture = DeviceCapture(
        x=arrays["x"],
        residual=arrays["r"],
        p_next=arrays["p_next"],
        ap=arrays["Ap"],
        q=arrays["q"],
        z=arrays["z"],
        gathered_p=arrays["gathered_p"],
        diagnostics=arrays["diagnostics"],
        metrics=arrays["metrics"],
        stats=arrays["stats"],
        status_words=arrays["status"],
        cycles=int(cycles[0]),
        gather_cycles=int(gather_cycles[0]),
        time_words=arrays["time_words"],
        gather_time_words=arrays["gather_time_words"],
        time_ref=arrays["time_ref"],
    )
    return capture, metadata


def run_arm_child(args: argparse.Namespace, prepared: PreparedFrame) -> dict[str, object]:
    if args.cmaddr is not None:
        raise ValueError("Gate B publication captures are Fabric Simulator only")
    if not args.name or args.arm is None or args.capture is None:
        raise ValueError("child mode requires --name, --arm, and --capture")
    if args.runtime_dir is None:
        raise ValueError("child mode requires --runtime-dir")
    invocation_id = str(args.invocation_id or "").strip()
    if not invocation_id:
        raise ValueError("child mode requires --invocation-id")
    compile_path = Path(args.name).resolve()
    runtime_dir = args.runtime_dir.resolve()
    capture_path = args.capture.resolve()
    if not runtime_dir.is_dir():
        raise NotADirectoryError(runtime_dir)
    if any(runtime_dir.iterdir()):
        raise FileExistsError(f"arm runtime directory is not empty: {runtime_dir}")
    trace_options = runtime_options(keep_simfab_trace=args.keep_simfab_trace)
    capture = _run_binary(
        compile_path,
        runtime_dir,
        prepared,
        arm=args.arm,
        cmaddr=None,
        trace_options=trace_options,
    )
    validation = validate_single_capture(args.arm, capture, prepared)
    sdk_path_label, sdk_sha256 = _sdk_cli_provenance(args)
    metadata: dict[str, object] = {
        "schema": CAPTURE_SCHEMA,
        "arm": args.arm,
        "invocation_id": invocation_id,
        "container_process_id": os.getpid(),
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "compile_out_json_sha256": _sha256_file(compile_path / "out.json"),
        "compiled_tree_sha256": _compiled_tree_sha256(compile_path),
        "compile_parameters": _compile_parameters(compile_path),
        "source_hashes": _source_hashes(),
        "input_hashes": _input_hashes(prepared),
        "runtime_artifacts": _runtime_artifact_hashes(runtime_dir),
        "build_artifacts": _build_artifact_hashes(runtime_dir),
        "suppress_simfab_trace": trace_options["suppress_simfab_trace"],
        "sdk_artifact_sha256": sdk_sha256,
        "sdk_artifact_path_label": sdk_path_label,
    }
    capture_sha256 = save_capture(capture_path, capture, metadata)
    return {
        "experiment": "006_cho105_sparse_wse_m3_exact_exchange_one_update_child",
        "target": "wse3-fabric-simulator",
        "arm": args.arm,
        "capture_sha256": capture_sha256,
        "validation": validation,
        "status": "capture-ready",
    }


def _replication_gate(
    arm: str,
    first: DeviceCapture,
    second: DeviceCapture,
) -> dict[str, object]:
    for name in _capture_arrays(first):
        _assert_bitwise_equal(
            f"{arm} replication A versus B {name}",
            _capture_arrays(first)[name],
            _capture_arrays(second)[name],
        )
    if first.cycles != second.cycles:
        raise AssertionError(
            f"{arm} one-update cycles differ across replications: "
            f"{first.cycles} != {second.cycles}"
        )
    if first.gather_cycles != second.gather_cycles:
        raise AssertionError(
            f"{arm} gather cycles differ across replications: "
            f"{first.gather_cycles} != {second.gather_cycles}"
        )
    return {
        "array_manifests_identical": True,
        "one_update_cycles": [first.cycles, second.cycles],
        "one_update_cycles_identical": True,
        "gather_cycles": [first.gather_cycles, second.gather_cycles],
        "gather_cycles_identical": True,
        "raw_timestamps_compared_for_equality": False,
    }


def aggregate_captures(
    paths: dict[str, Path],
    prepared: PreparedFrame,
    compile_path: Path,
    *,
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
) -> dict[str, object]:
    required = {"a_control", "a_exact", "b_control", "b_exact"}
    if set(paths) != required:
        raise ValueError(f"aggregate capture keys must be {sorted(required)}")
    _validate_compile_params(compile_path)
    loaded = {name: load_capture(path) for name, path in paths.items()}
    captures = {name: item[0] for name, item in loaded.items()}
    metadata = {name: item[1] for name, item in loaded.items()}
    for name, item in metadata.items():
        expected_arm = name.split("_", maxsplit=1)[1]
        if item.get("arm") != expected_arm:
            raise AssertionError(f"capture {name} has wrong arm metadata")
        if item.get("dataset_id") != DATASET_ID:
            raise AssertionError(f"capture {name} has wrong dataset metadata")
        if int(item.get("source_timestep", -1)) != prepared.source_timestep:
            raise AssertionError(f"capture {name} has wrong timestep metadata")
    invariant_metadata = {
        name: {
            key: value
            for key, value in item.items()
            if key
            not in {
                "arm",
                "invocation_id",
                "container_process_id",
                "runtime_artifacts",
            }
        }
        for name, item in metadata.items()
    }
    if len({json.dumps(item, sort_keys=True) for item in invariant_metadata.values()}) != 1:
        raise AssertionError("capture provenance differs across arm processes")
    expected_invocation_ids = {
        "a_control": "pair-a-control",
        "a_exact": "pair-a-exact",
        "b_control": "pair-b-control",
        "b_exact": "pair-b-exact",
    }
    invocation_ids = {
        name: str(item.get("invocation_id", "")) for name, item in metadata.items()
    }
    if invocation_ids != expected_invocation_ids or len(set(invocation_ids.values())) != 4:
        raise AssertionError("captures do not have the four expected unique invocation IDs")
    container_process_ids = {
        name: int(item.get("container_process_id", -1))
        for name, item in metadata.items()
    }
    if any(process_id <= 0 for process_id in container_process_ids.values()):
        raise AssertionError("capture container process ID is invalid")
    common = next(iter(metadata.values()))
    current_out_hash = _sha256_file(compile_path / "out.json")
    current_tree_hash = _compiled_tree_sha256(compile_path)
    current_source_hashes = _source_hashes()
    current_input_hashes = _input_hashes(prepared)
    current_sdk_path_label = sdk_artifact_path_label.strip()
    if not current_sdk_path_label:
        raise AssertionError("SDK artifact path label is required for aggregation")
    current_sdk_hash = _require_sha256(
        "sdk_artifact_sha256", sdk_artifact_sha256
    )
    for key, current in (
        ("compile_out_json_sha256", current_out_hash),
        ("compiled_tree_sha256", current_tree_hash),
        ("compile_parameters", _compile_parameters(compile_path)),
        ("source_hashes", current_source_hashes),
        ("input_hashes", current_input_hashes),
        ("sdk_artifact_sha256", current_sdk_hash),
        ("sdk_artifact_path_label", current_sdk_path_label),
    ):
        if common.get(key) != current:
            raise AssertionError(f"aggregate-time {key} differs from child metadata")
    simconfig_hashes = {
        str(item["runtime_artifacts"]["simconfig.json_sha256"])
        for item in metadata.values()
    }
    if len(simconfig_hashes) != 1:
        raise AssertionError("simconfig differs across arm processes")

    pair_a = validate_control_and_exact(
        captures["a_control"], captures["a_exact"], prepared
    )
    pair_b = validate_control_and_exact(
        captures["b_control"], captures["b_exact"], prepared
    )
    control_replication = _replication_gate(
        "control", captures["a_control"], captures["b_control"]
    )
    exact_replication = _replication_gate(
        "exact", captures["a_exact"], captures["b_exact"]
    )
    control = captures["a_control"]
    exact = captures["a_exact"]
    record = host_record(prepared)
    record.update(
        {
            "target": "wse3-fabric-simulator",
            "pairs": {"a": pair_a, "b": pair_b},
            "measurement": {
                "control_one_update_cycles": control.cycles,
                "exact_one_update_cycles": exact.cycles,
                "exact_minus_control_one_update_cycles": exact.cycles - control.cycles,
                "exact_over_control_one_update_ratio": exact.cycles / control.cycles,
                "control_gather_cycles": control.gather_cycles,
                "exact_gather_cycles": exact.gather_cycles,
                "exact_minus_control_gather_cycles": (
                    exact.gather_cycles - control.gather_cycles
                ),
                "exact_over_control_gather_ratio": (
                    exact.gather_cycles / control.gather_cycles
                ),
                "physical_wse3_speedup_inferred": False,
            },
            "replications": {
                "pair_count": 2,
                "separate_cs_python_arm_invocations": 4,
                "invocation_ids": invocation_ids,
                "container_process_ids_diagnostic": container_process_ids,
                "container_process_ids_required_unique": False,
                "control": control_replication,
                "exact": exact_replication,
            },
            "provenance": {
                "compiled_tree_sha256": current_tree_hash,
                "compiled_tree_hash_method": (
                    "sha256 of sorted '<file_sha256>  ./<relative_path>\\n' records"
                ),
                "compile_out_json_sha256": current_out_hash,
                "compile_parameters": _compile_parameters(compile_path),
                "sources": current_source_hashes,
                "inputs": current_input_hashes,
                "sdk_artifact_sha256": current_sdk_hash,
                "sdk_artifact_path_label": current_sdk_path_label,
                "simconfig_sha256": next(iter(simconfig_hashes)),
                "simconfig_identical_across_invocations": True,
                "capture_files": {
                    name: _sha256_file(path) for name, path in paths.items()
                },
                "runtime_artifacts": {
                    name: item["runtime_artifacts"] for name, item in metadata.items()
                },
                "build_artifacts": common["build_artifacts"],
            },
            "runtime": {
                "suppress_simfab_trace": all(
                    bool(item["suppress_simfab_trace"]) for item in metadata.values()
                ),
                "isolated_arm_working_directories": True,
                "raw_timestamp_equality_required": False,
            },
            "status": "passed",
        }
    )
    return record


def _emit(record: dict[str, object], output: Path | None) -> None:
    compact = json.dumps(record, sort_keys=True, separators=(",", ":"))
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, indent=2, sort_keys=True)
            handle.write("\n")
    print("RESULT_JSON=" + compact)


def main() -> None:
    args = parse_args()
    output = args.output.resolve() if args.output is not None else None
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    if args.aggregate:
        if args.cmaddr is not None:
            raise ValueError("Gate B aggregation is Fabric Simulator only")
        if not args.name:
            raise ValueError("aggregate mode requires --name for provenance")
        paths: dict[str, Path] = {}
        for pair in ("a", "b"):
            for arm in ARM_ENTRY_POINTS:
                value = getattr(args, f"pair_{pair}_{arm}_capture")
                if value is None:
                    raise ValueError(
                        f"aggregate mode requires --pair-{pair}-{arm}-capture"
                    )
                paths[f"{pair}_{arm}"] = value.resolve()
        sdk_path_label, sdk_sha256 = _sdk_cli_provenance(args)
        record = aggregate_captures(
            paths,
            prepared,
            Path(args.name).resolve(),
            sdk_artifact_path_label=sdk_path_label,
            sdk_artifact_sha256=sdk_sha256,
        )
    elif args.arm is not None:
        record = run_arm_child(args, prepared)
    elif args.host_only or not args.name:
        record = host_record(prepared)
        record["runtime"]["suppress_simfab_trace"] = not args.keep_simfab_trace
    else:
        raise ValueError(
            "device execution must use isolated --arm captures followed by --aggregate"
        )
    _emit(record, output)


if __name__ == "__main__":
    main()
