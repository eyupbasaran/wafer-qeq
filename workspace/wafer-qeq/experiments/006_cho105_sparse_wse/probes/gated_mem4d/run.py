#!/usr/bin/env cs_python
"""Validate one rebased planar mem4d DSD move through the WSE-3 fabric."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

N = 105
WIDTH = 15
PE_WIDTH = 2
PE_HEIGHT = 1
LOCAL_LENGTH = 2 * N
SOURCE_BASE = 3 * WIDTH
DESTINATION_BASE = 5 * WIDTH
SENTINEL = np.uint32(0xDEADBEEF)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True, type=Path)
    parser.add_argument("--runtime-dir", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def flatten(array: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(array.reshape(-1, order="F"))


def unflatten(array: np.ndarray, local_length: int) -> np.ndarray:
    return np.asarray(array).reshape(
        (PE_HEIGHT, PE_WIDTH, local_length), order="F"
    )


def copy_h2d(runner, symbol, values, data_type, order) -> None:
    runner.memcpy_h2d(
        symbol,
        flatten(values),
        0,
        0,
        PE_WIDTH,
        PE_HEIGHT,
        LOCAL_LENGTH,
        streaming=False,
        data_type=data_type,
        order=order,
        nonblock=False,
    )


def copy_d2h(runner, symbol, local_length, dtype, data_type, order):
    output = np.zeros(PE_WIDTH * PE_HEIGHT * local_length, dtype=dtype)
    runner.memcpy_d2h(
        output,
        symbol,
        0,
        0,
        PE_WIDTH,
        PE_HEIGHT,
        local_length,
        streaming=False,
        data_type=data_type,
        order=order,
        nonblock=False,
    )
    return unflatten(output, local_length)


def input_bits() -> tuple[np.ndarray, np.ndarray]:
    bits = np.full((PE_HEIGHT, PE_WIDTH, LOCAL_LENGTH), SENTINEL, dtype=np.uint32)
    source_s = np.array(
        [0x80000000, *range(0x3F000001, 0x3F00000F)], dtype=np.uint32
    )
    source_t = np.array(
        [0x7FC12345, *range(0xBF000001, 0xBF00000F)], dtype=np.uint32
    )
    if source_s.size != WIDTH or source_t.size != WIDTH:
        raise AssertionError("probe patterns must contain exactly 15 words")
    bits[0, 0, SOURCE_BASE : SOURCE_BASE + WIDTH] = source_s
    bits[0, 0, N + SOURCE_BASE : N + SOURCE_BASE + WIDTH] = source_t
    expected_wire = np.concatenate((source_s, source_t))
    return bits, expected_wire


def main() -> None:
    args = parse_args()
    compile_dir = args.name.resolve()
    runtime_dir = args.runtime_dir.resolve()
    if not compile_dir.is_dir():
        raise NotADirectoryError(compile_dir)
    if not runtime_dir.is_dir():
        raise NotADirectoryError(runtime_dir)

    from cerebras.sdk.runtime.sdkruntimepybind import (
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    inputs, expected_wire = input_bits()
    word32 = MemcpyDataType.MEMCPY_32BIT
    order = MemcpyOrder.COL_MAJOR

    os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_dir), suppress_simfab_trace=True)
    buffer_id = runner.get_id("buffer")
    status_id = runner.get_id("status")
    runner.load()
    runner.run()
    try:
        copy_h2d(runner, buffer_id, inputs.view(np.float32), word32, order)
        runner.launch("run_probe", nonblock=False)
        raw_status = copy_d2h(runner, status_id, 6, np.uint32, word32, order)
        expected_status = np.array(
            [
                [1, 0, SOURCE_BASE, DESTINATION_BASE, WIDTH, 2 * WIDTH],
                [1, 1, SOURCE_BASE, DESTINATION_BASE, WIDTH, 2 * WIDTH],
            ],
            dtype=np.uint32,
        ).reshape(1, 2, 6)
        np.testing.assert_array_equal(raw_status, expected_status)
        observed = copy_d2h(
            runner, buffer_id, LOCAL_LENGTH, np.float32, word32, order
        ).view(np.uint32)
    finally:
        runner.stop()

    received_s = observed[0, 1, DESTINATION_BASE : DESTINATION_BASE + WIDTH]
    received_t = observed[
        0, 1, N + DESTINATION_BASE : N + DESTINATION_BASE + WIDTH
    ]
    observed_wire = np.concatenate((received_s, received_t))
    np.testing.assert_array_equal(observed_wire, expected_wire)

    changed = np.flatnonzero(observed[0, 1] != SENTINEL)
    expected_changed = np.concatenate(
        (
            np.arange(DESTINATION_BASE, DESTINATION_BASE + WIDTH),
            np.arange(N + DESTINATION_BASE, N + DESTINATION_BASE + WIDTH),
        )
    )
    np.testing.assert_array_equal(changed, expected_changed)

    record = {
        "status": "passed",
        "target": "wse3-fabric-simulator",
        "source_base": SOURCE_BASE,
        "destination_base": DESTINATION_BASE,
        "extent_words": 2 * WIDTH,
        "wire_order": "S-row[0:15] then T-row[0:15]",
        "raw_bitwise_equal": True,
        "negative_zero_preserved": int(received_s[0]) == 0x80000000,
        "nan_payload_preserved": int(received_t[0]) == 0x7FC12345,
        "changed_destination_slots": changed.tolist(),
        "received_u32": [f"0x{int(value):08x}" for value in observed_wire],
    }
    if args.output is not None:
        output = args.output.resolve()
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, indent=2, sort_keys=True)
            handle.write("\n")
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
