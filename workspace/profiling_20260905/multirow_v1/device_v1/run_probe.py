"""Simulator-only transfer, owner gather, ordered SpMV and dot-product probe.

No full solver entry point is callable from this first qualification driver.
The original 105-row inputs and all retrieved evidence remain unchanged.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
if not (ROOT / 'packing.py').is_file():
    sys.path.insert(0, str(ROOT.parent))
from packing import (ONE_ROW, THREE_ROWS, flatten_sdk_col_major, local_buffer,
                     pack_rows, unflatten_sdk_col_major, unpack_rows)
from reference import load_frozen_inputs, validate_probe


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def save_npz(path, arrays):
    with Path(path).open('xb') as f:
        np.savez_compressed(f, **arrays)


def assert_bits(actual, expected, name):
    assert actual.shape == expected.shape, (name, actual.shape, expected.shape)
    assert actual.dtype == expected.dtype, (name, actual.dtype, expected.dtype)
    assert actual.tobytes(order='C') == expected.tobytes(order='C'), name


def read_rows(runner, symbol, shape, dtype, layout, datatype, order):
    local_length = layout.rows_per_pe * int(np.prod(shape, dtype=np.int64))
    raw = np.zeros(layout.npe * local_length, dtype=dtype)
    runner.memcpy_d2h(raw, symbol, 0, 0, layout.width, layout.height,
                      local_length, streaming=False, data_type=datatype,
                      order=order, nonblock=False)
    logical = unflatten_sdk_col_major(raw, layout, local_length)
    return unpack_rows(logical.reshape(layout.ownership_shape + tuple(shape)), layout)


def read_pe(runner, symbol, length, dtype, layout, datatype, order):
    raw = np.zeros(layout.npe * length, dtype=dtype)
    runner.memcpy_d2h(raw, symbol, 0, 0, layout.width, layout.height,
                      length, streaming=False, data_type=datatype,
                      order=order, nonblock=False)
    return unflatten_sdk_col_major(raw, layout, length).reshape(layout.npe, length)


def run(compiled, output, rows_per_pe):
    from cerebras.sdk.runtime.sdkruntimepybind import MemcpyDataType, MemcpyOrder, SdkRuntime
    layout = {1: ONE_ROW, 3: THREE_ROWS}[rows_per_pe]
    compiled, output = Path(compiled).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    params = json.loads((compiled / 'out.json').read_text())['params']
    for key, value in {'width': layout.width, 'height': layout.height,
                       'N': 105, 'ROWS_PER_PE': rows_per_pe, 'MAX_DEGREE': 66,
                       'REPLACE_INTERVAL': 8, 'MAX_GATHER_RECORDS': 128}.items():
        assert int(params[key]) == value, (key, params)
    frozen = load_frozen_inputs(ROOT)
    inputs = frozen.inputs
    probe_p = np.column_stack((np.arange(1, 106, dtype=np.float32),
                              -np.arange(1, 106, dtype=np.float32) / np.float32(2)))
    fields = {'diag': ('diag', ()), 'row_length': ('row_length', ()),
              'columns': ('columns', (66,)), 'values': ('values', (66,)),
              'rhs': ('rhs_local', (2,)), 'initial_x': ('x_local', (2,))}
    symbols_needed = {item[0] for item in fields.values()} | {
        'p_local', 'ap_local', 'row_ids', 'global_vector', 'probe_dot', 'status'}
    runtime = output / 'runtime'
    runtime.mkdir()
    os.chdir(runtime)
    runner = SdkRuntime(str(compiled), cmaddr=None, suppress_simfab_trace=True)
    symbols = {name: runner.get_id(name) for name in symbols_needed}
    word32, order = MemcpyDataType.MEMCPY_32BIT, MemcpyOrder.COL_MAJOR
    arrays = {}
    try:
        runner.load()
        runner.run()
        for key, (symbol, _) in {**fields, 'p': ('p_local', (2,))}.items():
            data = probe_p if key == 'p' else inputs[key]
            local = local_buffer(pack_rows(data, layout), layout)
            runner.memcpy_h2d(symbols[symbol], flatten_sdk_col_major(local, layout),
                              0, 0, layout.width, layout.height, local.shape[2],
                              streaming=False, data_type=word32, order=order, nonblock=False)
        echo = {}
        for key, (symbol, shape) in {**fields, 'p': ('p_local', (2,))}.items():
            expected = probe_p if key == 'p' else inputs[key]
            echo[key] = read_rows(runner, symbols[symbol], shape, expected.dtype,
                                  layout, word32, order)
        save_npz(output / 'input_echo.npz', echo)
        for key, actual in echo.items():
            assert_bits(actual, probe_p if key == 'p' else inputs[key], 'input echo ' + key)
        write_json(output / 'transfer_validation.json', {
            'status': 'all-seven-uploaded-arrays-bitwise-equal',
            'input_echo_sha256': sha(output / 'input_echo.npz'), 'layout': asdict(layout)})
        runner.launch('probe_spmv', nonblock=False)
        for key, (symbol, shape) in {**fields, 'p': ('p_local', (2,)),
                                    'ap': ('ap_local', (2,)), 'row_ids': ('row_ids', ())}.items():
            dtype = np.dtype('uint32') if key in ('row_length', 'columns', 'row_ids') else np.dtype('float32')
            arrays['x' if key == 'initial_x' else key] = read_rows(
                runner, symbols[symbol], shape, dtype, layout, word32, order)
        arrays['gathered_p'] = read_pe(runner, symbols['global_vector'], 210,
                                      np.float32, layout, word32, order)
        arrays['probe_dot'] = read_pe(runner, symbols['probe_dot'], 2,
                                      np.float32, layout, word32, order)
        arrays['status_words'] = read_pe(runner, symbols['status'], 4,
                                        np.uint32, layout, word32, order)
        save_npz(output / 'raw.npz', arrays)
    finally:
        runner.stop()
    checks = validate_probe(arrays, frozen, layout, probe_p)
    write_json(output / 'result.json', {
        'schema': 'qeq-multirow-probe-v1', 'status': 'validated',
        'layout': asdict(layout), 'compiled_params': params,
        'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
        'input_hashes': frozen.input_hashes,
        'raw_sha256': sha(output / 'raw.npz'),
        'input_echo_sha256': sha(output / 'input_echo.npz'),
        'validation': checks, 'scientific_solve_executed': False,
        'performance_claim': None, 'physical_endpoint': None})
    print(json.dumps({'status': 'validated', 'rows_per_pe': rows_per_pe,
                      'output': str(output)}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiled', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--rows-per-pe', type=int, choices=[1, 3], required=True)
    args = parser.parse_args()
    try:
        run(args.compiled, args.output, args.rows_per_pe)
    except Exception as error:
        out = Path(args.output).resolve()
        if out.is_dir() and not (out / 'failure.json').exists():
            write_json(out / 'failure.json', {'status': 'stopped', 'error': repr(error),
                                             'automatic_retry': False})
        raise
