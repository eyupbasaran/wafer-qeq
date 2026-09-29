"""Staged simulator driver using the unchanged probe-qualified multirow images.

one_update_control is a fixed one-update diagnostic and makes no convergence
claim. solve_control uses common RTOL=5e-6, ATOL=1e-7, max128, Q=0, and requires
validated one-update captures from both geometries before importing the SDK.
No compiler, exact path, physical endpoint or automatic retry is available.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys

sys.dont_write_bytecode = True
import numpy as np

ROOT = Path(__file__).resolve().parent
DEPENDENCY_ROOT = ROOT if (ROOT / 'run_probe.py').is_file() else ROOT.parent / 'device_v1'
sys.path.insert(0, str(DEPENDENCY_ROOT))
sys.path.insert(0, str(ROOT))
from run_probe import (assert_bits, flatten_sdk_col_major, local_buffer,
                       pack_rows, read_pe, read_rows, save_npz, sha, write_json)
from reference import (ONE_ROW, THREE_ROWS, load_frozen_inputs, require,
                       validate_input_echo, validate_probe)
import reference_solve as numerics
from packing import unpack_trace

RTOL, ATOL, MAX_ITERATIONS, TOTAL_CHARGE = 5.0e-6, 1.0e-7, 128, 0.0
STAGES = ('one_update', 'solve')
U48_MASK, U48_HALF = (1 << 48) - 1, 1 << 47
INPUT_FIELDS = {
    'diag': ('diag', ()), 'row_length': ('row_length', ()),
    'columns': ('columns', (66,)), 'values': ('values', (66,)),
    'rhs': ('rhs_local', (2,)), 'initial_x': ('x_local', (2,)),
}
ROW_OUTPUTS = {
    'x': ('x_local', (2,), np.float32),
    'residual': ('r_local', (2,), np.float32),
    'z': ('z_local', (2,), np.float32), 'p': ('p_local', (2,), np.float32),
    'ap': ('ap_local', (2,), np.float32),
    'fresh_residual': ('fresh_r_local', (2,), np.float32),
    'q': ('q_local', (), np.float32), 'row_ids': ('row_ids', (), np.uint32),
}
PE_OUTPUTS = {
    'diagnostics': ('diagnostics', 12, np.float32),
    'metrics': ('metrics', 16, np.float32), 'stats': ('stats', 8, np.uint32),
    'status_words': ('status', 4, np.uint32),
    'path_audit': ('path_audit', 5, np.uint32),
    'active_trace': ('active_trace', 128, np.uint32),
    'gathered_p': ('global_vector', 210, np.float32),
}


def inventory(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Invalid inventory root')
    paths = sorted(root.rglob('*'))
    require(not any(p.is_symlink() for p in paths), 'Symlink in inventory')
    return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size,
                                          'sha256': sha(p)}
            for p in paths if p.is_file()}


def inventory_sha(items):
    return hashlib.sha256(json.dumps(items, sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest()


def read_npz(path):
    with np.load(path, allow_pickle=False) as archive:
        return {key: archive[key].copy() for key in archive.files}


def qualify_build(qualification, compiled, layout):
    """Bind the complete probe campaign, raw gates and exact postload image."""
    qualification = Path(qualification).resolve(strict=True)
    arm = f'r{layout.rows_per_pe}'
    manifest_path = qualification / 'package_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    require(manifest['schema'] == 'qeq-multirow-probe-package-v1', 'Wrong probe package')
    entries = {}
    for entry in manifest['files']:
        relative = PurePosixPath(entry['path'])
        require(not relative.is_absolute() and '..' not in relative.parts
                and '\\' not in entry['path'] and ':' not in entry['path'], 'Unsafe manifest path')
        require(entry['path'] not in entries, 'Duplicate manifest path')
        path = qualification.joinpath(*relative.parts)
        require(path.is_file() and not path.is_symlink(), 'Missing probe package file')
        require(path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'],
                'Probe package file changed: ' + entry['path'])
        entries[entry['path']] = entry
    # Future driver may be a separate file, but reused helpers/reference must
    # be exactly the ones reviewed and packaged for this qualification.
    for name in ('run_probe.py', 'reference.py', 'packing.py'):
        local = DEPENDENCY_ROOT / name
        if name == 'packing.py' and not local.is_file():
            local = DEPENDENCY_ROOT.parent / name
        require(name in entries and sha(local) == entries[name]['sha256'],
                'Staged driver dependency differs from probe package: ' + name)
    completed = json.loads((qualification / 'completed.json').read_text())
    require(completed['status'] == 'two-geometries-probe-qualified'
            and completed['full_solve_executed'] is False, 'Probe campaign is incomplete')
    capture = qualification / 'captures' / arm
    result = json.loads((capture / 'result.json').read_text())
    require(result['schema'] == 'qeq-multirow-probe-v1'
            and result['status'] == 'validated'
            and result['layout'] == asdict(layout)
            and result['scientific_solve_executed'] is False
            and result['physical_endpoint'] is None, 'Wrong probe result')
    require(result['package_manifest_sha256'] == sha(manifest_path), 'Probe package binding differs')
    require(result['raw_sha256'] == sha(capture / 'raw.npz')
            and result['input_echo_sha256'] == sha(capture / 'input_echo.npz'), 'Probe raw binding differs')
    pre = json.loads((qualification / 'experiment_builds.json').read_text())[arm]
    post_path = qualification / 'builds' / (arm + '-postload.json')
    post = json.loads(post_path.read_text())
    require(post['status'] == 'all-preload-files-preserved', 'Probe image preservation failed')
    expected = post['postload_inventory']
    require(all(expected.get(name) == item for name, item in pre['preload_inventory'].items()),
            'A preloaded image file changed')
    added = {name: item for name, item in expected.items() if name not in pre['preload_inventory']}
    require(added == post['added_runtime_files'] and set(added) <= {
        'generated/MEMCPY_XY_ROUTES.elf', 'generated/coord.elf', 'generated/default.elf'},
        'Unexpected runtime materialization')
    require(inventory(compiled) == expected, 'Requested compiled tree differs from qualified postload tree')
    params = json.loads((Path(compiled) / 'out.json').read_text())['params']
    required = {'width': layout.width, 'height': layout.height, 'N': 105,
                'ROWS_PER_PE': layout.rows_per_pe, 'MAX_DEGREE': 66,
                'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8, 'MAX_GATHER_RECORDS': 128}
    require(all(int(params[key]) == value for key, value in required.items()), 'Wrong compiled parameters')
    require(params == pre['params'] == result['compiled_params'], 'Compiled parameter provenance differs')
    frozen = load_frozen_inputs(qualification)
    require(result['input_hashes'] == frozen.input_hashes, 'Probe input identity differs')
    validate_input_echo(read_npz(capture / 'input_echo.npz'), frozen, layout)
    probe_checks = validate_probe(read_npz(capture / 'raw.npz'), frozen, layout)
    return frozen, expected, params, {
        'status': 'qualified-probe-and-image-rechecked',
        'package_manifest_sha256': sha(manifest_path),
        'probe_result_sha256': sha(capture / 'result.json'),
        'probe_raw_sha256': sha(capture / 'raw.npz'),
        'postload_record_sha256': sha(post_path),
        'compiled_inventory_sha256': inventory_sha(expected),
        'probe_validation': probe_checks,
    }


def solver_settings(stage):
    require(stage in STAGES, 'Unknown stage')
    if stage == 'one_update':
        return {'entrypoint': 'one_update_control', 'max_iterations': 1,
                'rtol': 0.0, 'atol': 1.0e-10, 'total_charge': 0.0,
                'diagnostic_one_update': True}
    return {'entrypoint': 'solve_control', 'max_iterations': MAX_ITERATIONS,
            'rtol': RTOL, 'atol': ATOL, 'total_charge': TOTAL_CHARGE,
            'diagnostic_one_update': False}


def verify_new_package():
    manifest_path = ROOT / 'package_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    require(manifest['schema'] == 'qeq-multirow-solve-package-v1', 'Wrong staged package')
    entries = {}
    for entry in manifest['files']:
        relative = PurePosixPath(entry['path'])
        require(not relative.is_absolute() and '..' not in relative.parts
                and '\\' not in entry['path'] and ':' not in entry['path'], 'Unsafe staged path')
        require(entry['path'] not in entries, 'Duplicate staged path')
        path = ROOT.joinpath(*relative.parts)
        require(path.is_file() and not path.is_symlink(), 'Missing staged file')
        require(path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'],
                'Staged package file changed: ' + entry['path'])
        entries[entry['path']] = entry
    for name in ('run_solve.py', 'reference_solve.py', 'run_probe.py', 'reference.py', 'packing.py'):
        require(name in entries and sha(ROOT / name) == entries[name]['sha256'],
                'Staged driver dependency is not bound: ' + name)
    require(Path(numerics.__file__).resolve() == (ROOT / 'reference_solve.py').resolve(),
            'New reference imported from a different source root')
    require(float(numerics.RTOL) == RTOL and float(numerics.ATOL) == ATOL
            and int(numerics.MAX_ITERATIONS) == MAX_ITERATIONS,
            'New reference solver settings differ')
    return {'status': 'all-staged-package-files-verified',
            'package_manifest_sha256': sha(manifest_path),
            'driver_sha256': sha(ROOT / 'run_solve.py'),
            'reference_solve_sha256': sha(ROOT / 'reference_solve.py')}


def host_preflight(frozen, layout, stage, output=None):
    """Every stage has a host oracle; only full solves claim convergence."""
    require(stage in STAGES, 'Unknown stage')
    if stage == 'one_update':
        oracle = numerics.one_update_reference(frozen, layout)
        expected = oracle['expected']
        require(np.all(expected['stats'] == np.asarray([1, 1, 1, 7, 7, 5, 0, 0], np.uint32)),
                'Unexpected one-update oracle status')
        report = {'status': 'diagnostic-host-oracle-computed', 'stage': stage,
                  'solver_settings': solver_settings(stage), 'convergence_claim': False,
                  'chemistry_claim': False, 'sdk_imported': False}
        arrays = {key: value for key, value in expected.items() if isinstance(value, np.ndarray)}
    else:
        oracle = numerics.solve_reference(frozen, layout)
        result = oracle['result']
        arrays = {'stats': result.stats, 'metrics': result.metrics,
                  'x': result.auxiliary, 'q': result.charges,
                  'p_trace': oracle['p_trace'], 'ap_trace': oracle['ap_trace']}
        if output is not None:
            save_npz(Path(output) / 'host_oracle.npz', arrays)
        require(np.all(result.stats[3:6] == 0), 'Host full solve did not converge with valid charges')
        require(0 < int(result.stats[0]) <= MAX_ITERATIONS, 'Invalid host iteration count')
        require(np.all(np.isfinite(result.metrics)), 'Nonfinite host metrics')
        # No chemistry limits override: same thresholds as the probe-qualified
        # source campaign. The common solve tolerance is explicitly tighter.
        chemistry = frozen.m1.validate_candidate(frozen.prepared, result.charges,
                                                 float(result.metrics[0]), total_charge=TOTAL_CHARGE)
        report = {'status': 'unchanged-host-chemistry-gates-passed', 'stage': stage,
                  'solver_settings': solver_settings(stage), 'convergence_claim': True,
                  'stats': result.stats.tolist(), 'chemistry': asdict(chemistry),
                  'chemistry_thresholds_relaxed': False, 'sdk_imported': False}
    if output is not None:
        if stage == 'one_update':
            save_npz(Path(output) / 'host_oracle.npz', arrays)
        write_json(Path(output) / 'host_preflight.json', report)
    return oracle, report


def qualify_one_steps(one_step_root, qualification, frozen, package_record):
    """Recheck both independent one-update captures; a status label is insufficient."""
    require(one_step_root is not None, 'Full solve requires both one-update captures')
    root = Path(one_step_root).resolve(strict=True)
    records = {}
    for layout in (ONE_ROW, THREE_ROWS):
        arm = f'r{layout.rows_per_pe}'
        capture = root / arm
        result = json.loads((capture / 'result.json').read_text())
        require(result['schema'] == 'qeq-multirow-solve-capture-v1'
                and result['status'] == 'validated' and result['stage'] == 'one_update'
                and result['layout'] == asdict(layout)
                and result['convergence_claim'] is False
                and result['physical_endpoint'] is None, 'Wrong one-update record')
        require(result['solver_settings'] == solver_settings('one_update'), 'Wrong one-update settings')
        require(result['package_manifest_sha256'] == package_record['package_manifest_sha256']
                and result['driver_sha256'] == package_record['driver_sha256']
                and result['reference_solve_sha256'] == package_record['reference_solve_sha256'],
                'One-update package/dependency identity differs')
        require(result['input_hashes'] == frozen.input_hashes, 'One-update input identity differs')
        require(result['raw_sha256'] == sha(capture / 'raw.npz')
                and result['input_echo_sha256'] == sha(capture / 'input_echo.npz'),
                'One-update raw/echo identity differs')
        post = json.loads((Path(qualification) / 'builds' / (arm + '-postload.json')).read_text())
        require(result['compiled_inventory_sha256'] == inventory_sha(post['postload_inventory']),
                'One-update image differs from probe-qualified image')
        require(result['qualification']['package_manifest_sha256'] ==
                sha(Path(qualification) / 'package_manifest.json'), 'One-update probe package differs')
        arrays, echo = read_npz(capture / 'raw.npz'), read_npz(capture / 'input_echo.npz')
        for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
            assert_bits(arrays[key], frozen.inputs[key], 'one-update immutable input ' + key)
        science = numerics.validate_one_update(arrays, frozen, layout, input_echo=echo)
        timing = validate_times(arrays, layout)
        require(timing['gather_count'] == 1, 'One-update has multiple gathers')
        records[arm] = {'result_sha256': sha(capture / 'result.json'),
                        'raw_sha256': sha(capture / 'raw.npz'),
                        'input_echo_sha256': sha(capture / 'input_echo.npz'),
                        'science_validation': science, 'timing_validation': timing}
    return {'status': 'both-one-update-captures-revalidated', 'captures': records}


def read_time_words(runner, symbol, length, layout, datatype, order):
    # SDK MEMCPY_16BIT uses a uint32 host staging word per returned halfword,
    # matching the original runner. The canonical raw artifact is uint16.
    staging = read_pe(runner, symbol, length, np.uint32, layout, datatype, order)
    require(np.all(staging <= np.iinfo(np.uint16).max), 'Timestamp exceeds a halfword')
    return staging.astype(np.uint16)


def decode_u48(words):
    require(words.dtype == np.uint16 and words.shape[-1] == 3, 'Malformed timestamp words')
    return (words[..., 0].astype(np.uint64)
            | (words[..., 1].astype(np.uint64) << np.uint64(16))
            | (words[..., 2].astype(np.uint64) << np.uint64(32)))


def validate_times(arrays, layout):
    """Original distance correction and U48 checks with physical W/H/NPE."""
    for key, shape in (('time_words', (layout.npe, 6)),
                       ('time_ref', (layout.npe, 3)),
                       ('gather_time_words', (layout.npe, 6)),
                       ('gather_trace_words', (layout.npe, 128, 6))):
        require(arrays[key].dtype == np.uint16 and arrays[key].shape == shape,
                'Wrong timestamp shape/dtype: ' + key)
    audit = arrays['path_audit']
    require(audit.shape == (layout.npe, 5) and audit.dtype == np.uint32, 'Wrong path audit')
    require(np.all(audit == audit[0]), 'Unreplicated path audit')
    count = int(audit[0, 1])
    require(0 < count <= 128 and np.array_equal(audit[0], [0, count, count, 0, 0]), 'Invalid gather count')
    require(np.all(arrays['gather_trace_words'][:, count:] == 0), 'Nonzero unused timestamps')
    assert_bits(arrays['gather_time_words'], arrays['gather_trace_words'][:, count - 1].copy(),
                'last gather timestamp alias')
    ranks = np.arange(layout.npe, dtype=np.int64)
    correction = layout.width + layout.height - 2 - (ranks % layout.width + ranks // layout.width)
    reference = (decode_u48(arrays['time_ref']) - correction.astype(np.uint64)) & np.uint64(U48_MASK)
    def relative(words, refs):
        value = (decode_u48(words) - refs) & np.uint64(U48_MASK)
        require(np.all(value < np.uint64(U48_HALF)), 'Timestamp precedes corrected reference')
        return value.astype(np.int64)
    starts = relative(arrays['time_words'][:, :3], reference)
    ends = relative(arrays['time_words'][:, 3:], reference)
    gs = relative(arrays['gather_trace_words'][:, :count, :3], reference[:, None])
    ge = relative(arrays['gather_trace_words'][:, :count, 3:], reference[:, None])
    require(np.all(ends >= starts), 'Whole end precedes start')
    require(np.all((starts[:, None] <= gs) & (gs <= ge) & (ge <= ends[:, None])),
            'Gather interval outside whole solve')
    require(np.all(ge[:, :-1] <= gs[:, 1:]), 'Gather event order violated')
    whole = int(ends.max() - starts.min())
    envelopes = ge.max(axis=0) - gs.min(axis=0)
    require(whole > 0 and np.all(envelopes > 0), 'Nonpositive timing envelope')
    origin = int(starts.min())
    return {'status': 'validated', 'whole_cycles': whole, 'gather_count': count,
            'gather_event_envelope_cycles': envelopes.tolist(),
            'gather_envelope_sum_cycles': int(envelopes.sum()),
            'gather_scope': 'gather_p launch-to-callback only; excludes buffer preparation and all other communication',
            'whole_start_common_origin_cycles': (starts - origin).tolist(),
            'whole_end_common_origin_cycles': (ends - origin).tolist(),
            'per_pe_gather_duration_cycles': (ge - gs).tolist(),
            'physical_pes': layout.npe, 'geometry': [layout.width, layout.height],
            'hardware_claim': False}


def run(compiled, output, rows_per_pe, qualification, stage, one_step_root=None, preflight_only=False):
    require(stage in STAGES, 'Unknown stage')
    layout = {1: ONE_ROW, 3: THREE_ROWS}[rows_per_pe]
    compiled = Path(compiled).resolve(strict=True)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    try:
        package_record = verify_new_package()
        write_json(output / 'package_recheck.json', package_record)
        frozen, expected_image, params, qualification_record = qualify_build(qualification, compiled, layout)
        write_json(output / 'qualification_recheck.json', qualification_record)
        one_step_record = None
        if stage == 'solve':
            one_step_record = qualify_one_steps(one_step_root, qualification, frozen, package_record)
            write_json(output / 'one_step_recheck.json', one_step_record)
        oracle, preflight = host_preflight(frozen, layout, stage, output)
        if preflight_only:
            write_json(output / 'preflight_only.json', {'status': 'passed', 'scientific_runtime_executed': False})
            return
        # This import is deliberately after every qualification and host gate.
        from cerebras.sdk.runtime.sdkruntimepybind import MemcpyDataType, MemcpyOrder, SdkRuntime
        require(inventory(compiled) == expected_image, 'Qualified image changed before runtime')
        runtime = output / 'runtime'
        runtime.mkdir()
        previous_cwd = Path.cwd()
        runner = None
        arrays = {}
        runtime_error = None
        try:
            os.chdir(runtime)
            runner = SdkRuntime(str(compiled), cmaddr=None, suppress_simfab_trace=True)
            names = ({item[0] for item in INPUT_FIELDS.values()}
                     | {item[0] for item in ROW_OUTPUTS.values()}
                     | {item[0] for item in PE_OUTPUTS.values()}
                     | {'p_trace', 'ap_trace', 'time_words', 'time_ref',
                        'gather_trace_words', 'gather_time_words'})
            symbols = {name: runner.get_id(name) for name in names}
            word32, word16 = MemcpyDataType.MEMCPY_32BIT, MemcpyDataType.MEMCPY_16BIT
            order = MemcpyOrder.COL_MAJOR
            runner.load()
            runner.run()
            for key, (symbol, _) in INPUT_FIELDS.items():
                local = local_buffer(pack_rows(frozen.inputs[key], layout), layout)
                runner.memcpy_h2d(symbols[symbol], flatten_sdk_col_major(local, layout),
                                  0, 0, layout.width, layout.height, local.shape[2],
                                  streaming=False, data_type=word32, order=order, nonblock=False)
            echo = {key: read_rows(runner, symbols[symbol], shape, frozen.inputs[key].dtype,
                                   layout, word32, order)
                    for key, (symbol, shape) in INPUT_FIELDS.items()}
            save_npz(output / 'input_echo.npz', echo)
            echo_checks = validate_input_echo(echo, frozen, layout)
            write_json(output / 'transfer_validation.json', echo_checks)
            for entry in ('enable_timer', 'sync', 'reference_timestamps'):
                runner.launch(entry, nonblock=False)
            if stage == 'one_update':
                runner.launch('one_update_control', nonblock=False)
            else:
                runner.launch('solve_control', np.int16(MAX_ITERATIONS), np.float32(RTOL),
                              np.float32(ATOL), np.float32(TOTAL_CHARGE), nonblock=False)
            for key, (symbol, shape, dtype) in ROW_OUTPUTS.items():
                arrays[key] = read_rows(runner, symbols[symbol], shape, dtype, layout, word32, order)
            for key, (symbol, length, dtype) in PE_OUTPUTS.items():
                arrays[key] = read_pe(runner, symbols[symbol], length, dtype, layout, word32, order)
            for key in ('p_trace', 'ap_trace'):
                physical = read_pe(runner, symbols[key], 256 * layout.rows_per_pe,
                                   np.float32, layout, word32, order)
                logical = physical.reshape(layout.height, layout.width, 128, layout.rows_per_pe, 2)
                arrays[key] = unpack_trace(logical, layout)
            for key, length in (('time_words', 6), ('time_ref', 3),
                                ('gather_time_words', 6), ('gather_trace_words', 768)):
                arrays[key] = read_time_words(runner, symbols[key], length, layout, word16, order)
            arrays['gather_trace_words'] = arrays['gather_trace_words'].reshape(layout.npe, 128, 6)
            # Matrix and rhs are immutable inputs; x is intentionally overwritten.
            for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
                symbol, shape = INPUT_FIELDS[key]
                arrays[key] = read_rows(runner, symbols[symbol], shape, frozen.inputs[key].dtype,
                                       layout, word32, order)
            save_npz(output / 'raw.npz', arrays)
        except BaseException as error:
            runtime_error = error
            if arrays and not (output / 'raw.npz').exists():
                save_npz(output / 'partial_raw.npz', arrays)
            raise
        finally:
            try:
                if runner is not None:
                    try:
                        runner.stop()
                    except Exception as error:
                        write_json(output / 'runtime_stop_failure.json', {'error': repr(error)})
                        if runtime_error is None:
                            raise
            finally:
                os.chdir(previous_cwd)
        require(inventory(compiled) == expected_image, 'Qualified image changed during full runtime')
        for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
            assert_bits(arrays[key], frozen.inputs[key], 'postsolve immutable input ' + key)
        validator = numerics.validate_one_update if stage == 'one_update' else numerics.validate_full
        science = validator(arrays, frozen, layout, input_echo=echo, oracle=oracle)
        timing = validate_times(arrays, layout)
        if stage == 'one_update':
            require(timing['gather_count'] == 1, 'One-update capture must contain one gather')
        write_json(output / 'result.json', {
            'schema': 'qeq-multirow-solve-capture-v1', 'status': 'validated',
            'stage': stage, 'solver_settings': solver_settings(stage),
            'convergence_claim': stage == 'solve', 'solve_path': 'control', 'layout': asdict(layout),
            'compiled_params': params, 'compiled_inventory_sha256': inventory_sha(expected_image),
            'qualification': qualification_record, 'host_preflight': preflight,
            'one_step_qualification': one_step_record,
            'package_manifest_sha256': package_record['package_manifest_sha256'],
            'input_hashes': frozen.input_hashes, 'raw_sha256': sha(output / 'raw.npz'),
            'input_echo_sha256': sha(output / 'input_echo.npz'),
            'driver_sha256': package_record['driver_sha256'],
            'reference_sha256': sha(ROOT / 'reference.py'),
            'reference_solve_sha256': package_record['reference_solve_sha256'],
            'science_validation': science, 'timing_validation': timing,
            'physical_endpoint': None, 'automatic_retry': False,
            'timing_comparison_to_old_source_qualified': False})
        print(json.dumps({'status': 'validated', 'stage': stage, 'rows_per_pe': rows_per_pe,
                          'cycles': timing['whole_cycles'], 'output': str(output)}), flush=True)
    except BaseException as error:
        write_json(output / 'failure.json', {'status': 'stopped', 'error': repr(error),
                                             'automatic_retry': False})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=list(STAGES), required=True)
    parser.add_argument('--compiled', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--qualification', default=str(ROOT / 'probe_qualification'),
                        help='Complete probe campaign root, including package, builds and captures')
    parser.add_argument('--rows-per-pe', type=int, choices=[1, 3], required=True)
    parser.add_argument('--one-step-root', help='Both qualified one-update captures in r1 and r3 subdirectories')
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    run(args.compiled, args.output, args.rows_per_pe, args.qualification,
        args.stage, args.one_step_root, args.preflight_only)
