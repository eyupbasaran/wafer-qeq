#!/usr/bin/env cs_python
"""Replay the exact CHO105 trajectory through one loaded M1 WSE program.

The program and the preceding auxiliary solutions remain resident.  The host
streams each frame's sparse coefficients and right-hand sides before launching
the next solve.  Solver timestamps deliberately exclude host/device copies and
host-computed predictors.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from m1_reference import _mesh_dot, _spmv, validate_candidate
from m2_host_sizing import ARMS, select_initial, solve_with_initial
from preprocess import (
    DATASET_ID,
    FRAME_COUNT,
    HEIGHT,
    MAX_DEGREE,
    N_ATOMS,
    WIDTH,
    PreparedFrame,
    default_dataset_dir,
    prepare_frame,
)
from run_m1 import (
    _copy_d2h,
    _copy_h2d,
    _reshape,
    _validate_device_statuses,
    timing_envelope,
)

DEFAULT_SETTINGS: dict[str, float | int] = {
    "rtol": 2.0e-6,
    "atol": 1.0e-7,
    "max_iterations": 128,
    "replace_interval": 8,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True, help="compiled M1 output")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument(
        "--last-frame",
        type=int,
        default=FRAME_COUNT - 1,
        help="replay the consecutive prefix 0..LAST_FRAME",
    )
    parser.add_argument("--rtol", type=float, default=DEFAULT_SETTINGS["rtol"])
    parser.add_argument("--atol", type=float, default=DEFAULT_SETTINGS["atol"])
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=DEFAULT_SETTINGS["max_iterations"],
    )
    parser.add_argument(
        "--replace-interval",
        type=int,
        default=DEFAULT_SETTINGS["replace_interval"],
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="optional new path for the pretty machine-readable result",
    )
    parser.add_argument(
        "--keep-simfab-trace",
        action="store_true",
        help=(
            "retain the very large instruction trace; suppressed by default for "
            "trajectory runs"
        ),
    )
    return parser.parse_args()


def _settings(args: argparse.Namespace) -> dict[str, float | int]:
    result: dict[str, float | int] = {
        "rtol": args.rtol,
        "atol": args.atol,
        "max_iterations": args.max_iterations,
        "replace_interval": args.replace_interval,
    }
    rtol = np.float32(args.rtol)
    atol = np.float32(args.atol)
    if (
        not np.isfinite(rtol)
        or not np.isfinite(atol)
        or rtol < 0.0
        or atol < 0.0
        or (rtol == 0.0 and atol == 0.0)
    ):
        raise ValueError("tolerances are invalid after f32 conversion")
    if args.max_iterations <= 0 or args.max_iterations > 32767:
        raise ValueError("max_iterations must be in [1,32767]")
    if args.replace_interval <= 0:
        raise ValueError("replace_interval must be positive")
    if not 0 <= args.last_frame < FRAME_COUNT:
        raise ValueError(f"last_frame must be in [0,{FRAME_COUNT - 1}]")
    return result


def _sha256_array(array: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(array)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def _threshold2(
    rhs: np.ndarray, *, rtol: float, atol: float
) -> np.ndarray:
    result = np.empty(2, dtype=np.float32)
    for column in range(2):
        rhs2 = _mesh_dot(rhs[:, column], rhs[:, column])
        threshold = np.float32(
            np.float32(atol)
            + np.float32(np.float32(rtol) * np.float32(np.sqrt(rhs2)))
        )
        result[column] = np.float32(threshold * threshold)
    return result


def _fresh_residual2(prepared: PreparedFrame, x: np.ndarray) -> np.ndarray:
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32)
    ax = _spmv(prepared, x)
    residual = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            residual[rank, column] = np.float32(
                rhs[rank, column] - ax[rank, column]
            )
    return np.asarray(
        [_mesh_dot(residual[:, column], residual[:, column]) for column in range(2)],
        dtype=np.float32,
    )


def _initial_residual2(prepared: PreparedFrame, initial: np.ndarray) -> list[float]:
    return [float(value) for value in _fresh_residual2(prepared, initial)]


def _assert_initial_bits(observed: np.ndarray, expected: np.ndarray) -> None:
    observed_bits = np.ascontiguousarray(observed, dtype=np.float32).view(np.uint32)
    expected_bits = np.ascontiguousarray(expected, dtype=np.float32).view(np.uint32)
    np.testing.assert_array_equal(observed_bits, expected_bits)


def _validate_topology(prepared_frames: tuple[PreparedFrame, ...]) -> None:
    first = prepared_frames[0]
    for frame in prepared_frames[1:]:
        if not np.array_equal(frame.row_length, first.row_length):
            raise AssertionError("fixed-union row lengths differ between frames")
        if not np.array_equal(frame.columns, first.columns):
            raise AssertionError("fixed-union column slots differ between frames")
        if frame.union_edge_count != first.union_edge_count:
            raise AssertionError("fixed-union edge count differs between frames")


def _validate_solution(
    prepared: PreparedFrame,
    initial: np.ndarray,
    x: np.ndarray,
    q: np.ndarray,
    stats: np.ndarray,
    metrics: np.ndarray,
    settings: dict[str, float | int],
) -> dict[str, Any]:
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(q)):
        raise AssertionError("device returned a nonfinite auxiliary or charge vector")
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32)
    fresh2 = _fresh_residual2(prepared, x)
    requested_threshold2 = _threshold2(
        rhs,
        rtol=float(settings["rtol"]),
        atol=float(settings["atol"]),
    )
    if np.any(fresh2 > requested_threshold2):
        raise AssertionError("independent fresh residual exceeds requested tolerance")
    np.testing.assert_allclose(
        metrics[3:5], fresh2, rtol=5.0e-4, atol=2.0e-9
    )
    np.testing.assert_allclose(
        metrics[7:9], requested_threshold2, rtol=5.0e-5, atol=1.0e-12
    )

    device_lambda = np.float32(metrics[0])
    reconstructed = np.empty(N_ATOMS, dtype=np.float32)
    for rank in range(N_ATOMS):
        reconstructed[rank] = np.float32(
            x[rank, 0] - np.float32(device_lambda * x[rank, 1])
        )
    np.testing.assert_allclose(q, reconstructed, rtol=2.0e-6, atol=2.0e-6)
    total_charge = float(
        prepared.trajectory.frames[prepared.frame_index].problem.total_charge
    )
    neutrality = abs(float(np.sum(q.astype(np.float64))) - total_charge)
    if neutrality > 2.0e-5:
        raise AssertionError(f"independent neutrality gate failed: {neutrality}")
    gates = validate_candidate(
        prepared,
        q,
        float(device_lambda),
        total_charge=total_charge,
    )

    reference = solve_with_initial(prepared, initial, settings=settings)
    np.testing.assert_allclose(
        x, reference.auxiliary, rtol=5.0e-4, atol=5.0e-4
    )
    np.testing.assert_allclose(
        q, reference.charges, rtol=2.0e-4, atol=2.0e-4
    )
    return {
        "stats": [int(value) for value in stats],
        "metrics": [float(value) for value in metrics],
        "independent_fresh_residual2": [float(value) for value in fresh2],
        "independent_threshold2": [float(value) for value in requested_threshold2],
        "independent_neutrality_error": neutrality,
        "gates": asdict(gates),
        "ordered_host_synchronized_updates": int(
            reference.synchronized_iterations
        ),
        "ordered_host_rhs_updates": [int(value) for value in reference.iterations],
        "max_charge_abs_error_vs_ordered_host": float(
            np.max(
                np.abs(q.astype(np.float64) - reference.charges.astype(np.float64))
            )
        ),
    }


def _aggregate(frames: list[dict[str, Any]]) -> dict[str, Any]:
    gate_names = frames[0]["validation"]["gates"].keys()
    return {
        "frame_count": len(frames),
        "simulator_cycles_sum": sum(frame["simulator_cycles"] for frame in frames),
        "synchronized_updates_sum": sum(
            frame["validation"]["stats"][0] for frame in frames
        ),
        "rhs_updates_sum": [
            sum(frame["validation"]["stats"][1 + column] for frame in frames)
            for column in range(2)
        ],
        "rhs_refreshes_sum": [
            sum(frame["validation"]["stats"][6 + column] for frame in frames)
            for column in range(2)
        ],
        "max_gate_metrics": {
            name: max(frame["validation"]["gates"][name] for frame in frames)
            for name in gate_names
        },
        "x_sequence_sha256": hashlib.sha256(
            "".join(frame["x_sha256"] for frame in frames).encode("ascii")
        ).hexdigest(),
        "q_sequence_sha256": hashlib.sha256(
            "".join(frame["q_sha256"] for frame in frames).encode("ascii")
        ).hexdigest(),
    }


def _validate_compile(compile_path: Path, replace_interval: int) -> dict[str, Any]:
    with (compile_path / "out.json").open(encoding="utf-8") as handle:
        output = json.load(handle)
    params = output["params"]
    expected = {
        "width": WIDTH,
        "height": HEIGHT,
        "N": N_ATOMS,
        "MAX_DEGREE": MAX_DEGREE,
        "REPLACE_INTERVAL": replace_interval,
    }
    for key, value in expected.items():
        if int(params[key]) != value:
            raise ValueError(
                f"compiled {key}={params[key]} does not match requested {value}"
            )
    return {key: int(params[key]) for key in expected}


def run_device(args: argparse.Namespace) -> dict[str, Any]:
    settings = _settings(args)
    prepared_frames = tuple(
        prepare_frame(args.dataset_dir, timestep=timestep)
        for timestep in range(args.last_frame + 1)
    )
    _validate_topology(prepared_frames)
    compile_path = Path(args.name).resolve()
    compile_params = _validate_compile(
        compile_path, int(settings["replace_interval"])
    )

    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    runner = SdkRuntime(
        str(compile_path),
        cmaddr=args.cmaddr,
        suppress_simfab_trace=not args.keep_simfab_trace,
    )
    symbol_names = (
        "diag",
        "row_length",
        "columns",
        "values",
        "rhs_local",
        "x_local",
        "q_local",
        "metrics",
        "stats",
        "status",
        "time_words",
        "time_ref",
    )
    symbols = {name: runner.get_id(name) for name in symbol_names}
    order = MemcpyOrder.COL_MAJOR
    word32 = MemcpyDataType.MEMCPY_32BIT
    history: list[np.ndarray] = []
    records: list[dict[str, Any]] = []

    runner.load()
    runner.run()
    try:
        first = prepared_frames[0]
        _copy_h2d(runner, symbols["row_length"], first.row_length, 1, word32, order)
        _copy_h2d(
            runner, symbols["columns"], first.columns, MAX_DEGREE, word32, order
        )
        runner.launch("enable_timer", nonblock=False)

        for prepared in prepared_frames:
            initial, initial_provenance = select_initial(
                args.arm, prepared, history
            )
            rhs = prepared.expected_rhs.reshape(HEIGHT, WIDTH, 2).astype(np.float32)
            _copy_h2d(runner, symbols["diag"], prepared.diag, 1, word32, order)
            _copy_h2d(
                runner, symbols["values"], prepared.values, MAX_DEGREE, word32, order
            )
            _copy_h2d(runner, symbols["rhs_local"], rhs, 2, word32, order)

            retained_previous = args.arm == "previous" and bool(history)
            if not retained_previous:
                _copy_h2d(
                    runner,
                    symbols["x_local"],
                    initial.reshape(HEIGHT, WIDTH, 2),
                    2,
                    word32,
                    order,
                )
            observed_initial_raw = _copy_d2h(
                runner, symbols["x_local"], 2, np.float32, word32, order
            )
            observed_initial = _reshape(
                observed_initial_raw, 2, np.float32
            ).reshape(N_ATOMS, 2)
            _assert_initial_bits(observed_initial, initial)

            runner.launch("sync", nonblock=False)
            runner.launch("reference_timestamps", nonblock=False)
            runner.launch(
                "solve",
                np.int16(settings["max_iterations"]),
                np.float32(settings["rtol"]),
                np.float32(settings["atol"]),
                np.float32(
                    prepared.trajectory.frames[
                        prepared.frame_index
                    ].problem.total_charge
                ),
                nonblock=False,
            )

            status_raw = _copy_d2h(
                runner, symbols["status"], 4, np.uint32, word32, order
            )
            stats_raw = _copy_d2h(
                runner, symbols["stats"], 8, np.uint32, word32, order
            )
            metrics_raw = _copy_d2h(
                runner, symbols["metrics"], 16, np.float32, word32, order
            )
            status = _reshape(status_raw, 4, np.uint32)
            stats_grid = _reshape(stats_raw, 8, np.uint32)
            metrics_grid = _reshape(metrics_raw, 16, np.float32)
            stats, metrics = _validate_device_statuses(
                prepared,
                status,
                stats_grid,
                expected_completion=2,
                metrics=metrics_grid,
            )

            x_raw = _copy_d2h(
                runner, symbols["x_local"], 2, np.float32, word32, order
            )
            q_raw = _copy_d2h(
                runner, symbols["q_local"], 1, np.float32, word32, order
            )
            time_raw = _copy_d2h(
                runner,
                symbols["time_words"],
                6,
                np.uint32,
                MemcpyDataType.MEMCPY_16BIT,
                order,
            )
            ref_raw = _copy_d2h(
                runner,
                symbols["time_ref"],
                3,
                np.uint32,
                MemcpyDataType.MEMCPY_16BIT,
                order,
            )
            x = _reshape(x_raw, 2, np.float32).reshape(N_ATOMS, 2)
            q = _reshape(q_raw, 1, np.float32).reshape(N_ATOMS)
            time_words = _reshape(time_raw, 6, np.uint16)
            time_ref = _reshape(ref_raw, 3, np.uint16)
            cycles = timing_envelope(time_words, time_ref)
            if cycles <= 0:
                raise AssertionError("frame timing envelope is not positive")

            validation = _validate_solution(
                prepared, initial, x, q, stats, metrics, settings
            )
            records.append(
                {
                    "frame_index": prepared.frame_index,
                    "source_timestep": prepared.source_timestep,
                    "source_frame_sha256": prepared.source_frame_hashes[
                        prepared.frame_index
                    ],
                    "initial_provenance": initial_provenance,
                    "initial_state_retained_on_device": retained_previous,
                    "initial_state_bitwise_verified_before_solve": True,
                    "initial_residual2": _initial_residual2(prepared, initial),
                    "simulator_cycles": cycles,
                    "final_phase": int(status[0, 0, 3]),
                    "x_sha256": _sha256_array(x),
                    "q_sha256": _sha256_array(q),
                    "validation": validation,
                }
            )
            history.append(x.copy())
    finally:
        runner.stop()

    result = {
        "experiment": "006_cho105_sparse_wse_m2_streamed_trajectory",
        "target": "wse3-fabric-simulator",
        "dataset_id": DATASET_ID,
        "chemistry_payload_sha256": prepared_frames[0].trajectory.payload_sha256,
        "source_evidence_sha256": prepared_frames[0].evidence.payload_sha256,
        "arm": args.arm,
        "settings": settings,
        "compile_parameters": compile_params,
        "resident_scope": (
            "one loaded WSE program and carried auxiliary state; frame operators "
            "and right-hand sides streamed by the host"
        ),
        "timing_scope": (
            "per-frame solve only; excludes H2D/D2H, host predictor arithmetic, "
            "and synchronization/reference launches"
        ),
        "predictor_execution": (
            "previous retains x_local on device; all other starts are computed or "
            "selected by the host and uploaded outside the timed region"
        ),
        "simfab_instruction_trace_suppressed": not args.keep_simfab_trace,
        "frames": records,
        "aggregate": _aggregate(records),
        "status": "passed",
    }
    return result


def main() -> None:
    args = parse_args()
    result = run_device(args)
    serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        if args.output.exists():
            raise FileExistsError(f"refusing to overwrite {args.output}")
        args.output.write_text(serialized, encoding="utf-8")
    print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
