#!/usr/bin/env cs_python
"""Run or host-validate the exact CHO105 sparse dual-SpMV M0 experiment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="CSL compile output directory")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=default_dataset_dir(),
        help="manifest-backed converted WaferQEq chemistry dataset",
    )
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--spmv-rtol", type=float, default=5.0e-5)
    parser.add_argument("--spmv-atol", type=float, default=2.0e-5)
    return parser.parse_args()


def summary(prepared) -> dict[str, object]:
    residual = np.asarray(prepared.expected_ap, dtype=np.float64) - np.asarray(
        prepared.expected_rhs, dtype=np.float64
    )
    return {
        "experiment": "006_cho105_sparse_wse_m0",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "n_atoms": N_ATOMS,
        "frames": len(prepared.trajectory.frames),
        "rectangle": [WIDTH, HEIGHT],
        "union_edges": prepared.union_edge_count,
        "intersection_edges": prepared.intersection_edge_count,
        "max_union_degree": prepared.max_degree,
        "compiled_max_degree": MAX_DEGREE,
        "frame_edges": prepared.frame_edge_count,
        "chemistry_payload_sha256": prepared.trajectory.payload_sha256,
        "source_evidence_sha256": prepared.evidence.payload_sha256,
        "source_frame_sha256": list(prepared.source_frame_hashes),
        "max_f32_final_vector_residual": float(np.max(np.abs(residual))),
        "sign_normalization": "b_t,t0,t negated from LAMMPS v1 to H*t=+1",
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


def run_device(args: argparse.Namespace, prepared) -> dict[str, object]:
    if not args.name:
        raise ValueError("--name is required unless --prepare-only is used")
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
    }
    for key, expected in expected_params.items():
        if int(params[key]) != expected:
            raise ValueError(f"compiled {key}={params[key]} does not match expected {expected}")

    runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
    names = (
        "diag",
        "row_length",
        "columns",
        "values",
        "p_local",
        "p_global",
        "ap_local",
        "checksum",
        "status",
        "time_words",
        "time_ref",
    )
    symbols = {name: runner.get_id(name) for name in names}
    order = MemcpyOrder.COL_MAJOR
    f32 = MemcpyDataType.MEMCPY_32BIT
    u32 = MemcpyDataType.MEMCPY_32BIT

    runner.load()
    runner.run()
    try:
        _copy_h2d(runner, symbols["diag"], prepared.diag, 1, f32, order)
        _copy_h2d(runner, symbols["row_length"], prepared.row_length, 1, u32, order)
        _copy_h2d(runner, symbols["columns"], prepared.columns, MAX_DEGREE, u32, order)
        _copy_h2d(runner, symbols["values"], prepared.values, MAX_DEGREE, f32, order)
        _copy_h2d(runner, symbols["p_local"], prepared.p_local, 2, f32, order)

        runner.launch("enable_timer", nonblock=False)
        runner.launch("sync", nonblock=False)
        runner.launch("reference_timestamps", nonblock=False)
        runner.launch("sparse_dual_spmv", nonblock=False)

        p_global_1d = _copy_d2h(
            runner, symbols["p_global"], 2 * N_ATOMS, np.float32, f32, order
        )
        ap_1d = _copy_d2h(runner, symbols["ap_local"], 2, np.float32, f32, order)
        checksum_1d = _copy_d2h(runner, symbols["checksum"], 2, np.float32, f32, order)
        status_1d = _copy_d2h(runner, symbols["status"], 4, np.uint32, u32, order)
        time_1d = _copy_d2h(
            runner,
            symbols["time_words"],
            6,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
        ref_1d = _copy_d2h(
            runner,
            symbols["time_ref"],
            3,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
    finally:
        runner.stop()

    p_global = unflatten_colmajor(
        p_global_1d,
        height=HEIGHT,
        width=WIDTH,
        local_length=2 * N_ATOMS,
        dtype=np.float32,
    )
    ap_local = unflatten_colmajor(
        ap_1d, height=HEIGHT, width=WIDTH, local_length=2, dtype=np.float32
    )
    checksum = unflatten_colmajor(
        checksum_1d, height=HEIGHT, width=WIDTH, local_length=2, dtype=np.float32
    )
    status = unflatten_colmajor(
        status_1d, height=HEIGHT, width=WIDTH, local_length=4, dtype=np.uint32
    )
    time_words = unflatten_colmajor(
        time_1d, height=HEIGHT, width=WIDTH, local_length=6, dtype=np.uint16
    )
    time_ref = unflatten_colmajor(
        ref_1d, height=HEIGHT, width=WIDTH, local_length=3, dtype=np.uint16
    )

    local_by_rank = prepared.p_local.reshape(N_ATOMS, 2)
    expected_global = np.concatenate((local_by_rank[:, 0], local_by_rank[:, 1]))
    np.testing.assert_array_equal(
        p_global,
        np.broadcast_to(expected_global, (HEIGHT, WIDTH, 2 * N_ATOMS)),
    )
    np.testing.assert_allclose(
        ap_local,
        prepared.expected_ap,
        rtol=args.spmv_rtol,
        atol=args.spmv_atol,
    )
    expected_checksum = np.sum(
        prepared.expected_ap.reshape(N_ATOMS, 2), axis=0, dtype=np.float64
    ).astype(np.float32)
    np.testing.assert_allclose(
        checksum,
        np.broadcast_to(expected_checksum, (HEIGHT, WIDTH, 2)),
        rtol=2.0e-5,
        atol=2.0e-5,
    )
    np.testing.assert_array_equal(status[:, :, 0], np.ones((HEIGHT, WIDTH), np.uint32))
    expected_ranks = np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    np.testing.assert_array_equal(status[:, :, 1], expected_ranks)
    np.testing.assert_array_equal(status[:, :, 2], prepared.row_length[:, :, 0])

    record = summary(prepared)
    record.update(
        {
            "target": "wse3-fabric-simulator",
            "simulator_cycles": timing_envelope(time_words, time_ref),
            "max_spmv_abs_error": float(
                np.max(np.abs(ap_local.astype(np.float64) - prepared.expected_ap))
            ),
            "checksum": checksum[0, 0, :].tolist(),
            "status": "passed",
        }
    )
    return record


def main() -> None:
    args = parse_args()
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    record = summary(prepared) if args.prepare_only else run_device(args, prepared)
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
