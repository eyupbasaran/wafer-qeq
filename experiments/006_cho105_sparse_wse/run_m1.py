#!/usr/bin/env cs_python
"""Host oracle and SDK driver for the Experiment 006 M1 fused PCG solve."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

from m1_reference import (
    _mesh_dot,
    _spmv,
    one_update_ordered_f32,
    solve_ordered_f32,
    validate_candidate,
)
from preprocess import (
    DATASET_ID,
    HEIGHT,
    MAX_DEGREE,
    N_ATOMS,
    WIDTH,
    default_dataset_dir,
    flatten_colmajor,
    prepare_frame,
    unflatten_colmajor,
)

PUBLICATION_GATE = {
    "rtol": 1.0e-5,
    "atol": 1.0e-7,
    "max_iterations": 128,
    "replace_interval": 8,
}
STRICT_REFERENCE = {
    "rtol": 1.0e-6,
    "atol": 1.0e-7,
    "max_iterations": 512,
    "replace_interval": 8,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="CSL compile output directory")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument(
        "--dataset-dir", type=Path, default=default_dataset_dir()
    )
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument("--host-only", action="store_true")
    parser.add_argument(
        "--mode", choices=("one-update", "full"), default="one-update"
    )
    parser.add_argument("--rtol", type=float, default=PUBLICATION_GATE["rtol"])
    parser.add_argument("--atol", type=float, default=PUBLICATION_GATE["atol"])
    parser.add_argument(
        "--max-iterations", type=int, default=PUBLICATION_GATE["max_iterations"]
    )
    parser.add_argument(
        "--replace-interval", type=int, default=PUBLICATION_GATE["replace_interval"]
    )
    parser.add_argument("--total-charge", type=float, default=0.0)
    return parser.parse_args()


def _profile(prepared, options: dict[str, float | int], total_charge: float) -> dict:
    result = solve_ordered_f32(prepared, total_charge=total_charge, **options)
    gates = validate_candidate(
        prepared,
        result.charges,
        result.lagrange_multiplier,
        total_charge=total_charge,
    )
    return {
        "settings": options,
        "iterations": list(result.iterations),
        "synchronized_iterations": result.synchronized_iterations,
        "replacement_counts": list(result.replacement_counts),
        "fresh_residual2": list(result.fresh_residual2),
        "threshold2": list(result.threshold2),
        "lagrange_multiplier": result.lagrange_multiplier,
        "first_update": asdict(result.first_update),
        "gates": asdict(gates),
    }


def host_record(prepared, args: argparse.Namespace) -> dict[str, object]:
    requested = {
        "rtol": args.rtol,
        "atol": args.atol,
        "max_iterations": args.max_iterations,
        "replace_interval": args.replace_interval,
    }
    one_update = one_update_ordered_f32(prepared)
    return {
        "experiment": "006_cho105_sparse_wse_m1",
        "target": "ordered-f32-host-reference",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "initial_guess": "source_s_start,wafer_t_start (exact zero at frame 0)",
        "default_simulator_mode": "one-update",
        "one_update": {
            "diagnostics": one_update.diagnostics.tolist(),
            "anchors": asdict(one_update.anchors),
            "vector_max_abs": {
                "x": np.max(np.abs(one_update.x), axis=0).tolist(),
                "r": np.max(np.abs(one_update.residual), axis=0).tolist(),
                "p_next": np.max(np.abs(one_update.p_next), axis=0).tolist(),
                "ap": np.max(np.abs(one_update.ap), axis=0).tolist(),
            },
        },
        "publication_gate": _profile(prepared, PUBLICATION_GATE, args.total_charge),
        "strict_reference": _profile(prepared, STRICT_REFERENCE, args.total_charge),
        "requested_profile": _profile(prepared, requested, args.total_charge),
        "status": "passed",
    }


def _copy_h2d(runner, symbol, array, local_length, data_type, order) -> None:
    runner.memcpy_h2d(
        symbol,
        flatten_colmajor(array),
        0,
        0,
        WIDTH,
        HEIGHT,
        local_length,
        streaming=False,
        data_type=data_type,
        order=order,
        nonblock=False,
    )


def _copy_d2h(runner, symbol, local_length, dtype, data_type, order) -> np.ndarray:
    output = np.zeros(WIDTH * HEIGHT * local_length, dtype=dtype)
    runner.memcpy_d2h(
        output,
        symbol,
        0,
        0,
        WIDTH,
        HEIGHT,
        local_length,
        streaming=False,
        data_type=data_type,
        order=order,
        nonblock=False,
    )
    return output


def _reshape(array: np.ndarray, local_length: int, dtype) -> np.ndarray:
    return unflatten_colmajor(
        array,
        height=HEIGHT,
        width=WIDTH,
        local_length=local_length,
        dtype=dtype,
    )


def _u48(words: np.ndarray) -> int:
    return int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)


def timing_envelope(time_words: np.ndarray, time_ref: np.ndarray) -> int:
    starts = np.zeros((HEIGHT, WIDTH), dtype=np.int64)
    ends = np.zeros((HEIGHT, WIDTH), dtype=np.int64)
    references = np.zeros((HEIGHT, WIDTH), dtype=np.int64)
    for py in range(HEIGHT):
        for px in range(WIDTH):
            starts[py, px] = _u48(time_words[py, px, :3])
            ends[py, px] = _u48(time_words[py, px, 3:])
            references[py, px] = _u48(time_ref[py, px, :])
            references[py, px] -= (WIDTH + HEIGHT - 2) - (px + py)
    starts -= references
    ends -= references
    return int(ends.max() - starts.min())


def _assert_replicated(name: str, array: np.ndarray) -> np.ndarray:
    first = array[0, 0].copy()
    expected = np.broadcast_to(first, array.shape)
    if not np.array_equal(array, expected):
        raise AssertionError(f"{name} is not bitwise replicated across all PEs")
    return first


def _validate_device_statuses(
    prepared,
    status: np.ndarray,
    stats: np.ndarray,
    *,
    expected_completion: int,
    metrics: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Fail closed on status words before any device solution is accepted."""

    np.testing.assert_array_equal(
        status[:, :, 0],
        np.full((HEIGHT, WIDTH), expected_completion, dtype=np.uint32),
    )
    np.testing.assert_array_equal(
        status[:, :, 1], np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    )
    np.testing.assert_array_equal(status[:, :, 2], prepared.row_length[:, :, 0])
    final_phase = status[:, :, 3]
    if np.any(final_phase == 0) or not np.all(final_phase == final_phase[0, 0]):
        raise AssertionError("device did not report one nonzero final phase")
    global_stats = _assert_replicated("stats", stats)
    if expected_completion == 1:
        if not np.array_equal(global_stats[3:6], np.asarray([7, 7, 5], np.uint32)):
            raise AssertionError(
                "diagnostic statuses must be RHS 7/7 and Q status 5: "
                f"{global_stats[3:6].tolist()}"
            )
        return global_stats, np.empty(0, dtype=np.float32)
    if metrics is None or not np.all(np.isfinite(metrics)):
        raise AssertionError("full-solve device metrics are absent or nonfinite")
    global_metrics = _assert_replicated("metrics", metrics)
    if np.any(global_stats[3:6] != 0):
        raise AssertionError(
            "device reported RHS or charge reconstruction failure: "
            f"{global_stats[3:6].tolist()}"
        )
    if np.any(global_metrics[3:5] > global_metrics[7:9]):
        raise AssertionError("device final fresh residual exceeds rtol+atol threshold")
    if global_metrics[10] <= global_metrics[13]:
        raise AssertionError("device constraint denominator failed its guard")
    return global_stats, global_metrics


def run_device(args: argparse.Namespace, prepared) -> dict[str, object]:
    if not args.name:
        raise ValueError("--name is required for a device run")
    if (
        not np.isfinite(args.rtol)
        or not np.isfinite(args.atol)
        or args.rtol < 0.0
        or args.atol < 0.0
    ):
        raise ValueError("rtol and atol must be finite and nonnegative")
    if args.max_iterations < 0 or args.max_iterations > 32767:
        raise ValueError("max_iterations must be in [0,32767]")
    if args.replace_interval <= 0:
        raise ValueError("replace_interval must be positive")
    if not np.isfinite(args.total_charge):
        raise ValueError("total_charge must be finite")
    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    compile_path = Path(args.name)
    with (compile_path / "out.json").open(encoding="utf-8") as handle:
        params = json.load(handle)["params"]
    expected_params = {
        "width": WIDTH,
        "height": HEIGHT,
        "N": N_ATOMS,
        "MAX_DEGREE": MAX_DEGREE,
        "REPLACE_INTERVAL": args.replace_interval,
    }
    for key, expected in expected_params.items():
        if int(params[key]) != expected:
            raise ValueError(
                f"compiled {key}={params[key]} does not match expected {expected}"
            )

    runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
    names = (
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
    symbols = {name: runner.get_id(name) for name in names}
    order = MemcpyOrder.COL_MAJOR
    word32 = MemcpyDataType.MEMCPY_32BIT

    starts = np.column_stack(
        (
            prepared.evidence.arrays["source_s_start"][prepared.frame_index],
            prepared.evidence.arrays["wafer_t_start"][prepared.frame_index],
        )
    ).astype(np.float32)
    if prepared.source_timestep == 0 and np.any(starts != 0):
        raise AssertionError("frame-zero device initial guess is not exact zero")
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32)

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
            runner, symbols["rhs_local"], rhs.reshape(HEIGHT, WIDTH, 2), 2, word32, order
        )
        _copy_h2d(
            runner,
            symbols["x_local"],
            starts.reshape(HEIGHT, WIDTH, 2),
            2,
            word32,
            order,
        )

        runner.launch("enable_timer", nonblock=False)
        runner.launch("sync", nonblock=False)
        runner.launch("reference_timestamps", nonblock=False)
        if args.mode == "one-update":
            runner.launch("one_update", nonblock=False)
        else:
            runner.launch(
                "solve",
                np.int16(args.max_iterations),
                np.float32(args.rtol),
                np.float32(args.atol),
                np.float32(args.total_charge),
                nonblock=False,
            )

        raw = {
            "x": _copy_d2h(runner, symbols["x_local"], 2, np.float32, word32, order),
            "r": _copy_d2h(runner, symbols["r_local"], 2, np.float32, word32, order),
            "p": _copy_d2h(runner, symbols["p_local"], 2, np.float32, word32, order),
            "ap": _copy_d2h(
                runner, symbols["ap_local"], 2, np.float32, word32, order
            ),
            "q": _copy_d2h(runner, symbols["q_local"], 1, np.float32, word32, order),
            "diagnostics": _copy_d2h(
                runner, symbols["diagnostics"], 12, np.float32, word32, order
            ),
            "metrics": _copy_d2h(
                runner, symbols["metrics"], 16, np.float32, word32, order
            ),
            "stats": _copy_d2h(
                runner, symbols["stats"], 8, np.uint32, word32, order
            ),
            "status": _copy_d2h(
                runner, symbols["status"], 4, np.uint32, word32, order
            ),
            "time": _copy_d2h(
                runner,
                symbols["time_words"],
                6,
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

    # Status is deliberately decoded and checked before x/q are interpreted.
    status = _reshape(raw["status"], 4, np.uint32)
    stats = _reshape(raw["stats"], 8, np.uint32)
    metrics = _reshape(raw["metrics"], 16, np.float32)
    expected_completion = 1 if args.mode == "one-update" else 2
    global_stats, global_metrics = _validate_device_statuses(
        prepared,
        status,
        stats,
        expected_completion=expected_completion,
        metrics=metrics if args.mode == "full" else None,
    )

    x = _reshape(raw["x"], 2, np.float32).reshape(N_ATOMS, 2)
    r = _reshape(raw["r"], 2, np.float32).reshape(N_ATOMS, 2)
    p_next = _reshape(raw["p"], 2, np.float32).reshape(N_ATOMS, 2)
    ap = _reshape(raw["ap"], 2, np.float32).reshape(N_ATOMS, 2)
    if args.mode == "one-update":
        diagnostics = _reshape(raw["diagnostics"], 12, np.float32)
        if not np.all(np.isfinite(diagnostics)):
            raise AssertionError("diagnostic scalars contain nonfinite values")
        global_diagnostics = _assert_replicated("diagnostics", diagnostics)
        oracle = one_update_ordered_f32(prepared)
        np.testing.assert_allclose(
            global_diagnostics, oracle.diagnostics, rtol=5.0e-5, atol=2.0e-4
        )
        for name, observed, expected in (
            ("x", x, oracle.x),
            ("r", r, oracle.residual),
            ("p_next", p_next, oracle.p_next),
            ("Ap", ap, oracle.ap),
        ):
            if not np.all(np.isfinite(observed)):
                raise AssertionError(f"device {name} contains nonfinite values")
            np.testing.assert_allclose(
                observed, expected, rtol=5.0e-5, atol=2.0e-5
            )
        time_words = _reshape(raw["time"], 6, np.uint16)
        time_ref = _reshape(raw["ref"], 3, np.uint16)
        cycles = timing_envelope(time_words, time_ref)
        if cycles <= 0:
            raise AssertionError("diagnostic timing envelope is not positive")
        return {
            "experiment": "006_cho105_sparse_wse_m1_one_update",
            "target": "wse3-fabric-simulator",
            "dataset_id": DATASET_ID,
            "source_timestep": prepared.source_timestep,
            "simulator_cycles": cycles,
            "stats": global_stats.tolist(),
            "diagnostics": global_diagnostics.tolist(),
            "first_update": asdict(oracle.anchors),
            "final_phase": int(status[0, 0, 3]),
            "status": "passed",
        }

    q = _reshape(raw["q"], 1, np.float32).reshape(N_ATOMS)
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(q)):
        raise AssertionError("device solution contains nonfinite values")
    # Recompute the residual and threshold from returned x and the exact
    # uploaded matrix. Device metrics are audit outputs, never their own proof.
    fresh_ax = _spmv(prepared, x)
    fresh = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            fresh[rank, column] = np.float32(
                rhs[rank, column] - fresh_ax[rank, column]
            )
    independent_fresh2 = np.asarray(
        [_mesh_dot(fresh[:, column], fresh[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    independent_threshold2 = np.empty(2, dtype=np.float32)
    for column in range(2):
        rhs2 = _mesh_dot(rhs[:, column], rhs[:, column])
        threshold = np.float32(
            np.float32(args.atol)
            + np.float32(np.float32(args.rtol) * np.float32(np.sqrt(rhs2)))
        )
        independent_threshold2[column] = np.float32(threshold * threshold)
    if np.any(independent_fresh2 > independent_threshold2):
        raise AssertionError(
            "independently reconstructed fresh residual exceeds tolerance"
        )
    np.testing.assert_allclose(
        global_metrics[3:5], independent_fresh2, rtol=5.0e-4, atol=2.0e-9
    )
    np.testing.assert_allclose(
        global_metrics[7:9], independent_threshold2, rtol=5.0e-5, atol=1.0e-12
    )
    reconstructed_q = np.empty(N_ATOMS, dtype=np.float32)
    device_lambda = np.float32(global_metrics[0])
    for rank in range(N_ATOMS):
        reconstructed_q[rank] = np.float32(
            x[rank, 0] - np.float32(device_lambda * x[rank, 1])
        )
    np.testing.assert_allclose(q, reconstructed_q, rtol=2.0e-6, atol=2.0e-6)
    independent_neutrality = abs(
        float(np.sum(q.astype(np.float64))) - float(args.total_charge)
    )
    if independent_neutrality > 2.0e-5:
        raise AssertionError(
            f"independent neutrality gate failed: {independent_neutrality}"
        )
    gates = validate_candidate(
        prepared,
        q,
        float(device_lambda),
        total_charge=args.total_charge,
    )
    reference = solve_ordered_f32(
        prepared,
        rtol=args.rtol,
        atol=args.atol,
        max_iterations=args.max_iterations,
        replace_interval=args.replace_interval,
        total_charge=args.total_charge,
    )
    np.testing.assert_allclose(
        x, reference.auxiliary, rtol=5.0e-4, atol=5.0e-4
    )
    np.testing.assert_allclose(q, reference.charges, rtol=2.0e-4, atol=2.0e-4)

    time_words = _reshape(raw["time"], 6, np.uint16)
    time_ref = _reshape(raw["ref"], 3, np.uint16)
    cycles = timing_envelope(time_words, time_ref)
    if cycles <= 0:
        raise AssertionError("full-solve timing envelope is not positive")
    return {
        "experiment": "006_cho105_sparse_wse_m1_full",
        "target": "wse3-fabric-simulator",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "settings": {
            "rtol": args.rtol,
            "atol": args.atol,
            "max_iterations": args.max_iterations,
            "replace_interval": args.replace_interval,
        },
        "simulator_cycles": cycles,
        "stats": global_stats.tolist(),
        "metrics": global_metrics.tolist(),
        "final_phase": int(status[0, 0, 3]),
        "gates": asdict(gates),
        "independent_fresh_residual2": independent_fresh2.tolist(),
        "independent_threshold2": independent_threshold2.tolist(),
        "independent_neutrality_error": independent_neutrality,
        "max_charge_abs_error_vs_ordered_host": float(
            np.max(np.abs(q.astype(np.float64) - reference.charges))
        ),
        "status": "passed",
    }


def main() -> None:
    args = parse_args()
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    if args.host_only or not args.name:
        record = host_record(prepared, args)
    else:
        record = run_device(args, prepared)
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
