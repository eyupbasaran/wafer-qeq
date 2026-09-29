#!/usr/bin/env cs_python
"""Run the matched Gate D control/split/batched full PCG solve.

Publication execution is deliberately split across nine fresh ``cs_python``
processes in the frozen balanced order C,S,B; S,B,C; B,C,S.  A child may only
create a lossless, independently validated capture.  A tenth process reloads
and distrusts all nine captures, repeats the scientific and provenance gates,
and is the only process allowed to emit a ``passed`` result.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re

import numpy as np

import m1_reference as M1
import preprocess as PREPROCESS_MODULE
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
import run_m1 as RUN_M1_MODULE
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
FROZEN_GATE_D_ABI_SHA256 = (
    "9b41f68bba47adc154b10f6d2b5bb8c8cffe89aeb3d1e4fb18f25672429ef6c3"
)
FROZEN_CHEMISTRY_PAYLOAD_SHA256 = (
    "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
)
FROZEN_SOURCE_EVIDENCE_SHA256 = (
    "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
)
FROZEN_FRAME0_SHA256 = (
    "7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2"
)
FROZEN_SDK_ARTIFACT_SHA256 = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
EXPECTED_RUNTIME_SUPPORT_ARTIFACTS = {
    "generated/MEMCPY_XY_ROUTES.elf": (
        "8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807"
    ),
    "generated/coord.elf": (
        "10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731"
    ),
    "generated/default.elf": (
        "dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079"
    ),
}
MATERIALIZATION_PASSES = ("initial", "verify")
NO_LAUNCH_LIFECYCLE = {
    "construct": 1,
    "load": 1,
    "run": 1,
    "stop": 1,
    "get_id": 0,
    "memcpy_h2d": 0,
    "memcpy_d2h": 0,
    "launch": 0,
    "capture": 0,
}
CAPTURE_SCHEMA = "waferqeq-m3-dual-rhs-batching-full-solve-capture-v1"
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
GATE_D_SYMBOLS = (
    "z_local",
    "fresh_r_local",
    "path_audit",
    "gather_trace_words",
    "p_trace",
    "ap_trace",
    "active_trace",
)
COMMON_ENTRY_POINTS = ("enable_timer", "sync", "reference_timestamps")
ARM_ENTRY_POINTS = {
    "control": "solve_control",
    "split": "solve_split",
    "batched": "solve_batched",
}
BLOCKS = ("a", "b", "c")
FROZEN_BLOCK_ORDER = {
    "a": ("control", "split", "batched"),
    "b": ("split", "batched", "control"),
    "c": ("batched", "control", "split"),
}


def _assert_imported_local_module_paths() -> None:
    """Reject same-named modules imported from outside the frozen checkout."""

    root = Path(__file__).resolve().parent
    expected = {
        "m1_reference": (M1, root / "m1_reference.py"),
        "preprocess": (PREPROCESS_MODULE, root / "preprocess.py"),
        "run_m1": (RUN_M1_MODULE, root / "run_m1.py"),
        "run_m3_pcg_one_update": (
            GATE_B,
            root / "run_m3_pcg_one_update.py",
        ),
        "run_m3_allgather": (GATE_B.EXACT, root / "run_m3_allgather.py"),
    }
    for name, (module, required_path) in expected.items():
        module_file = getattr(module, "__file__", None)
        if module_file is None:
            raise AssertionError(f"imported local module {name} has no __file__")
        observed_path = Path(module_file).resolve()
        if observed_path != required_path.resolve():
            raise AssertionError(
                f"imported local module {name} resolved outside the frozen "
                f"repository path: {observed_path} != {required_path.resolve()}"
            )


_assert_imported_local_module_paths()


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
    parser.add_argument("--name", help="compiled Gate D output directory")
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
    parser.add_argument("--verify-result", type=Path, help=argparse.SUPPRESS)
    parser.add_argument(
        "--materialize-runtime-artifacts",
        choices=MATERIALIZATION_PASSES,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--audit-materialization-evidence",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--materialization-results-root", type=Path, help=argparse.SUPPRESS
    )
    parser.add_argument("--sdk-artifact-path-label", help=argparse.SUPPRESS)
    parser.add_argument("--sdk-artifact-sha256", help=argparse.SUPPRESS)
    parser.add_argument("--pre-run-manifest-sha256", help=argparse.SUPPRESS)
    parser.add_argument("--invocation-id", help=argparse.SUPPRESS)
    for block in BLOCKS:
        for arm in ARM_ENTRY_POINTS:
            parser.add_argument(
                f"--block-{block}-{arm}-capture",
                type=Path,
                help=argparse.SUPPRESS,
            )
            parser.add_argument(
                f"--block-{block}-{arm}-runtime-dir",
                type=Path,
                help=argparse.SUPPRESS,
            )
    return parser.parse_args()


def runtime_options(*, keep_simfab_trace: bool) -> dict[str, bool]:
    return {"suppress_simfab_trace": not keep_simfab_trace}


def _f32_bits(value: float | np.floating) -> int:
    return int(np.asarray([value], dtype=np.float32).view(np.uint32)[0])


def validate_publication_settings(args: argparse.Namespace) -> None:
    """Reject any run outside the predeclared frame-zero Gate D contract."""

    if args.cmaddr is not None:
        raise ValueError("Gate D publication captures are Fabric Simulator only")
    if args.timestep != 0:
        raise ValueError("Gate D publication captures are pinned to timestep zero")
    if args.max_iterations != PUBLICATION_MAX_ITERATIONS:
        raise ValueError("Gate D max_iterations must equal 128")
    if args.replace_interval != REPLACE_INTERVAL:
        raise ValueError("Gate D replace_interval must equal 8")
    expected = (
        ("rtol", args.rtol, PUBLICATION_RTOL),
        ("atol", args.atol, PUBLICATION_ATOL),
        ("total_charge", args.total_charge, PUBLICATION_TOTAL_CHARGE),
    )
    for name, observed, required in expected:
        if not np.isfinite(observed) or _f32_bits(observed) != _f32_bits(required):
            raise ValueError(f"Gate D {name} differs from the publication setting")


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
        values = [0, gather_count, gather_count, 0, 0, 0]
    elif arm == "split":
        values = [1, gather_count, 0, gather_count, 0, 0]
    elif arm == "batched":
        values = [2, gather_count, 0, 0, gather_count, 0]
    else:
        raise ValueError(f"unknown Gate D arm: {arm}")
    return np.asarray(values, dtype=np.uint32)


def validate_path_audit(
    arm: str,
    path_audit: np.ndarray,
    *,
    expected_gathers: int | None,
) -> np.ndarray:
    observed = np.asarray(path_audit, dtype=np.uint32)
    if observed.shape != (HEIGHT, WIDTH, 6):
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
        _assert_bitwise_equal(
            f"Ap trace event {event} ordered-f32 reconstruction",
            observed_ap,
            expected_ap,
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
        "path_audit": (np.dtype(np.uint32), (N_ATOMS, 6)),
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
        capture.path_audit.reshape(HEIGHT, WIDTH, 6),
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


def validate_three_arm_parity(
    captures: dict[str, DeviceCapture], prepared: PreparedFrame
) -> dict[str, object]:
    """Repeat every single-arm gate and require strict three-arm parity."""

    if set(captures) != set(ARM_ENTRY_POINTS):
        raise ValueError("three-arm parity requires control, split, and batched")
    validations = {
        arm: validate_single_capture(arm, capture, prepared)
        for arm, capture in captures.items()
    }
    arm_pairs = (
        ("control", "split"),
        ("control", "batched"),
        ("split", "batched"),
    )
    for left_arm, right_arm in arm_pairs:
        for field, left_array in _parity_arrays(captures[left_arm]).items():
            _assert_bitwise_equal(
                f"{left_arm} versus {right_arm} {field}",
                left_array,
                _parity_arrays(captures[right_arm])[field],
            )

    manifests = {
        arm: {
            key: value
            for key, value in validation["arrays"].items()
            if key != "path_audit"
        }
        for arm, validation in validations.items()
    }
    if len({json.dumps(value, sort_keys=True) for value in manifests.values()}) != 1:
        raise AssertionError("bitwise parity passed but scientific manifests differ")

    negative_zero_counts = {
        arm: int(validation["iteration_traces"]["active_negative_zero_count"])
        for arm, validation in validations.items()
    }
    return {
        "all_pairwise_scientific_trace_bitwise_equal": True,
        "first_mismatch": None,
        "compared_arm_pairs": [list(pair) for pair in arm_pairs],
        "compared_arrays": list(_parity_arrays(captures["control"])),
        "excluded_array": "path_audit",
        "active_p_negative_zero_scan": {
            "counts": negative_zero_counts,
            "locations_rank_event_rhs": {
                arm: validation["iteration_traces"][
                    "active_negative_zero_locations_rank_event_rhs"
                ]
                for arm, validation in validations.items()
            },
            "no_active_negative_zero": all(
                count == 0 for count in negative_zero_counts.values()
            ),
            "comparison_policy": (
                "strict uint32-bitwise parity; no signed-zero canonicalization"
            ),
            "zero_sign_fallback_used": False,
        },
        "scientific_array_manifest": manifests["control"],
        "path_audits": {
            arm: validation["arrays"]["path_audit"]
            for arm, validation in validations.items()
        },
        "timestamps": {
            arm: validation["timestamps"] for arm, validation in validations.items()
        },
        "chemistry": validations["control"]["chemistry"],
        "iteration_traces": validations["control"]["iteration_traces"],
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
    dataset_files = validate_frozen_dataset_files(prepared.dataset_dir)
    starts, rhs = M1.frame0_initial_and_rhs(prepared)
    frozen = {
        "chemistry_payload_sha256": FROZEN_CHEMISTRY_PAYLOAD_SHA256,
        "source_evidence_sha256": FROZEN_SOURCE_EVIDENCE_SHA256,
        "source_frame_sha256": FROZEN_FRAME0_SHA256,
    }
    observed = {
        "chemistry_payload_sha256": prepared.trajectory.payload_sha256,
        "source_evidence_sha256": prepared.evidence.payload_sha256,
        "source_frame_sha256": prepared.source_frame_hashes[prepared.frame_index],
    }
    if observed != frozen:
        raise AssertionError(
            f"Gate D frozen input hashes differ: observed={observed}, frozen={frozen}"
        )
    on_disk = {
        "chemistry_payload_sha256": dataset_files[
            "chemistry_payload_sha256"
        ],
        "source_evidence_sha256": dataset_files["source_evidence_sha256"],
    }
    if on_disk != {
        key: observed[key] for key in on_disk
    }:
        raise AssertionError(
            "Gate D prepared input metadata differs from the re-read dataset "
            f"bytes: prepared={observed}, on_disk={on_disk}"
        )
    return {
        **observed,
        "dataset_manifest_sha256": dataset_files["manifest_sha256"],
        "diag_sha256": _sha256_array(prepared.diag, np.float32),
        "row_length_sha256": _sha256_array(prepared.row_length, np.uint32),
        "columns_sha256": _sha256_array(prepared.columns, np.uint32),
        "values_sha256": _sha256_array(prepared.values, np.float32),
        "rhs_sha256": _sha256_array(rhs, np.float32),
        "initial_x_sha256": _sha256_array(starts, np.float32),
    }


def validate_frozen_dataset_files(root: Path) -> dict[str, str]:
    """Bind mutable manifest metadata to the preregistered payload bytes."""

    dataset = root.resolve()
    manifest_path = dataset / "manifest.json"
    with manifest_path.open(encoding="utf-8") as handle:
        manifest = json.load(handle)
    evidence = manifest.get("source_evidence")
    if not isinstance(evidence, dict):
        raise AssertionError("Gate D manifest source_evidence object is missing")
    required = {
        "chemistry_payload": (
            manifest.get("payload"),
            manifest.get("payload_sha256"),
            "arrays.npz",
            FROZEN_CHEMISTRY_PAYLOAD_SHA256,
        ),
        "source_evidence": (
            evidence.get("payload"),
            evidence.get("payload_sha256"),
            "source-evidence.npz",
            FROZEN_SOURCE_EVIDENCE_SHA256,
        ),
    }
    result = {"manifest_sha256": _sha256_file(manifest_path)}
    for label, (name, declared, expected_name, expected_hash) in required.items():
        if name != expected_name or declared != expected_hash:
            raise AssertionError(
                f"Gate D frozen {label} manifest binding differs: "
                f"name={name!r}, hash={declared!r}"
            )
        payload_path = dataset / expected_name
        observed_hash = _sha256_file(payload_path)
        if observed_hash != expected_hash:
            raise AssertionError(
                f"Gate D frozen {label} bytes differ: "
                f"{observed_hash} != {expected_hash}"
            )
        result[f"{label}_sha256"] = observed_hash
    return result


def _source_hashes() -> dict[str, str]:
    _assert_imported_local_module_paths()
    root = Path(__file__).resolve().parent
    waferqeq_python_root = root.parents[1] / "src" / "waferqeq"
    paths = {
        "layout_sha256": root / "layout_m3_dual_rhs_batching.csl",
        "pe_sha256": root / "pe_m3_dual_rhs_batching.csl",
        "abi_sha256": root / "M3_DUAL_RHS_BATCHING_ABI.md",
        "runner_sha256": Path(__file__).resolve(),
        "commands_sha256": root / "commands_m3_dual_rhs_batching.sh",
        "m1_reference_sha256": root / "m1_reference.py",
        "preprocess_sha256": root / "preprocess.py",
        "run_m1_sha256": root / "run_m1.py",
        "gate_b_runner_sha256": root / "run_m3_pcg_one_update.py",
        "gate_b_exact_runner_sha256": root / "run_m3_allgather.py",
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
        raise FileNotFoundError(f"Gate D provenance sources are missing: {missing}")
    if not waferqeq_python_root.is_dir():
        raise FileNotFoundError(
            f"Gate D WaferQEq Python source tree is missing: {waferqeq_python_root}"
        )
    result = {name: _sha256_file(path) for name, path in paths.items()}
    if result["abi_sha256"] != FROZEN_GATE_D_ABI_SHA256:
        raise AssertionError(
            "Gate D ABI SHA256 differs from the preregistered digest: "
            f"{result['abi_sha256']} != {FROZEN_GATE_D_ABI_SHA256}"
        )
    result["waferqeq_python_tree_sha256"] = _python_tree_sha256(
        waferqeq_python_root
    )
    return result


def _compiled_tree_sha256(root: Path) -> str:
    return GATE_B._compiled_tree_sha256(root)


def _compiled_file_hashes(root: Path) -> dict[str, str]:
    """Snapshot every regular compiled artifact by relative path and digest."""

    resolved = root.resolve()
    if not resolved.is_dir() or resolved.is_symlink():
        raise NotADirectoryError(resolved)
    symlinks = sorted(
        path.relative_to(resolved).as_posix()
        for path in resolved.rglob("*")
        if path.is_symlink()
    )
    if symlinks:
        raise AssertionError(
            f"compiled tree contains forbidden symlinks: {symlinks}"
        )
    files = sorted(
        (path for path in resolved.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(resolved).as_posix(),
    )
    if not files:
        raise AssertionError(f"compiled tree contains no files: {resolved}")
    return {
        path.relative_to(resolved).as_posix(): _sha256_file(path)
        for path in files
    }


def _compiled_file_manifest_sha256(file_hashes: dict[str, str]) -> str:
    """Hash one immutable compiled-file snapshot using the frozen tree method."""

    manifest = "".join(
        f"{digest}  ./{relative}\n"
        for relative, digest in sorted(file_hashes.items())
    ).encode("utf-8")
    return hashlib.sha256(manifest).hexdigest()


def _compile_parameters(path: Path) -> dict[str, object]:
    return GATE_B._compile_parameters(path)


def _runtime_artifact_hashes(path: Path) -> dict[str, str]:
    return GATE_B._runtime_artifact_hashes(path)


def _sdk_runtime_class():
    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        SdkRuntime,
    )

    return SdkRuntime


def _run_no_launch_sdk_lifecycle(
    compile_path: Path,
    runtime_dir: Path,
    *,
    trace_options: dict[str, bool],
) -> dict[str, str]:
    """Start and stop the simulator without symbols, transfers, or launches."""

    if not runtime_dir.is_dir() or runtime_dir.is_symlink():
        raise NotADirectoryError(runtime_dir)
    if any(runtime_dir.iterdir()):
        raise FileExistsError(
            f"materialization runtime directory is not empty: {runtime_dir}"
        )
    previous_cwd = Path.cwd()
    os.chdir(runtime_dir)
    runner = None
    loaded = False
    try:
        runner = _sdk_runtime_class()(
            str(compile_path), cmaddr=None, **trace_options
        )
        runner.load()
        loaded = True
        runner.run()
    finally:
        try:
            if loaded and runner is not None:
                runner.stop()
        finally:
            os.chdir(previous_cwd)
    return _runtime_artifact_hashes(runtime_dir)


def materialize_runtime_support_artifacts(
    compile_path: Path,
    runtime_dir: Path,
    *,
    pass_name: str,
    trace_options: dict[str, bool],
) -> dict[str, object]:
    """Materialize or reverify the pinned SDK's lazy support executables."""

    if pass_name not in MATERIALIZATION_PASSES:
        raise ValueError(f"unknown materialization pass: {pass_name}")
    if not trace_options.get("suppress_simfab_trace", False):
        raise ValueError("materialization requires suppressed simulator tracing")
    compile_path = compile_path.resolve()
    runtime_dir = runtime_dir.resolve()
    _validate_compile_params(compile_path)
    before = _compiled_file_hashes(compile_path)
    expected_paths = set(EXPECTED_RUNTIME_SUPPORT_ARTIFACTS)
    generated_before = {
        relative for relative in before if relative.startswith("generated/")
    }
    if pass_name == "initial":
        if generated_before:
            raise AssertionError(
                "fresh compiler output unexpectedly contains generated files: "
                f"{sorted(generated_before)}"
            )
    else:
        if generated_before != expected_paths:
            raise AssertionError(
                "verification pass requires exactly the frozen SDK support "
                f"artifacts: {sorted(generated_before)} != "
                f"{sorted(expected_paths)}"
            )
        wrong_before = {
            relative: before.get(relative)
            for relative, digest in EXPECTED_RUNTIME_SUPPORT_ARTIFACTS.items()
            if before.get(relative) != digest
        }
        if wrong_before:
            raise AssertionError(
                "SDK support artifact hashes differ before verification: "
                f"{wrong_before}"
            )

    runtime_artifacts = _run_no_launch_sdk_lifecycle(
        compile_path,
        runtime_dir,
        trace_options=trace_options,
    )
    after = _compiled_file_hashes(compile_path)
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    modified = sorted(
        relative
        for relative in set(before) & set(after)
        if before[relative] != after[relative]
    )
    if pass_name == "initial":
        if set(added) != expected_paths or removed or modified:
            raise AssertionError(
                "initial SDK lifecycle changed the compiled tree outside the "
                "frozen support-artifact contract: "
                + json.dumps(
                    {
                        "added": added,
                        "removed": removed,
                        "modified": modified,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                )
            )
    elif after != before:
        raise AssertionError(
            "verification SDK lifecycle changed the materialized compiled tree: "
            + json.dumps(
                {"added": added, "removed": removed, "modified": modified},
                sort_keys=True,
                separators=(",", ":"),
            )
        )

    wrong_after = {
        relative: after.get(relative)
        for relative, digest in EXPECTED_RUNTIME_SUPPORT_ARTIFACTS.items()
        if after.get(relative) != digest
    }
    generated_after = {
        relative for relative in after if relative.startswith("generated/")
    }
    if generated_after != expected_paths or wrong_after:
        raise AssertionError(
            "materialized SDK support artifacts differ from the frozen set: "
            + json.dumps(
                {
                    "generated": sorted(generated_after),
                    "wrong_hashes": wrong_after,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
        )

    before_tree = _compiled_file_manifest_sha256(before)
    after_tree = _compiled_file_manifest_sha256(after)
    if after_tree != _compiled_tree_sha256(compile_path):
        raise AssertionError(
            "materialization snapshot disagrees with an independent compiled-tree "
            "rehash"
        )
    return {
        "experiment": (
            "006_cho105_sparse_wse_m3_dual_rhs_batching_sdk_materialization"
        ),
        "target": "wse3-fabric-simulator",
        "pass": pass_name,
        "lifecycle": dict(NO_LAUNCH_LIFECYCLE),
        "added_files": added,
        "removed_files": removed,
        "modified_files": modified,
        "support_artifacts": {
            relative: {
                "sha256": after[relative],
                "size_bytes": (compile_path / relative).stat().st_size,
            }
            for relative in sorted(expected_paths)
        },
        "compiled_file_count_before": len(before),
        "compiled_file_count_after": len(after),
        "compiled_tree_sha256_before": before_tree,
        "compiled_tree_sha256_after": after_tree,
        "runtime_artifacts": runtime_artifacts,
        "suppress_simfab_trace": trace_options["suppress_simfab_trace"],
        "timing_eligible": False,
        "status": "materialization-passed",
    }


def _read_unique_json_object(path: Path) -> tuple[dict[str, object], bytes]:
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError(f"required non-symlink JSON record is missing: {path}")
    payload = path.read_bytes()
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AssertionError(f"JSON record is not UTF-8: {path}") from exc

    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise AssertionError(f"duplicate JSON key in {path}: {key}")
            result[key] = value
        return result

    try:
        value = json.loads(text, object_pairs_hook=reject_duplicates)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"malformed JSON record: {path}") from exc
    if not isinstance(value, dict):
        raise AssertionError(f"JSON record must be an object: {path}")
    return value, payload


def _logged_materialization_record(path: Path) -> dict[str, object]:
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError(
            f"required non-symlink materialization log is missing: {path}"
        )
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise AssertionError(f"materialization log is not UTF-8: {path}") from exc
    result_lines = [line for line in lines if line.startswith("RESULT_JSON=")]
    if len(result_lines) != 1:
        raise AssertionError(
            f"materialization log must contain exactly one RESULT_JSON line: {path}"
        )
    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, item in pairs:
            if key in result:
                raise AssertionError(
                    f"duplicate RESULT_JSON key in {path}: {key}"
                )
            result[key] = item
        return result

    try:
        value = json.loads(
            result_lines[0].removeprefix("RESULT_JSON="),
            object_pairs_hook=reject_duplicates,
        )
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"materialization log RESULT_JSON is malformed: {path}"
        ) from exc
    if not isinstance(value, dict):
        raise AssertionError(
            f"materialization log RESULT_JSON must be an object: {path}"
        )
    return value


def _validate_materialization_evidence(
    compile_path: Path,
    results_root: Path,
    *,
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
) -> dict[str, object]:
    """Cross-link both setup records, live runtime files, and compiled tree."""

    compile_path = compile_path.resolve()
    results_root = results_root.resolve()
    if not results_root.is_dir() or results_root.is_symlink():
        raise NotADirectoryError(results_root)
    sdk_label = str(sdk_artifact_path_label).strip()
    sdk_digest = GATE_B._require_sha256(
        "sdk_artifact_sha256", sdk_artifact_sha256
    )
    live_files = _compiled_file_hashes(compile_path)
    live_tree = _compiled_file_manifest_sha256(live_files)
    if live_tree != _compiled_tree_sha256(compile_path):
        raise AssertionError(
            "materialization evidence live-tree snapshot disagrees with rehash"
        )
    expected_paths = set(EXPECTED_RUNTIME_SUPPORT_ARTIFACTS)
    generated_live = {
        relative
        for relative in live_files
        if relative.startswith("generated/")
    }
    wrong_live = {
        relative: live_files.get(relative)
        for relative, expected_digest in (
            EXPECTED_RUNTIME_SUPPORT_ARTIFACTS.items()
        )
        if live_files.get(relative) != expected_digest
    }
    if generated_live != expected_paths or wrong_live:
        raise AssertionError(
            "live SDK support artifacts differ from the ABI-frozen set: "
            + json.dumps(
                {
                    "generated": sorted(generated_live),
                    "wrong_hashes": wrong_live,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
        )
    expected_support_record = {
        relative: {
            "sha256": digest,
            "size_bytes": (compile_path / relative).stat().st_size,
        }
        for relative, digest in sorted(
            EXPECTED_RUNTIME_SUPPORT_ARTIFACTS.items()
        )
    }
    expected_record_keys = {
        "experiment",
        "target",
        "pass",
        "lifecycle",
        "added_files",
        "removed_files",
        "modified_files",
        "support_artifacts",
        "compiled_file_count_before",
        "compiled_file_count_after",
        "compiled_tree_sha256_before",
        "compiled_tree_sha256_after",
        "runtime_artifacts",
        "suppress_simfab_trace",
        "timing_eligible",
        "status",
        "sdk_artifact_path_label",
        "sdk_artifact_sha256",
    }
    records: dict[str, dict[str, object]] = {}
    evidence: dict[str, object] = {}
    for pass_name in MATERIALIZATION_PASSES:
        record_path = results_root / "logs" / f"materialize-{pass_name}.json"
        log_path = results_root / "logs" / f"materialize-{pass_name}.log"
        runtime_path = results_root / f"materialization-{pass_name}"
        record, record_payload = _read_unique_json_object(record_path)
        if set(record) != expected_record_keys:
            raise AssertionError(
                f"materialization {pass_name} record keys differ: "
                f"{sorted(record)} != {sorted(expected_record_keys)}"
            )
        logged = _logged_materialization_record(log_path)
        if logged != record:
            raise AssertionError(
                f"materialization {pass_name} log and JSON record disagree"
            )
        expected_runtime = _runtime_artifact_hashes(runtime_path)
        scalar_expectations = {
            "experiment": (
                "006_cho105_sparse_wse_m3_dual_rhs_batching_"
                "sdk_materialization"
            ),
            "target": "wse3-fabric-simulator",
            "pass": pass_name,
            "lifecycle": NO_LAUNCH_LIFECYCLE,
            "support_artifacts": expected_support_record,
            "runtime_artifacts": expected_runtime,
            "suppress_simfab_trace": True,
            "timing_eligible": False,
            "status": "materialization-passed",
            "sdk_artifact_path_label": sdk_label,
            "sdk_artifact_sha256": sdk_digest,
        }
        wrong_fields = {
            key: {"observed": record.get(key), "expected": expected}
            for key, expected in scalar_expectations.items()
            if record.get(key) != expected
        }
        if wrong_fields:
            raise AssertionError(
                f"materialization {pass_name} evidence fields differ: "
                + json.dumps(
                    wrong_fields, sort_keys=True, separators=(",", ":")
                )
            )
        for field in ("compiled_file_count_before", "compiled_file_count_after"):
            if type(record[field]) is not int or record[field] < 1:
                raise AssertionError(
                    f"materialization {pass_name} {field} must be a positive int"
                )
        for field in (
            "compiled_tree_sha256_before",
            "compiled_tree_sha256_after",
        ):
            GATE_B._require_sha256(
                f"materialization {pass_name} {field}", record[field]
            )
        records[pass_name] = record
        evidence[pass_name] = {
            "record_sha256": hashlib.sha256(record_payload).hexdigest(),
            "log_sha256": _sha256_file(log_path),
            "runtime_artifacts": expected_runtime,
        }

    initial = records["initial"]
    verify = records["verify"]
    if initial["added_files"] != sorted(expected_paths):
        raise AssertionError(
            "initial materialization record does not add exactly the frozen "
            "support artifacts"
        )
    if initial["removed_files"] != [] or initial["modified_files"] != []:
        raise AssertionError(
            "initial materialization record reports removed or modified files"
        )
    if (
        initial["compiled_file_count_after"]
        != initial["compiled_file_count_before"] + len(expected_paths)
    ):
        raise AssertionError(
            "initial materialization compiled-file count delta is not three"
        )
    if initial["compiled_tree_sha256_before"] == live_tree:
        raise AssertionError(
            "initial materialization before-tree unexpectedly equals final tree"
        )
    for field in ("added_files", "removed_files", "modified_files"):
        if verify[field] != []:
            raise AssertionError(
                f"verification materialization record reports nonempty {field}"
            )
    cross_pass_hashes = (
        initial["compiled_tree_sha256_after"],
        verify["compiled_tree_sha256_before"],
        verify["compiled_tree_sha256_after"],
        live_tree,
    )
    if len(set(cross_pass_hashes)) != 1:
        raise AssertionError(
            "materialization cross-pass and live compiled-tree hashes disagree: "
            f"{cross_pass_hashes}"
        )
    counts = (
        initial["compiled_file_count_after"],
        verify["compiled_file_count_before"],
        verify["compiled_file_count_after"],
        len(live_files),
    )
    if len(set(counts)) != 1:
        raise AssertionError(
            f"materialization cross-pass compiled-file counts disagree: {counts}"
        )
    return {
        "status": "materialization-evidence-passed",
        "compiled_file_count": len(live_files),
        "compiled_tree_sha256": live_tree,
        "support_artifacts": expected_support_record,
        "sdk_artifact_path_label": sdk_label,
        "sdk_artifact_sha256": sdk_digest,
        "passes": evidence,
        "timing_eligible": False,
    }


def _build_artifact_hashes(
    path: Path, pre_run_manifest_sha256: str
) -> dict[str, str]:
    """Validate and snapshot the build log, manifest, and immutable root."""

    expected_digest = GATE_B._require_sha256(
        "--pre-run-manifest-sha256", pre_run_manifest_sha256
    )
    runtime_dir = path.resolve()
    try:
        results_root = runtime_dir.parents[1]
    except IndexError as exc:
        raise AssertionError(
            f"runtime directory cannot identify a results root: {runtime_dir}"
        ) from exc
    logs = results_root / "logs"
    artifact_paths = {
        "compile.log_sha256": logs / "compile.log",
        "sdk-artifact.sha256_sha256": logs / "sdk-artifact.sha256",
        "materialize-initial.log_sha256": logs / "materialize-initial.log",
        "materialize-initial.json_sha256": logs / "materialize-initial.json",
        "materialize-verify.log_sha256": logs / "materialize-verify.log",
        "materialize-verify.json_sha256": logs / "materialize-verify.json",
        "materialization-audit.log_sha256": logs / "materialization-audit.log",
        "materialization-audit.json_sha256": logs / "materialization-audit.json",
        "materialize-initial.simconfig.json_sha256": (
            results_root / "materialization-initial" / "simconfig.json"
        ),
        "materialize-initial.sim_stats.json_sha256": (
            results_root / "materialization-initial" / "sim_stats.json"
        ),
        "materialize-initial.sim.log_sha256": (
            results_root / "materialization-initial" / "sim.log"
        ),
        "materialize-verify.simconfig.json_sha256": (
            results_root / "materialization-verify" / "simconfig.json"
        ),
        "materialize-verify.sim_stats.json_sha256": (
            results_root / "materialization-verify" / "sim_stats.json"
        ),
        "materialize-verify.sim.log_sha256": (
            results_root / "materialization-verify" / "sim.log"
        ),
        "pre_run_artifacts_manifest_sha256": (
            logs / "PRE_RUN_ARTIFACTS.sha256"
        ),
        "pre_run_artifacts_root_file_sha256": (
            logs / "PRE_RUN_ARTIFACTS.root.sha256"
        ),
    }
    missing = [str(item) for item in artifact_paths.values() if not item.is_file()]
    if missing:
        raise FileNotFoundError(f"build artifacts are missing: {missing}")
    snapshots = {
        name: artifact_path.read_bytes()
        for name, artifact_path in artifact_paths.items()
    }
    manifest_digest = hashlib.sha256(
        snapshots["pre_run_artifacts_manifest_sha256"]
    ).hexdigest()
    try:
        anchor_text = snapshots[
            "pre_run_artifacts_root_file_sha256"
        ].decode("ascii")
    except UnicodeDecodeError as exc:
        raise AssertionError("pre-run manifest root is not ASCII") from exc
    match = re.fullmatch(
        r"([0-9a-f]{64})  PRE_RUN_ARTIFACTS\.sha256\n",
        anchor_text,
    )
    if match is None:
        raise AssertionError(
            "pre-run manifest root must contain exactly one standard "
            "'<digest>  PRE_RUN_ARTIFACTS.sha256' line"
        )
    anchor_digest = match.group(1)
    if not (
        expected_digest == anchor_digest == manifest_digest
    ):
        raise AssertionError(
            "pre-run manifest digest disagreement: "
            f"cli={expected_digest}, anchor={anchor_digest}, "
            f"manifest={manifest_digest}"
        )
    result = {
        name: hashlib.sha256(payload).hexdigest()
        for name, payload in snapshots.items()
    }
    result["anchored_pre_run_manifest_sha256"] = expected_digest
    return result


def _sdk_cli_provenance(args: argparse.Namespace) -> tuple[str, str]:
    label, digest = GATE_B._sdk_cli_provenance(args)
    if digest != FROZEN_SDK_ARTIFACT_SHA256:
        raise AssertionError(
            "Gate D SDK artifact SHA256 differs from the preregistered digest: "
            f"{digest} != {FROZEN_SDK_ARTIFACT_SHA256}"
        )
    return label, digest


def _pre_run_manifest_cli_digest(args: argparse.Namespace) -> str:
    return GATE_B._require_sha256(
        "--pre-run-manifest-sha256", args.pre_run_manifest_sha256
    )


def _frozen_publication_state(
    prepared: PreparedFrame,
    compile_path: Path,
    runtime_dir: Path,
    *,
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
    pre_run_manifest_sha256: str,
) -> dict[str, object]:
    """Re-read every publication-frozen input and provenance dependency."""

    _assert_imported_local_module_paths()
    _validate_compile_params(compile_path)
    sdk_label = str(sdk_artifact_path_label).strip()
    if not sdk_label:
        raise AssertionError("SDK artifact path label is required")
    sdk_digest = GATE_B._require_sha256(
        "sdk_artifact_sha256", sdk_artifact_sha256
    )
    if sdk_digest != FROZEN_SDK_ARTIFACT_SHA256:
        raise AssertionError(
            "Gate D SDK artifact SHA256 differs from the preregistered digest: "
            f"{sdk_digest} != {FROZEN_SDK_ARTIFACT_SHA256}"
        )
    manifest_digest = GATE_B._require_sha256(
        "pre_run_manifest_sha256", pre_run_manifest_sha256
    )
    resolved_runtime_dir = runtime_dir.resolve()
    try:
        results_root = resolved_runtime_dir.parents[1]
    except IndexError as exc:
        raise AssertionError(
            "runtime directory cannot identify the Gate D results root: "
            f"{resolved_runtime_dir}"
        ) from exc
    materialization_evidence = _validate_materialization_evidence(
        compile_path,
        results_root,
        sdk_artifact_path_label=sdk_label,
        sdk_artifact_sha256=sdk_digest,
    )
    return {
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "settings": publication_settings(),
        "compile_out_json_sha256": _sha256_file(compile_path / "out.json"),
        "compiled_tree_sha256": _compiled_tree_sha256(compile_path),
        "compile_parameters": _compile_parameters(compile_path),
        "source_hashes": _source_hashes(),
        "input_hashes": _input_hashes(prepared),
        "build_artifacts": _build_artifact_hashes(
            runtime_dir, manifest_digest
        ),
        "materialization_evidence": materialization_evidence,
        "sdk_artifact_sha256": sdk_digest,
        "sdk_artifact_path_label": sdk_label,
        "pre_run_manifest_sha256": manifest_digest,
    }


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
        raise ValueError(f"unknown Gate D arm: {arm}")
    if not runtime_dir.is_dir():
        raise NotADirectoryError(runtime_dir)
    os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_path), cmaddr=None, **trace_options)
    symbols = {
        name: runner.get_id(name) for name in BASE_SYMBOLS + GATE_D_SYMBOLS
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
                runner, symbols["path_audit"], 6, np.uint32, word32, order
            ),
            6,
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
        path_audit=path_audit.reshape(N_ATOMS, 6),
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


def _decode_capture_snapshot(
    path: Path, snapshot: bytes
) -> tuple[DeviceCapture, dict[str, object]]:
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
    with np.load(io.BytesIO(snapshot), allow_pickle=False) as archive:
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


def _load_capture_snapshot(
    path: Path,
) -> tuple[DeviceCapture, dict[str, object], str]:
    """Read, hash, and decode one immutable in-memory capture snapshot."""

    resolved = path.resolve()
    snapshot = resolved.read_bytes()
    digest = hashlib.sha256(snapshot).hexdigest()
    capture, metadata = _decode_capture_snapshot(resolved, snapshot)
    return capture, metadata, digest


def load_capture(path: Path) -> tuple[DeviceCapture, dict[str, object]]:
    capture, metadata, _ = _load_capture_snapshot(path)
    return capture, metadata


def host_record(prepared: PreparedFrame) -> dict[str, object]:
    if prepared.source_timestep != 0:
        raise ValueError("Gate D is pinned to source timestep zero")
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
        "experiment": "006_cho105_sparse_wse_m3_dual_rhs_batching_full_solve",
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
    # Resolve and validate every frozen invariant before SdkRuntime is created
    # or any timed device work can begin.
    sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
    pre_run_manifest_sha256 = _pre_run_manifest_cli_digest(args)
    frozen_before_run = _frozen_publication_state(
        prepared,
        compile_path,
        runtime_dir,
        sdk_artifact_path_label=sdk_label,
        sdk_artifact_sha256=sdk_sha256,
        pre_run_manifest_sha256=pre_run_manifest_sha256,
    )
    trace_options = runtime_options(keep_simfab_trace=args.keep_simfab_trace)
    capture = _run_binary(
        compile_path,
        runtime_dir,
        prepared,
        arm=args.arm,
        trace_options=trace_options,
    )
    validation = validate_single_capture(args.arm, capture, prepared)
    runtime_artifacts = _runtime_artifact_hashes(runtime_dir)
    # Re-read the complete frozen state after validation and immediately before
    # the exclusive capture save. A capture is never written across mutation.
    frozen_after_validation = _frozen_publication_state(
        prepared,
        compile_path,
        runtime_dir,
        sdk_artifact_path_label=sdk_label,
        sdk_artifact_sha256=sdk_sha256,
        pre_run_manifest_sha256=pre_run_manifest_sha256,
    )
    if frozen_after_validation != frozen_before_run:
        differences = {
            key: {
                "before": frozen_before_run.get(key),
                "after": frozen_after_validation.get(key),
            }
            for key in sorted(
                set(frozen_before_run) | set(frozen_after_validation)
            )
            if frozen_before_run.get(key) != frozen_after_validation.get(key)
        }
        raise AssertionError(
            "Gate D frozen publication state changed during child execution: "
            + json.dumps(differences, sort_keys=True, separators=(",", ":"))
        )
    metadata: dict[str, object] = {
        "schema": CAPTURE_SCHEMA,
        "arm": args.arm,
        "entry_point": ARM_ENTRY_POINTS[args.arm],
        "invocation_id": invocation_id,
        "container_process_id": os.getpid(),
        **frozen_after_validation,
        "runtime_artifacts": runtime_artifacts,
        "suppress_simfab_trace": trace_options["suppress_simfab_trace"],
    }
    capture_sha256 = save_capture(capture_path, capture, metadata)
    return {
        "experiment": "006_cho105_sparse_wse_m3_dual_rhs_batching_child",
        "target": "wse3-fabric-simulator",
        "arm": args.arm,
        "capture_sha256": capture_sha256,
        "validation": validation,
        "status": "capture-ready",
    }


def _replication_gate(
    arm: str, captures: list[DeviceCapture]
) -> dict[str, object]:
    if len(captures) != 3:
        raise ValueError(f"{arm} replication gate requires exactly three captures")
    first = captures[0]
    timing_records = [validate_timestamps(capture) for capture in captures]
    for index, capture in enumerate(captures[1:], start=2):
        for name, array in _all_capture_arrays(first).items():
            _assert_bitwise_equal(
                f"{arm} replication 1 versus {index} {name}",
                array,
                _all_capture_arrays(capture)[name],
            )
    full_solve_cycles = [int(capture.cycles) for capture in captures]
    per_event_cycles = [
        list(record["per_event_envelope_cycles"]) for record in timing_records
    ]
    sum_gather_cycles = [
        int(record["sum_event_envelope_cycles"]) for record in timing_records
    ]
    full_identical = len(set(full_solve_cycles)) == 1
    per_event_identical = all(
        values == per_event_cycles[0] for values in per_event_cycles[1:]
    )
    sum_identical = len(set(sum_gather_cycles)) == 1
    timing_deterministic = full_identical and per_event_identical and sum_identical
    return {
        "array_manifests_identical": True,
        "replication_count": 3,
        "full_solve_cycles": full_solve_cycles,
        "sum_gather_cycles": sum_gather_cycles,
        "full_solve_cycles_identical": full_identical,
        "per_event_gather_cycles_identical": per_event_identical,
        "sum_gather_cycles_identical": sum_identical,
        "timing_deterministic": timing_deterministic,
        "timing_drift_observed": not timing_deterministic,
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
        "split": {
            "unchanged_allreduce_lanes": unchanged_lanes,
            "unchanged_allreduce_word_hops": unchanged_lanes * links_per_lane,
            "gather_p_word_hops": exact_exchange_word_hops,
            "payload_word_hops": exact_word_hops,
        },
        "batched": {
            "unchanged_allreduce_lanes": unchanged_lanes,
            "unchanged_allreduce_word_hops": unchanged_lanes * links_per_lane,
            "gather_p_word_hops": exact_exchange_word_hops,
            "payload_word_hops": exact_word_hops,
        },
        "exact_arms_payload_word_hops_identical": True,
        "saved_payload_word_hops": control_word_hops - exact_word_hops,
        "reduction_percent_control_denominator": (
            100.0 * (control_word_hops - exact_word_hops) / control_word_hops
        ),
        "model_boundary": (
            "source-counted payload-link traversals only; excludes headers, "
            "routing/control wavelets, queueing, backpressure, task activation, "
            "DSR/XDSR/SR work, completion, arithmetic, and teardown; not measured "
            "bytes, bandwidth, latency, throughput, energy, or power"
        ),
    }


def _timing_summary(values: list[int]) -> dict[str, object]:
    if len(values) != 3:
        raise ValueError("Gate D timing summaries require three values")
    ordered = sorted(int(value) for value in values)
    return {
        "individual": [int(value) for value in values],
        "median": ordered[1],
        "minimum": ordered[0],
        "maximum": ordered[2],
        "identical": ordered[0] == ordered[2],
    }


def _endpoint_record(values: dict[str, list[int]]) -> dict[str, object]:
    if set(values) != set(ARM_ENTRY_POINTS):
        raise ValueError("endpoint record requires all three Gate D arms")
    summaries = {arm: _timing_summary(items) for arm, items in values.items()}
    pair_definitions = {
        "split_minus_control": ("split", "control"),
        "batched_minus_split": ("batched", "split"),
        "batched_minus_control": ("batched", "control"),
    }
    paired_deltas = {
        name: _timing_summary(
            [
                int(left) - int(right)
                for left, right in zip(values[left_arm], values[right_arm])
            ]
        )
        for name, (left_arm, right_arm) in pair_definitions.items()
    }
    median_deltas = {
        name: int(summary["median"]) for name, summary in paired_deltas.items()
    }
    delta_bs = median_deltas["batched_minus_split"]
    delta_bc = median_deltas["batched_minus_control"]
    delta_sc = median_deltas["split_minus_control"]
    if delta_bs < 0 and delta_bc < 0:
        outcome = "batching_improves_and_batched_beats_control"
    elif delta_bs < 0 and delta_bc == 0:
        outcome = "batching_improves_and_batched_matches_control"
    elif delta_bs < 0:
        outcome = "batching_helps_exact_deficit_remains"
    elif delta_bs == 0:
        outcome = "batching_hypothesis_unsupported_equal_to_split"
    else:
        outcome = "batching_hypothesis_reversed"
    result: dict[str, object] = {
        "arms": summaries,
        "paired_delta_cycles": paired_deltas,
        "median_deltas": median_deltas,
        "predeclared_conditions": {
            "batched_faster_than_split": delta_bs < 0,
            "batched_equal_to_split": delta_bs == 0,
            "batched_reaches_or_beats_control": delta_bc <= 0,
            "batched_equal_to_control": delta_bc == 0,
        },
        "predeclared_outcome": outcome,
    }
    if delta_sc > 0:
        result["recovered_fraction_split_control_denominator"] = (
            -delta_bs / delta_sc
        )
    return result


def aggregate_captures(
    paths: dict[str, Path],
    prepared: PreparedFrame,
    compile_path: Path,
    *,
    runtime_paths: dict[str, Path],
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
    pre_run_manifest_sha256: str,
) -> dict[str, object]:
    required = {
        f"{block}_{arm}" for block in BLOCKS for arm in ARM_ENTRY_POINTS
    }
    if set(paths) != required:
        raise ValueError(f"aggregate capture keys must be {sorted(required)}")
    if set(runtime_paths) != required:
        raise ValueError(
            f"aggregate runtime directory keys must be {sorted(required)}"
        )
    resolved_paths = {name: path.resolve() for name, path in paths.items()}
    resolved_runtime_paths = {
        name: path.resolve() for name, path in runtime_paths.items()
    }
    for name, runtime_dir in resolved_runtime_paths.items():
        if not runtime_dir.is_dir():
            raise NotADirectoryError(runtime_dir)
        block, arm = name.split("_", maxsplit=1)
        if (
            runtime_dir.name != arm
            or runtime_dir.parent.name != f"block-{block}"
        ):
            raise AssertionError(
                f"runtime directory {name} is not the frozen block/arm path: "
                f"{runtime_dir}"
            )
    results_roots = {
        runtime_dir.parents[1] for runtime_dir in resolved_runtime_paths.values()
    }
    if len(results_roots) != 1:
        raise AssertionError("aggregate runtime directories do not share one root")

    current_manifest_digest = GATE_B._require_sha256(
        "pre_run_manifest_sha256", pre_run_manifest_sha256
    )
    representative_runtime = resolved_runtime_paths[sorted(required)[0]]
    frozen_at_start = _frozen_publication_state(
        prepared,
        compile_path,
        representative_runtime,
        sdk_artifact_path_label=sdk_artifact_path_label,
        sdk_artifact_sha256=sdk_artifact_sha256,
        pre_run_manifest_sha256=current_manifest_digest,
    )
    build_artifacts_at_start = {
        name: _build_artifact_hashes(
            runtime_dir, current_manifest_digest
        )
        for name, runtime_dir in resolved_runtime_paths.items()
    }
    if len(
        {
            json.dumps(value, sort_keys=True)
            for value in build_artifacts_at_start.values()
        }
    ) != 1:
        raise AssertionError("build artifacts differ across runtime directories")
    runtime_artifacts_at_start = {
        name: _runtime_artifact_hashes(runtime_dir)
        for name, runtime_dir in resolved_runtime_paths.items()
    }

    # Each NPZ is read once into bytes. Decoding and the recorded digest both
    # derive from that exact immutable snapshot, never from separate path reads.
    loaded = {
        name: _load_capture_snapshot(path)
        for name, path in resolved_paths.items()
    }
    captures = {name: item[0] for name, item in loaded.items()}
    metadata = {name: item[1] for name, item in loaded.items()}
    capture_snapshot_hashes = {name: item[2] for name, item in loaded.items()}
    expected_ids = {
        f"{block}_{arm}": f"block-{block}-{arm}"
        for block in BLOCKS
        for arm in ARM_ENTRY_POINTS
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
    if len({str(item["invocation_id"]) for item in metadata.values()}) != 9:
        raise AssertionError("capture invocation IDs are not unique")
    for name, item in metadata.items():
        if item.get("runtime_artifacts") != runtime_artifacts_at_start[name]:
            raise AssertionError(
                f"capture {name} runtime artifacts differ from the actual files"
            )
        if item.get("build_artifacts") != build_artifacts_at_start[name]:
            raise AssertionError(
                f"capture {name} build artifacts differ from the anchored files"
            )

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
    for key, value in frozen_at_start.items():
        if common.get(key) != value:
            raise AssertionError(f"aggregate-time {key} differs from child metadata")
    simconfig_hashes = {
        str(item["simconfig.json_sha256"])
        for item in runtime_artifacts_at_start.values()
    }
    if len(simconfig_hashes) != 1:
        raise AssertionError("simconfig differs across child processes")

    block_parity = {
        block: validate_three_arm_parity(
            {
                arm: captures[f"{block}_{arm}"]
                for arm in ARM_ENTRY_POINTS
            },
            prepared,
        )
        for block in BLOCKS
    }
    replications = {
        arm: _replication_gate(
            arm, [captures[f"{block}_{arm}"] for block in BLOCKS]
        )
        for arm in ARM_ENTRY_POINTS
    }
    timings = {
        arm: [
            validate_timestamps(captures[f"{block}_{arm}"])
            for block in BLOCKS
        ]
        for arm in ARM_ENTRY_POINTS
    }
    full_solve_endpoint = _endpoint_record(
        {
            arm: [captures[f"{block}_{arm}"].cycles for block in BLOCKS]
            for arm in ARM_ENTRY_POINTS
        }
    )
    gather_sum_endpoint = _endpoint_record(
        {
            arm: [
                int(timing["sum_event_envelope_cycles"])
                for timing in arm_timings
            ]
            for arm, arm_timings in timings.items()
        }
    )
    timing_deterministic = all(
        bool(replication["timing_deterministic"])
        for replication in replications.values()
    )
    if not timing_deterministic:
        for endpoint in (full_solve_endpoint, gather_sum_endpoint):
            endpoint.pop("predeclared_conditions", None)
            endpoint.pop("predeclared_outcome", None)
            endpoint.pop("recovered_fraction_split_control_denominator", None)
            endpoint["interpretation_suppressed_due_to_timing_drift"] = True
    record = host_record(prepared)
    record.update(
        {
            "target": "wse3-fabric-simulator",
            "blocks": block_parity,
            "measurement": {
                "full_solve_cycles": full_solve_endpoint,
                "sum_gather_envelope_cycles": gather_sum_endpoint,
                "recovered_fraction_policy": (
                    "reported per endpoint only when paired-median "
                    "split-minus-control is positive"
                ),
                "performance_interpreted": timing_deterministic,
                "timing_status": (
                    "deterministic" if timing_deterministic else "inconclusive"
                ),
                "physical_wse3_speedup_inferred": False,
            },
            "traffic": _traffic_record(),
            "replications": {
                "block_count": 3,
                "replications_per_arm": 3,
                "separate_cs_python_arm_invocations": 9,
                "frozen_balanced_order": {
                    block: list(order) for block, order in FROZEN_BLOCK_ORDER.items()
                },
                "invocation_ids": {
                    name: item["invocation_id"] for name, item in metadata.items()
                },
                "container_process_ids_diagnostic": {
                    name: int(item["container_process_id"])
                    for name, item in metadata.items()
                },
                "container_process_ids_required_unique": False,
                "arms": replications,
            },
            "provenance": {
                "compiled_tree_sha256": frozen_at_start[
                    "compiled_tree_sha256"
                ],
                "compiled_tree_hash_method": (
                    "sha256 of sorted '<file_sha256>  ./<relative_path>\\n' records"
                ),
                "compile_out_json_sha256": frozen_at_start[
                    "compile_out_json_sha256"
                ],
                "compile_parameters": frozen_at_start["compile_parameters"],
                "sources": frozen_at_start["source_hashes"],
                "inputs": frozen_at_start["input_hashes"],
                "sdk_artifact_sha256": frozen_at_start[
                    "sdk_artifact_sha256"
                ],
                "sdk_artifact_path_label": frozen_at_start[
                    "sdk_artifact_path_label"
                ],
                "pre_run_manifest_sha256": frozen_at_start[
                    "pre_run_manifest_sha256"
                ],
                "simconfig_sha256": next(iter(simconfig_hashes)),
                "simconfig_identical_across_invocations": True,
                "capture_files": capture_snapshot_hashes,
                "capture_hashes_derive_from_decoded_snapshots": True,
                "runtime_artifacts": runtime_artifacts_at_start,
                "build_artifacts": frozen_at_start["build_artifacts"],
            },
            "claim_boundary": (
                "For finite CHO105 frame-zero data, frozen full-solve settings, "
                "and one fixed 15x7 WSE-3 Fabric Simulator image, Gate D compares "
                "split 15+15-word with batched 30-word vertical exact transfers "
                "while preserving audited scientific output, planar placement, "
                "payload address and word order, static routes, 20 dependent "
                "stages, and source-counted payload word-hops. Any cycle effect "
                "belongs to the complete DSD-transfer-batching package, not a pure "
                "task, header, DSR, or bandwidth coefficient. This is not physical "
                "WSE-3 latency, throughput, energy, or power; trajectory or scaling "
                "evidence; or a result for another frame, chemistry system, size, "
                "rectangle, tolerance, or arbitrary-bit ADD input."
            ),
            "correctness_and_provenance_status": "passed",
            "status": "passed" if timing_deterministic else "inconclusive",
        }
    )

    # Close every path-based TOCTOU window after all scientific validation and
    # result construction. The record above contains only start snapshots that
    # have now been proven identical to these final path reads.
    capture_hashes_at_end = {
        name: _sha256_file(path) for name, path in resolved_paths.items()
    }
    if capture_hashes_at_end != capture_snapshot_hashes:
        raise AssertionError("a capture file changed during aggregation")
    runtime_artifacts_at_end = {
        name: _runtime_artifact_hashes(runtime_dir)
        for name, runtime_dir in resolved_runtime_paths.items()
    }
    if runtime_artifacts_at_end != runtime_artifacts_at_start:
        raise AssertionError("simulator runtime artifacts changed during aggregation")
    build_artifacts_at_end = {
        name: _build_artifact_hashes(
            runtime_dir, current_manifest_digest
        )
        for name, runtime_dir in resolved_runtime_paths.items()
    }
    if build_artifacts_at_end != build_artifacts_at_start:
        raise AssertionError("anchored build artifacts changed during aggregation")
    frozen_at_end = _frozen_publication_state(
        prepared,
        compile_path,
        representative_runtime,
        sdk_artifact_path_label=sdk_artifact_path_label,
        sdk_artifact_sha256=sdk_artifact_sha256,
        pre_run_manifest_sha256=current_manifest_digest,
    )
    if frozen_at_end != frozen_at_start:
        raise AssertionError("frozen publication state changed during aggregation")
    return record


def _cohort_cli_paths(
    args: argparse.Namespace,
) -> tuple[dict[str, Path], dict[str, Path]]:
    captures: dict[str, Path] = {}
    runtime_dirs: dict[str, Path] = {}
    for block in BLOCKS:
        for arm in ARM_ENTRY_POINTS:
            key = f"{block}_{arm}"
            capture = getattr(args, f"block_{block}_{arm}_capture")
            runtime_dir = getattr(args, f"block_{block}_{arm}_runtime_dir")
            if capture is None:
                raise ValueError(
                    f"aggregate mode requires --block-{block}-{arm}-capture"
                )
            if runtime_dir is None:
                raise ValueError(
                    "aggregate mode requires "
                    f"--block-{block}-{arm}-runtime-dir"
                )
            captures[key] = capture.resolve()
            runtime_dirs[key] = runtime_dir.resolve()
    return captures, runtime_dirs


def _pretty_result_bytes(record: dict[str, object]) -> bytes:
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")


def verify_existing_result(
    result_path: Path,
    paths: dict[str, Path],
    prepared: PreparedFrame,
    compile_path: Path,
    *,
    runtime_paths: dict[str, Path],
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
    pre_run_manifest_sha256: str,
) -> dict[str, object]:
    """Regenerate the aggregate and require byte-exact existing JSON output."""

    resolved_result = result_path.resolve()
    existing_snapshot = resolved_result.read_bytes()
    existing_digest = hashlib.sha256(existing_snapshot).hexdigest()
    regenerated = aggregate_captures(
        paths,
        prepared,
        compile_path,
        runtime_paths=runtime_paths,
        sdk_artifact_path_label=sdk_artifact_path_label,
        sdk_artifact_sha256=sdk_artifact_sha256,
        pre_run_manifest_sha256=pre_run_manifest_sha256,
    )
    expected_bytes = _pretty_result_bytes(regenerated)
    if existing_snapshot != expected_bytes:
        raise AssertionError(
            "existing aggregate result is not byte-exactly equal to the "
            "independently regenerated result"
        )
    if _sha256_file(resolved_result) != existing_digest:
        raise AssertionError("existing aggregate result changed during verification")
    return {
        "experiment": (
            "006_cho105_sparse_wse_m3_dual_rhs_batching_result_verification"
        ),
        "target": "wse3-fabric-simulator",
        "verified_result_sha256": existing_digest,
        "comparison": "byte-exact regenerated aggregate JSON",
        "status": "verification-passed",
    }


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
    if args.aggregate and args.verify_result is not None:
        raise ValueError("--aggregate and --verify-result are mutually exclusive")
    if args.verify_result is not None and output is not None:
        raise ValueError("--verify-result does not accept --output")
    if args.audit_materialization_evidence:
        conflicts = (
            args.materialize_runtime_artifacts is not None
            or args.aggregate
            or args.verify_result is not None
            or args.arm is not None
            or args.host_only
            or args.capture is not None
            or args.invocation_id is not None
            or args.runtime_dir is not None
        )
        if conflicts:
            raise ValueError(
                "materialization evidence audit is mutually exclusive with all "
                "run, capture, aggregate, and verification modes"
            )
        if (
            not args.name
            or args.materialization_results_root is None
            or output is None
        ):
            raise ValueError(
                "materialization evidence audit requires --name, "
                "--materialization-results-root, and --output"
            )
        sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
        evidence = _validate_materialization_evidence(
            Path(args.name),
            args.materialization_results_root,
            sdk_artifact_path_label=sdk_label,
            sdk_artifact_sha256=sdk_sha256,
        )
        record = {
            "experiment": (
                "006_cho105_sparse_wse_m3_dual_rhs_batching_"
                "materialization_evidence_audit"
            ),
            "target": "wse3-fabric-simulator",
            **evidence,
        }
        _emit(record, output)
        return
    if args.materialize_runtime_artifacts is not None:
        conflicts = (
            args.audit_materialization_evidence
            or args.aggregate
            or args.verify_result is not None
            or args.arm is not None
            or args.host_only
            or args.capture is not None
            or args.invocation_id is not None
            or args.materialization_results_root is not None
        )
        if conflicts:
            raise ValueError(
                "runtime materialization is mutually exclusive with all run, "
                "capture, aggregate, and verification modes"
            )
        if not args.name or args.runtime_dir is None or output is None:
            raise ValueError(
                "runtime materialization requires --name, --runtime-dir, and "
                "--output"
            )
        sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
        record = materialize_runtime_support_artifacts(
            Path(args.name),
            args.runtime_dir,
            pass_name=args.materialize_runtime_artifacts,
            trace_options=runtime_options(
                keep_simfab_trace=args.keep_simfab_trace
            ),
        )
        record["sdk_artifact_path_label"] = sdk_label
        record["sdk_artifact_sha256"] = sdk_sha256
        _emit(record, output)
        return
    if args.materialization_results_root is not None:
        raise ValueError(
            "--materialization-results-root requires "
            "--audit-materialization-evidence"
        )
    validate_frozen_dataset_files(args.dataset_dir)
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    if args.aggregate or args.verify_result is not None:
        if not args.name:
            raise ValueError("aggregate/verify mode requires --name")
        paths, runtime_paths = _cohort_cli_paths(args)
        sdk_label, sdk_sha256 = _sdk_cli_provenance(args)
        pre_run_manifest_sha256 = _pre_run_manifest_cli_digest(args)
        aggregate_kwargs = {
            "runtime_paths": runtime_paths,
            "sdk_artifact_path_label": sdk_label,
            "sdk_artifact_sha256": sdk_sha256,
            "pre_run_manifest_sha256": pre_run_manifest_sha256,
        }
        if args.aggregate:
            record = aggregate_captures(
                paths,
                prepared,
                Path(args.name).resolve(),
                **aggregate_kwargs,
            )
        else:
            record = verify_existing_result(
                args.verify_result,
                paths,
                prepared,
                Path(args.name).resolve(),
                **aggregate_kwargs,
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
