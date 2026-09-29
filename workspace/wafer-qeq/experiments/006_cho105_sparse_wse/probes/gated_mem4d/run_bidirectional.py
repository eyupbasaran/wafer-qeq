#!/usr/bin/env cs_python
"""Validate concurrent planar mem4d sends and receives on both PEs."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

N = 105
WIDTH = 15
PE_WIDTH = 2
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
    return np.asarray(array).reshape((1, PE_WIDTH, local_length), order="F")


def copy_h2d(runner, symbol, values, data_type, order) -> None:
    runner.memcpy_h2d(
        symbol, flatten(values), 0, 0, PE_WIDTH, 1, LOCAL_LENGTH,
        streaming=False, data_type=data_type, order=order, nonblock=False,
    )


def copy_d2h(runner, symbol, local_length, dtype, data_type, order):
    output = np.zeros(PE_WIDTH * local_length, dtype=dtype)
    runner.memcpy_d2h(
        output, symbol, 0, 0, PE_WIDTH, 1, local_length,
        streaming=False, data_type=data_type, order=order, nonblock=False,
    )
    return unflatten(output, local_length)


def make_inputs() -> tuple[np.ndarray, list[np.ndarray]]:
    bits = np.full((1, PE_WIDTH, LOCAL_LENGTH), SENTINEL, dtype=np.uint32)
    wires: list[np.ndarray] = []
    for px, offsets in enumerate(((0x3F000000, 0xBF000000), (0x40000000, 0xC0000000))):
        source_s = np.arange(offsets[0], offsets[0] + WIDTH, dtype=np.uint32)
        source_t = np.arange(offsets[1], offsets[1] + WIDTH, dtype=np.uint32)
        if px == 0:
            source_s[0] = np.uint32(0x80000000)
            source_t[0] = np.uint32(0x7FC12345)
        bits[0, px, SOURCE_BASE : SOURCE_BASE + WIDTH] = source_s
        bits[0, px, N + SOURCE_BASE : N + SOURCE_BASE + WIDTH] = source_t
        wires.append(np.concatenate((source_s, source_t)))
    return bits, wires


def main() -> None:
    args = parse_args()
    compile_dir = args.name.resolve()
    runtime_dir = args.runtime_dir.resolve()
    from cerebras.sdk.runtime.sdkruntimepybind import (
        MemcpyDataType, MemcpyOrder, SdkRuntime,
    )

    inputs, wires = make_inputs()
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
        status = copy_d2h(runner, status_id, 6, np.uint32, word32, order)
        expected_status = np.array(
            [[3, 0, SOURCE_BASE, DESTINATION_BASE, WIDTH, 2 * WIDTH],
             [3, 1, SOURCE_BASE, DESTINATION_BASE, WIDTH, 2 * WIDTH]],
            dtype=np.uint32,
        ).reshape(1, 2, 6)
        np.testing.assert_array_equal(status, expected_status)
        observed = copy_d2h(
            runner, buffer_id, LOCAL_LENGTH, np.float32, word32, order
        ).view(np.uint32)
    finally:
        runner.stop()

    for receiver in range(PE_WIDTH):
        received = np.concatenate(
            (observed[0, receiver, DESTINATION_BASE : DESTINATION_BASE + WIDTH],
             observed[0, receiver, N + DESTINATION_BASE : N + DESTINATION_BASE + WIDTH])
        )
        np.testing.assert_array_equal(received, wires[1 - receiver])

    expected = inputs.copy()
    for receiver in range(PE_WIDTH):
        expected[0, receiver, DESTINATION_BASE : DESTINATION_BASE + WIDTH] = wires[1 - receiver][:WIDTH]
        expected[0, receiver, N + DESTINATION_BASE : N + DESTINATION_BASE + WIDTH] = wires[1 - receiver][WIDTH:]
    np.testing.assert_array_equal(observed, expected)

    record = {
        "status": "passed",
        "target": "wse3-fabric-simulator",
        "concurrent_send_receive_per_pe": True,
        "send_resources": {"dsr": 2, "xdsr": 0, "sr": [0, 1, 2]},
        "receive_resources": {"dsr": 3, "xdsr": 1, "sr": [3, 4, 5]},
        "wire_order": "S-row[0:15] then T-row[0:15]",
        "raw_bitwise_equal": True,
    }
    if args.output is not None:
        output = args.output.resolve()
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, indent=2, sort_keys=True)
            handle.write("\n")
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
