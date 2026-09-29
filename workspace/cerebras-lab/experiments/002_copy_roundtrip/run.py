#!/usr/bin/env cs_python

import argparse
import numpy as np

from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=no-name-in-module
    MemcpyDataType,
    MemcpyOrder,
    SdkRuntime,
)


parser = argparse.ArgumentParser()
parser.add_argument("--name", required=True, help="compile output directory")
parser.add_argument("--cmaddr", help="IP:port for CS system")
args = parser.parse_args()

N = 4

f32_original = np.array([0.5, 1.5, 2.5, 3.5], dtype=np.float32)
u32_original = np.array([0, 1, 2, 3], dtype=np.uint32)

runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
f32_symbol = runner.get_id("f32_buffer")
u32_symbol = runner.get_id("u32_buffer")

runner.load()
runner.run()

runner.memcpy_h2d(
    f32_symbol,
    f32_original,
    0,
    0,
    1,
    1,
    N,
    streaming=False,
    order=MemcpyOrder.ROW_MAJOR,
    data_type=MemcpyDataType.MEMCPY_32BIT,
    nonblock=False,
)
runner.memcpy_h2d(
    u32_symbol,
    u32_original,
    0,
    0,
    1,
    1,
    N,
    streaming=False,
    order=MemcpyOrder.ROW_MAJOR,
    data_type=MemcpyDataType.MEMCPY_32BIT,
    nonblock=False,
)

f32_back = np.zeros([N], dtype=np.float32)
u32_back = np.zeros([N], dtype=np.uint32)

runner.memcpy_d2h(
    f32_back,
    f32_symbol,
    0,
    0,
    1,
    1,
    N,
    streaming=False,
    order=MemcpyOrder.ROW_MAJOR,
    data_type=MemcpyDataType.MEMCPY_32BIT,
    nonblock=False,
)
runner.memcpy_d2h(
    u32_back,
    u32_symbol,
    0,
    0,
    1,
    1,
    N,
    streaming=False,
    order=MemcpyOrder.ROW_MAJOR,
    data_type=MemcpyDataType.MEMCPY_32BIT,
    nonblock=False,
)

runner.stop()

np.testing.assert_array_equal(f32_back, f32_original)
np.testing.assert_array_equal(u32_back, u32_original)
print("SUCCESS!")
