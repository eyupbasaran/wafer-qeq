"""Separate ordinary-chi source/storage-v2/known-answer qualification.

No SDK, compiler, simulator, transport or scientific solver is invoked here.
The source audit independently reconstructs each tile from the frozen input.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import runtime_once as transport
import static_init_once as custody
from numerical_oracle import load_oracle
import audit as output_audit

ANCESTOR = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=2165,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
MATRIX = output_audit.MATRIX
EXTENT_NAMES = dict(mat_vals_buf='max_local_nnz', mat_rows_buf='max_local_nnz',
    mat_col_idx_buf='max_local_nnz_cols', mat_col_loc_buf='max_local_nnz_cols',
    mat_col_len_buf='max_local_nnz_cols', y_rows_init_buf='max_local_nnz_rows',
    local_nnz='1', local_nnz_cols='1', local_nnz_rows='1')
KERNEL_IMPORT = '\nparam initialization_module;\nconst frozen_matrix = @import_module(initialization_module);'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def file_id(path):
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file: '+str(path))
    return ident(path.read_bytes())


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def module(name, path, expected):
    need(file_id(path) == expected, 'Authenticated inspector module: '+name)
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); sys.modules[name] = value; spec.loader.exec_module(value)
    return value


def expected_tile(arrays, owner):
    """Separate reconstruction from the archive, without importing the generator."""
    y, x = divmod(owner, 40)
    lines = [f'// Generated exact native matrix payload for logical PE ({x},{y}).\n']
    entries = {}; payload = bytearray()
    for name, (extent, kind) in MATRIX.items():
        values = arrays['input_'+name][y, x]
        raw = values.astype('<'+kind, copy=False).tobytes(order='C')
        payload.extend(raw)
        entries[name] = dict(extent=extent, dtype=kind, **ident(raw), all_zero=not any(raw))
        if kind == 'f4':
            literals = [f'@bitcast(f32, @as(u32, 0x{int(word):08x}))' for word in values.view('u4')]
            csl = 'f32'
        else:
            literals = [str(int(word)) for word in values]; csl = 'u16'
        lines.append(f'const {name} = [{extent}]{csl}{{\n')
        lines.extend('    '+', '.join(literals[i:i+16])+',\n' for i in range(0, extent, 16))
        lines.append('};\n')
    tile = dict(owner=owner, x=x, y=y, module=f'matrix/pe_{owner:04d}.csl',
                payload_sha256=ident(payload)['sha256'], arrays=entries)
    return ''.join(lines).encode(), tile


def expected_changed_sources(original):
    kernel = original['kernel.csl'].decode()
    need(kernel.count('param ownership;') == 1, 'Unique original ownership parameter')
    kernel = kernel.replace('param ownership;', 'param ownership;'+KERNEL_IMPORT)
    replacements = []
    for name, (_, kind) in MATRIX.items():
        extent = EXTENT_NAMES[name]; csl = 'f32' if kind == 'f4' else 'u16'
        before = f'var {name} = @zeros([{extent}]{csl});'
        after = f'var {name}: [{extent}]{csl} = frozen_matrix.{name};'
        need(kernel.count(before) == 1, 'Unique original zero declaration: '+name)
        kernel = kernel.replace(before, after)
        replacements.append(dict(symbol=name, before=before, after=after))
    layout = original['layout.csl'].decode()
    start = layout.index('    var pcol_id: u16 = 0;')
    end_token = '    } // while pcol_id'
    end = layout.index(end_token, start)+len(end_token)
    old_loop = layout[start:end]
    start_body = old_loop.index('            const memcpyParams')
    last = '            @set_tile_code(pcol_id, prow_id, "kernel.csl", params);'
    body = old_loop[start_body:old_loop.index(last, start_body)+len(last)]
    need(body.count('.py = prow_id,') == 1, 'Unique per-tile binding point')
    blocks = []
    for owner in range(1000):
        y, x = divmod(owner, 40)
        tile = body.replace('            ', '        ')
        tile = tile.replace('.py = prow_id,', f'.py = prow_id,\n            .initialization_module = "matrix/pe_{owner:04d}.csl",')
        blocks.append(f'    {{\n        const pcol_id: u16 = {x};\n        const prow_id: u16 = {y};\n'+tile+'\n    }')
    new_loop = '\n'.join(blocks)
    changed = dict(original)
    changed['kernel.csl'] = kernel.encode()
    changed['layout.csl'] = (layout[:start]+new_loop+layout[end:]).encode()
    patch = dict(kernel_import=KERNEL_IMPORT, kernel_replacements=replacements,
                 layout=dict(original_tile_loop_sha256=ident(old_loop.encode())['sha256'],
                             generated_tile_block_sha256=ident(new_loop.encode())['sha256'], tile_instantiations=1000),
                 numerical_arithmetic_unchanged=True)
    return changed, patch


def audit_source(root, manifest_path):
    fixture = output_audit.driver_module.load_fixture(BASE/'input-v1')
    manifest = read(manifest_path)
    need(manifest['schema'] == 'full3000-public-csl-preloaded-matrix-v1'
         and manifest['status'] == 'PASS_GENERATED_EXACT_STATIC_MATRIX_SOURCES_ONLY', 'Fixed initializer source schema')
    need(manifest['input_archive'] == dict(bytes=5405060, sha256=INPUT_SHA)
         and manifest['compile_source_receipt_sha256'] == ANCESTOR, 'Frozen matrix/source ancestor')
    need((manifest['width'], manifest['height'], manifest['n'], manifest['nnz']) == (40, 25, 3000, 1259670), 'Initializer geometry')
    need(manifest['matrix_symbol_order'] == list(MATRIX), 'Canonical nine-symbol order')
    proof_path = BASE/'compile-v3/retrieved/retrieval-manifest.json'
    need(file_id(proof_path)['sha256'] == ANCESTOR, 'Pinned original compile-v3 proof')
    ancestor = read(proof_path)
    original_records = {name[7:]: entry for name, entry in ancestor['files'].items() if name.startswith('source/')}
    need(len(original_records) == 9 and manifest['original_sources'] == original_records, 'Complete original source inventory')
    original = {}
    for name, entry in original_records.items():
        path = BASE/'compile-v3/retrieved/source'/name
        need(file_id(path) == entry, 'Original source byte identity: '+name)
        original[name] = path.read_bytes()
    changed, patch = expected_changed_sources(original)
    need(manifest['source_patch'] == patch, 'Exactly reviewed initializer-only source transformation')
    expected_names = set(changed) | {f'matrix/pe_{owner:04d}.csl' for owner in range(1000)}
    actual_names = set()
    for path in root.rglob('*'):
        need(not path.is_symlink(), 'No initializer source links')
        if path.is_file(): actual_names.add(path.relative_to(root).as_posix())
    need(actual_names == expected_names == set(manifest['sources']), 'Closed new 1009-file source inventory')
    checked_sources = {}
    for name, expected in changed.items():
        path = root/name
        need(path.read_bytes() == expected and file_id(path) == manifest['sources'][name], 'Unchanged arithmetic/source patch: '+name)
        checked_sources[name] = ident(expected)
    need(len(manifest['tiles']) == 1000 and manifest['tile_count'] == 1000, 'All tile descriptors')
    seen = set(); elements = 0; byte_count = 0
    for owner in range(1000):
        raw, tile = expected_tile(fixture, owner)
        need(manifest['tiles'][owner] == tile, 'Independent archive-to-tile manifest: '+str(owner))
        name = tile['module']; path = root/name
        need(path.read_bytes() == raw and file_id(path) == manifest['sources'][name], 'Entire generated tile source: '+str(owner))
        checked_sources[name] = ident(raw)
        need(tile['payload_sha256'] not in seen, 'Unique initializer tile payload')
        seen.add(tile['payload_sha256'])
        elements += sum(e['extent'] for e in tile['arrays'].values())
        byte_count += sum(e['bytes'] for e in tile['arrays'].values())
    need(elements == manifest['logical_elements_checked'] == 4678000
         and byte_count == manifest['matrix_bytes_checked'] == 13686000
         and len(seen) == manifest['unique_tile_payloads'] == 1000, 'Exact initializer coverage totals')
    return dict(status='PASS_INDEPENDENT_PRELOADED_SOURCE_AND_INPUT_AUDIT', source_ancestry_verified=True,
                initializer_manifest_sha256=file_id(manifest_path)['sha256'], input_arrays_sha256=INPUT_SHA,
                compile_source_receipt_sha256=ANCESTOR, unchanged_csl_files=6, changed_csl_files=2,
                unchanged_source_metadata_files=1, added_tile_modules=1000,
                logical_elements_checked=elements, matrix_bytes_checked=byte_count,
                unique_tile_payloads=1000, sources=checked_sources,
                numerical_arithmetic_unchanged=True, runtime_placement_verified=False)


FAILED_COMPILE_RECEIPT = '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173'
REVISION = 'stored-symbol-prefix-v2'
STORAGE = BASE/'preloaded_storage_v2'
EXPECTED_COMPILE_OPERATION = dict(status='FAIL_EXACT_INITIALIZERS', compile_invocations=1,
    runtime_sessions_requested=0, scientific_entrypoints=0, full_solver_executed=False,
    automatic_retry=False, cleanup=False, error="ValueError('All nine matrix object symbols required')")


def authenticate_compile(attempt):
    result = read(attempt/'result.json'); intent = read(attempt/'intent.json'); root = attempt/'retrieved'
    need(result['status'] == 'PASS_COMPLETE_RETRIEVAL' and result['returncode'] == 0
         and result['receipt_sha256'] == FAILED_COMPILE_RECEIPT and result['operation_returncode'] == 2,
         'Only exact preserved failed-inspection compile receipt')
    complete = dict(job=result['job'], returncode=2, guard_phase='awaiting_results', shutdown_armed=False)
    verified = custody.verify_return(root, intent['manifest'], result['job'], complete)
    need(verified['receipt_sha256'] == FAILED_COMPILE_RECEIPT and verified['operation_returncode'] == 2
         and verified['operation'] == EXPECTED_COMPILE_OPERATION,
         'Preserve exact FAIL_EXACT_INITIALIZERS outcome; no general failure waiver')
    package = intent['manifest']
    need(package['runtime_sessions'] == 0 and package['matrix_source'] == 'compiled-initializers'
         and package['input_arrays_sha256'] == INPUT_SHA, 'Compile-only frozen matrix operation')
    process = read(root/'logs/compile.status.json')
    need(process['status'] == 'PASS_COMMAND' and process['known_terminated'] is True and process['returncode'] == 0
         and process['timeout'] is False and process['monitor_error'] is None and process['termination'] is None,
         'Compiler itself succeeded and terminated')
    need(not (root/'logs/runtime.status.json').exists() and not (root/'initialized-memory.json').exists(),
         'Original failed inspection has no successful initializer proof or runtime')
    return root, intent, verified


def memory_module(root, compile_receipt):
    original = read(BASE/'compile-v3/retrieved/retrieval-manifest.json')
    need(compile_receipt['files']['elf_gate.py'] == original['files']['elf_gate.py'], 'Unchanged memory inspector ancestor')
    return module('ordinary_qualification_memory', root/'elf_gate.py', original['files']['elf_gate.py'])


def inspect_storage_v2(build, manifest, parser_path):
    local_parser = STORAGE/'elf_initializers.py'
    inspector = module('ordinary_qualification_storage_v2', parser_path, file_id(local_parser))
    value = inspector.inspect_build(build, manifest)
    need(value['status'] == 'PASS_FULL3000_COMPILED_MATRIX_INITIALIZERS' and value['compute_images'] == 1000
         and value['logical_elements_checked'] == 4678000 and value['matrix_bytes_checked'] == 13686000
         and value['runtime_placement_verified'] is False, 'Complete separate storage-v2 proof')
    return value


def prelaunch(attempt, oracle_directory, output):
    root, intent, verified = authenticate_compile(attempt)
    receipt = read(root/'retrieval-manifest.json')
    source = audit_source(root/'source', root/'initializer-manifest.json')
    memory_inspector = memory_module(root, receipt)
    memory = memory_inspector.inspect_build(root/'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
    need(memory == read(root/'memory.json') and memory['stored_compute_images'] == 1000
         and memory['max_low_memory_end'] == 48320, 'Replay actual successful original compilation memory')
    initialized = inspect_storage_v2(root/'build', read(root/'initializer-manifest.json'), STORAGE/'elf_initializers.py')
    need(initialized == read(STORAGE/'initialized-memory.json'), 'Independent complete storage-v2 replay')
    oracle, numerical = load_oracle(oracle_directory)
    fixture = output_audit.driver_module.load_fixture(BASE/'input-v1')
    need(numerical['input_archive'] == dict(bytes=5405060, sha256=INPUT_SHA)
         and oracle['source_vector_bits'].tobytes() == fixture['global_rhs_bits'].tobytes(), 'Unchanged fixed numerical oracle')
    write(output/'source-audit.json', source); write(output/'memory-replay.json', memory)
    write(output/'initialized-memory-v2-replay.json', initialized)
    return dict(status='PASS_ORDINARY_OPERATOR_PRELAUNCH_AUDIT', source_ancestry_verified=True,
                compile_receipt_sha256=FAILED_COMPILE_RECEIPT,
                preserved_compile_operation_status='FAIL_EXACT_INITIALIZERS', preserved_compile_operation_returncode=2,
                compiler_command_returncode=0, initializer_revision=REVISION,
                initialized_memory_sha256=file_id(STORAGE/'initialized-memory.json')['sha256'],
                initializer_manifest_sha256=file_id(root/'initializer-manifest.json')['sha256'],
                input_arrays_sha256=INPUT_SHA, numerical_preflight_sha256=file_id(oracle_directory/'manifest.json')['sha256'],
                original_compile_source_receipt_sha256=ANCESTOR,
                build_files={name:entry for name,entry in receipt['files'].items() if name.startswith('build/')},
                max_low_memory_end=48320, compute_images=1000, logical_elements_checked=4678000, matrix_bytes_checked=13686000,
                evidence={name:file_id(output/name) for name in ('source-audit.json','memory-replay.json','initialized-memory-v2-replay.json')},
                source_inspector=file_id(Path(__file__)), initializer_inspector=file_id(STORAGE/'elf_initializers.py'),
                original_initializer_inspector=receipt['files']['elf_initializers.py'],
                driver=file_id(HERE/'driver.py'), capture_audit=file_id(HERE/'audit.py'),
                protocol_checker=file_id(BASE/'protocol_validation.py'), qualification_gate=file_id(HERE/'GATE.md'),
                planned_calls=[dict(epoch=1, mode=0, input='chi')], kahan_calls=0,
                numerical_outputs_checked=False, runtime_placement_verified=False,
                full_solver_fit_proven=False, full_solver_executed=False)


def authenticate_runtime(attempt):
    result = read(attempt/'result.json'); intent = read(attempt/'intent.json')
    need(result['status'] == 'PASS_COMPLETE_RETRIEVAL' and result['returncode'] == 0
         and result['operation_returncode'] == 0, 'Complete successful ordinary runtime retrieval')
    complete = dict(job=result['job'], returncode=0, guard_phase='awaiting_results', shutdown_armed=False)
    verified = transport.verify_return(attempt/'retrieved', intent['manifest'], result['job'], complete)
    need(verified['receipt_sha256'] == result['receipt_sha256'], 'Exact runtime receipt')
    return attempt/'retrieved', intent, verified


def final(attempt, compile_attempt, oracle_directory, output):
    need(compile_attempt is not None, '--compile-attempt required')
    compile_root, _, compiled = authenticate_compile(compile_attempt)
    root, intent, verified = authenticate_runtime(attempt)
    package = intent['manifest']; receipt = read(compile_root/'retrieval-manifest.json')
    proof_path = root/'provenance/prelaunch-audit.json'; proof = read(proof_path)
    need(proof['status'] == 'PASS_ORDINARY_OPERATOR_PRELAUNCH_AUDIT'
         and proof['initializer_revision'] == package['initializer_revision'] == REVISION,
         'Separate prospective ordinary storage-v2 gate')
    need(file_id(proof_path)['sha256'] == package['prelaunch_audit_sha256'], 'Exact prelaunch proof')
    need(proof['compile_receipt_sha256'] == package['compile_receipt_sha256'] == FAILED_COMPILE_RECEIPT
         and file_id(root/'provenance/compile-retrieval-manifest.json')['sha256'] == FAILED_COMPILE_RECEIPT,
         'Only exact stored compiled images despite preserved inspection failure')
    need(proof['preserved_compile_operation_status'] == 'FAIL_EXACT_INITIALIZERS'
         and proof['preserved_compile_operation_returncode'] == 2 and proof['compiler_command_returncode'] == 0,
         'Original failed operation remains disclosed')
    need(package['qualification_scope'] == 'ordinary-chi-known-answer-v1'
         and package['matrix_source'] == 'compiled-initializers', 'Single ordinary experiment scope')
    need(proof['planned_calls'] == [dict(epoch=1, mode=0, input='chi')] and proof['kahan_calls'] == 0, 'One prespecified ordinary chi call')
    need(proof['source_ancestry_verified'] is True and proof['source_inspector'] == file_id(Path(__file__)), 'Unchanged independent source auditor')
    source = audit_source(compile_root/'source', compile_root/'initializer-manifest.json')
    need(source['initializer_manifest_sha256'] == proof['initializer_manifest_sha256']
         == file_id(root/'initializer-manifest.json')['sha256'], 'Independent source and input replay')
    write(output/'source-replay.json', source)
    need(proof['input_arrays_sha256'] == package['input_arrays_sha256'] == INPUT_SHA, 'Frozen actual matrix dataset')
    need(proof['numerical_preflight_sha256'] == file_id(oracle_directory/'manifest.json')['sha256']
         == package['local_preflight_sha256'] == intent['local_numerical_preflight']['sha256'], 'Unchanged prelaunch numerical oracle')
    expected_build = {name:entry for name,entry in receipt['files'].items() if name.startswith('build/')}
    need(expected_build == proof['build_files'] == {name:entry for name,entry in package['files'].items() if name.startswith('build/')},
         'Complete preserved compiled build')
    for name, entry in expected_build.items(): need(file_id(root/name) == entry, 'Original compiled bytes: '+name)
    for name in ('initializer-manifest.json', 'elf_gate.py', 'process_support.py'):
        need(package['files'][name] == receipt['files'][name], 'Original compiled support: '+name)
    need(package['files']['provenance/original-initializer-inspector.py'] == receipt['files']['elf_initializers.py']
         == proof['original_initializer_inspector'], 'Original failed inspector preserved')
    need(package['files']['elf_initializers_v2.py'] == file_id(STORAGE/'elf_initializers.py') == proof['initializer_inspector'],
         'Exact new storage-v2 inspector')
    need(file_id(root/'provenance/compile-memory.json') == receipt['files']['memory.json'], 'Original static memory evidence')
    need(file_id(root/'provenance/initialized-memory-v2.json')['sha256'] == proof['initialized_memory_sha256'], 'Separate v2 initializer proof bytes')
    for remote, local, key in (('simulator_driver.py',HERE/'driver.py','driver'),
                               ('protocol_validation.py',BASE/'protocol_validation.py','protocol_checker'),
                               ('qualification-gate.md',HERE/'GATE.md','qualification_gate')):
        need(package['files'][remote] == file_id(local) == proof[key], 'Exact prospective source: '+remote)
    need(file_id(HERE/'audit.py') == proof['capture_audit'], 'Exact prospective output auditor')
    operation = verified['operation']
    need(operation['status'] == 'PASS_PRELOADED_ORDINARY_RUNTIME_PROTOCOL_ONLY'
         and operation['compile_invocations'] == 0 and operation['runtime_sessions_requested'] == 1,
         'Successful one-session ordinary-only runtime')
    process = read(root/'logs/runtime.status.json')
    need(process['known_terminated'] is True and process['returncode'] == 0, 'Runtime terminated successfully')
    memory_inspector = memory_module(root, receipt)
    before = read(root/'provenance/compile-memory.json')
    need(before == read(root/'prelaunch-memory.json'), 'Prelaunch original memory replay')
    need(memory_inspector.recheck(root/'build', before, PARAMS) == read(root/'postruntime-memory.json'), 'Original images and generated auxiliaries replay')
    initialized = inspect_storage_v2(root/'build', read(root/'initializer-manifest.json'), root/'elf_initializers_v2.py')
    need(initialized == read(root/'provenance/initialized-memory-v2.json') == read(root/'prelaunch-initialized-memory.json'),
         'All stored initializer bytes unchanged')
    oracle, _ = load_oracle(oracle_directory)
    fixture = output_audit.driver_module.load_fixture(root/'fixture')
    calls = output_audit.audit_capture(root/'output', fixture, oracle)
    need(len(calls) == 1 and (calls[0]['epoch'], calls[0]['mode'], calls[0]['input']) == (1, 0, 'chi'), 'Exactly one accepted ordinary chi output')
    return dict(status='PASS_FULL3000_SINGLE_ORDINARY_CHI_KNOWN_ANSWER', calls=calls,
                compile_receipt_sha256=FAILED_COMPILE_RECEIPT, runtime_receipt_sha256=verified['receipt_sha256'],
                preserved_compile_operation_status='FAIL_EXACT_INITIALIZERS', initializer_revision=REVISION,
                prelaunch_audit_sha256=file_id(proof_path)['sha256'], input_arrays_sha256=INPUT_SHA,
                matrix_source='compiled-initializers', matrix_h2d_operations=0, kahan_calls=0,
                complete_device_matrix_persistence_verified=False, arbitrary_input_correctness_proven=False,
                repeated_calls_qualified=False, kahan_qualified=False, full_solver_executed=False,
                accepted_qeq_endpoint=False, physical_hardware_executed=False,
                permitted_claim='All 3000 output rows passed the fixed gamma117 bound for one ordinary H32*chi32 call on frame997.',
                timing_scope='Same instrumented READY-to-DONE wrapper interval only; no solver, Kahan, pure-kernel, matrix-update or hardware speedup claim.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('source','prelaunch','final'), required=True)
    parser.add_argument('--attempt', type=Path, required=True)
    parser.add_argument('--compile-attempt', type=Path)
    parser.add_argument('--oracle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); args.output.mkdir(exist_ok=False)
    started = time.perf_counter(); result = dict(status='FAIL_ORDINARY_'+args.mode.upper()+'_AUDIT')
    try:
        if args.mode == 'source': result = audit_source(args.attempt/'source', args.attempt/'initializer-manifest.json')
        elif args.mode == 'prelaunch': result = prelaunch(args.attempt, args.oracle, args.output)
        else: result = final(args.attempt, args.compile_attempt, args.oracle, args.output)
    except BaseException as exc: result['error'] = repr(exc)
    result['audit_wall_seconds'] = time.perf_counter()-started
    write(args.output/'result.json', result)
    print(json.dumps({key:result.get(key) for key in ('status','error','audit_wall_seconds','max_low_memory_end')}, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__': raise SystemExit(main())
