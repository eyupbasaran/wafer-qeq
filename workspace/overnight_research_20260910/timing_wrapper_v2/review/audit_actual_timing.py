"""Independent actual tiny-wrapper audit; never calls the runtime driver validator."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
E = ROOT / 'device-evidence-v1'
OUT = HERE / 'actual-independent-v1'
FIELDS = {'status': (12, 'u4'), 'time_words': (6, 'u4'), 'ready_result': (3, 'f4'),
          'done_result': (3, 'f4'), 'work_output': (1, 'f4'), 'cumulative_errors': (1, 'u4')}
REMOTE = '/home/ubuntu/qeq-timing-wrapper-20260910-v2'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def load(path, pin, name):
    require(sha(path) == pin, 'Helper pin')
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def main():
    require((E / 'retrieval_manifest.json').exists(), 'Actual evidence prerequisite')
    OUT.mkdir()
    helper = load(ROOT.parent / 'water_spmv_v1/review/audit_actual.py', 'fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37', 'timing_custody')
    elf = load(ROOT.parent / 'water_spmv_v1/review/audit_recovered_compile.py', 'a2fe05d841cf996d18b7f004d30f6948ba90a972df446e07f892fa55f9f0128b', 'timing_elf')
    package = helper.identity(ROOT / 'package-v1/package.tar.gz')
    require(package == {'bytes': 25142, 'sha256': 'eafbae11638f76b66bb0f1f643df27bebdf83a9492344630c710091e75c0f222'}, 'Reviewed package pin')
    manifest = helper.small_json(ROOT / 'package-v1/manifest.json')
    require(manifest == helper.small_json(E / 'package_manifest.json'), 'Packaged manifest')
    helper.verify_archive(ROOT / 'package-v1/package.tar.gz', manifest['files'], {'package_manifest.json': helper.identity(E / 'package_manifest.json')})
    for name, meta in manifest['files'].items():
        require(helper.identity(E / name) == meta, 'Returned source identity: ' + name)
    require(manifest['files']['device/pe_timing.csl']['sha256'] == 'e56005d8ac56b867b0c9bfd54369a2962e66451add9e0ca03a41af19a9cb5ddb', 'V2 PE source pin')
    require(manifest['files']['simulator_driver.py']['sha256'] == '23dfd51a488621465de921617c3585a128dd910608bcf1c586dd4b9a5b38189c', 'Driver source pin')
    old = (ROOT.parent / 'timing_wrapper_v1/device/pe_timing.csl').read_bytes()
    corrected = old.replace(b'not IS_ROOT or not active', b'!IS_ROOT or !active').replace(b'if (not active)', b'if (!active)')
    require(corrected == (E / 'device/pe_timing.csl').read_bytes(), 'Exact narrow v1-to-v2 PE correction')
    for name in manifest['files']:
        if name.startswith('device/') and name != 'device/pe_timing.csl':
            require(sha(ROOT.parent / 'timing_wrapper_v1' / name) == sha(E / name), 'Other device bytes preserved')
    retrieval = helper.small_json(E / 'retrieval_manifest.json')
    for name, meta in retrieval.items():
        require(helper.identity(helper.local_path(E, name)) == meta, 'Recovered bytes: ' + name)
    require({p.relative_to(E).as_posix() for p in E.rglob('*') if p.is_file()} == set(retrieval) | {'retrieval_manifest.json'}, 'Exact retrieved file set')
    helper.verify_archive(ROOT / 'launch-v1/returned.tar.gz', retrieval, {'retrieval_manifest.json': helper.identity(E / 'retrieval_manifest.json')})
    returned_bytes, omitted = helper.verify_preserved_inventory(helper.small_json(E / 'preserved_inventory.json'), retrieval)
    require(helper.small_json(E / 'operation.json') == {'status': 'PASS_TINY_TIMING_WRAPPER_THREE_EPOCHS', 'compile_invocations': 1, 'runtime_sessions_requested': 1}, 'Single operation success')
    compile_status = helper.small_json(E / 'logs/compile.status.json')
    runtime_status = helper.small_json(E / 'logs/runtime.status.json')
    expected_compile = [helper.SDK + '/cs_python', '-B', helper.FRONTEND, '--arch=wse3', './layout_timing.csl', '--params=width:2,height:2',
                        '--fabric-dims=9,4', '--fabric-offsets=4,1', '-o', REMOTE + '/build', '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
    expected_runtime = [helper.SDK + '/cs_python', '-B', REMOTE + '/simulator_driver.py', '--build', REMOTE + '/build', '--width', '2', '--height', '2', '--output', REMOTE + '/runtime-output']
    for status, args in [(compile_status, expected_compile), (runtime_status, expected_runtime)]:
        require(status['args'] == args and status['returncode'] == 0 and status['timeout'] is False and status['trace_limit_exceeded'] is False, 'Process identity/outcome')
        require(all(status[x] is None for x in ['monitor_error', 'termination_error', 'trace_inventory_error']), 'Process cleanup/monitor status')
    trace = helper.small_json(E / 'trace-state.json')
    require(trace == {'directory_exists': False, 'files': [], 'total_bytes': 0}, 'Trace suppression')
    require(helper.small_json(ROOT / 'launch-v1/status.json')['returncode'] == 0, 'Single transport success')
    capture = helper.small_json(E / 'runtime-output/capture.json')
    result = helper.small_json(E / 'runtime-output/result.json')
    require(capture['error'] is None and capture['stop_error'] is None and len(capture['records']) == 18, 'Complete raw capture')
    require(result['status'] == 'PASS_TINY_TIMING_WRAPPER_THREE_EPOCHS' and result['runtime_sessions'] == 1 and result['entrypoint_calls'] == 3, 'Complete runtime result')
    require(result['epochs'] == capture['completed_epochs'], 'Epoch reports/capture consistency')
    records = capture['records']
    require([(x['epoch'], x['symbol']) for x in records] == [(epoch, name) for epoch in [1, 2, 3] for name in FIELDS], 'Epoch/symbol capture order')
    expected_output_files = {'capture.json', 'result.json'}
    epochs = []
    for index, (epoch, steps) in enumerate([(1, 0), (2, 16), (3, 0)]):
        arrays = {}
        for name, (extent, kind) in FIELDS.items():
            record = records[index * len(FIELDS) + list(FIELDS).index(name)]
            require(record['complete'] is True and record['file'] == f'epoch-{epoch:02d}-{name}.npz', 'Raw record identity/completeness')
            path = E / 'runtime-output' / record['file']
            expected_output_files.add(record['file'])
            require(helper.identity(path) == {k: record[k] for k in ['bytes', 'sha256']}, 'Raw record hash')
            with np.load(path, allow_pickle=False) as z:
                require(z.files == [name], 'Raw symbol set')
                a = z[name]
            require(a.shape == (2, 2, extent) and a.dtype == np.dtype(kind), 'Raw symbol ABI')
            arrays[name] = a
        for y in range(2):
            for x in range(2):
                is_root = x == y == 1
                expected = np.array([1, epoch, 2, 0, int(is_root), int(is_root), 1, 1, 1, steps, epoch, epoch], dtype=np.uint32)
                require(np.array_equal(arrays['status'][y, x], expected), 'Every PE phase/callback/body/epoch counter')
                require(arrays['cumulative_errors'][y, x, 0] == 0, 'Persistent errors')
                for name in ['ready_result', 'done_result']:
                    require(np.array_equal(arrays[name][y, x].view(np.uint32), np.array([4., 4. * epoch, 0.], dtype=np.float32).view(np.uint32)), 'Every PE complete collective record')
                expected_value = np.float32(4 * epoch + (x + 2 * y) / 16 + steps)
                require(arrays['work_output'][y, x, 0].view(np.uint32) == expected_value.view(np.uint32), 'Observable body exact value')
                if not is_root:
                    require(np.array_equal(arrays['time_words'][y, x], np.zeros(6, dtype=np.uint32)), 'Nonroot has no timestamp')
        words = [int(x) for x in arrays['time_words'][1, 1]]
        require(all(0 <= x < 65536 for x in words), 'Actual timestamp word bounds')
        start = sum(words[i] * 2 ** (16 * i) for i in range(3))
        end = sum(words[i + 3] * 2 ** (16 * i) for i in range(3))
        require(0 < start < end < 2 ** 48, 'No counter reset/wrap within interval')
        saved = helper.small_json(E / f'runtime-output/epoch-{epoch:02d}-validation.json')
        expected_output_files.add(f'epoch-{epoch:02d}-validation.json')
        require(saved == result['epochs'][index] and saved['start'] == start and saved['end'] == end and saved['cycles'] == end - start and saved['epoch'] == epoch and saved['add_steps'] == steps, 'Independent timestamp decode/report')
        epochs.append({'epoch': epoch, 'add_steps': steps, 'timestamp_words': words, 'root_start': start, 'root_end': end, 'reference_interval_cycles': end - start})
    require({p.relative_to(E / 'runtime-output').as_posix() for p in (E / 'runtime-output').rglob('*') if p.is_file()} == expected_output_files, 'No missing/partial/unlisted runtime output')
    stages = []
    for line in (E / 'logs/runtime.stderr').read_text().splitlines():
        if line.startswith('{'):
            item = json.loads(line)
            if 'stage' in item:
                stages.append((item['stage'], item.get('epoch'), item.get('symbol')))
    expected_stages = [('load', None, None), ('run', None, None)]
    for epoch in [1, 2, 3]:
        expected_stages += [('h2d', epoch, 'run_config'), ('h2d', epoch, 'work_input'), ('launch', epoch, 'start')]
        expected_stages += [(stage, epoch, name) for name in FIELDS for stage in ['d2h_begin', 'd2h_end']]
    expected_stages += [('stop', None, None)]
    require(stages == expected_stages, 'Host stage ordering')
    memory = helper.small_json(E / 'memory.json')
    require(memory['status'] == 'PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO' and memory['stored_compute_images'] == 4 and memory['stored_all_images'] == 14, 'Pre-runtime memory gate')
    require(memory['expected_params'] == helper.small_json(E / 'build/out.json')['params'] == {'width': '2', 'height': '2'}, 'Build echo')
    images = [elf.elf_record(p, p.relative_to(E).as_posix(), helper) for p in sorted((E / 'build').rglob('*.elf'))]
    require(len(images) == 17, 'Four compute, ten support, three generated files')
    mapping = {x['file'][6:]: x for x in images}
    for item in memory['images']:
        actual = mapping[item['file']]
        require(actual['sha256'] == item['sha256'] and actual['low_memory_end'] == item['low_memory_end'], 'Independent program memory evidence')
        require(actual['sections'] == [{k: x[k] for k in ['name', 'address', 'bytes']} for x in item['allocated_low_sections']], 'Independent sections')
    report = {'status': 'PASS_INDEPENDENT_ACTUAL_TINY_TIMING_WRAPPER', 'package_identity': package,
              'retrieval_files_verified': len(retrieval), 'bounded_returned_bytes': returned_bytes, 'excluded_metadata_only': omitted,
              'raw_arrays': 18, 'raw_words': 3 * 4 * sum(x[0] for x in FIELDS.values()), 'epochs': epochs,
              'host_stage_records': len(stages), 'compile_status': compile_status, 'runtime_status': runtime_status,
              'trace_state': trace, 'images': images, 'compute_static_end_max': max(x['low_memory_end'] for x in images if x['category'] == 'compute'),
              'review_script_sha256': sha(Path(__file__)),
              'caveats': ['Standalone four-PE wrapper correctness only. Native/custom kernel composition remains unqualified.',
                          'The 32-cycle difference is specific to this tiny body, compiler and wrapper; it is not general addition cost or SpMV speedup.',
                          'Counters are from the same reference PE; no cross-PE clock synchronization or physical-clock conversion is asserted.',
                          'Static sections do not prove stack or complete solver residency.',
                          'V1 did not compile; this independent source review missed its not/! syntax. V2 contains only the reviewed three-negation device correction.']}
    with (OUT / 'result.json').open('x') as f:
        json.dump(report, f, indent=2)
    print(json.dumps({'status': report['status'], 'intervals': [x['reference_interval_cycles'] for x in epochs], 'raw_words': report['raw_words'], 'compute_static_end_max': report['compute_static_end_max']}))


if __name__ == '__main__':
    main()
