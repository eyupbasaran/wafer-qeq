#!/usr/bin/env cs_python
"""Run M4 Gate F0 with the authoritative V2 device ABI.

V2 contains a single schedule-driven state machine.  The host selects packed
exact (P) or graph-selective sparse (S) by uploading an arm-tagged schedule;
only the schedule data and exported arm entry point differ.  Qualification
uses the same entry points with device timing disabled and never resolves or
copies a timer symbol.  Retained measurements use four fresh simulator
processes in the frozen P,S,S,P order.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, fields
import hashlib
import io
import json
import os
from pathlib import Path

import numpy as np

import m4_device_contract as CONTRACT
import m4_sparse_schedule as M4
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
from run_m1 import _copy_d2h, _copy_h2d, _reshape


ARM_PACKED_EXACT = CONTRACT.ARM_PACKED_EXACT
ARM_PACKED_SPARSE = CONTRACT.ARM_PACKED_SPARSE
ARMS = CONTRACT.ARMS
ARM_CODES = CONTRACT.ARM_CODES
ARM_ENTRY_POINTS = {
    ARM_PACKED_EXACT: "exchange_spmv_packed_exact",
    ARM_PACKED_SPARSE: "exchange_spmv_packed_sparse",
}
COMMON_ENTRY_POINTS = ("enable_timer", "sync", "reference_timestamps")

HORIZONTAL_STAGES = CONTRACT.HORIZONTAL_STAGES
VERTICAL_STAGES = CONTRACT.VERTICAL_STAGES
PATH_AUDIT_WORDS = CONTRACT.PATH_AUDIT_WORDS
STATUS_WORDS = CONTRACT.STATUS_WORDS
VECTOR_SLOTS = CONTRACT.VECTOR_SLOTS
U48_MASK = (1 << 48) - 1
U48_HALF = 1 << 47

INPUT_SYMBOLS = (
    "diag",
    "row_length",
    "columns",
    "values",
    "local_pair",
    "schedule_tag",
    "sparse_x_min_row",
    "sparse_x_max_row",
    "sparse_send_south_masks",
    "sparse_recv_from_north_masks",
    "sparse_send_north_masks",
    "sparse_recv_from_south_masks",
)
SCHEDULE_SYMBOLS = (
    "sparse_x_min_row",
    "sparse_x_max_row",
    "sparse_send_south_masks",
    "sparse_recv_from_north_masks",
    "sparse_send_north_masks",
    "sparse_recv_from_south_masks",
)
OUTPUT_SYMBOLS = (
    "exchange_vector",
    "ap_local",
    "precheck_status",
    "status",
    "path_audit",
)
TIMER_SYMBOLS = ("exchange_time_words", "time_words", "time_ref")

QUALIFICATION_SCHEMA = "waferqeq-m4-sparse-multicast-v2-qualification-arm-v1"
CAPTURE_SCHEMA = "waferqeq-m4-sparse-multicast-v2-retained-arm-v1"
SCHEDULE_FINGERPRINT = (
    "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
)


@dataclass(frozen=True, slots=True)
class UntimedCapture:
    exchange_vector: np.ndarray
    ap: np.ndarray
    precheck_status: np.ndarray
    status_words: np.ndarray
    path_audit: np.ndarray


@dataclass(frozen=True, slots=True)
class DeviceCapture:
    exchange_vector: np.ndarray
    ap: np.ndarray
    precheck_status: np.ndarray
    status_words: np.ndarray
    path_audit: np.ndarray
    exchange_time_words: np.ndarray
    time_words: np.ndarray
    time_ref: np.ndarray
    exchange_cycles: int
    total_cycles: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="fully materialized compiled V2 tree")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument("--host-only", action="store_true")
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--keep-simfab-trace", action="store_true")

    parser.add_argument("--qualification-arm", choices=ARMS)
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--aggregate-qualification", action="store_true")
    parser.add_argument("--aggregate", action="store_true")
    parser.add_argument("--verify-qualification-result", type=Path)
    parser.add_argument("--verify-result", type=Path)
    parser.add_argument("--invocation-id")
    parser.add_argument("--schedule-index", type=int)
    parser.add_argument("--sdk-artifact-path-label")
    parser.add_argument("--sdk-artifact-sha256")
    parser.add_argument("--pre-run-manifest-sha256")
    parser.add_argument("--qualification-result", type=Path)

    for arm in ARMS:
        parser.add_argument(
            f"--qualification-{arm.replace('_', '-')}-capture", type=Path
        )
    for pair in ("a", "b"):
        for arm in ARMS:
            parser.add_argument(
                f"--pair-{pair}-{arm.replace('_', '-')}-capture", type=Path
            )
    return parser.parse_args()


def runtime_options(*, keep_simfab_trace: bool) -> dict[str, bool]:
    return {"suppress_simfab_trace": not keep_simfab_trace}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha256_array(array: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(array)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def _require_sha256(name: str, value: object) -> str:
    text = str(value or "")
    if len(text) != 64 or any(char not in "0123456789abcdef" for char in text):
        raise AssertionError(f"{name} must be a lowercase 64-hex SHA256")
    return text


def _assert_bitwise_equal(
    name: str, observed: np.ndarray, expected: np.ndarray
) -> None:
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
        width = 8
    elif left.dtype == np.uint32:
        left_bits = left
        right_bits = right
        width = 8
    elif left.dtype == np.uint16:
        left_bits = left
        right_bits = right
        width = 4
    else:
        raise TypeError(f"unsupported bitwise dtype for {name}: {left.dtype}")
    mismatch = np.argwhere(left_bits != right_bits)
    if mismatch.size:
        index = tuple(int(value) for value in mismatch[0])
        raise AssertionError(
            f"{name} bitwise mismatch at {index}: "
            f"observed=0x{int(left_bits[index]):0{width}x}, "
            f"expected=0x{int(right_bits[index]):0{width}x}"
        )


def _device_inputs(
    prepared: PreparedFrame, schedule: M4.SparseSchedule, arm: str
) -> CONTRACT.DeviceInputs:
    if prepared.source_timestep != 0:
        raise ValueError("M4 Gate F0 is pinned to source timestep zero")
    M4.validate_sparse_schedule(schedule, prepared)
    if M4.schedule_fingerprint(schedule) != SCHEDULE_FINGERPRINT:
        raise AssertionError("M4 schedule fingerprint differs from preregistration")
    return CONTRACT.build_device_inputs(prepared, schedule, arm)


def expected_path_audit(inputs: CONTRACT.DeviceInputs, arm: str) -> np.ndarray:
    return CONTRACT.expected_path_audit(inputs, arm)


def expected_exchange_vector(
    prepared: PreparedFrame, schedule: M4.SparseSchedule, arm: str
) -> np.ndarray:
    return CONTRACT.expected_exchange_vector(prepared, schedule, arm)


def expected_ap(prepared: PreparedFrame) -> np.ndarray:
    return CONTRACT.expected_ap(prepared)


def _require_array(
    name: str,
    array: np.ndarray,
    dtype: np.dtype,
    shape: tuple[int, ...],
) -> None:
    if array.dtype != dtype or array.shape != shape:
        raise AssertionError(
            f"{name} must be {dtype.name}{shape}, found {array.dtype.name}{array.shape}"
        )


def validate_capture(
    capture: UntimedCapture | DeviceCapture,
    inputs: CONTRACT.DeviceInputs,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    arm: str,
) -> dict[str, object]:
    _require_array(
        "exchange_vector",
        capture.exchange_vector,
        np.dtype(np.float32),
        (HEIGHT, WIDTH, VECTOR_SLOTS),
    )
    _require_array("Ap", capture.ap, np.dtype(np.float32), (HEIGHT, WIDTH, 2))
    _require_array(
        "precheck_status",
        capture.precheck_status,
        np.dtype(np.uint32),
        (HEIGHT, WIDTH, STATUS_WORDS),
    )
    _require_array(
        "status",
        capture.status_words,
        np.dtype(np.uint32),
        (HEIGHT, WIDTH, STATUS_WORDS),
    )
    _require_array(
        "path_audit",
        capture.path_audit,
        np.dtype(np.uint32),
        (HEIGHT, WIDTH, PATH_AUDIT_WORDS),
    )
    _assert_bitwise_equal(
        f"{arm} precheck status",
        capture.precheck_status,
        CONTRACT.expected_precheck_status(prepared, arm),
    )
    _assert_bitwise_equal(
        f"{arm} final status",
        capture.status_words,
        CONTRACT.expected_status(prepared, arm),
    )
    _assert_bitwise_equal(
        f"{arm} path audit",
        capture.path_audit,
        expected_path_audit(inputs, arm),
    )
    expected_vector = expected_exchange_vector(prepared, schedule, arm)
    _assert_bitwise_equal(
        f"{arm} exchange vector", capture.exchange_vector, expected_vector
    )
    _assert_bitwise_equal(f"{arm} Ap", capture.ap, expected_ap(prepared))
    if np.any(~np.isfinite(capture.exchange_vector)):
        raise AssertionError(f"{arm} exchange vector contains nonfinite values")
    if np.any(~np.isfinite(capture.ap)):
        raise AssertionError(f"{arm} Ap contains nonfinite values")

    present_slots = N_ATOMS * VECTOR_SLOTS
    absent_slots = 0
    if arm == ARM_PACKED_SPARSE:
        membership = np.asarray(schedule.membership, dtype=np.bool_).reshape(
            HEIGHT, WIDTH, N_ATOMS
        )
        present = np.concatenate((membership, membership), axis=2)
        absent = ~present
        present_slots = int(np.count_nonzero(present))
        absent_slots = int(np.count_nonzero(absent))
        if (present_slots, absent_slots) != (12_786, 9_264):
            raise AssertionError((present_slots, absent_slots))
        observed_bits = capture.exchange_vector.view(np.uint32)
        if np.any(observed_bits[absent] != np.uint32(0)):
            raise AssertionError("sparse absent slot is not raw +0.0")
    arrays = {
        "exchange_vector": capture.exchange_vector,
        "Ap": capture.ap,
        "precheck_status": capture.precheck_status,
        "status": capture.status_words,
        "path_audit": capture.path_audit,
    }
    return {
        "arrays": {
            name: {
                "dtype": array.dtype.name,
                "shape": list(array.shape),
                "sha256": _sha256_array(array),
            }
            for name, array in arrays.items()
        },
        "verified_exchange_vector_f32_slots": N_ATOMS * VECTOR_SLOTS,
        "predicted_present_f32_slots": present_slots,
        "raw_positive_zero_absent_slots": absent_slots,
        "ordered_f32_spmv_bitwise": True,
        "path_audit_exact_per_pe": True,
    }


def _decode_u48(words: np.ndarray) -> np.ndarray:
    values = np.asarray(words, dtype=np.uint16)
    if values.ndim != 2 or values.shape[1] != 3:
        raise ValueError(f"u48 words must have shape (n,3), found {values.shape}")
    return (
        values[:, 0].astype(np.int64)
        + (values[:, 1].astype(np.int64) << 16)
        + (values[:, 2].astype(np.int64) << 32)
    )


def _relative_u48(raw: np.ndarray, reference: np.ndarray) -> np.ndarray:
    delta = (raw - reference) & U48_MASK
    return np.where(delta >= U48_HALF, delta - (1 << 48), delta)


def _timestamp_components(
    exchange_words: np.ndarray,
    total_words: np.ndarray,
    time_ref: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rank = np.arange(N_ATOMS, dtype=np.int64)
    px = rank % WIDTH
    py = rank // WIDTH
    reference = (_decode_u48(time_ref) - ((WIDTH + HEIGHT - 2) - (px + py))) & U48_MASK
    total_start = _relative_u48(_decode_u48(total_words[:, :3]), reference)
    total_end = _relative_u48(_decode_u48(total_words[:, 3:]), reference)
    exchange_start = _relative_u48(_decode_u48(exchange_words[:, :3]), reference)
    exchange_end = _relative_u48(_decode_u48(exchange_words[:, 3:]), reference)
    return total_start, total_end, exchange_start, exchange_end


def validate_timestamps(capture: DeviceCapture) -> dict[str, object]:
    _require_array(
        "exchange_time_words",
        capture.exchange_time_words,
        np.dtype(np.uint16),
        (N_ATOMS, 6),
    )
    _require_array(
        "time_words",
        capture.time_words,
        np.dtype(np.uint16),
        (N_ATOMS, 6),
    )
    _require_array(
        "time_ref",
        capture.time_ref,
        np.dtype(np.uint16),
        (N_ATOMS, 3),
    )
    total_start, total_end, exchange_start, exchange_end = _timestamp_components(
        capture.exchange_time_words,
        capture.time_words,
        capture.time_ref,
    )
    valid = (
        (total_start == exchange_start)
        & (exchange_start <= exchange_end)
        & (exchange_end <= total_end)
    )
    if not np.all(valid):
        bad = int(np.flatnonzero(~valid)[0])
        raise AssertionError(
            f"nested timestamp failure at rank {bad}: "
            f"total=[{total_start[bad]},{total_end[bad]}], "
            f"exchange=[{exchange_start[bad]},{exchange_end[bad]}]"
        )
    exchange_cycles = int(exchange_end.max() - exchange_start.min())
    total_cycles = int(total_end.max() - total_start.min())
    if (
        exchange_cycles != capture.exchange_cycles
        or total_cycles != capture.total_cycles
    ):
        raise AssertionError("stored cycles differ from decoded envelopes")
    if exchange_cycles <= 0 or total_cycles < exchange_cycles:
        raise AssertionError("M4 timing envelopes are not positive and nested")
    return {
        "exchange_cycles": exchange_cycles,
        "total_cycles": total_cycles,
        "per_pe_nested": True,
        "raw_timestamp_equality_required": False,
    }


def _input_lengths() -> dict[str, int]:
    return {
        "diag": 1,
        "row_length": 1,
        "columns": MAX_DEGREE,
        "values": MAX_DEGREE,
        "local_pair": 2,
        "schedule_tag": 1,
        "sparse_x_min_row": WIDTH,
        "sparse_x_max_row": WIDTH,
        "sparse_send_south_masks": VERTICAL_STAGES,
        "sparse_recv_from_north_masks": VERTICAL_STAGES,
        "sparse_send_north_masks": VERTICAL_STAGES,
        "sparse_recv_from_south_masks": VERTICAL_STAGES,
    }


def _validate_compile_params(path: Path) -> None:
    with (path / "out.json").open(encoding="utf-8") as handle:
        params = json.load(handle)["params"]
    expected = {
        "width": WIDTH,
        "height": HEIGHT,
        "N": N_ATOMS,
        "MAX_DEGREE": MAX_DEGREE,
        "REDUCE_COLOR_ID": 8,
    }
    for name, value in expected.items():
        if int(params[name]) != value:
            raise AssertionError(f"compiled {name}={params[name]} differs from {value}")


def _upload_inputs(runner, symbols, inputs, word32, order) -> None:
    lengths = _input_lengths()
    for name in INPUT_SYMBOLS:
        _copy_h2d(
            runner,
            symbols[name],
            getattr(inputs, name),
            lengths[name],
            word32,
            order,
        )


def _read_u32(runner, symbol, length, word32, order) -> np.ndarray:
    return _reshape(
        _copy_d2h(runner, symbol, length, np.uint32, word32, order),
        length,
        np.uint32,
    )


def _read_f32(runner, symbol, length, word32, order) -> np.ndarray:
    return _reshape(
        _copy_d2h(runner, symbol, length, np.float32, word32, order),
        length,
        np.float32,
    )


def _readback_and_validate_schedule(
    runner,
    symbols,
    inputs: CONTRACT.DeviceInputs,
    word32,
    order,
) -> dict[str, str]:
    """Read every uploaded schedule tensor back before arming."""

    lengths = _input_lengths()
    observed: dict[str, np.ndarray] = {}
    for name in SCHEDULE_SYMBOLS:
        array = _read_u32(runner, symbols[name], lengths[name], word32, order)
        _assert_bitwise_equal(f"device-read {name}", array, getattr(inputs, name))
        observed[name] = array
    for y in range(HEIGHT - 1):
        _assert_bitwise_equal(
            f"device-read south/north link y={y}",
            observed["sparse_send_south_masks"][y],
            observed["sparse_recv_from_north_masks"][y + 1],
        )
        _assert_bitwise_equal(
            f"device-read north/south link y={y}",
            observed["sparse_send_north_masks"][y + 1],
            observed["sparse_recv_from_south_masks"][y],
        )
    return {name + "_sha256": _sha256_array(array) for name, array in observed.items()}


def _run_untimed_binary(
    compile_path: Path,
    runtime_dir: Path,
    inputs: CONTRACT.DeviceInputs,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    *,
    arm: str,
    trace_options: dict[str, bool],
) -> UntimedCapture:
    """Run V2 without resolving, enabling, naming, or copying timer state."""

    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    _validate_compile_params(compile_path)
    if not runtime_dir.is_dir() or runtime_dir.is_symlink():
        raise NotADirectoryError(runtime_dir)
    if any(runtime_dir.iterdir()):
        raise FileExistsError(f"qualification runtime is not fresh: {runtime_dir}")
    previous_cwd = Path.cwd()
    runner = None
    try:
        os.chdir(runtime_dir)
        runner = SdkRuntime(str(compile_path), cmaddr=None, **trace_options)
        symbols = {name: runner.get_id(name) for name in INPUT_SYMBOLS + OUTPUT_SYMBOLS}
        order = MemcpyOrder.COL_MAJOR
        word32 = MemcpyDataType.MEMCPY_32BIT
        runner.load()
        runner.run()
        _upload_inputs(runner, symbols, inputs, word32, order)
        runner.launch("reset_and_validate", np.int16(ARM_CODES[arm]), nonblock=False)
        precheck = _read_u32(
            runner, symbols["precheck_status"], STATUS_WORDS, word32, order
        )
        _assert_bitwise_equal(
            f"{arm} precheck status",
            precheck,
            CONTRACT.expected_precheck_status(prepared, arm),
        )
        _readback_and_validate_schedule(runner, symbols, inputs, word32, order)
        runner.launch(ARM_ENTRY_POINTS[arm], nonblock=False)
        status = _read_u32(runner, symbols["status"], STATUS_WORDS, word32, order)
        _assert_bitwise_equal(
            f"{arm} final status",
            status,
            CONTRACT.expected_status(prepared, arm),
        )
        audit = _read_u32(
            runner,
            symbols["path_audit"],
            PATH_AUDIT_WORDS,
            word32,
            order,
        )
        _assert_bitwise_equal(
            f"{arm} path audit", audit, expected_path_audit(inputs, arm)
        )
        vector = _read_f32(
            runner, symbols["exchange_vector"], VECTOR_SLOTS, word32, order
        )
        ap = _read_f32(runner, symbols["ap_local"], 2, word32, order)
    finally:
        try:
            if runner is not None:
                runner.stop()
        finally:
            os.chdir(previous_cwd)
    capture = UntimedCapture(vector, ap, precheck, status, audit)
    validate_capture(capture, inputs, prepared, schedule, arm)
    return capture


def _run_binary(
    compile_path: Path,
    runtime_dir: Path,
    inputs: CONTRACT.DeviceInputs,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    *,
    arm: str,
    trace_options: dict[str, bool],
) -> DeviceCapture:
    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    _validate_compile_params(compile_path)
    if not runtime_dir.is_dir() or runtime_dir.is_symlink():
        raise NotADirectoryError(runtime_dir)
    if any(runtime_dir.iterdir()):
        raise FileExistsError(f"retained runtime is not fresh: {runtime_dir}")
    previous_cwd = Path.cwd()
    runner = None
    try:
        os.chdir(runtime_dir)
        runner = SdkRuntime(str(compile_path), cmaddr=None, **trace_options)
        symbols = {
            name: runner.get_id(name)
            for name in INPUT_SYMBOLS + OUTPUT_SYMBOLS + TIMER_SYMBOLS
        }
        order = MemcpyOrder.COL_MAJOR
        word32 = MemcpyDataType.MEMCPY_32BIT
        runner.load()
        runner.run()
        _upload_inputs(runner, symbols, inputs, word32, order)
        runner.launch("reset_and_validate", np.int16(ARM_CODES[arm]), nonblock=False)
        precheck = _read_u32(
            runner, symbols["precheck_status"], STATUS_WORDS, word32, order
        )
        _assert_bitwise_equal(
            f"{arm} precheck status",
            precheck,
            CONTRACT.expected_precheck_status(prepared, arm),
        )
        _readback_and_validate_schedule(runner, symbols, inputs, word32, order)
        for entry_point in COMMON_ENTRY_POINTS:
            runner.launch(entry_point, nonblock=False)
        runner.launch(ARM_ENTRY_POINTS[arm], nonblock=False)
        status = _read_u32(runner, symbols["status"], STATUS_WORDS, word32, order)
        _assert_bitwise_equal(
            f"{arm} final status",
            status,
            CONTRACT.expected_status(prepared, arm),
        )
        audit = _read_u32(
            runner,
            symbols["path_audit"],
            PATH_AUDIT_WORDS,
            word32,
            order,
        )
        _assert_bitwise_equal(
            f"{arm} path audit", audit, expected_path_audit(inputs, arm)
        )
        vector = _read_f32(
            runner, symbols["exchange_vector"], VECTOR_SLOTS, word32, order
        )
        ap = _read_f32(runner, symbols["ap_local"], 2, word32, order)
        raw_exchange = _copy_d2h(
            runner,
            symbols["exchange_time_words"],
            6,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
        raw_total = _copy_d2h(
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
    finally:
        try:
            if runner is not None:
                runner.stop()
        finally:
            os.chdir(previous_cwd)

    exchange = _reshape(raw_exchange, 6, np.uint16).reshape(N_ATOMS, 6)
    total = _reshape(raw_total, 6, np.uint16).reshape(N_ATOMS, 6)
    reference = _reshape(raw_ref, 3, np.uint16).reshape(N_ATOMS, 3)
    total_start, total_end, exchange_start, exchange_end = _timestamp_components(
        exchange, total, reference
    )
    capture = DeviceCapture(
        exchange_vector=vector,
        ap=ap,
        precheck_status=precheck,
        status_words=status,
        path_audit=audit,
        exchange_time_words=exchange,
        time_words=total,
        time_ref=reference,
        exchange_cycles=int(exchange_end.max() - exchange_start.min()),
        total_cycles=int(total_end.max() - total_start.min()),
    )
    validate_capture(capture, inputs, prepared, schedule, arm)
    validate_timestamps(capture)
    return capture


def _compiled_tree_sha256(root: Path) -> str:
    lines = bytearray()
    files = sorted(
        (path for path in root.rglob("*") if path.is_file() and not path.is_symlink()),
        key=lambda path: path.relative_to(root).as_posix(),
    )
    if not files:
        raise AssertionError(f"compiled tree is empty: {root}")
    for path in files:
        relative = path.relative_to(root).as_posix()
        lines.extend(f"{_sha256_file(path)}  ./{relative}\n".encode("utf-8"))
    return hashlib.sha256(lines).hexdigest()


def _source_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parent
    paths = {
        "runner_sha256": Path(__file__).resolve(),
        "layout_v2_sha256": root / "layout_m4_sparse_multicast_v2.csl",
        "pe_v2_sha256": root / "pe_m4_sparse_multicast_v2.csl",
        "device_contract_sha256": root / "m4_device_contract.py",
        "schedule_sha256": root / "m4_sparse_schedule.py",
        "preregistration_sha256": (root / "M4_SPARSE_MULTICAST_PREREGISTRATION.md"),
        "implementation_ledger_sha256": root / "M4_IMPLEMENTATION_LEDGER.md",
        "preprocess_sha256": root / "preprocess.py",
        "m1_reference_sha256": root / "m1_reference.py",
        "m3_allgather_runner_sha256": root / "run_m3_allgather.py",
    }
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"M4 provenance sources are missing: {missing}")
    return {name: _sha256_file(path) for name, path in paths.items()}


def _input_hashes(inputs: CONTRACT.DeviceInputs) -> dict[str, str]:
    return {
        field.name + "_sha256": _sha256_array(getattr(inputs, field.name))
        for field in fields(inputs)
    }


def _runtime_artifacts(runtime_dir: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for name in ("simconfig.json", "sim_stats.json", "sim.log"):
        path = runtime_dir / name
        if not path.is_file() or path.is_symlink():
            raise FileNotFoundError(f"runtime artifact is missing: {path}")
        result[name + "_sha256"] = _sha256_file(path)
    return result


def _sdk_provenance(args: argparse.Namespace) -> tuple[str, str]:
    label = str(args.sdk_artifact_path_label or "").strip()
    if not label:
        raise AssertionError("--sdk-artifact-path-label is required")
    return label, _require_sha256("--sdk-artifact-sha256", args.sdk_artifact_sha256)


def _frozen_state(
    compile_path: Path,
    inputs: CONTRACT.DeviceInputs,
    prepared: PreparedFrame,
    *,
    sdk_label: str,
    sdk_sha256: str,
) -> dict[str, object]:
    _validate_compile_params(compile_path)
    with (compile_path / "out.json").open(encoding="utf-8") as handle:
        parameters = json.load(handle)["params"]
    return {
        "compiled_tree_sha256": _compiled_tree_sha256(compile_path),
        "compile_out_json_sha256": _sha256_file(compile_path / "out.json"),
        "compile_parameters": {
            str(key): value for key, value in sorted(parameters.items())
        },
        "source_hashes": _source_hashes(),
        "input_hashes": _input_hashes(inputs),
        "schedule_fingerprint_sha256": SCHEDULE_FINGERPRINT,
        "source_frame_sha256": prepared.source_frame_hashes[prepared.frame_index],
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "sdk_artifact_path_label": sdk_label,
        "sdk_artifact_sha256": sdk_sha256,
    }


def _capture_arrays(
    capture: UntimedCapture | DeviceCapture,
) -> dict[str, np.ndarray]:
    return {
        "exchange_vector": capture.exchange_vector,
        "Ap": capture.ap,
        "precheck_status": capture.precheck_status,
        "status": capture.status_words,
        "path_audit": capture.path_audit,
    }


def save_qualification_capture(
    path: Path, capture: UntimedCapture, metadata: dict[str, object]
) -> str:
    payload = dict(_capture_arrays(capture))
    payload["metadata_json_utf8"] = np.frombuffer(
        json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode(),
        dtype=np.uint8,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        np.savez_compressed(handle, **payload)
    return _sha256_file(path)


def save_capture(
    path: Path, capture: DeviceCapture, metadata: dict[str, object]
) -> str:
    payload = dict(_capture_arrays(capture))
    payload.update(
        {
            "exchange_time_words": capture.exchange_time_words,
            "time_words": capture.time_words,
            "time_ref": capture.time_ref,
            "exchange_cycles": np.asarray([capture.exchange_cycles], dtype=np.int64),
            "total_cycles": np.asarray([capture.total_cycles], dtype=np.int64),
            "metadata_json_utf8": np.frombuffer(
                json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode(),
                dtype=np.uint8,
            ),
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        np.savez_compressed(handle, **payload)
    return _sha256_file(path)


def _read_capture(
    path: Path, *, retained: bool
) -> tuple[UntimedCapture | DeviceCapture, dict[str, object], str]:
    resolved = path.resolve()
    if not resolved.is_file() or resolved.is_symlink():
        raise FileNotFoundError(resolved)
    snapshot = resolved.read_bytes()
    digest = hashlib.sha256(snapshot).hexdigest()
    base = {
        "exchange_vector",
        "Ap",
        "precheck_status",
        "status",
        "path_audit",
        "metadata_json_utf8",
    }
    timers = {
        "exchange_time_words",
        "time_words",
        "time_ref",
        "exchange_cycles",
        "total_cycles",
    }
    required = base | timers if retained else base
    with np.load(io.BytesIO(snapshot), allow_pickle=False) as archive:
        if set(archive.files) != required:
            raise AssertionError(
                f"capture schema differs for {resolved}: {sorted(archive.files)}"
            )
        arrays = {name: np.array(archive[name], copy=True) for name in required}
    metadata_bytes = arrays.pop("metadata_json_utf8")
    if metadata_bytes.dtype != np.uint8 or metadata_bytes.ndim != 1:
        raise AssertionError(f"invalid metadata bytes in {resolved}")
    metadata = json.loads(bytes(metadata_bytes).decode("utf-8"))
    expected_schema = CAPTURE_SCHEMA if retained else QUALIFICATION_SCHEMA
    if metadata.get("schema") != expected_schema:
        raise AssertionError(f"unsupported capture schema in {resolved}")
    common = {
        "exchange_vector": arrays["exchange_vector"],
        "ap": arrays["Ap"],
        "precheck_status": arrays["precheck_status"],
        "status_words": arrays["status"],
        "path_audit": arrays["path_audit"],
    }
    if retained:
        exchange_cycles = arrays["exchange_cycles"]
        total_cycles = arrays["total_cycles"]
        if (
            exchange_cycles.dtype != np.int64
            or exchange_cycles.shape != (1,)
            or total_cycles.dtype != np.int64
            or total_cycles.shape != (1,)
        ):
            raise AssertionError(f"invalid cycle scalar in {resolved}")
        capture: UntimedCapture | DeviceCapture = DeviceCapture(
            **common,
            exchange_time_words=arrays["exchange_time_words"],
            time_words=arrays["time_words"],
            time_ref=arrays["time_ref"],
            exchange_cycles=int(exchange_cycles[0]),
            total_cycles=int(total_cycles[0]),
        )
    else:
        capture = UntimedCapture(**common)
    return capture, metadata, digest


def host_record(
    prepared: PreparedFrame, schedule: M4.SparseSchedule
) -> dict[str, object]:
    arms: dict[str, object] = {}
    for arm in ARMS:
        inputs = _device_inputs(prepared, schedule, arm)
        audit = expected_path_audit(inputs, arm)
        vector = expected_exchange_vector(prepared, schedule, arm)
        arms[arm] = {
            "arm_code": ARM_CODES[arm],
            "schedule_tag_u32": int(CONTRACT.SCHEDULE_TAGS[arm]),
            "entry_point": ARM_ENTRY_POINTS[arm],
            "input_hashes": _input_hashes(inputs),
            "expected_precheck_status_sha256": _sha256_array(
                CONTRACT.expected_precheck_status(prepared, arm)
            ),
            "expected_status_sha256": _sha256_array(
                CONTRACT.expected_status(prepared, arm)
            ),
            "expected_path_audit_sha256": _sha256_array(audit),
            "expected_exchange_vector_sha256": _sha256_array(vector),
            "global_audit_sums": {
                "horizontal_owner_edges": int(np.sum(audit[:, :, 3])),
                "vertical_nonempty_batches": int(np.sum(audit[:, :, 5])),
                "vertical_owner_edges": int(np.sum(audit[:, :, 7])),
                "payload_words": int(np.sum(audit[:, :, 9])),
                "physical_send_operations": int(
                    np.sum(audit[:, :, 3] + audit[:, :, 5])
                ),
            },
        }
    return {
        "schema_version": 2,
        "experiment": "006_cho105_sparse_wse_m4_sparse_multicast",
        "target": "host-device-v2-abi-oracle",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "max_degree": MAX_DEGREE,
        "schedule_fingerprint_sha256": M4.schedule_fingerprint(schedule),
        "expected_ap_sha256": _sha256_array(expected_ap(prepared)),
        "arms": arms,
        "abi": {
            "input_symbols": list(INPUT_SYMBOLS),
            "output_symbols": list(OUTPUT_SYMBOLS),
            "timer_symbols": list(TIMER_SYMBOLS),
            "entry_points": dict(ARM_ENTRY_POINTS),
            "precheck_entry_point": "reset_and_validate",
            "path_audit_words": PATH_AUDIT_WORDS,
            "status_words": STATUS_WORDS,
            "exchange_vector_slots_per_pe": VECTOR_SLOTS,
        },
        "qualification_policy": {
            "fresh_process_per_arm": True,
            "timer_symbols_resolved": False,
            "timer_entry_points_launched": False,
            "timer_arrays_copied": False,
            "cycle_values_emitted": False,
        },
        "retained_schedule": [
            "pair-a-packed-exact",
            "pair-a-packed-sparse",
            "pair-b-packed-sparse",
            "pair-b-packed-exact",
        ],
        "v1_execution_allowed": False,
        "claim_boundary": (
            "Host-derived V2 ABI, path, storage, and ordered-f32 SpMV "
            "oracles only. No Fabric Simulator or physical WSE-3 timing."
        ),
        "status": "oracle-ready",
    }


def _qualification_paths(args: argparse.Namespace) -> dict[str, Path]:
    result: dict[str, Path] = {}
    for arm in ARMS:
        value = getattr(args, f"qualification_{arm}_capture")
        if value is None:
            raise ValueError(f"missing qualification capture for {arm}")
        result[arm] = value.resolve()
    return result


def _retained_paths(args: argparse.Namespace) -> dict[str, Path]:
    result: dict[str, Path] = {}
    for pair in ("a", "b"):
        for arm in ARMS:
            value = getattr(args, f"pair_{pair}_{arm}_capture")
            if value is None:
                raise ValueError(f"missing retained capture {pair}/{arm}")
            result[f"{pair}_{arm}"] = value.resolve()
    return result


def run_qualification_child(
    args: argparse.Namespace,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
) -> dict[str, object]:
    if args.cmaddr is not None:
        raise ValueError("M4 qualification is Fabric Simulator only")
    if args.keep_simfab_trace:
        raise ValueError("M4 qualification forbids simulator trace retention")
    if (
        not args.name
        or args.qualification_arm is None
        or args.capture is None
        or args.runtime_dir is None
    ):
        raise ValueError(
            "qualification child requires --name, --qualification-arm, "
            "--capture, and --runtime-dir"
        )
    arm = args.qualification_arm
    expected_invocation = f"qualification-{arm.replace('_', '-')}"
    if args.invocation_id != expected_invocation:
        raise ValueError(f"qualification invocation ID must be {expected_invocation}")
    compile_path = Path(args.name).resolve()
    runtime_dir = args.runtime_dir.resolve()
    capture_path = args.capture.resolve()
    sdk_label, sdk_sha256 = _sdk_provenance(args)
    inputs = _device_inputs(prepared, schedule, arm)
    frozen_before = _frozen_state(
        compile_path,
        inputs,
        prepared,
        sdk_label=sdk_label,
        sdk_sha256=sdk_sha256,
    )
    capture = _run_untimed_binary(
        compile_path,
        runtime_dir,
        inputs,
        prepared,
        schedule,
        arm=arm,
        trace_options=runtime_options(keep_simfab_trace=False),
    )
    validation = validate_capture(capture, inputs, prepared, schedule, arm)
    validation["device_schedule_readback_raw_bitwise"] = True
    validation["device_schedule_readback_adjacent_masks_paired"] = True
    frozen_after = _frozen_state(
        compile_path,
        inputs,
        prepared,
        sdk_label=sdk_label,
        sdk_sha256=sdk_sha256,
    )
    if frozen_after != frozen_before:
        raise AssertionError("frozen state changed during M4 qualification")
    metadata = {
        "schema": QUALIFICATION_SCHEMA,
        "arm": arm,
        "entry_point": ARM_ENTRY_POINTS[arm],
        "invocation_id": expected_invocation,
        "container_process_id": os.getpid(),
        "runtime_directory": str(runtime_dir),
        **frozen_after,
        "runtime_artifacts": _runtime_artifacts(runtime_dir),
        "timer_api_policy": {
            "timer_symbols_resolved": False,
            "timer_entry_points_launched": False,
            "timer_arrays_copied": False,
            "cycle_values_emitted": False,
        },
    }
    digest = save_qualification_capture(capture_path, capture, metadata)
    return {
        "experiment": "006_cho105_sparse_wse_m4_v2_qualification_child",
        "target": "wse3-fabric-simulator",
        "arm": arm,
        "capture_sha256": digest,
        "validation": validation,
        "timing_eligible": False,
        "status": "qualification-capture-ready",
    }


def _current_frozen_by_arm(
    args: argparse.Namespace,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
) -> dict[str, dict[str, object]]:
    if not args.name:
        raise ValueError("aggregation/verification requires --name")
    sdk_label, sdk_sha256 = _sdk_provenance(args)
    compile_path = Path(args.name).resolve()
    return {
        arm: _frozen_state(
            compile_path,
            _device_inputs(prepared, schedule, arm),
            prepared,
            sdk_label=sdk_label,
            sdk_sha256=sdk_sha256,
        )
        for arm in ARMS
    }


def aggregate_qualification(
    paths: dict[str, Path],
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    current_frozen: dict[str, dict[str, object]],
) -> dict[str, object]:
    if set(paths) != set(ARMS):
        raise ValueError("qualification requires exactly P and S")
    loaded = {arm: _read_capture(path, retained=False) for arm, path in paths.items()}
    validations: dict[str, dict[str, object]] = {}
    runtime_dirs: set[str] = set()
    for arm in ARMS:
        capture, metadata, _ = loaded[arm]
        expected_invocation = f"qualification-{arm.replace('_', '-')}"
        if (
            metadata.get("arm") != arm
            or metadata.get("entry_point") != ARM_ENTRY_POINTS[arm]
            or metadata.get("invocation_id") != expected_invocation
            or int(metadata.get("container_process_id", -1)) <= 0
        ):
            raise AssertionError(f"qualification metadata differs for {arm}")
        for key, value in current_frozen[arm].items():
            if metadata.get(key) != value:
                raise AssertionError(f"qualification current {key} differs for {arm}")
        runtime_dirs.add(str(metadata.get("runtime_directory", "")))
        validations[arm] = validate_capture(
            capture,
            _device_inputs(prepared, schedule, arm),
            prepared,
            schedule,
            arm,
        )
    if len(runtime_dirs) != 2 or "" in runtime_dirs:
        raise AssertionError("qualification runtime directories are not distinct")
    _assert_bitwise_equal(
        "qualification P/S Ap",
        loaded[ARM_PACKED_EXACT][0].ap,
        loaded[ARM_PACKED_SPARSE][0].ap,
    )
    for arm, path in paths.items():
        if _sha256_file(path) != loaded[arm][2]:
            raise AssertionError("qualification capture changed during aggregation")
    return {
        "schema": "waferqeq-m4-sparse-multicast-v2-qualification-v1",
        "experiment": "006_cho105_sparse_wse_m4_v2_qualification",
        "target": "wse3-fabric-simulator",
        "arms": {
            arm: {
                "capture_sha256": loaded[arm][2],
                "validation": validations[arm],
            }
            for arm in ARMS
        },
        "cross_arm_ap_bitwise_equal": True,
        "exchange_vectors_compared_across_arms": False,
        "timer_symbols_present_in_captures": False,
        "timing_eligible": False,
        "correctness_and_provenance_status": "passed",
        "status": "qualification-passed",
    }


def run_retained_child(
    args: argparse.Namespace,
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
) -> dict[str, object]:
    if args.cmaddr is not None:
        raise ValueError("M4 retained capture is Fabric Simulator only")
    if (
        not args.name
        or args.arm is None
        or args.capture is None
        or args.runtime_dir is None
        or args.qualification_result is None
    ):
        raise ValueError(
            "retained child requires --name, --arm, --capture, "
            "--runtime-dir, and --qualification-result"
        )
    frozen_order = {
        "pair-a-packed-exact": (ARM_PACKED_EXACT, 1),
        "pair-a-packed-sparse": (ARM_PACKED_SPARSE, 2),
        "pair-b-packed-sparse": (ARM_PACKED_SPARSE, 3),
        "pair-b-packed-exact": (ARM_PACKED_EXACT, 4),
    }
    invocation_id = str(args.invocation_id or "")
    if invocation_id not in frozen_order:
        raise ValueError("retained invocation is outside P,S,S,P schedule")
    expected_arm, expected_index = frozen_order[invocation_id]
    if args.arm != expected_arm or args.schedule_index != expected_index:
        raise ValueError("retained arm/index differs from P,S,S,P schedule")

    qualification_path = args.qualification_result.resolve()
    qualification = json.loads(qualification_path.read_text(encoding="utf-8"))
    if qualification.get("status") != "qualification-passed":
        raise AssertionError("retained run lacks a passed qualification")
    qualification_sha256 = _sha256_file(qualification_path)
    manifest_sha256 = _require_sha256(
        "--pre-run-manifest-sha256", args.pre_run_manifest_sha256
    )
    compile_path = Path(args.name).resolve()
    runtime_dir = args.runtime_dir.resolve()
    capture_path = args.capture.resolve()
    sdk_label, sdk_sha256 = _sdk_provenance(args)
    inputs = _device_inputs(prepared, schedule, args.arm)
    frozen_before = _frozen_state(
        compile_path,
        inputs,
        prepared,
        sdk_label=sdk_label,
        sdk_sha256=sdk_sha256,
    )
    capture = _run_binary(
        compile_path,
        runtime_dir,
        inputs,
        prepared,
        schedule,
        arm=args.arm,
        trace_options=runtime_options(keep_simfab_trace=args.keep_simfab_trace),
    )
    validation = validate_capture(capture, inputs, prepared, schedule, args.arm)
    validation["device_schedule_readback_raw_bitwise"] = True
    validation["device_schedule_readback_adjacent_masks_paired"] = True
    validation["timestamps"] = validate_timestamps(capture)
    frozen_after = _frozen_state(
        compile_path,
        inputs,
        prepared,
        sdk_label=sdk_label,
        sdk_sha256=sdk_sha256,
    )
    if frozen_after != frozen_before:
        raise AssertionError("frozen state changed during retained M4 child")
    metadata = {
        "schema": CAPTURE_SCHEMA,
        "arm": args.arm,
        "entry_point": ARM_ENTRY_POINTS[args.arm],
        "invocation_id": invocation_id,
        "schedule_index": expected_index,
        "container_process_id": os.getpid(),
        "runtime_directory": str(runtime_dir),
        **frozen_after,
        "qualification_result_sha256": qualification_sha256,
        "pre_run_manifest_sha256": manifest_sha256,
        "runtime_artifacts": _runtime_artifacts(runtime_dir),
        "suppress_simfab_trace": not args.keep_simfab_trace,
    }
    digest = save_capture(capture_path, capture, metadata)
    return {
        "experiment": "006_cho105_sparse_wse_m4_v2_retained_child",
        "target": "wse3-fabric-simulator",
        "arm": args.arm,
        "invocation_id": invocation_id,
        "schedule_index": expected_index,
        "capture_sha256": digest,
        "validation": validation,
        "status": "capture-ready",
    }


def aggregate_retained(
    paths: dict[str, Path],
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    current_frozen: dict[str, dict[str, object]],
    *,
    qualification_sha256: str,
    pre_run_manifest_sha256: str,
) -> dict[str, object]:
    required = {
        "a_packed_exact",
        "a_packed_sparse",
        "b_packed_sparse",
        "b_packed_exact",
    }
    if set(paths) != required:
        raise ValueError(f"retained captures must be {sorted(required)}")
    loaded = {name: _read_capture(path, retained=True) for name, path in paths.items()}
    expected_metadata = {
        "a_packed_exact": ("pair-a-packed-exact", ARM_PACKED_EXACT, 1),
        "a_packed_sparse": ("pair-a-packed-sparse", ARM_PACKED_SPARSE, 2),
        "b_packed_sparse": ("pair-b-packed-sparse", ARM_PACKED_SPARSE, 3),
        "b_packed_exact": ("pair-b-packed-exact", ARM_PACKED_EXACT, 4),
    }
    validations: dict[str, dict[str, object]] = {}
    runtime_dirs: set[str] = set()
    for name, (invocation, arm, index) in expected_metadata.items():
        capture, metadata, _ = loaded[name]
        if (
            metadata.get("invocation_id") != invocation
            or metadata.get("arm") != arm
            or int(metadata.get("schedule_index", -1)) != index
            or metadata.get("entry_point") != ARM_ENTRY_POINTS[arm]
            or int(metadata.get("container_process_id", -1)) <= 0
        ):
            raise AssertionError(f"retained metadata differs for {name}")
        for key, value in current_frozen[arm].items():
            if metadata.get(key) != value:
                raise AssertionError(f"retained current {key} differs for {name}")
        if metadata.get("qualification_result_sha256") != qualification_sha256:
            raise AssertionError(f"qualification hash differs for {name}")
        if metadata.get("pre_run_manifest_sha256") != pre_run_manifest_sha256:
            raise AssertionError(f"pre-run manifest hash differs for {name}")
        runtime_dirs.add(str(metadata.get("runtime_directory", "")))
        validations[name] = validate_capture(
            capture,
            _device_inputs(prepared, schedule, arm),
            prepared,
            schedule,
            arm,
        )
        validations[name]["timestamps"] = validate_timestamps(capture)
    if len(runtime_dirs) != 4 or "" in runtime_dirs:
        raise AssertionError("retained runtime directories are not distinct")

    captures = {name: item[0] for name, item in loaded.items()}
    for arm, left, right in (
        (ARM_PACKED_EXACT, "a_packed_exact", "b_packed_exact"),
        (ARM_PACKED_SPARSE, "a_packed_sparse", "b_packed_sparse"),
    ):
        for field, array in _capture_arrays(captures[left]).items():
            _assert_bitwise_equal(
                f"{arm} replication {field}",
                array,
                _capture_arrays(captures[right])[field],
            )
        if (
            captures[left].exchange_cycles != captures[right].exchange_cycles
            or captures[left].total_cycles != captures[right].total_cycles
        ):
            raise AssertionError(f"{arm} derived cycles are nondeterministic")
    for pair in ("a", "b"):
        _assert_bitwise_equal(
            f"{pair} P/S Ap",
            captures[f"{pair}_packed_exact"].ap,
            captures[f"{pair}_packed_sparse"].ap,
        )

    delta_a = (
        captures["a_packed_sparse"].exchange_cycles
        - captures["a_packed_exact"].exchange_cycles
    )
    delta_b = (
        captures["b_packed_sparse"].exchange_cycles
        - captures["b_packed_exact"].exchange_cycles
    )
    total_delta_a = (
        captures["a_packed_sparse"].total_cycles
        - captures["a_packed_exact"].total_cycles
    )
    total_delta_b = (
        captures["b_packed_sparse"].total_cycles
        - captures["b_packed_exact"].total_cycles
    )
    if delta_a != delta_b or total_delta_a != total_delta_b:
        raise AssertionError("paired derived deltas are nondeterministic")
    primary_supported = delta_a < 0 and delta_b < 0
    progression = primary_supported and total_delta_a <= 0 and total_delta_b <= 0
    for name, path in paths.items():
        if _sha256_file(path) != loaded[name][2]:
            raise AssertionError("retained capture changed during aggregation")
    return {
        "schema": "waferqeq-m4-sparse-multicast-v2-result-v1",
        "experiment": "006_cho105_sparse_wse_m4_sparse_multicast",
        "target": "wse3-fabric-simulator",
        "fixed_process_order": ["P", "S", "S", "P"],
        "captures": {
            name: {
                "capture_sha256": loaded[name][2],
                "validation": validations[name],
            }
            for name in sorted(loaded)
        },
        "measurement": {
            "pair_a_sparse_minus_packed_exact_exchange_cycles": delta_a,
            "pair_b_sparse_minus_packed_exact_exchange_cycles": delta_b,
            "median_sparse_minus_packed_exact_exchange_cycles": delta_a,
            "pair_a_sparse_minus_packed_exact_total_cycles": total_delta_a,
            "pair_b_sparse_minus_packed_exact_total_cycles": total_delta_b,
            "primary_supported": primary_supported,
            "progression_authorized": progression,
            "physical_wse3_speedup_inferred": False,
        },
        "replication": {
            "scientific_arrays_bitwise_identical_within_arm": True,
            "derived_cycles_identical_within_arm": True,
            "raw_timestamp_equality_required": False,
        },
        "correctness_and_provenance_status": "passed",
        "status": "completed",
    }


def _pretty_bytes(record: dict[str, object]) -> bytes:
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _verify_result(path: Path, regenerated: dict[str, object]) -> dict[str, object]:
    resolved = path.resolve()
    if not resolved.is_file() or resolved.is_symlink():
        raise FileNotFoundError(resolved)
    snapshot = resolved.read_bytes()
    if snapshot != _pretty_bytes(regenerated):
        raise AssertionError("saved result differs from byte-exact regeneration")
    return {
        "verified_result_sha256": hashlib.sha256(snapshot).hexdigest(),
        "comparison": "byte-exact regenerated JSON",
        "status": "verification-passed",
    }


def _emit(record: dict[str, object], output: Path | None) -> None:
    compact = json.dumps(record, sort_keys=True, separators=(",", ":"))
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as handle:
            handle.write(_pretty_bytes(record))
    print("RESULT_JSON=" + compact)


def _selected_mode(args: argparse.Namespace) -> str:
    modes = [
        ("qualification-child", args.qualification_arm is not None),
        ("retained-child", args.arm is not None),
        ("qualification-aggregate", args.aggregate_qualification),
        (
            "qualification-verify",
            args.verify_qualification_result is not None,
        ),
        ("retained-aggregate", args.aggregate),
        ("retained-verify", args.verify_result is not None),
    ]
    selected = [name for name, active in modes if active]
    if len(selected) > 1:
        raise ValueError(f"M4 runner modes are mutually exclusive: {selected}")
    return selected[0] if selected else "host"


def _retained_aggregate_inputs(
    args: argparse.Namespace,
) -> tuple[str, str]:
    if args.qualification_result is None:
        raise ValueError("retained aggregation requires --qualification-result")
    qualification_path = args.qualification_result.resolve()
    qualification = json.loads(qualification_path.read_text(encoding="utf-8"))
    if qualification.get("status") != "qualification-passed":
        raise AssertionError("qualification result is not passed")
    return (
        _sha256_file(qualification_path),
        _require_sha256("--pre-run-manifest-sha256", args.pre_run_manifest_sha256),
    )


def main() -> None:
    args = parse_args()
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    schedule = M4.build_sparse_schedule(prepared)
    output = args.output.resolve() if args.output is not None else None
    mode = _selected_mode(args)

    if mode == "qualification-child":
        record = run_qualification_child(args, prepared, schedule)
    elif mode == "retained-child":
        record = run_retained_child(args, prepared, schedule)
    elif mode in {"qualification-aggregate", "qualification-verify"}:
        regenerated = aggregate_qualification(
            _qualification_paths(args),
            prepared,
            schedule,
            _current_frozen_by_arm(args, prepared, schedule),
        )
        record = (
            _verify_result(args.verify_qualification_result, regenerated)
            if mode == "qualification-verify"
            else regenerated
        )
    elif mode in {"retained-aggregate", "retained-verify"}:
        qualification_sha256, manifest_sha256 = _retained_aggregate_inputs(args)
        regenerated = aggregate_retained(
            _retained_paths(args),
            prepared,
            schedule,
            _current_frozen_by_arm(args, prepared, schedule),
            qualification_sha256=qualification_sha256,
            pre_run_manifest_sha256=manifest_sha256,
        )
        record = (
            _verify_result(args.verify_result, regenerated)
            if mode == "retained-verify"
            else regenerated
        )
    elif args.host_only or not args.name:
        record = host_record(prepared, schedule)
    else:
        raise ValueError(
            "device execution requires an isolated qualification/retained "
            "child followed by aggregation"
        )
    _emit(record, output)


if __name__ == "__main__":
    main()
