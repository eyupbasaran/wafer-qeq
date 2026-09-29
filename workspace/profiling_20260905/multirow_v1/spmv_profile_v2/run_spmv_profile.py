"""Matched R1/R3 raw SpMV capture for the fixed common-tolerance full solve.

The 26-field scientific capture ABI and frozen numerical validators are reused
without modification. Two physical-PE SpMV profiler arrays are saved separately.
New OFF/ON images have their own source, parameter and memory qualifications.
Hash-pinned same-geometry captures remain the 22-field scientific anchors.
No compiler, physical endpoint, one-update entrypoint or retry is exposed.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import sys

sys.dont_write_bytecode = True
import numpy as np

ROOT = Path(__file__).resolve().parent
PARENT = (ROOT / 'parent_qualification' if (ROOT / 'parent_qualification').is_dir()
          else ROOT.parent / 'solve_v1/package-v1')
PARENT_MANIFEST_SHA256 = '56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad'
DEPENDENCY_PINS = {
    'run_solve.py': '4e743a0e49b3f5e3fdfe6d115e187474af6ee687395fb2e0287f892ad16ac718',
    'run_probe.py': '62203c86cff339cd88a4aa3b590839ab57afc0dcc369028e9a6b35054d78ad7d',
    'reference.py': '90e73ef943d58913d31264661f6aba34fee23508256b3a5c51980b1f7399be9b',
    'reference_solve.py': 'c41ce5946aa4c1bf9b3d1609db2fb53120e07a6b032beeff19ce6a2b6bf7ed66',
    'packing.py': 'f95c16f76869894df5811392e97f8d676b179dea269df4a458ccc12a3cc144a7',
}


def _file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Authenticate every imported historical helper before executing its source.
# The sibling fallback permits local tests only: verify_package rejects it for
# an actual run because the package must contain its own parent_qualification.
for _name, _digest in DEPENDENCY_PINS.items():
    if _file_sha(PARENT / _name) != _digest:
        raise ValueError('Frozen driver dependency changed: ' + _name)
for _name in ('run_probe', 'reference', 'reference_solve', 'packing'):
    if _name in sys.modules:
        _loaded = Path(sys.modules[_name].__file__).resolve()
        if _loaded != (PARENT / (_name + '.py')).resolve():
            raise ValueError('Conflicting preloaded historical module: ' + _name)
sys.path.insert(0, str(PARENT))
base = _load_module(PARENT / 'run_solve.py', 'multirow_spmv_frozen_solve_driver')
numerics = base.numerics
ONE_ROW, THREE_ROWS = base.ONE_ROW, base.THREE_ROWS
require, assert_bits = base.require, base.assert_bits
sha, save_npz, write_json = base.sha, base.save_npz, base.write_json
inventory, inventory_sha, read_npz = base.inventory, base.inventory_sha, base.read_npz
read_pe, read_rows, read_time_words = base.read_pe, base.read_rows, base.read_time_words
pack_rows, local_buffer = base.pack_rows, base.local_buffer
flatten_sdk_col_major, unpack_trace = base.flatten_sdk_col_major, base.unpack_trace
INPUT_FIELDS, ROW_OUTPUTS, PE_OUTPUTS = base.INPUT_FIELDS, base.ROW_OUTPUTS, base.PE_OUTPUTS
RTOL, ATOL, MAX_ITERATIONS, TOTAL_CHARGE = base.RTOL, base.ATOL, base.MAX_ITERATIONS, base.TOTAL_CHARGE
TIME_FIELDS = frozenset(('time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'))
CORE_FIELDS = (frozenset(ROW_OUTPUTS) | frozenset(PE_OUTPUTS) | TIME_FIELDS
               | {'p_trace', 'ap_trace', 'diag', 'row_length', 'columns', 'values', 'rhs'})
PROFILE_FIELDS = {'spmv_trace_words': 330, 'spmv_profile_meta': 4}
GENERATED_FILES = frozenset(('generated/MEMCPY_XY_ROUTES.elf',
                             'generated/coord.elf', 'generated/default.elf'))
SOURCE_NAMES = ('pe_spmv_profile.csl', 'layout_spmv_profile.csl', 'spmv_profile_schema.json')
ANCHORS = {
    1: ('0-r1', '842993c726094a128ce164f3e6d08ecf154ab88af06a3a7a0aa80894c879d47c',
        'd514ccac0eea6e4b788f8987297a64b4f21e803d40e8ea6a0142e61f8525a25d'),
    3: ('1-r3', '602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b',
        'cfe339bba328d8220e9e65ce0fc9f0612c424418ad98e49a82018a1fa519507f'),
}


def verified_manifest(root, schema):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Invalid package root')
    path = root / 'package_manifest.json'
    require(path.is_file() and not path.is_symlink(), 'Missing package manifest')
    manifest = json.loads(path.read_text())
    require(manifest['schema'] == schema, 'Wrong package schema')
    entries = {}
    for entry in manifest['files']:
        name, relative = entry['path'], PurePosixPath(entry['path'])
        require(name and not relative.is_absolute() and '..' not in relative.parts
                and '\\' not in name and ':' not in name and relative.as_posix() == name,
                'Unsafe manifest path')
        require(name not in entries, 'Duplicate manifest path')
        file = root.joinpath(*relative.parts)
        require(not any(root.joinpath(*relative.parts[:i]).is_symlink()
                        for i in range(1, len(relative.parts) + 1)), 'Symlink in package path')
        require(file.is_file() and file.stat().st_size == entry['bytes']
                and sha(file) == entry['sha256'], 'Package file changed: ' + name)
        entries[name] = entry
    return manifest, entries


def verify_package():
    require(sys.flags.optimize == 0, 'Qualification requires Python assertions enabled')
    require(PARENT.resolve() == (ROOT / 'parent_qualification').resolve(),
            'Runtime requires packaged parent_qualification, not the local development fallback')
    _, entries = verified_manifest(ROOT, 'qeq-multirow-spmv-profile-package-v1')
    required = {'run_spmv_profile.py', 'spmv_analysis.py', 'memory_inspection.py',
                'parent_qualification/package_manifest.json', 'parent_evidence/completed.json'}
    required.update('generated/' + name for name in SOURCE_NAMES)
    required.update('parent_qualification/' + name for name in DEPENDENCY_PINS)
    for rows, (name, _, _) in ANCHORS.items():
        required.update('parent_evidence/captures/full/' + name + '/' + file
                        for file in ('raw.npz', 'result.json', 'input_echo.npz'))
        required.update(f'parent_evidence/builds/r{rows}/' + name for name in GENERATED_FILES)
    require(required <= entries.keys(), 'Required source or historical evidence is not manifest-bound')
    require(sha(PARENT / 'package_manifest.json') == PARENT_MANIFEST_SHA256,
            'Historical solve package identity changed')
    verified_manifest(PARENT, 'qeq-multirow-solve-package-v1')
    for name, digest in DEPENDENCY_PINS.items():
        require(sha(PARENT / name) == digest, 'Historical dependency changed: ' + name)
    require(Path(base.__file__).resolve() == (PARENT / 'run_solve.py').resolve()
            and Path(numerics.__file__).resolve() == (PARENT / 'reference_solve.py').resolve(),
            'Historical imported source root differs')
    require((RTOL, ATOL, MAX_ITERATIONS, TOTAL_CHARGE) == (5e-6, 1e-7, 128, 0.0)
            and float(numerics.RTOL) == RTOL and float(numerics.ATOL) == ATOL
            and int(numerics.MAX_ITERATIONS) == MAX_ITERATIONS, 'Solver settings changed')
    analysis = _load_module(ROOT / 'spmv_analysis.py', 'multirow_current_spmv_analysis')
    memory = _load_module(ROOT / 'memory_inspection.py', 'multirow_current_memory_inspection')
    return {'status': 'profile-and-parent-package-files-verified',
            'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
            'driver_sha256': sha(ROOT / 'run_spmv_profile.py'),
            'parent_manifest_sha256': PARENT_MANIFEST_SHA256,
            'reference_solve_sha256': DEPENDENCY_PINS['reference_solve.py'],
            'profile_analysis_sha256': sha(ROOT / 'spmv_analysis.py')}, analysis, memory


def materialization_record(preload, current, support):
    require(all(current.get(name) == item for name, item in preload.items()),
            'Compiled file changed or disappeared')
    additions = {name: item for name, item in current.items() if name not in preload}
    require(set(additions) == GENERATED_FILES, 'Runtime additions differ from the exact three SDK support ELFs')
    require(additions == support, 'Runtime support ELF identity differs from the same-geometry parent')
    return {'status': 'all-preload-files-preserved',
            'added_runtime_files': additions, 'postload_inventory': current}


def qualify_build(compiled, layout, mode, package_record, memory):
    require(layout in (ONE_ROW, THREE_ROWS) and mode in ('off', 'on'), 'SpMV supports R1/R3 OFF/ON only')
    arm = f'r{layout.rows_per_pe}-{mode}'
    require(not (ROOT / 'builds').is_symlink() and not (ROOT / 'builds' / arm).is_symlink(),
            'Symlink in compiled tree root')
    require(compiled == (ROOT / 'builds' / arm).resolve(), 'Build must be the declared package arm')
    path = ROOT / 'builds' / (arm + '-qualification.json')
    record = json.loads(path.read_text())
    require(record['schema'] == 'qeq-multirow-spmv-profile-build-v1' and record['arm'] == arm,
            'Wrong profile image qualification')
    require(record['package_manifest_sha256'] == package_record['package_manifest_sha256'],
            'Build belongs to a different package')
    require(record['source_sha256'] == {name: sha(ROOT / 'generated' / name) for name in SOURCE_NAMES},
            'Build source identity differs')
    params = json.loads((compiled / 'out.json').read_text())['params']
    expected_params = {'width': layout.width, 'height': layout.height, 'N': 105,
                       'ROWS_PER_PE': layout.rows_per_pe, 'MAX_DEGREE': 66,
                       'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8,
                       'MAX_GATHER_RECORDS': 128, 'ENABLE_PROFILE': int(mode == 'on')}
    require(set(params) == set(expected_params)
            and all(int(params[key]) == value for key, value in expected_params.items())
            and params == record['params'], 'Compiled geometry, profiling mode or solver parameter differs')
    preload = record['preload_inventory']
    require(not (GENERATED_FILES & preload.keys()), 'Preload unexpectedly contains runtime-generated files')
    support = {}
    for name in GENERATED_FILES:
        file = ROOT / 'parent_evidence/builds' / f'r{layout.rows_per_pe}' / name
        support[name] = {'bytes': file.stat().st_size, 'sha256': sha(file)}
    post_path = ROOT / 'builds' / (arm + '-postload.json')
    post = json.loads(post_path.read_text()) if post_path.is_file() else None
    if post is not None:
        require(post == materialization_record(preload, post['postload_inventory'], support),
                'Recorded postload identity is inconsistent')
    expected = preload if post is None else post['postload_inventory']
    require(inventory(compiled) == expected, 'Compiled inventory differs from its current qualification')
    paths = sorted((compiled / 'bin').glob('*.elf'))
    require(record['physical_pes'] == layout.npe and len(paths) == layout.npe, 'Wrong number of physical PE ELFs')
    parsed = []
    for file in paths:
        items = memory.sections(file)
        require(bool(items), 'No allocated low-address ELF sections')
        allocated = sorted((item['address'], item['address'] + item['bytes']) for item in items if item['bytes'])
        require(all(0 <= start < end <= 48 * 1024 for start, end in allocated), 'Section exceeds 48 KiB')
        require(all(left[1] <= right[0] for left, right in zip(allocated, allocated[1:])),
                'Overlapping low-address allocated sections')
        parsed.append({'file': file.name, 'sections': items,
                       'low_memory_high_water_bytes': max(item['address'] + item['bytes'] for item in items)})
    require(parsed == record['per_pe_memory']
            and max(item['low_memory_high_water_bytes'] for item in parsed)
            == record['max_low_memory_high_water_bytes'], 'ELF memory qualification differs')
    return {'arm': arm, 'preload_inventory': preload, 'expected_inventory': expected,
            'prior_postload': post, 'support_files': support, 'params': params,
            'qualification': {'status': 'source-parameters-inventory-and-elf-fit-rechecked',
                              'qualification_sha256': sha(path),
                              'preload_inventory_sha256': inventory_sha(preload),
                              'current_inventory_sha256': inventory_sha(expected),
                              'max_low_memory_high_water_bytes': record['max_low_memory_high_water_bytes'],
                              'memory_caveat': 'Allocated low-address ELF sections; not a stack bound or physical qualification.'}}


def qualify_anchor(frozen, layout, oracle):
    require(layout in (ONE_ROW, THREE_ROWS), 'SpMV supports R1/R3 only')
    name, raw_hash, result_hash = ANCHORS[layout.rows_per_pe]
    folder = ROOT / 'parent_evidence/captures/full' / name
    require(sha(folder / 'raw.npz') == raw_hash and sha(folder / 'result.json') == result_hash,
            'Frozen same-geometry full anchor changed')
    completed = json.loads((ROOT / 'parent_evidence/completed.json').read_text())
    require(completed['status'] == 'two-one-update-and-four-full-captures-complete'
            and completed['physical_endpoint'] is None, 'Incomplete historical full campaign')
    ledger = [item for item in completed['runs'] if item['name'] == name and item['stage'] == 'solve']
    require(len(ledger) == 1 and ledger[0]['raw_sha256'] == raw_hash
            and ledger[0]['result_sha256'] == result_hash, 'Historical completion ledger differs')
    record = json.loads((folder / 'result.json').read_text())
    require(record['schema'] == 'qeq-multirow-solve-capture-v1'
            and record['status'] == 'validated' and record['stage'] == 'solve'
            and record['layout'] == asdict(layout) and record['physical_endpoint'] is None
            and record['convergence_claim'] is True and record['solve_path'] == 'control',
            'Wrong historical anchor result')
    require(record['solver_settings'] == base.solver_settings('solve')
            and record['package_manifest_sha256'] == PARENT_MANIFEST_SHA256
            and record['driver_sha256'] == DEPENDENCY_PINS['run_solve.py']
            and record['reference_solve_sha256'] == DEPENDENCY_PINS['reference_solve.py'],
            'Historical anchor settings or source identity differs')
    require(record['input_hashes'] == frozen.input_hashes
            and record['raw_sha256'] == raw_hash
            and record['input_echo_sha256'] == sha(folder / 'input_echo.npz'), 'Historical raw or input binding differs')
    arrays, echo = read_npz(folder / 'raw.npz'), read_npz(folder / 'input_echo.npz')
    require(set(arrays) == CORE_FIELDS and len(arrays) == 26, 'Historical core ABI differs')
    for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
        assert_bits(arrays[key], frozen.inputs[key], 'historical immutable input ' + key)
    science = numerics.validate_full(arrays, frozen, layout, input_echo=echo, oracle=oracle)
    timing = base.validate_times(arrays, layout)
    require(timing == record['timing_validation'], 'Historical recorded timing differs from raw words')
    return arrays, {'status': 'frozen-full-anchor-revalidated', 'capture': name,
                    'raw_sha256': raw_hash, 'result_sha256': result_hash,
                    'science_validation': science, 'timing_validation': timing}


def compare_science(arrays, anchor):
    require(set(arrays) == CORE_FIELDS and len(arrays) == 26, 'New core capture ABI differs')
    keys = sorted(CORE_FIELDS - TIME_FIELDS)
    require(len(keys) == 22, 'Unexpected scientific parity field count')
    for key in keys:
        assert_bits(arrays[key], anchor[key], 'same-geometry historical science ' + key)
    return {'status': 'bitwise-identical-to-same-geometry-parent', 'fields': keys,
            'field_count': len(keys), 'timing_fields_excluded': sorted(TIME_FIELDS)}


def run(compiled, output, rows_per_pe, profile, preflight_only=False):
    require(rows_per_pe in (1, 3) and profile in ('off', 'on'), 'Unknown geometry or profiler mode; R1/R3 OFF/ON only')
    layout = ONE_ROW if rows_per_pe == 1 else THREE_ROWS
    compiled, output = Path(compiled).resolve(strict=True), Path(output).resolve()
    require(output != compiled and compiled not in output.parents and output not in compiled.parents,
            'Capture directory must be separate from the compiled tree')
    output.mkdir(parents=True, exist_ok=False)
    try:
        package_record, analysis, memory = verify_package()
        write_json(output / 'package_recheck.json', package_record)
        build = qualify_build(compiled, layout, profile, package_record, memory)
        write_json(output / 'qualification_recheck.json', build['qualification'])
        frozen = numerics.load_frozen_inputs(PARENT / 'probe_qualification')
        oracle, preflight = base.host_preflight(frozen, layout, 'solve', output)
        require(np.array_equal(oracle['result'].stats, np.array([46, 45, 46, 0, 0, 0, 6, 7], np.uint32)),
                'Frozen common-tolerance host path changed')
        anchor, anchor_record = qualify_anchor(frozen, layout, oracle)
        write_json(output / 'anchor_recheck.json', anchor_record)
        if preflight_only:
            write_json(output / 'preflight_only.json', {'status': 'passed', 'scientific_runtime_executed': False})
            return
        # Every source, image, host and historical-anchor gate precedes SDK import.
        from cerebras.sdk.runtime.sdkruntimepybind import MemcpyDataType, MemcpyOrder, SdkRuntime
        require(inventory(compiled) == build['expected_inventory'], 'Qualified image changed before runtime')
        runtime = output / 'runtime'
        runtime.mkdir()
        previous_cwd, runner, runtime_error = Path.cwd(), None, None
        arrays, profile_arrays = {}, {}
        try:
            os.chdir(runtime)
            runner = SdkRuntime(str(compiled), cmaddr=None, suppress_simfab_trace=True)
            names = ({item[0] for item in INPUT_FIELDS.values()} | {item[0] for item in ROW_OUTPUTS.values()}
                     | {item[0] for item in PE_OUTPUTS.values()} | TIME_FIELDS | {'p_trace', 'ap_trace'}
                     | set(PROFILE_FIELDS))
            symbols = {name: runner.get_id(name) for name in names}
            word32, word16, order = MemcpyDataType.MEMCPY_32BIT, MemcpyDataType.MEMCPY_16BIT, MemcpyOrder.COL_MAJOR
            runner.load()
            runner.run()
            for key, (symbol, _) in INPUT_FIELDS.items():
                local = local_buffer(pack_rows(frozen.inputs[key], layout), layout)
                runner.memcpy_h2d(symbols[symbol], flatten_sdk_col_major(local, layout),
                                  0, 0, layout.width, layout.height, local.shape[2],
                                  streaming=False, data_type=word32, order=order, nonblock=False)
            echo = {key: read_rows(runner, symbols[symbol], shape, frozen.inputs[key].dtype, layout, word32, order)
                    for key, (symbol, shape) in INPUT_FIELDS.items()}
            save_npz(output / 'input_echo.npz', echo)
            write_json(output / 'transfer_validation.json', numerics.validate_input_echo(echo, frozen, layout))
            for entry in ('enable_timer', 'sync', 'reference_timestamps'):
                runner.launch(entry, nonblock=False)
            runner.launch('solve_control', np.int16(MAX_ITERATIONS), np.float32(RTOL),
                          np.float32(ATOL), np.float32(TOTAL_CHARGE), nonblock=False)
            for key, (symbol, shape, dtype) in ROW_OUTPUTS.items():
                arrays[key] = read_rows(runner, symbols[symbol], shape, dtype, layout, word32, order)
            for key, (symbol, length, dtype) in PE_OUTPUTS.items():
                arrays[key] = read_pe(runner, symbols[symbol], length, dtype, layout, word32, order)
            for key in ('p_trace', 'ap_trace'):
                physical = read_pe(runner, symbols[key], 256 * layout.rows_per_pe, np.float32, layout, word32, order)
                arrays[key] = unpack_trace(physical.reshape(layout.height, layout.width, 128, layout.rows_per_pe, 2), layout)
            for key, length in (('time_words', 6), ('time_ref', 3), ('gather_time_words', 6), ('gather_trace_words', 768)):
                arrays[key] = read_time_words(runner, symbols[key], length, layout, word16, order)
            arrays['gather_trace_words'] = arrays['gather_trace_words'].reshape(layout.npe, 128, 6)
            for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
                symbol, shape = INPUT_FIELDS[key]
                arrays[key] = read_rows(runner, symbols[symbol], shape, frozen.inputs[key].dtype, layout, word32, order)
            # Preserve complete science even if a subsequent profiler transfer fails.
            save_npz(output / 'raw.npz', arrays)
            for key, length in PROFILE_FIELDS.items():
                if key == 'spmv_trace_words':
                    # One timestamp halfword per uint32 staging word; preserve
                    # physical PEs and event-major start/end triples exactly.
                    words = read_time_words(runner, symbols[key], length, layout, word16, order)
                    profile_arrays[key] = words.reshape(layout.npe, 55, 6)
                else:
                    profile_arrays[key] = read_pe(runner, symbols[key], length, np.uint32, layout, word32, order)
            save_npz(output / 'profile.npz', profile_arrays)
        except BaseException as error:
            runtime_error = error
            if arrays and not (output / 'raw.npz').exists():
                save_npz(output / 'partial_raw.npz', arrays)
            if profile_arrays and not (output / 'profile.npz').exists():
                save_npz(output / 'partial_profile.npz', profile_arrays)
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
        post = materialization_record(build['preload_inventory'], inventory(compiled), build['support_files'])
        if build['prior_postload'] is not None:
            require(post == build['prior_postload'], 'Compiled postload tree changed during repeated runtime')
        write_json(output / 'postload.json', post)
        for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
            assert_bits(arrays[key], frozen.inputs[key], 'postsolve immutable input ' + key)
        science = numerics.validate_full(arrays, frozen, layout, input_echo=echo, oracle=oracle)
        timing = base.validate_times(arrays, layout)
        parity = compare_science(arrays, anchor)
        profile_validation = analysis.validate_profile(profile_arrays, arrays, layout, profile == 'on')
        write_json(output / 'result.json', {
            'schema': 'qeq-multirow-spmv-profile-capture-v1', 'status': 'validated',
            'stage': 'solve', 'solve_path': 'control', 'profile': profile, 'arm': build['arm'],
            'layout': asdict(layout), 'solver_settings': base.solver_settings('solve'),
            'compiled_params': build['params'],
            'compiled_inventory_sha256': inventory_sha(post['postload_inventory']),
            'preload_inventory_sha256': inventory_sha(build['preload_inventory']),
            'qualification': build['qualification'], 'host_preflight': preflight,
            'parent_anchor': anchor_record, 'parent_science_parity': parity,
            **package_record, 'status': 'validated',
            'input_hashes': frozen.input_hashes, 'raw_sha256': sha(output / 'raw.npz'),
            'input_echo_sha256': sha(output / 'input_echo.npz'),
            'profile_sha256': sha(output / 'profile.npz'), 'postload_sha256': sha(output / 'postload.json'),
            'science_validation': science, 'timing_validation': timing, 'profile_validation': profile_validation,
            'physical_endpoint': None, 'automatic_retry': False, 'convergence_claim': True,
            'profile_scope': 'Raw timestamps around 55 fused local SpMV calls on the declared physical R1/R3 geometry; instrumented durations exclude vector communication and do not form a full phase decomposition.'})
        print(json.dumps({'status': 'validated', 'arm': build['arm'], 'cycles': timing['whole_cycles'],
                          'output': str(output)}), flush=True)
    except BaseException as error:
        write_json(output / 'failure.json', {'status': 'stopped', 'error': repr(error), 'automatic_retry': False})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiled', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--rows-per-pe', type=int, choices=[1, 3], required=True)
    parser.add_argument('--profile', choices=['off', 'on'], required=True)
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    run(args.compiled, args.output, args.rows_per_pe, args.profile, args.preflight_only)
