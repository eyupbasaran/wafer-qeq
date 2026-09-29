#!/usr/bin/env cs_python

import argparse
import json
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

with open(f"{args.name}/out.json", encoding="utf-8") as json_file:
    compile_data = json.load(json_file)

N = int(compile_data["params"]["N"])

rng = np.random.default_rng(0)
x = rng.normal(size=N).astype(np.float32)
y = rng.normal(size=N).astype(np.float32)
a = np.float32(1.25)
expected = a * x + y

runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
x_symbol = runner.get_id("x")
y_symbol = runner.get_id("y")

runner.load()
runner.run()

runner.memcpy_h2d(
    x_symbol,
    x,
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
    y_symbol,
    y,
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

runner.launch("saxpy", a, nonblock=False)

result = np.zeros([N], dtype=np.float32)
runner.memcpy_d2h(
    result,
    y_symbol,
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

np.testing.assert_allclose(result, expected, rtol=1e-5, atol=1e-5)
print("SUCCESS!")
