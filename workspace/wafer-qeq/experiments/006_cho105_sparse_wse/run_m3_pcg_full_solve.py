#!/usr/bin/env cs_python
"""Run the matched Gate C control/exact full PCG solve.

Publication execution is deliberately split across four fresh ``cs_python``
processes.  A child may only create a lossless, independently validated
capture.  A fifth process reloads and distrusts all four captures, repeats the
scientific and provenance gates, and is the only process allowed to emit a
``passed`` result.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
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
from run_m1 import _copy_d2h, _copy_h2d, _reshape
import run_m3_pcg_one_update as GATE_B


REPLACE_INTERVAL = 8
MAX_GATHER_RECORDS = 128
EXPECTED_GATHERS = 43
FINAL_PHASE = 15
PUBLICATION_MAX_ITERATIONS = 128
PUBLICATION_RTOL = np.float32(1.0e-5)
PUBLICATION_ATOL = np.float32(1.0e-7)
PUBLICATION_TOTAL_CHARGE = np.float32(0.0)
EXPECTED_STATS = np.asarray([43, 41, 43, 0, 0, 0, 6, 7], dtype=np.uint32)
FROZEN_M1_FULL_PATH = Path(__file__).resolve().with_name("M1_FULL_RESULT.json")
FROZEN_M1_FULL_SHA256 = (
    "00c3663a0005f1d48f65e982637b33cc0e405c52d76c296fddc1a484dc96fe22"
)
CAPTURE_SCHEMA = "waferqeq-m3-pcg-full-solve-capture-v1"
U48_MASK = (1 << 48) - 1
U48_HALF = 1 << 47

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
GATE_C_SYMBOLS = (
    "z_local",
    "fresh_r_local",
    "path_audit",
    "gather_trace_words",
    "p_trace",
    "ap_trace",
    "active_trace",
)
COMMON_ENTRY_POINTS = ("enable_timer", "sync", "reference_timestamps")
ARM_ENTRY_POINTS = {"control": "solve_control", "exact": "solve_exact"}


@dataclass(frozen=True, slots=True)
class DeviceCapture:
    """Lossless host representation of one full-solve invocation."""

    x: np.ndarray
    residual: np.ndarray
    z: np.ndarray
    p: np.ndarray
    ap: np.ndarray
    fresh_residual: np.ndarray
    q: np.ndarray
    diagnostics: np.ndarray
    metrics: np.ndarray
    stats: np.ndarray
    status_words: np.ndarray
    path_audit: np.ndarray
    p_trace: np.ndarray
    ap_trace: np.ndarray
    active_trace: np.ndarray
    cycles: int
    time_words: np.ndarray
    gather_trace_words: np.ndarray
    time_ref: np.ndarray


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="compiled Gate C output directory")
    parser.add_argument("--cmaddr", help="rejected for publication captures")
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument("--max-iterations", type=int, default=128)
    parser.add_argument("--rtol", type=float, default=1.0e-5)
    parser.add_argument("--atol", type=float, default=1.0e-7)
    parser.add_argument("--replace-interval", type=int, default=8)
    parser.add_argument("--total-charge", type=float, default=0.0)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--host-only", action="store_true")
    parser.add_argument("--keep-simfab-trace", action="store_true")
    parser.add_argument("--output", type=Path)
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


def _f32_bits(value: float | np.floating) -> int:
    return int(np.asarray([value], dtype=np.float32).view(np.uint32)[0])


def validate_publication_settings(args: argparse.Namespace) -> None:
    """Reject any run outside the predeclared frame-zero Gate C contract."""

    if args.cmaddr is not None:
        raise ValueError("Gate C publication captures are Fabric Simulator only")
    if args.timestep != 0:
        raise ValueError("Gate C publication captures are pinned to timestep zero")
    if args.max_iterations != PUBLICATION_MAX_ITERATIONS:
        raise ValueError("Gate C max_iterations must equal 128")
    if args.replace_interval != REPLACE_INTERVAL:
        raise ValueError("Gate C replace_interval must equal 8")
    expected = (
        ("rtol", args.rtol, PUBLICATION_RTOL),
        ("atol", args.atol, PUBLICATION_ATOL),
        ("total_charge", args.total_charge, PUBLICATION_TOTAL_CHARGE),
    )
    for name, observed, required in expected:
        if not np.isfinite(observed) or _f32_bits(observed) != _f32_bits(required):
            raise ValueError(f"Gate C {name} differs from the publication setting")


def publication_settings() -> dict[str, object]:
    return {
        "max_iterations": PUBLICATION_MAX_ITERATIONS,
        "replace_interval": REPLACE_INTERVAL,
        "rtol": float(PUBLICATION_RTOL),
        "rtol_f32_bits": f"0x{_f32_bits(PUBLICATION_RTOL):08x}",
        "atol": float(PUBLICATION_ATOL),
        "atol_f32_bits": f"0x{_f32_bits(PUBLICATION_ATOL):08x}",
        "total_charge": float(PUBLICATION_TOTAL_CHARGE),
        "total_charge_f32_bits": (
            f"0x{_f32_bits(PUBLICATION_TOTAL_CHARGE):08x}"
        ),
    }


def _sha256_array(array: np.ndarray, dtype) -> str:
    contiguous = np.ascontiguousarray(array, dtype=dtype)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _python_tree_sha256(root: Path) -> str:
    """Hash a sorted manifest of every non-symlink Python source in ``root``."""

    lines = bytearray()
    files = sorted(
        (
            path
            for path in root.rglob("*.py")
            if path.is_file() and not path.is_symlink()
        ),
        key=lambda path: path.relative_to(root).as_posix(),
    )
    if not files:
        raise AssertionError(f"Python source tree contains no files: {root}")
    for path in files:
        relative = path.relative_to(root).as_posix()
        lines.extend(f"{_sha256_file(path)}  ./{relative}\n".encode("utf-8"))
    return hashlib.sha256(lines).hexdigest()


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
            f"{name} bitwise mismatch at index={index}: "
            f"observed=0x{int(left_bits[index]):0{width}x}, "
            f"expected=0x{int(right_bits[index]):0{width}x}"
        )


def _assert_replicated(name: str, array: np.ndarray) -> np.ndarray:
    return GATE_B._assert_replicated(name, array)


def load_frozen_m1_full_record() -> dict[str, object]:
    observed_sha256 = _sha256_file(FROZEN_M1_FULL_PATH)
    if observed_sha256 != FROZEN_M1_FULL_SHA256:
        raise AssertionError(
            "frozen M1 full-solve record SHA256 differs: "
            f"{observed_sha256} != {FROZEN_M1_FULL_SHA256}"
        )
    record = json.loads(FROZEN_M1_FULL_PATH.read_text(encoding="utf-8"))
    expected_settings = {
        "max_iterations": 128,
        "replace_interval": 8,
        "rtol": 1.0e-5,
        "atol": 1.0e-7,
    }
    if (
        record.get("status") != "passed"
        or record.get("experiment") != "006_cho105_sparse_wse_m1_full"
        or record.get("target") != "wse3-fabric-simulator"
        or record.get("dataset_id") != DATASET_ID
        or int(record.get("source_timestep", -1)) != 0
        or record.get("settings") != expected_settings
    ):
        raise AssertionError("frozen M1 full-solve record is not accepted")
    return record


def expected_status(prepared: PreparedFrame) -> np.ndarray:
    result = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint32)
    result[:, :, 0] = 2
    result[:, :, 1] = np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    result[:, :, 2] = prepared.row_length[:, :, 0]
    result[:, :, 3] = FINAL_PHASE
    return result


def validate_status(prepared: PreparedFrame, status: np.ndarray) -> None:
    observed = np.asarray(status, dtype=np.uint32)
    if observed.shape != (HEIGHT, WIDTH, 4):
        raise AssertionError(f"full-solve status shape is invalid: {observed.shape}")
    _assert_bitwise_equal("full-solve status", observed, expected_status(prepared))


def expected_path_audit(arm: str, gather_count: int = EXPECTED_GATHERS) -> np.ndarray:
    if arm == "control":
        return np.asarray([0, gather_count, gather_count, 0, 0], dtype=np.uint32)
    if arm == "exact":
        return np.asarray([1, gather_count, 0, gather_count, 0], dtype=np.uint32)
    raise ValueError(f"unknown Gate C arm: {arm}")


def validate_path_audit(
    arm: str,
    path_audit: np.ndarray,
    *,
    expected_gathers: int | None,
) -> np.ndarray:
    observed = np.asarray(path_audit, dtype=np.uint32)
    if observed.shape != (HEIGHT, WIDTH, 5):
        raise AssertionError(f"path_audit shape is invalid: {observed.shape}")
    global_audit = _assert_replicated(f"{arm} path_audit", observed)
    gather_count = int(global_audit[1])
    if gather_count <= 0 or gather_count > MAX_GATHER_RECORDS:
        raise AssertionError(f"{arm} gather count is invalid: {gather_count}")
    required_count = gather_count if expected_gathers is None else expected_gathers
    _assert_bitwise_equal(
        f"{arm} path_audit expected counters",
        global_audit,
        expected_path_audit(arm, required_count),
    )
    return global_audit


def validate_stats(stats: np.ndarray) -> np.ndarray:
    observed = np.asarray(stats, dtype=np.uint32)
    if observed.shape != (HEIGHT, WIDTH, 8):
        raise AssertionError(f"full-solve stats shape is invalid: {observed.shape}")
    global_stats = _assert_replicated("full-solve stats", observed)
    _assert_bitwise_equal("full-solve expected stats", global_stats, EXPECTED_STATS)
    return global_stats


def validate_metrics(metrics: np.ndarray) -> np.ndarray:
    observed = np.asarray(metrics, dtype=np.float32)
    if observed.shape != (HEIGHT, WIDTH, 16):
        raise AssertionError(f"full-solve metrics shape is invalid: {observed.shape}")
    if not np.all(np.isfinite(observed)):
        raise AssertionError("full-solve metrics contain nonfinite values")
    global_metrics = _assert_replicated("full-solve metrics", observed)
    _assert_bitwise_equal(
        "full-solve reserved metric",
        global_metrics[15:16],
        np.zeros(1, dtype=np.float32),
    )
    if np.any(global_metrics[3:5] > global_metrics[7:9]):
        raise AssertionError("device final fresh residual exceeds its threshold")
    if global_metrics[10] <= global_metrics[13]:
        raise AssertionError("device charge denominator failed its guard")
    return global_metrics


def _decode_u48(words: np.ndarray) -> np.ndarray:
    values = np.asarray(words, dtype=np.uint16)
    if values.shape[-1] != 3:
        raise ValueError(f"u48 words require a final dimension of three: {values.shape}")
    return (
        values[..., 0].astype(np.uint64)
        | (values[..., 1].astype(np.uint64) << np.uint64(16))
        | (values[..., 2].astype(np.uint64) << np.uint64(32))
    )


def _relative_u48(raw: np.ndarray, reference: np.ndarray, name: str) -> np.ndarray:
    relative = (raw.astype(np.uint64) - reference.astype(np.uint64)) & np.uint64(
        U48_MASK
    )
    if np.any(relative >= np.uint64(U48_HALF)):
        bad = tuple(int(value) for value in np.argwhere(relative >= U48_HALF)[0])
        raise AssertionError(f"{name} precedes its corrected reference at {bad}")
    return relative.astype(np.int64)


def _corrected_reference(time_ref: np.ndarray) -> np.ndarray:
    rank = np.arange(N_ATOMS, dtype=np.int64)
    correction = (WIDTH + HEIGHT - 2) - (rank % WIDTH + rank // WIDTH)
    raw = _decode_u48(time_ref)
    return (raw - correction.astype(np.uint64)) & np.uint64(U48_MASK)


def _whole_cycles(time_words: np.ndarray, time_ref: np.ndarray) -> int:
    reference = _corrected_reference(time_ref)
    start = _relative_u48(_decode_u48(time_words[:, :3]), reference, "whole start")
    end = _relative_u48(_decode_u48(time_words[:, 3:]), reference, "whole end")
    if np.any(end < start):
        raise AssertionError("whole-solve end precedes start")
    return int(end.max() - start.min())


def validate_timestamps(capture: DeviceCapture) -> dict[str, object]:
    expected_shapes = {
        "time_words": (N_ATOMS, 6),
        "gather_trace_words": (N_ATOMS, MAX_GATHER_RECORDS, 6),
        "time_ref": (N_ATOMS, 3),
    }
    timestamp_arrays = {
        "time_words": capture.time_words,
        "gather_trace_words": capture.gather_trace_words,
        "time_ref": capture.time_ref,
    }
    for name, array in timestamp_arrays.items():
        if array.dtype != np.uint16 or array.shape != expected_shapes[name]:
            raise AssertionError(
                f"{name} must be uint16{expected_shapes[name]}, "
                f"found {array.dtype}{array.shape}"
            )

    audit = _assert_replicated("timestamp path_audit", capture.path_audit)
    count = int(audit[1])
    if count != EXPECTED_GATHERS:
        raise AssertionError(f"timestamp gather count is {count}, expected 43")
    unused = capture.gather_trace_words[:, count:, :]
    _assert_bitwise_equal(
        "unused gather timestamp records",
        unused,
        np.zeros_like(unused),
    )

    reference = _corrected_reference(capture.time_ref)
    total_start = _relative_u48(
        _decode_u48(capture.time_words[:, :3]), reference, "whole start"
    )
    total_end = _relative_u48(
        _decode_u48(capture.time_words[:, 3:]), reference, "whole end"
    )
    gather_start = _relative_u48(
        _decode_u48(capture.gather_trace_words[:, :count, :3]),
        reference[:, None],
        "gather start",
    )
    gather_end = _relative_u48(
        _decode_u48(capture.gather_trace_words[:, :count, 3:]),
        reference[:, None],
        "gather end",
    )
    contained = (
        (total_start[:, None] <= gather_start)
        & (gather_start <= gather_end)
        & (gather_end <= total_end[:, None])
    )
    if not np.all(contained):
        rank, event = (int(value) for value in np.argwhere(~contained)[0])
        raise AssertionError(
            "gather timestamp containment failed at "
            f"rank {rank}, event {event}"
        )
    if np.any(gather_end[:, :-1] > gather_start[:, 1:]):
        rank, event = (
            int(value)
            for value in np.argwhere(gather_end[:, :-1] > gather_start[:, 1:])[0]
        )
        raise AssertionError(
            f"gather timestamp order failed at rank {rank}, event {event}"
        )
    cycles = int(total_end.max() - total_start.min())
    if cycles <= 0 or cycles != capture.cycles:
        raise AssertionError(
            f"whole timestamp envelope disagrees with capture: {cycles}/{capture.cycles}"
        )
    event_envelopes = [
        int(gather_end[:, event].max() - gather_start[:, event].min())
        for event in range(count)
    ]
    if any(value <= 0 for value in event_envelopes):
        raise AssertionError("a gather timestamp envelope is not positive")
    return {
        "arrays": {
            name: {
                "dtype": array.dtype.name,
                "shape": list(array.shape),
                "sha256": _sha256_array(array, np.uint16),
            }
            for name, array in timestamp_arrays.items()
        },
        "gather_count": count,
        "per_event_envelope_cycles": event_envelopes,
        "sum_event_envelope_cycles": int(sum(event_envelopes)),
        "whole_envelope_cycles": cycles,
        "per_pe_containment": True,
        "per_pe_ordered_nonoverlap": True,
        "unused_records_bitwise_zero": True,
    }


def expected_active_trace() -> np.ndarray:
    result = np.zeros(MAX_GATHER_RECORDS, dtype=np.uint32)
    for event in range(EXPECTED_GATHERS):
        if event < int(EXPECTED_STATS[1]):
            result[event] |= np.uint32(1)
        if event < int(EXPECTED_STATS[2]):
            result[event] |= np.uint32(2)
    return result


def validate_iteration_traces(
    capture: DeviceCapture, prepared: PreparedFrame
) -> dict[str, object]:
    expected_shapes = {
        "p_trace": (N_ATOMS, MAX_GATHER_RECORDS, 2),
        "ap_trace": (N_ATOMS, MAX_GATHER_RECORDS, 2),
        "active_trace": (N_ATOMS, MAX_GATHER_RECORDS),
    }
    if capture.p_trace.dtype != np.float32 or capture.p_trace.shape != expected_shapes[
        "p_trace"
    ]:
        raise AssertionError("p_trace has the wrong dtype or shape")
    if capture.ap_trace.dtype != np.float32 or capture.ap_trace.shape != expected_shapes[
        "ap_trace"
    ]:
        raise AssertionError("ap_trace has the wrong dtype or shape")
    if (
        capture.active_trace.dtype != np.uint32
        or capture.active_trace.shape != expected_shapes["active_trace"]
    ):
        raise AssertionError("active_trace has the wrong dtype or shape")
    active = _assert_replicated("active_trace", capture.active_trace)
    _assert_bitwise_equal("expected active_trace", active, expected_active_trace())
    for name, array in (
        ("p_trace", capture.p_trace),
        ("ap_trace", capture.ap_trace),
    ):
        used = array[:, :EXPECTED_GATHERS]
        if not np.all(np.isfinite(used)):
            raise AssertionError(f"{name} contains nonfinite used records")
        unused = array[:, EXPECTED_GATHERS:]
        _assert_bitwise_equal(f"unused {name}", unused, np.zeros_like(unused))

    # Signed zero is part of the declared experiment boundary: an exact mov32
    # route preserves every owner bit, whereas ADD-to-zero is not an arbitrary-
    # bit allgather.  Scan every active owner word by raw bits and retain every
    # location so an observed -0.0 can never be normalized or hidden.
    p_bits = np.ascontiguousarray(
        capture.p_trace[:, :EXPECTED_GATHERS, :], dtype=np.float32
    ).view(np.uint32)
    active_negative_zero_locations: list[list[int]] = []
    for event in range(EXPECTED_GATHERS):
        mask = int(active[event])
        for rhs_index, bit in enumerate((1, 2)):
            if mask & bit:
                ranks = np.flatnonzero(
                    p_bits[:, event, rhs_index] == np.uint32(0x80000000)
                )
                active_negative_zero_locations.extend(
                    [int(rank), event, rhs_index] for rank in ranks
                )

    maximum_ap_error = 0.0
    for event in range(EXPECTED_GATHERS):
        effective_p = capture.p_trace[:, event, :].copy()
        mask = int(active[event])
        for rhs_index, bit in enumerate((1, 2)):
            if not mask & bit:
                _assert_bitwise_equal(
                    f"inactive p_trace event {event} rhs {rhs_index}",
                    effective_p[:, rhs_index],
                    np.zeros(N_ATOMS, dtype=np.float32),
                )
                effective_p[:, rhs_index] = np.float32(0.0)
        expected_ap = M1._spmv(prepared, effective_p)
        observed_ap = capture.ap_trace[:, event, :]
        np.testing.assert_allclose(
            observed_ap,
            expected_ap,
            rtol=5.0e-5,
            atol=2.0e-5,
            err_msg=f"Ap trace event {event} disagrees with uploaded sparse matrix",
        )
        maximum_ap_error = max(
            maximum_ap_error,
            float(
                np.max(
                    np.abs(
                        observed_ap.astype(np.float64)
                        - expected_ap.astype(np.float64)
                    )
                )
            ),
        )
    return {
        "gather_count": EXPECTED_GATHERS,
        "active_masks": active[:EXPECTED_GATHERS].tolist(),
        "p_trace_sha256": _sha256_array(capture.p_trace, np.float32),
        "ap_trace_sha256": _sha256_array(capture.ap_trace, np.float32),
        "active_trace_sha256": _sha256_array(capture.active_trace, np.uint32),
        "active_negative_zero_count": len(active_negative_zero_locations),
        "active_negative_zero_locations_rank_event_rhs": (
            active_negative_zero_locations
        ),
        "active_negative_zero_raw_bits": "0x80000000",
        "unused_records_bitwise_zero": True,
        "maximum_ap_error": maximum_ap_error,
    }


def _fresh_residual(
    prepared: PreparedFrame, x: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    _, rhs = M1.frame0_initial_and_rhs(prepared)
    ax = M1._spmv(prepared, x)
    fresh = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for rhs_index in range(2):
            fresh[rank, rhs_index] = np.float32(
                rhs[rank, rhs_index] - ax[rank, rhs_index]
            )
    return ax, fresh


def _independent_thresholds(prepared: PreparedFrame) -> np.ndarray:
    _, rhs = M1.frame0_initial_and_rhs(prepared)
    result = np.empty(2, dtype=np.float32)
    for rhs_index in range(2):
        rhs2 = M1._mesh_dot(rhs[:, rhs_index], rhs[:, rhs_index])
        threshold = np.float32(
            PUBLICATION_ATOL
            + np.float32(PUBLICATION_RTOL * np.float32(np.sqrt(rhs2)))
        )
        result[rhs_index] = np.float32(threshold * threshold)
    return result


def validate_chemistry(
    name: str, capture: DeviceCapture, prepared: PreparedFrame
) -> dict[str, object]:
    f32_arrays = {
        "x": capture.x,
        "r": capture.residual,
        "z": capture.z,
        "p": capture.p,
        "Ap": capture.ap,
        "fresh_r": capture.fresh_residual,
        "q": capture.q,
        "diagnostics": capture.diagnostics,
        "metrics": capture.metrics,
    }
    for field, array in f32_arrays.items():
        if array.dtype != np.float32 or not np.all(np.isfinite(array)):
            raise AssertionError(f"{name} {field} is malformed or nonfinite")

    global_metrics = _assert_replicated(f"{name} metrics", capture.metrics)
    global_stats = _assert_replicated(f"{name} stats", capture.stats)
    global_diagnostics = _assert_replicated(
        f"{name} diagnostics", capture.diagnostics
    )
    frozen = load_frozen_m1_full_record()
    _assert_bitwise_equal(
        f"{name} frozen metrics",
        global_metrics,
        np.asarray(frozen["metrics"], dtype=np.float32),
    )
    _assert_bitwise_equal(
        f"{name} frozen stats",
        global_stats,
        np.asarray(frozen["stats"], dtype=np.uint32),
    )
    if int(capture.status_words[0, 3]) != int(frozen["final_phase"]):
        raise AssertionError(f"{name} final phase differs from frozen M1")

    expected_ap, fresh = _fresh_residual(prepared, capture.x)
    np.testing.assert_allclose(
        capture.ap,
        expected_ap,
        rtol=5.0e-5,
        atol=2.0e-5,
        err_msg=f"{name} final Ap disagrees with Hx",
    )
    np.testing.assert_allclose(
        capture.fresh_residual,
        fresh,
        rtol=5.0e-5,
        atol=2.0e-5,
        err_msg=f"{name} exported fresh residual disagrees with b-Hx",
    )
    fresh2 = np.asarray(
        [M1._mesh_dot(fresh[:, index], fresh[:, index]) for index in range(2)],
        dtype=np.float32,
    )
    threshold2 = _independent_thresholds(prepared)
    if np.any(fresh2 > threshold2):
        raise AssertionError(f"{name} independent fresh residual exceeds tolerance")
    np.testing.assert_allclose(
        global_metrics[3:5], fresh2, rtol=5.0e-4, atol=5.0e-9
    )
    np.testing.assert_allclose(
        global_metrics[7:9], threshold2, rtol=5.0e-5, atol=1.0e-12
    )

    reconstructed_q = np.empty(N_ATOMS, dtype=np.float32)
    device_lambda = np.float32(global_metrics[0])
    for rank in range(N_ATOMS):
        reconstructed_q[rank] = np.float32(
            capture.x[rank, 0]
            - np.float32(device_lambda * capture.x[rank, 1])
        )
    np.testing.assert_allclose(
        capture.q, reconstructed_q, rtol=2.0e-6, atol=2.0e-6
    )
    neutrality = abs(float(np.sum(capture.q.astype(np.float64))))
    if neutrality > 2.0e-5:
        raise AssertionError(f"{name} independent neutrality gate failed: {neutrality}")
    gates = M1.validate_candidate(
        prepared,
        capture.q,
        float(device_lambda),
        total_charge=float(PUBLICATION_TOTAL_CHARGE),
    )
    reference = M1.solve_ordered_f32(
        prepared,
        rtol=float(PUBLICATION_RTOL),
        atol=float(PUBLICATION_ATOL),
        max_iterations=PUBLICATION_MAX_ITERATIONS,
        replace_interval=REPLACE_INTERVAL,
        total_charge=float(PUBLICATION_TOTAL_CHARGE),
    )
    np.testing.assert_allclose(
        capture.x, reference.auxiliary, rtol=5.0e-4, atol=5.0e-4
    )
    np.testing.assert_allclose(
        capture.q, reference.charges, rtol=2.0e-4, atol=2.0e-4
    )
    np.testing.assert_allclose(
        global_metrics,
        reference.metrics,
        rtol=5.0e-4,
        atol=2.0e-4,
    )
    return {
        "gates": asdict(gates),
        "independent_fresh_residual2": fresh2.tolist(),
        "independent_threshold2": threshold2.tolist(),
        "independent_neutrality_error": neutrality,
        "max_x_abs_error_vs_ordered_host": float(
            np.max(
                np.abs(
                    capture.x.astype(np.float64)
                    - reference.auxiliary.astype(np.float64)
                )
            )
        ),
        "max_q_abs_error_vs_ordered_host": float(
            np.max(
                np.abs(
                    capture.q.astype(np.float64)
                    - reference.charges.astype(np.float64)
                )
            )
        ),
        "diagnostics_sha256": _sha256_array(global_diagnostics, np.float32),
        "frozen_m1_metrics_stats_phase_bitwise": True,
    }


def _parity_arrays(capture: DeviceCapture) -> dict[str, np.ndarray]:
    return {
        "x": capture.x,
        "r": capture.residual,
        "z": capture.z,
        "p": capture.p,
        "Ap": capture.ap,
        "fresh_r": capture.fresh_residual,
        "q": capture.q,
        "diagnostics": capture.diagnostics,
        "metrics": capture.metrics,
        "stats": capture.stats,
        "status": capture.status_words,
        "p_trace": capture.p_trace,
        "ap_trace": capture.ap_trace,
        "active_trace": capture.active_trace,
    }


def _all_capture_arrays(capture: DeviceCapture) -> dict[str, np.ndarray]:
    result = dict(_parity_arrays(capture))
    result["path_audit"] = capture.path_audit
    return result


def _capture_manifest(capture: DeviceCapture) -> dict[str, dict[str, object]]:
    return {
        name: {
            "dtype": array.dtype.name,
            "shape": list(array.shape),
            "sha256": _sha256_array(array, array.dtype),
        }
        for name, array in _all_capture_arrays(capture).items()
    }


def _validate_capture_shapes(capture: DeviceCapture) -> None:
    expected = {
        "x": (np.dtype(np.float32), (N_ATOMS, 2)),
        "r": (np.dtype(np.float32), (N_ATOMS, 2)),
        "z": (np.dtype(np.float32), (N_ATOMS, 2)),
        "p": (np.dtype(np.float32), (N_ATOMS, 2)),
        "Ap": (np.dtype(np.float32), (N_ATOMS, 2)),
        "fresh_r": (np.dtype(np.float32), (N_ATOMS, 2)),
        "q": (np.dtype(np.float32), (N_ATOMS,)),
        "diagnostics": (np.dtype(np.float32), (N_ATOMS, 12)),
        "metrics": (np.dtype(np.float32), (N_ATOMS, 16)),
        "stats": (np.dtype(np.uint32), (N_ATOMS, 8)),
        "status": (np.dtype(np.uint32), (N_ATOMS, 4)),
        "path_audit": (np.dtype(np.uint32), (N_ATOMS, 5)),
        "p_trace": (
            np.dtype(np.float32),
            (N_ATOMS, MAX_GATHER_RECORDS, 2),
        ),
        "ap_trace": (
            np.dtype(np.float32),
            (N_ATOMS, MAX_GATHER_RECORDS, 2),
        ),
        "active_trace": (
            np.dtype(np.uint32),
            (N_ATOMS, MAX_GATHER_RECORDS),
        ),
    }
    for name, array in _all_capture_arrays(capture).items():
        dtype, shape = expected[name]
        if array.dtype != dtype or array.shape != shape:
            raise AssertionError(
                f"capture {name} must be {dtype.name}{shape}, "
                f"found {array.dtype.name}{array.shape}"
            )


def validate_single_capture(
    arm: str, capture: DeviceCapture, prepared: PreparedFrame
) -> dict[str, object]:
    _validate_capture_shapes(capture)
    validate_status(prepared, capture.status_words.reshape(HEIGHT, WIDTH, 4))
    validate_stats(capture.stats.reshape(HEIGHT, WIDTH, 8))
    validate_metrics(capture.metrics.reshape(HEIGHT, WIDTH, 16))
    validate_path_audit(
        arm,
        capture.path_audit.reshape(HEIGHT, WIDTH, 5),
        expected_gathers=EXPECTED_GATHERS,
    )
    iteration_traces = validate_iteration_traces(capture, prepared)
    timestamps = validate_timestamps(capture)
    chemistry = validate_chemistry(arm, capture, prepared)
    return {
        "arrays": _capture_manifest(capture),
        "chemistry": chemistry,
        "iteration_traces": iteration_traces,
        "timestamps": timestamps,
        "full_solve_cycles": capture.cycles,
    }


def validate_control_and_exact(
    control: DeviceCapture,
    exact: DeviceCapture,
    prepared: PreparedFrame,
) -> dict[str, object]:
    control_validation = validate_single_capture("control", control, prepared)
    exact_validation = validate_single_capture("exact", exact, prepared)
    control_negative_zeros = control_validation["iteration_traces"][
        "active_negative_zero_count"
    ]
    exact_negative_zeros = exact_validation["iteration_traces"][
        "active_negative_zero_count"
    ]
    for field, control_array in _parity_arrays(control).items():
        _assert_bitwise_equal(
            f"control versus exact {field}",
            control_array,
            _parity_arrays(exact)[field],
        )
    control_manifest = {
        key: value
        for key, value in control_validation["arrays"].items()
        if key != "path_audit"
    }
    exact_manifest = {
        key: value
        for key, value in exact_validation["arrays"].items()
        if key != "path_audit"
    }
    if control_manifest != exact_manifest:
        raise AssertionError("bitwise parity passed but manifests differ")
    return {
        "control_exact_bitwise_equal": True,
        "first_mismatch": None,
        "compared_arrays": list(_parity_arrays(control)),
        "active_p_negative_zero_scan": {
            "control_count": control_negative_zeros,
            "exact_count": exact_negative_zeros,
            "control_locations_rank_event_rhs": control_validation[
                "iteration_traces"
            ]["active_negative_zero_locations_rank_event_rhs"],
            "exact_locations_rank_event_rhs": exact_validation[
                "iteration_traces"
            ]["active_negative_zero_locations_rank_event_rhs"],
            "no_active_negative_zero": (
                control_negative_zeros == 0 and exact_negative_zeros == 0
            ),
            "comparison_policy": (
                "strict uint32-bitwise parity; no signed-zero canonicalization"
            ),
            "zero_sign_fallback_used": False,
        },
        "scientific_array_manifest": control_manifest,
        "control_path_audit": control_validation["arrays"]["path_audit"],
        "exact_path_audit": exact_validation["arrays"]["path_audit"],
        "control_timestamps": control_validation["timestamps"],
        "exact_timestamps": exact_validation["timestamps"],
        "chemistry": control_validation["chemistry"],
        "iteration_traces": control_validation["iteration_traces"],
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
        "REPLACE_INTERVAL": REPLACE_INTERVAL,
        "MAX_GATHER_RECORDS": MAX_GATHER_RECORDS,
    }
    for key, value in expected.items():
        if int(params[key]) != value:
            raise ValueError(
                f"compiled {key}={params[key]} does not match expected {value}"
            )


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
    waferqeq_python_root = root.parents[1] / "src" / "waferqeq"
    paths = {
        "layout_sha256": root / "layout_m3_pcg_full_solve.csl",
        "pe_sha256": root / "pe_m3_pcg_full_solve.csl",
        "abi_sha256": root / "M3_PCG_FULL_SOLVE_ABI.md",
        "runner_sha256": Path(__file__).resolve(),
        "commands_sha256": root / "commands_m3_pcg_full_solve.sh",
        "m1_reference_sha256": root / "m1_reference.py",
        "preprocess_sha256": root / "preprocess.py",
        "run_m1_sha256": root / "run_m1.py",
        "gate_b_runner_sha256": root / "run_m3_pcg_one_update.py",
        "m1_full_result_sha256": FROZEN_M1_FULL_PATH,
        "vendored_allreduce_layout_sha256": (
            root / "third_party" / "cerebras_allreduce" / "layout.csl"
        ),
        "vendored_allreduce_pe_sha256": (
            root / "third_party" / "cerebras_allreduce" / "pe.csl"
        ),
    }
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Gate C provenance sources are missing: {missing}")
    if not waferqeq_python_root.is_dir():
        raise FileNotFoundError(
            f"Gate C WaferQEq Python source tree is missing: {waferqeq_python_root}"
        )
    result = {name: _sha256_file(path) for name, path in paths.items()}
    result["waferqeq_python_tree_sha256"] = _python_tree_sha256(
        waferqeq_python_root
    )
    return result


def _compiled_tree_sha256(root: Path) -> str:
    return GATE_B._compiled_tree_sha256(root)


def _compile_parameters(path: Path) -> dict[str, object]:
    return GATE_B._compile_parameters(path)


def _runtime_artifact_hashes(path: Path) -> dict[str, str]:
    return GATE_B._runtime_artifact_hashes(path)


def _build_artifact_hashes(path: Path) -> dict[str, str]:
    return GATE_B._build_artifact_hashes(path)


def _sdk_cli_provenance(args: argparse.Namespace) -> tuple[str, str]:
    return GATE_B._sdk_cli_provenance(args)


def _run_binary(
    compile_path: Path,
    runtime_dir: Path,
    prepared: PreparedFrame,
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
    if arm not in ARM_ENTRY_POINTS:
        raise ValueError(f"unknown Gate C arm: {arm}")
    if not runtime_dir.is_dir():
        raise NotADirectoryError(runtime_dir)
    os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_path), cmaddr=None, **trace_options)
    symbols = {
        name: runner.get_id(name) for name in BASE_SYMBOLS + GATE_C_SYMBOLS
    }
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
        runner.launch(
            ARM_ENTRY_POINTS[arm],
            np.int16(PUBLICATION_MAX_ITERATIONS),
            PUBLICATION_RTOL,
            PUBLICATION_ATOL,
            PUBLICATION_TOTAL_CHARGE,
            nonblock=False,
        )

        # Completion, path identity, counts, and replicated metadata are
        # validated before any scientific payload leaves the device.
        status = _reshape(
            _copy_d2h(runner, symbols["status"], 4, np.uint32, word32, order),
            4,
            np.uint32,
        )
        validate_status(prepared, status)
        path_audit = _reshape(
            _copy_d2h(
                runner, symbols["path_audit"], 5, np.uint32, word32, order
            ),
            5,
            np.uint32,
        )
        validate_path_audit(arm, path_audit, expected_gathers=None)
        stats = _reshape(
            _copy_d2h(runner, symbols["stats"], 8, np.uint32, word32, order),
            8,
            np.uint32,
        )
        validate_stats(stats)
        validate_path_audit(
            arm, path_audit, expected_gathers=int(EXPECTED_STATS[0])
        )
        metrics = _reshape(
            _copy_d2h(
                runner, symbols["metrics"], 16, np.float32, word32, order
            ),
            16,
            np.float32,
        )
        validate_metrics(metrics)

        def read_f32(symbol: str, length: int) -> np.ndarray:
            return _copy_d2h(
                runner, symbols[symbol], length, np.float32, word32, order
            )

        raw = {
            "x": read_f32("x_local", 2),
            "r": read_f32("r_local", 2),
            "z": read_f32("z_local", 2),
            "p": read_f32("p_local", 2),
            "Ap": read_f32("ap_local", 2),
            "fresh_r": read_f32("fresh_r_local", 2),
            "q": read_f32("q_local", 1),
            "diagnostics": read_f32("diagnostics", 12),
            "p_trace": read_f32("p_trace", 2 * MAX_GATHER_RECORDS),
            "ap_trace": read_f32("ap_trace", 2 * MAX_GATHER_RECORDS),
            "active_trace": _copy_d2h(
                runner,
                symbols["active_trace"],
                MAX_GATHER_RECORDS,
                np.uint32,
                word32,
                order,
            ),
            "time": _copy_d2h(
                runner,
                symbols["time_words"],
                6,
                np.uint32,
                MemcpyDataType.MEMCPY_16BIT,
                order,
            ),
            "gather_trace": _copy_d2h(
                runner,
                symbols["gather_trace_words"],
                6 * MAX_GATHER_RECORDS,
                np.uint32,
                MemcpyDataType.MEMCPY_16BIT,
                order,
            ),
            "ref": _copy_d2h(
                runner,
                symbols["time_ref"],
                3,
                np.uint32,
                MemcpyDataType.MEMCPY_16BIT,
                order,
            ),
        }
    finally:
        runner.stop()

    def state(name: str) -> np.ndarray:
        return _reshape(raw[name], 2, np.float32).reshape(N_ATOMS, 2)

    time_words = _reshape(raw["time"], 6, np.uint16).reshape(N_ATOMS, 6)
    time_ref = _reshape(raw["ref"], 3, np.uint16).reshape(N_ATOMS, 3)
    gather_trace_words = _reshape(
        raw["gather_trace"], 6 * MAX_GATHER_RECORDS, np.uint16
    ).reshape(N_ATOMS, MAX_GATHER_RECORDS, 6)
    capture = DeviceCapture(
        x=state("x"),
        residual=state("r"),
        z=state("z"),
        p=state("p"),
        ap=state("Ap"),
        fresh_residual=state("fresh_r"),
        q=_reshape(raw["q"], 1, np.float32).reshape(N_ATOMS),
        diagnostics=_reshape(raw["diagnostics"], 12, np.float32).reshape(
            N_ATOMS, 12
        ),
        metrics=metrics.reshape(N_ATOMS, 16),
        stats=stats.reshape(N_ATOMS, 8),
        status_words=status.reshape(N_ATOMS, 4),
        path_audit=path_audit.reshape(N_ATOMS, 5),
        p_trace=_reshape(
            raw["p_trace"], 2 * MAX_GATHER_RECORDS, np.float32
        ).reshape(N_ATOMS, MAX_GATHER_RECORDS, 2),
        ap_trace=_reshape(
            raw["ap_trace"], 2 * MAX_GATHER_RECORDS, np.float32
        ).reshape(N_ATOMS, MAX_GATHER_RECORDS, 2),
        active_trace=_reshape(
            raw["active_trace"], MAX_GATHER_RECORDS, np.uint32
        ).reshape(N_ATOMS, MAX_GATHER_RECORDS),
        cycles=_whole_cycles(time_words, time_ref),
        time_words=time_words,
        gather_trace_words=gather_trace_words,
        time_ref=time_ref,
    )
    return capture


def save_capture(
    path: Path, capture: DeviceCapture, metadata: dict[str, object]
) -> str:
    payload = dict(_all_capture_arrays(capture))
    payload.update(
        {
            "time_words": capture.time_words,
            "gather_trace_words": capture.gather_trace_words,
            "time_ref": capture.time_ref,
            "cycles": np.asarray([capture.cycles], dtype=np.int64),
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
        "x",
        "r",
        "z",
        "p",
        "Ap",
        "fresh_r",
        "q",
        "diagnostics",
        "metrics",
        "stats",
        "status",
        "path_audit",
        "p_trace",
        "ap_trace",
        "active_trace",
        "time_words",
        "gather_trace_words",
        "time_ref",
        "cycles",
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
    if cycles.dtype != np.int64 or cycles.shape != (1,):
        raise AssertionError(f"invalid cycle scalar in {path}")
    capture = DeviceCapture(
        x=arrays["x"],
        residual=arrays["r"],
        z=arrays["z"],
        p=arrays["p"],
        ap=arrays["Ap"],
        fresh_residual=arrays["fresh_r"],
        q=arrays["q"],
        diagnostics=arrays["diagnostics"],
        metrics=arrays["metrics"],
        stats=arrays["stats"],
        status_words=arrays["status"],
        path_audit=arrays["path_audit"],
        p_trace=arrays["p_trace"],
        ap_trace=arrays["ap_trace"],
        active_trace=arrays["active_trace"],
        cycles=int(cycles[0]),
        time_words=arrays["time_words"],
        gather_trace_words=arrays["gather_trace_words"],
        time_ref=arrays["time_ref"],
    )
    return capture, metadata


def host_record(prepared: PreparedFrame) -> dict[str, object]:
    if prepared.source_timestep != 0:
        raise ValueError("Gate C is pinned to source timestep zero")
    reference = M1.solve_ordered_f32(
        prepared,
        rtol=float(PUBLICATION_RTOL),
        atol=float(PUBLICATION_ATOL),
        max_iterations=PUBLICATION_MAX_ITERATIONS,
        replace_interval=REPLACE_INTERVAL,
        total_charge=float(PUBLICATION_TOTAL_CHARGE),
    )
    frozen = load_frozen_m1_full_record()
    return {
        "experiment": "006_cho105_sparse_wse_m3_exact_exchange_full_solve",
        "target": "host-and-frozen-device-oracle",
        "dataset_id": DATASET_ID,
        "source_timestep": 0,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "settings": publication_settings(),
        "expected_stats": reference.stats.tolist(),
        "expected_gather_count": reference.synchronized_iterations,
        "expected_active_masks": expected_active_trace()[:EXPECTED_GATHERS].tolist(),
        "frozen_m1_full": {
            "record_sha256": _sha256_file(FROZEN_M1_FULL_PATH),
            "recorded_cycles": int(frozen["simulator_cycles"]),
            "role": "external historical anchor; not the matched control",
        },
        "status": "oracle-ready",
    }


def run_arm_child(
    args: argparse.Namespace, prepared: PreparedFrame
) -> dict[str, object]:
    validate_publication_settings(args)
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
        trace_options=trace_options,
    )
    validation = validate_single_capture(args.arm, capture, prepared)
    sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
    metadata: dict[str, object] = {
        "schema": CAPTURE_SCHEMA,
        "arm": args.arm,
        "entry_point": ARM_ENTRY_POINTS[args.arm],
        "invocation_id": invocation_id,
        "container_process_id": os.getpid(),
        "dataset_id": DATASET_ID,
        "source_timestep": 0,
        "settings": publication_settings(),
        "compile_out_json_sha256": _sha256_file(compile_path / "out.json"),
        "compiled_tree_sha256": _compiled_tree_sha256(compile_path),
        "compile_parameters": _compile_parameters(compile_path),
        "source_hashes": _source_hashes(),
        "input_hashes": _input_hashes(prepared),
        "runtime_artifacts": _runtime_artifact_hashes(runtime_dir),
        "build_artifacts": _build_artifact_hashes(runtime_dir),
        "suppress_simfab_trace": trace_options["suppress_simfab_trace"],
        "sdk_artifact_sha256": sdk_sha256,
        "sdk_artifact_path_label": sdk_label,
    }
    capture_sha256 = save_capture(capture_path, capture, metadata)
    return {
        "experiment": "006_cho105_sparse_wse_m3_full_solve_child",
        "target": "wse3-fabric-simulator",
        "arm": args.arm,
        "capture_sha256": capture_sha256,
        "validation": validation,
        "status": "capture-ready",
    }


def _replication_gate(
    arm: str, first: DeviceCapture, second: DeviceCapture
) -> dict[str, object]:
    for name, array in _all_capture_arrays(first).items():
        _assert_bitwise_equal(
            f"{arm} replication A versus B {name}",
            array,
            _all_capture_arrays(second)[name],
        )
    if first.cycles != second.cycles:
        raise AssertionError(
            f"{arm} full-solve cycles differ: {first.cycles} != {second.cycles}"
        )
    first_timing = validate_timestamps(first)
    second_timing = validate_timestamps(second)
    if (
        first_timing["per_event_envelope_cycles"]
        != second_timing["per_event_envelope_cycles"]
    ):
        raise AssertionError(f"{arm} per-event gather cycles differ")
    return {
        "array_manifests_identical": True,
        "full_solve_cycles": [first.cycles, second.cycles],
        "full_solve_cycles_identical": True,
        "per_event_gather_cycles_identical": True,
        "raw_timestamps_compared_for_equality": False,
    }


def _traffic_record() -> dict[str, object]:
    links_per_lane = 1154
    control_lanes = 11563
    replaced_lanes = EXPECTED_GATHERS * (2 * N_ATOMS)
    unchanged_lanes = control_lanes - replaced_lanes
    exact_exchange_word_hops = EXPECTED_GATHERS * 21840
    control_word_hops = control_lanes * links_per_lane
    exact_word_hops = unchanged_lanes * links_per_lane + exact_exchange_word_hops
    return {
        "counting_unit": "source-counted payload f32 word-hop",
        "vendored_allreduce_links_per_lane": links_per_lane,
        "observed_gather_p_calls": EXPECTED_GATHERS,
        "control": {
            "allreduce_lanes": control_lanes,
            "payload_word_hops": control_word_hops,
        },
        "exact": {
            "unchanged_allreduce_lanes": unchanged_lanes,
            "unchanged_allreduce_word_hops": unchanged_lanes * links_per_lane,
            "gather_p_word_hops": exact_exchange_word_hops,
            "payload_word_hops": exact_word_hops,
        },
        "saved_payload_word_hops": control_word_hops - exact_word_hops,
        "reduction_percent_control_denominator": (
            100.0 * (control_word_hops - exact_word_hops) / control_word_hops
        ),
        "model_boundary": (
            "excludes headers, control, backpressure, task overhead, and teardown"
        ),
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
    expected_ids = {
        "a_control": "pair-a-control",
        "a_exact": "pair-a-exact",
        "b_control": "pair-b-control",
        "b_exact": "pair-b-exact",
    }
    for name, item in metadata.items():
        arm = name.split("_", maxsplit=1)[1]
        if item.get("arm") != arm or item.get("entry_point") != ARM_ENTRY_POINTS[arm]:
            raise AssertionError(f"capture {name} has wrong arm or entrypoint")
        if item.get("dataset_id") != DATASET_ID or int(
            item.get("source_timestep", -1)
        ) != 0:
            raise AssertionError(f"capture {name} has wrong dataset metadata")
        if item.get("settings") != publication_settings():
            raise AssertionError(f"capture {name} has wrong solver settings")
        if item.get("invocation_id") != expected_ids[name]:
            raise AssertionError(f"capture {name} has wrong invocation ID")
        if int(item.get("container_process_id", -1)) <= 0:
            raise AssertionError(f"capture {name} has invalid process ID")
    if len({str(item["invocation_id"]) for item in metadata.values()}) != 4:
        raise AssertionError("capture invocation IDs are not unique")

    excluded = {
        "arm",
        "entry_point",
        "invocation_id",
        "container_process_id",
        "runtime_artifacts",
    }
    invariants = [
        {key: value for key, value in item.items() if key not in excluded}
        for item in metadata.values()
    ]
    if len({json.dumps(value, sort_keys=True) for value in invariants}) != 1:
        raise AssertionError("capture provenance differs across child processes")
    common = next(iter(metadata.values()))
    current_sdk = GATE_B._require_sha256(
        "sdk_artifact_sha256", sdk_artifact_sha256
    )
    current_values = {
        "compile_out_json_sha256": _sha256_file(compile_path / "out.json"),
        "compiled_tree_sha256": _compiled_tree_sha256(compile_path),
        "compile_parameters": _compile_parameters(compile_path),
        "source_hashes": _source_hashes(),
        "input_hashes": _input_hashes(prepared),
        "sdk_artifact_sha256": current_sdk,
        "sdk_artifact_path_label": sdk_artifact_path_label.strip(),
        "settings": publication_settings(),
    }
    if not current_values["sdk_artifact_path_label"]:
        raise AssertionError("SDK artifact path label is required")
    for key, value in current_values.items():
        if common.get(key) != value:
            raise AssertionError(f"aggregate-time {key} differs from child metadata")
    simconfig_hashes = {
        str(item["runtime_artifacts"]["simconfig.json_sha256"])
        for item in metadata.values()
    }
    if len(simconfig_hashes) != 1:
        raise AssertionError("simconfig differs across child processes")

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
    control_timing = validate_timestamps(control)
    exact_timing = validate_timestamps(exact)
    delta = exact.cycles - control.cycles
    record = host_record(prepared)
    record.update(
        {
            "target": "wse3-fabric-simulator",
            "pairs": {"a": pair_a, "b": pair_b},
            "measurement": {
                "control_full_solve_cycles": control.cycles,
                "exact_full_solve_cycles": exact.cycles,
                "exact_minus_control_cycles": delta,
                "exact_over_control_ratio": exact.cycles / control.cycles,
                "control_sum_gather_envelope_cycles": control_timing[
                    "sum_event_envelope_cycles"
                ],
                "exact_sum_gather_envelope_cycles": exact_timing[
                    "sum_event_envelope_cycles"
                ],
                "gate_b_predeclared_delta_cycles": EXPECTED_GATHERS * 985,
                "physical_wse3_speedup_inferred": False,
            },
            "traffic": _traffic_record(),
            "replications": {
                "pair_count": 2,
                "separate_cs_python_arm_invocations": 4,
                "invocation_ids": {
                    name: item["invocation_id"] for name, item in metadata.items()
                },
                "container_process_ids_diagnostic": {
                    name: int(item["container_process_id"])
                    for name, item in metadata.items()
                },
                "container_process_ids_required_unique": False,
                "control": control_replication,
                "exact": exact_replication,
            },
            "provenance": {
                "compiled_tree_sha256": current_values["compiled_tree_sha256"],
                "compiled_tree_hash_method": (
                    "sha256 of sorted '<file_sha256>  ./<relative_path>\\n' records"
                ),
                "compile_out_json_sha256": current_values[
                    "compile_out_json_sha256"
                ],
                "compile_parameters": current_values["compile_parameters"],
                "sources": current_values["source_hashes"],
                "inputs": current_values["input_hashes"],
                "sdk_artifact_sha256": current_sdk,
                "sdk_artifact_path_label": current_values[
                    "sdk_artifact_path_label"
                ],
                "simconfig_sha256": next(iter(simconfig_hashes)),
                "simconfig_identical_across_invocations": True,
                "capture_files": {
                    name: _sha256_file(path) for name, path in paths.items()
                },
                "runtime_artifacts": {
                    name: item["runtime_artifacts"]
                    for name, item in metadata.items()
                },
                "build_artifacts": common["build_artifacts"],
            },
            "claim_boundary": (
                "CHO105 frame 0, frozen full-solve settings, Fabric Simulator; "
                "not physical WSE-3 performance or a chemistry generalization"
            ),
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
    validate_publication_settings(args)
    output = args.output.resolve() if args.output is not None else None
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    if args.aggregate:
        if not args.name:
            raise ValueError("aggregate mode requires --name")
        paths: dict[str, Path] = {}
        for pair in ("a", "b"):
            for arm in ARM_ENTRY_POINTS:
                value = getattr(args, f"pair_{pair}_{arm}_capture")
                if value is None:
                    raise ValueError(
                        f"aggregate mode requires --pair-{pair}-{arm}-capture"
                    )
                paths[f"{pair}_{arm}"] = value.resolve()
        sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
        record = aggregate_captures(
            paths,
            prepared,
            Path(args.name).resolve(),
            sdk_artifact_path_label=sdk_label,
            sdk_artifact_sha256=sdk_sha256,
        )
    elif args.arm is not None:
        record = run_arm_child(args, prepared)
    elif args.host_only or not args.name:
        record = host_record(prepared)
        record["runtime"] = runtime_options(
            keep_simfab_trace=args.keep_simfab_trace
        )
    else:
        raise ValueError(
            "device execution requires isolated --arm captures and --aggregate"
        )
    _emit(record, output)


if __name__ == "__main__":
    main()
