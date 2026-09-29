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

runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
result_symbol = runner.get_id("result")

runner.load()
runner.run()

runner.launch("set_value", nonblock=False)

result = np.zeros([1], dtype=np.uint32)
runner.memcpy_d2h(
    result,
    result_symbol,
    0,
    0,
    1,
    1,
    1,
    streaming=False,
    order=MemcpyOrder.ROW_MAJOR,
    data_type=MemcpyDataType.MEMCPY_32BIT,
    nonblock=False,
)

runner.stop()

expected = np.array([42], dtype=np.uint32)
np.testing.assert_array_equal(result, expected)
print("SUCCESS!")
