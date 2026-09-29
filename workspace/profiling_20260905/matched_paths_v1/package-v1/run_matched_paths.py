"""Matched control/exact captures on the qualified optimized image; simulator only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
EXP = ROOT / 'repo/experiments/006_cho105_sparse_wse'
sys.path.insert(0, str(EXP))
import run_m3_pcg_full_solve as base
from preprocess import prepare_frame, HEIGHT, WIDTH, N_ATOMS, MAX_DEGREE
from run_m1 import _copy_h2d, _copy_d2h, _reshape


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def run(compiled, output, profile, solve_path):
    if profile != 'original':
        raise ValueError('Matched paths require the uninstrumented original capture ABI')
    if solve_path not in ('control', 'exact'):
        raise ValueError('Unknown matched solve path')
    from cerebras.sdk.runtime.sdkruntimepybind import MemcpyDataType, MemcpyOrder, SdkRuntime
    compiled = Path(compiled).resolve()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    runtime = output / 'runtime'
    runtime.mkdir()
    prepared = prepare_frame(ROOT / 'repo/data/generated/lammps-reaxff-cho105-exact-v1', timestep=0)
    base._validate_compile_params(compiled)
    params = json.loads((compiled / 'out.json').read_text())['params']
    if profile != 'original':
        assert int(params['ENABLE_PROFILE']) == int(profile == 'on'), params
        max_events = int(params['MAX_PROFILE_EVENTS'])
    else:
        max_events = 0
    os.chdir(runtime)
    runner = SdkRuntime(str(compiled), cmaddr=None, suppress_simfab_trace=True)
    names = base.BASE_SYMBOLS + base.GATE_C_SYMBOLS
    symbols = {n: runner.get_id(n) for n in names}
    if profile != 'original':
        symbols.update({n: runner.get_id(n) for n in ('profile_events', 'profile_meta')})
    order = MemcpyOrder.COL_MAJOR
    word32 = MemcpyDataType.MEMCPY_32BIT
    word16 = MemcpyDataType.MEMCPY_16BIT
    starts, rhs = base.M1.frame0_initial_and_rhs(prepared)
    runner.load()
    runner.run()
    arrays = {}
    try:
        for name, data, length in (
            ('diag', prepared.diag, 1), ('row_length', prepared.row_length, 1),
            ('columns', prepared.columns, MAX_DEGREE), ('values', prepared.values, MAX_DEGREE),
            ('rhs_local', rhs.reshape(HEIGHT, WIDTH, 2), 2),
            ('x_local', starts.reshape(HEIGHT, WIDTH, 2), 2),
        ):
            _copy_h2d(runner, symbols[name], data, length, word32, order)
        for entry in base.COMMON_ENTRY_POINTS:
            runner.launch(entry, nonblock=False)
        runner.launch(f'solve_{solve_path}', np.int16(128), base.PUBLICATION_RTOL,
                      base.PUBLICATION_ATOL, base.PUBLICATION_TOTAL_CHARGE, nonblock=False)

        fields = {
            'x': ('x_local', 2, np.float32), 'residual': ('r_local', 2, np.float32),
            'z': ('z_local', 2, np.float32), 'p': ('p_local', 2, np.float32),
            'ap': ('ap_local', 2, np.float32), 'fresh_residual': ('fresh_r_local', 2, np.float32),
            'q': ('q_local', 1, np.float32), 'diagnostics': ('diagnostics', 12, np.float32),
            'metrics': ('metrics', 16, np.float32), 'stats': ('stats', 8, np.uint32),
            'status_words': ('status', 4, np.uint32), 'path_audit': ('path_audit', 5, np.uint32),
            'p_trace': ('p_trace', 256, np.float32), 'ap_trace': ('ap_trace', 256, np.float32),
            'active_trace': ('active_trace', 128, np.uint32),
        }
        for field, (symbol, length, dtype) in fields.items():
            raw = _copy_d2h(runner, symbols[symbol], length, dtype, word32, order)
            arrays[field] = _reshape(raw, length, dtype).reshape(N_ATOMS, length)
        for field, symbol, length in (
            ('time_words', 'time_words', 6), ('time_ref', 'time_ref', 3),
            ('gather_trace_words', 'gather_trace_words', 768),
        ):
            raw = _copy_d2h(runner, symbols[symbol], length, np.uint32, word16, order)
            arrays[field] = _reshape(raw, length, np.uint16).reshape(N_ATOMS, length)
        if profile != 'original':
            raw = _copy_d2h(runner, symbols['profile_meta'], 4, np.uint32, word32, order)
            arrays['profile_meta'] = _reshape(raw, 4, np.uint32).reshape(N_ATOMS, 4)
            raw = _copy_d2h(runner, symbols['profile_events'], 5*max_events, np.uint32, word16, order)
            arrays['profile_events'] = _reshape(raw, 5*max_events, np.uint16).reshape(N_ATOMS, max_events, 5)
    finally:
        runner.stop()

    arrays['q'] = arrays['q'].reshape(N_ATOMS)
    for f in ('p_trace', 'ap_trace'):
        arrays[f] = arrays[f].reshape(N_ATOMS, 128, 2)
    arrays['gather_trace_words'] = arrays['gather_trace_words'].reshape(N_ATOMS, 128, 6)
    # Preserve retrieved evidence before validation, including failed diagnostics.
    with (output / 'raw.npz').open('xb') as f:
        np.savez_compressed(f, **arrays)
    capture_fields = {k: v for k, v in arrays.items() if not k.startswith('profile_')}
    try:
        capture = base.DeviceCapture(**capture_fields, cycles=base._whole_cycles(arrays['time_words'], arrays['time_ref']))
        checks = base.validate_single_capture(solve_path, capture, prepared)
        if profile != 'original':
            m = arrays['profile_meta']
            assert np.all(m[:,0] == 1), 'profile schema'
            assert np.all(m[:,1] == int(profile == 'on')), 'profile enable'
            assert np.all(m[:,3] == 0), 'profile overflow'
            assert np.all(m[:,2] <= max_events), 'profile count'
            assert np.all(m[:,2] > 1) if profile == 'on' else np.all(m[:,2] == 0)
        result = {
            'schema': 'qeq-matched-path-capture-v1', 'status': 'validated',
            'mode': profile, 'solve_path': solve_path,
            'source': f'M3 optimized allbuffers image; {solve_path} path with unchanged PCG settings',
            'package_manifest_sha256': hashlib.sha256((ROOT/'package_manifest.json').read_bytes()).hexdigest(),
            'compiled_params': params, 'compiled_tree_sha256': base._compiled_tree_sha256(compiled),
            'input_hashes': base._input_hashes(prepared),
            'raw_sha256': hashlib.sha256((output/'raw.npz').read_bytes()).hexdigest(),
            'validation': checks,
        }
        write_json(output / 'result.json', result)
        print(json.dumps({'status': 'validated', 'mode': profile, 'solve_path': solve_path, 'cycles': capture.cycles, 'output': str(output)}), flush=True)
    except Exception as error:
        write_json(output / 'failure.json', {'status': 'validation-failed', 'error': repr(error)})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compiled', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--profile', choices=['original'], required=True)
    parser.add_argument('--solve-path', choices=['control','exact'], required=True)
    args = parser.parse_args()
    run(args.compiled, args.output, args.profile, args.solve_path)
