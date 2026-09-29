"""Independent audit of the actual SDK192 timeout and saved initial echoes."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVIDENCE = ROOT / 'device-evidence-v1'
OUT = HERE / 'actual-partial-audit-v1'
MATRIX = {'mat_vals_buf': (200, 'f4'), 'mat_rows_buf': (200, 'u2'),
          'mat_col_loc_buf': (24, 'u2'), 'mat_col_len_buf': (24, 'u2'),
          'mat_col_idx_buf': (24, 'u2'), 'y_rows_init_buf': (24, 'u2'),
          'local_nnz': (1, 'u2'), 'local_nnz_cols': (1, 'u2'), 'local_nnz_rows': (1, 'u2')}
ECHO_ORDER = ['local_nnz', 'local_nnz_cols', 'local_nnz_rows', 'mat_vals_buf', 'mat_rows_buf',
              'mat_col_loc_buf', 'mat_col_len_buf', 'mat_col_idx_buf', 'y_rows_init_buf']
PARAMS = dict(nrows=192, ncols=192, pcols=8, prows=8, max_local_nnz=200,
              max_local_nnz_cols=24, max_local_nnz_rows=24, local_vec_sz=3, local_out_vec_sz=3, y_pad_start_row_idx=24)
REMOTE = '/home/ubuntu/qeq-sdk-principal192-20260910-v1'


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def module(path, pin, name):
    require(sha(path) == pin, 'Authenticated independent helper')
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    require((EVIDENCE / 'retrieval_manifest.json').exists(), 'Actual retrieval required')
    OUT.mkdir()
    common = module(ROOT.parent / 'water_spmv_v1/review/audit_actual.py',
                    'fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37', 'common_custody')
    elf = module(ROOT.parent / 'water_spmv_v1/review/audit_recovered_compile.py',
                 'a2fe05d841cf996d18b7f004d30f6948ba90a972df446e07f892fa55f9f0128b', 'independent_elf_parser')
    pm = common.small_json(ROOT / 'package-v1/manifest.json')
    package_identity = common.identity(ROOT / 'package-v1/package.tar.gz')
    require(package_identity == {'bytes': 109728, 'sha256': '63f71107c7b42bc39439eff2664b17d52f3c2d394899383c335c04b996d5a1b3'}, 'Reviewed package pin')
    require(common.small_json(EVIDENCE / 'package_manifest.json') == pm, 'Returned package manifest')
    common.verify_archive(ROOT / 'package-v1/package.tar.gz', pm['files'], {'package_manifest.json': common.identity(EVIDENCE / 'package_manifest.json')})
    for name, identity in pm['files'].items():
        require(common.identity(EVIDENCE / name) == identity, 'Returned packaged bytes: ' + name)
    pins = {'fixture.json': 'e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1',
            'arrays.npz': 'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093',
            'simulator_driver.py': '26e02b7bd0a3d658ba2a073f11eb805e8be3a0262828285b1a065980e75693cb',
            'remote_runner.py': '93d4357070e7a56c169d2cf28d9ac9814f5667f797d549ad29225d19aa23ed01',
            'elf_gate.py': '6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833'}
    for name, pin in pins.items():
        require(pm['files'][name]['sha256'] == pin, 'Source pin: ' + name)
    priorpath = HERE / 'bundle-audit-v1/result.json'
    require(sha(priorpath) == 'c59873b11aa699bab450d4eb50a1bb8b31281674e0d9d69f97e6066aca44f7f8', 'Prior independent bundle audit pin')
    prior = common.small_json(priorpath)
    require(prior['status'] == 'PASS_INDEPENDENT_NATIVE192_BUNDLE' and prior['manifest_sha256'] == pins['fixture.json'] and prior['arrays_sha256'] == pins['arrays.npz'], 'Prior source/fixture audit status')
    for name, pin in prior['source_files'].items():
        require(pm['files']['source/' + name.replace('\\', '/')]['sha256'] == pin, 'Reviewed derivative source')
    retrieval = common.small_json(EVIDENCE / 'retrieval_manifest.json')
    for name, identity in retrieval.items():
        require(common.identity(common.local_path(EVIDENCE, name)) == identity, 'Retrieved bytes/hash: ' + name)
    require({p.relative_to(EVIDENCE).as_posix() for p in EVIDENCE.rglob('*') if p.is_file()} == set(retrieval) | {'retrieval_manifest.json'}, 'Exact retrieval file inventory')
    common.verify_archive(ROOT / 'launch-v1/returned.tar.gz', retrieval, {'retrieval_manifest.json': common.identity(EVIDENCE / 'retrieval_manifest.json')})
    returned_bytes, omitted = common.verify_preserved_inventory(common.small_json(EVIDENCE / 'preserved_inventory.json'), retrieval)
    launch_status = common.small_json(ROOT / 'launch-v1/status.json')
    require(launch_status['returncode'] == 0 and launch_status['timeout'] is False, 'Retrieval transport success')
    operation = common.small_json(EVIDENCE / 'operation.json')
    require(operation == {'status': 'FAIL_RUNTIME', 'compile_invocations': 1, 'runtime_sessions_requested': 1}, 'Observed operation status')
    compile_status = common.small_json(EVIDENCE / 'logs/compile.status.json')
    runtime_status = common.small_json(EVIDENCE / 'logs/runtime.status.json')
    expected_compile = [common.SDK + '/cs_python', '-B', common.FRONTEND, '--arch=wse3', './layout.csl',
                        '--params=' + ','.join(f'{k}:{v}' for k, v in PARAMS.items()), '--fabric-dims=15,10', '--fabric-offsets=4,1',
                        '-o', REMOTE + '/build', '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
    require(compile_status['args'] == expected_compile and compile_status['returncode'] == 0 and compile_status['timeout'] is False, 'Compile status and parameters')
    require(runtime_status['args'] == [common.SDK + '/cs_python', '-B', REMOTE + '/simulator_driver.py', '--build', REMOTE + '/build', '--fixture', REMOTE + '/fixture.json', '--arrays', REMOTE + '/arrays.npz', '--output', REMOTE + '/runtime-output'], 'Runtime driver invocation')
    require(runtime_status['returncode'] == -9 and runtime_status['timeout'] is True and runtime_status['trace_limit_exceeded'] is False, 'Runtime watchdog timeout')
    require(all(status[k] is None for status in [compile_status, runtime_status] for k in ['monitor_error', 'termination_error', 'trace_inventory_error']), 'Monitor status')
    trace = common.small_json(EVIDENCE / 'trace-state.json')
    require(trace == {'directory_exists': False, 'files': [], 'total_bytes': 0}, 'No traces')
    memory = common.small_json(EVIDENCE / 'memory.json')
    require(memory['status'] == 'PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO', 'Pre-runtime static gate')
    require(memory['expected_params'] == common.small_json(EVIDENCE / 'build/out.json')['params'] == {k: str(v) for k, v in PARAMS.items()}, 'Complete build parameter echo')
    images = [elf.elf_record(p, p.relative_to(EVIDENCE).as_posix(), common) for p in sorted((EVIDENCE / 'build').rglob('*.elf'))]
    by_name = {x['file'][len('build/'):]: x for x in images}
    require(len(images) == memory['stored_all_images'] + 3 == 37 and memory['stored_compute_images'] == 20, 'Shared-program and generated image counts')
    for item in memory['images']:
        actual = by_name[item['file']]
        require(item['sha256'] == actual['sha256'] and item['low_memory_end'] == actual['low_memory_end'], 'ELF static record identity')
        require([{k: s[k] for k in ['name', 'address', 'bytes']} for s in item['allocated_low_sections']] == actual['sections'], 'Independent ELF sections')
    require(set(by_name) - {x['file'] for x in memory['images']} == {'generated/coord.elf', 'generated/default.elf', 'generated/MEMCPY_XY_ROUTES.elf'}, 'Runtime generated-image inventory')
    with np.load(EVIDENCE / 'arrays.npz', allow_pickle=False) as z:
        arrays = dict(z)
    expected_raw = {f'initial-{name}.npz': (name, kind, extent, arrays['input_' + name]) for name, (extent, kind) in MATRIX.items()}
    expected_raw['initial-y.npz'] = ('y_local_buf', 'f4', 3, np.full((8, 8, 3), -12345.25, dtype=np.float32))
    expected_raw['call-00-s-x-before.npz'] = ('x_tx_buf', 'f4', 3, arrays['input_x_s'])
    output = EVIDENCE / 'runtime-output'
    require({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()} == {'raw/' + name for name in expected_raw}, 'Exactly eleven partial-operation saved raw files, no result/capture/y output')
    checks = []
    for filename, (symbol, kind, extent, expected) in expected_raw.items():
        with np.load(output / 'raw' / filename, allow_pickle=False) as z:
            require(z.files == [symbol], 'Echo raw symbol')
            a = z[symbol]
        require(a.shape == (8, 8, extent) and a.dtype == np.dtype('u4' if kind == 'u2' else 'f4'), 'Echo raw ABI')
        if kind == 'u2':
            require(np.array_equal(a & np.uint32(65535), expected.astype(np.uint32)), 'Native16 complete initial echo')
            upper = int(np.count_nonzero(a >> 16))
        else:
            require(np.array_equal(a.view(np.uint32), expected.view(np.uint32)), 'FP32 complete initial echo')
            upper = None
        checks.append({'file': filename, 'symbol': symbol, 'staging_words': int(a.size), 'low16_or_fp32_bit_mismatches': 0, 'native16_nonzero_upper_words': upper})
    stages = []
    for line in (EVIDENCE / 'logs/runtime.stderr').read_text().splitlines():
        if line.startswith('{'):
            item = json.loads(line)
            if 'host_stage' in item:
                require(item['scope'] == 'orchestration progress only', 'Stage scope')
                stages.append((item['host_stage'], item.get('field')))
    expected_stages = [(name, None) for name in ['constructor_begin', 'constructor_end', 'load_begin', 'load_end', 'run_begin', 'run_end']]
    expected_stages += [(stage, name) for name in MATRIX for stage in ['h2d_begin', 'h2d_end']]
    expected_stages += [(stage, 'initial-' + name) for name in ECHO_ORDER for stage in ['d2h_begin', 'd2h_end']]
    expected_stages += [('h2d_begin', 'y_local_buf'), ('h2d_end', 'y_local_buf'), ('d2h_begin', 'initial-y'), ('d2h_end', 'initial-y'),
                        ('entrypoint_begin', 'f_enable_tsc'), ('entrypoint_end', 'f_enable_tsc'), ('h2d_begin', 'x_tx_buf'), ('h2d_end', 'x_tx_buf'),
                        ('d2h_begin', 'call-00-s-x-before'), ('d2h_end', 'call-00-s-x-before'),
                        ('entrypoint_begin', 'f_spmv'), ('entrypoint_end', 'f_spmv'), ('d2h_begin', 'call-00-s-y')]
    require(stages == expected_stages, 'Exact actual prefix through pending first y read')
    result = {'status': 'PASS_INDEPENDENT_PARTIAL_EVIDENCE_AUDIT', 'scientific_operation_status': 'FAIL_RUNTIME',
              'spmv_numerical_result': 'UNAVAILABLE', 'completed_scalar_spmv_outputs': 0,
              'package_identity': package_identity, 'source_files_verified': len(pm['files']),
              'retrieval_files_verified': len(retrieval), 'bounded_returned_bytes': returned_bytes, 'excluded_metadata_only': omitted,
              'raw_initial_echo_records': len(checks), 'initial_echo_staging_words': sum(x['staging_words'] for x in checks),
              'initial_echo_checks': checks, 'host_stage_receipts': len(stages), 'last_observed_host_stage': stages[-1],
              'compile_status': compile_status, 'runtime_status': runtime_status, 'trace_state': trace,
              'stored_compute_code_images': 20, 'pre_runtime_program_or_support_images': 34, 'post_runtime_generated_images': 3,
              'compute_static_end_max': max(x['low_memory_end'] for x in images if x['category'] == 'compute'),
              'program_or_support_static_end_max': max(x['low_memory_end'] for x in images if x['low_memory_end'] is not None),
              'images': images, 'audit_script_sha256': sha(Path(__file__)),
              'caveats': ['Twenty compute code images are shared across the requested64PE rectangle; filename count is not destination coverage.',
                          'All nine complete initial matrix echoes, the finite y sentinel and the first s input echo pass on64PEs; no post-SpMV y or final matrix echo exists.',
                          'The first f_spmv launch returned on the host. Its following blocking y read did not return before watchdog termination; source-level progress and deadlock cause are unproven.',
                          'Static-memory and raw ABI evidence do not qualify the native SpMV result, repeated calls, performance, or full-water scalability.',
                          'The principal192 matrix is a numerical source slice, not an independently physical192atom QEq workload.']}
    with (OUT / 'result.json').open('x') as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({k: result[k] for k in ['status', 'scientific_operation_status', 'spmv_numerical_result', 'raw_initial_echo_records', 'initial_echo_staging_words', 'host_stage_receipts', 'compute_static_end_max']}))


if __name__ == '__main__':
    main()
