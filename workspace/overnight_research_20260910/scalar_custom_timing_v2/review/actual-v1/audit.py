"""Independent scalar-v2 capture audit; no SDK, SSH, solver or driver execution.

Run only after the parent confirms complete retrieval. This auditor authenticates
the source-bound abstract model independently from the device driver. Timing is
decoded only from the actual reference PE's two 48-bit timestamps.
"""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REMOTE = '/home/ubuntu/qeq-scalar-custom-timing-20260910-v2'
PACKAGE = {'bytes': 101830, 'sha256': 'd82cb85a89680bba51d44dc53e97b84bc7ad19ab28fa874f23feabe5b1e32b0b'}
SEQUENCE = ((1, 0, 's'), (2, 1, 's'), (3, 1, 't'), (4, 1, 's'), (5, 1, 't'), (6, 0, 's'))
PARAMS = dict(width=8, height=8, K_MAX=180, H_MAX=102,
              SEND_GROUP_MAX=40, SEND_ENTRY_MAX=75, RECV_GROUP_MAX=40)
PINS = {
    'fixture.json': '70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8',
    'arrays.npz': '7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418',
    'simulator_driver.py': '822587ec42249fc23eee99bbf8b89b8df93dfecd89d49ee28f74d9d20b54e4e2',
    'remote_runner.py': '14657e6064dd0f4d853676710737c86460fc6a45dda593c101b4beab93d12e08',
    'elf_gate.py': '6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833',
    'device/pe_halo.csl': 'f5d6dabdb7f5b35bf8777ce36600aea833e87e8547ca3cab1cba5fdb8f79f5c5',
    'device/layout_halo.csl': '90b817af3fbafe024d8abeef0159dfeb1d9aac076e7336cf0e4a9b31f379d4c6',
    'device/third_party/cerebras_allreduce/pe.csl': '46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35',
    'device/third_party/cerebras_allreduce/layout.csl': 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3',
}


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def load(path, pin, name):
    require(sha(path) == pin, 'Read-only helper pin: ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def helpers():
    common = load(ROOT.parent / 'water_spmv_v1/review/audit_actual.py',
                  'fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37', 'scalar_custody')
    elf = load(ROOT.parent / 'water_spmv_v1/review/audit_recovered_compile.py',
               'a2fe05d841cf996d18b7f004d30f6948ba90a972df446e07f892fa55f9f0128b', 'scalar_elf')
    model = load(ROOT / 'design/test_scalar_model.py',
                 '2a1764e519665a26512383198d4642d6f9a63c62f1bf2355e522195186b2ee54', 'scalar_independent_model')
    # Only source/fixture loading and pure model methods. Never its test runner,
    # old output-writing entrypoint, host fixture generator or device driver.
    model.Review.setUpClass()
    return common, elf, model, model.Review()


def canonical_numerical(values, model, review, label):
    require(values.shape == (8, 8, 3) and values.dtype == np.dtype('f4'), 'Numerical ABI')
    words = values.view('u4')
    require(np.isfinite(values).all(), 'Finite numerical output')
    require(not np.any(((words & 0x7f800000) == 0) & ((words & 0x7fffff) != 0)), 'Subnormal output')
    rhs = int(label == 't')
    max_error = max_ratio = 0.0
    for row, value in enumerate(words.ravel()):
        begin, end = review.h.indptr[row:row + 2]
        products = [model.decode(review.h.data.view('u4')[j]) *
                    model.decode(review.global_bits[review.h.indices[j], rhs]) for j in range(begin, end)]
        exact = sum(products, Fraction(0))
        scale = sum(map(abs, products), Fraction(0))
        k = max(34, 2 * int(end - begin) + 1)
        bound = Fraction(k, 2**24 - k) * scale
        error = abs(model.decode(value) - exact)
        require(error <= bound, f'Independent exact dyadic bound row {row}')
        max_error = max(max_error, float(error))
        if bound:
            max_ratio = max(max_ratio, float(error / bound))
    return dict(scalars=192, max_absolute_error=max_error, max_error_over_bound=max_ratio)


def clocks(words):
    require(words.shape == (8, 8, 6) and words.dtype == np.dtype('u4'), 'Clock ABI')
    require(not np.any(words[:7]) and not np.any(words[7, :7]), 'Nonroot clock words')
    w = list(map(int, words[7, 7]))
    require(all(0 <= x <= 65535 for x in w), 'Clock u16 staging')
    start = sum(w[j] << (16 * j) for j in range(3))
    end = sum(w[j + 3] << (16 * j) for j in range(3))
    require(0 < start < end < 2**48, 'Clock endpoints/reset/wrap')
    return dict(start=start, end=end, cycles=end - start, timestamp_words=w)


def validate_epoch(raw, expected, model, review, epoch, mode, label):
    require(set(raw) == set(expected) | {'time_words'}, 'Every epoch output required')
    for name, target in expected.items():
        value = raw[name]
        target = target.reshape(8, 8, -1)
        require(value.shape == target.shape and value.dtype == target.dtype, 'Epoch ABI: ' + name)
        if name == 'kernel_output' and mode:
            continue
        require(np.array_equal(value.view('u4'), target.view('u4')), 'Independent state/value: ' + name)
    numerical = canonical_numerical(raw['kernel_output'], model, review, label) if mode else None
    reference = expected['kernel_output'].reshape(8, 8, 3)
    return dict(epoch=epoch, mode=mode, input=label, **clocks(raw['time_words']), numerical=numerical,
                split_reference_bit_differences=int(np.count_nonzero(raw['kernel_output'].view('u4') != reference.view('u4'))))


def expected_session(meta, arrays):
    """Independently enumerate every wire operation, raw record and host marker."""
    static = [k for k in meta['h2d_extents'] if k not in ('run_config', 'owned_bits')]
    operations, records = [], []
    stages = [(x, None) for x in ('constructor_begin', 'constructor_end', 'load_begin', 'load_end', 'run_begin', 'run_end')]
    def upload(name):
        operations.append(dict(operation='h2d', symbol=name, status='completed'))
        stages.extend((s, name) for s in ('h2d_begin', 'h2d_end'))
    def download(label, name, n, kind, target=None):
        operations.append(dict(operation='d2h', symbol=name, label=label, status='completed'))
        stages.extend((s, label) for s in ('d2h_begin', 'd2h_end'))
        records.append(dict(label=label, name=name, n=n, kind=kind, target=target))
    for name in static:
        upload(name)
    for name in static:
        download('initial-' + name, name, meta['h2d_extents'][name], 'u4', arrays['input_' + name])
    for epoch, mode, label in SEQUENCE:
        prefix = f'epoch-{epoch:02d}'
        dynamic = {'owned_bits': arrays['input_owned_' + label], 'run_config': arrays[f'epoch_{epoch:02d}_run_config']}
        for name in dynamic:
            upload(name)
        for name, target in dynamic.items():
            download(prefix + '-' + name + '-before', name, target.shape[2], 'u4', target)
        operations.append(dict(operation='launch', symbol='start', epoch=epoch, status='completed'))
        stages.extend((s, 'start') for s in ('entrypoint_begin', 'entrypoint_end'))
        for name, (n, kind) in meta['d2h_spec'].items():
            download(prefix + '-' + name, name, n, kind)
        for name, target in dynamic.items():
            download(prefix + '-' + name + '-after', name, target.shape[2], 'u4', target)
    for name in static:
        download('final-' + name, name, meta['h2d_extents'][name], 'u4', arrays['input_' + name])
    stages.extend((x, None) for x in ('stop_begin', 'stop_end'))
    return operations, records, stages


def audit(evidence):
    common, elf, model, review = helpers()
    pm = common.small_json(ROOT / 'package-v1/manifest.json')
    require(common.identity(ROOT / 'package-v1/package.tar.gz') == PACKAGE, 'Package launch pin')
    require(pm == common.small_json(evidence / 'package_manifest.json'), 'Returned package manifest')
    require(set(pm['files']) == set(PINS), 'Package source inventory')
    for name, pin in PINS.items():
        require(pm['files'][name]['sha256'] == pin, 'Reviewed source: ' + name)
        require(common.identity(common.local_path(evidence, name)) == pm['files'][name], 'Returned source: ' + name)
    common.verify_archive(ROOT / 'package-v1/package.tar.gz', pm['files'],
                          {'package_manifest.json': common.identity(evidence / 'package_manifest.json')})
    retrieval = common.small_json(evidence / 'retrieval_manifest.json')
    for name, identity in retrieval.items():
        require(common.identity(common.local_path(evidence, name)) == identity, 'Returned bytes: ' + name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()} == set(retrieval) | {'retrieval_manifest.json'}, 'Returned file inventory')
    common.verify_archive(ROOT / 'launch-v1/returned.tar.gz', retrieval,
                          {'retrieval_manifest.json': common.identity(evidence / 'retrieval_manifest.json')})
    bounded_bytes, omitted = common.verify_preserved_inventory(common.small_json(evidence / 'preserved_inventory.json'), retrieval)
    transport = common.small_json(ROOT / 'launch-v1/status.json')
    require(transport['returncode'] == 0 and transport['timeout'] is False, 'Completed transport')
    operation = common.small_json(evidence / 'operation.json')
    require(operation.get('compile_invocations') == 1 and operation.get('runtime_sessions_requested') in (0, 1), 'Operation cardinality')
    process = {}
    args = {
        'compile': [common.SDK + '/cs_python', '-B', common.FRONTEND, '--arch=wse3', './layout_halo.csl',
                    '--params=' + ','.join(f'{k}:{v}' for k, v in PARAMS.items()), '--fabric-dims=15,10',
                    '--fabric-offsets=4,1', '-o', REMOTE + '/build', '--memcpy', '--channels', '1',
                    '--width-west-buf=0', '--width-east-buf=0'],
        'runtime': [common.SDK + '/cs_python', '-B', REMOTE + '/simulator_driver.py', '--build', REMOTE + '/build',
                    '--fixture', REMOTE + '/fixture.json', '--arrays', REMOTE + '/arrays.npz', '--output', REMOTE + '/runtime-output']}
    for name in ('compile', 'runtime'):
        path = evidence / f'logs/{name}.status.json'
        if path.exists():
            process[name] = common.small_json(path)
            require(process[name]['args'] == args[name], 'Exact process invocation: ' + name)
    resource = common.small_json(evidence / 'resource-preflight.json')
    require(resource['minimum_available_memory_bytes'] == 2*1024**3 and resource['minimum_disk_free_bytes'] == 1024**3,
            'Resource minimums')
    require(resource['memory_bytes']['MemAvailable'] >= 2*1024**3 and resource['disk_free_bytes'] >= 1024**3, 'Resource headroom receipt')
    report = dict(status='VERIFIED_CAPTURE_OF_FAILED_OPERATION', operation=operation, processes=process,
                  package=PACKAGE, retrieval_files=len(retrieval), bounded_returned_bytes=bounded_bytes,
                  omitted_remote_metadata_only=omitted, runtime_numerical_pass=False, driver_validator_called=False)
    if (evidence / 'memory.json').exists():
        memory = common.small_json(evidence / 'memory.json')
        require(memory['status'] == 'PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO', 'Static gate status')
        require(memory['expected_params'] == common.small_json(evidence / 'build/out.json')['params'] == {k:str(v) for k,v in PARAMS.items()}, 'Build params')
        images = [elf.elf_record(p, p.relative_to(evidence).as_posix(), common) for p in sorted((evidence / 'build').rglob('*.elf'))]
        mapping = {row['file'][6:]: row for row in images}
        require(len(mapping) == len(images), 'Unique ELF paths')
        for row in memory['images']:
            actual = mapping[row['file']]
            require(actual['sha256'] == row['sha256'] and actual['low_memory_end'] == row['low_memory_end'], 'ELF gate image identity')
            require(actual['sections'] == [{k:s[k] for k in ('name','address','bytes')} for s in row['allocated_low_sections']], 'Independent ELF sections')
        prior = {x['file'] for x in memory['images']}
        require(len(prior) == len(memory['images']) == memory['stored_all_images'], 'Pre-runtime image count')
        require(sum(Path(x).parent.as_posix() == 'bin' for x in prior) == memory['stored_compute_images'], 'Pre-runtime compute image count')
        require({x for x in mapping if x not in prior} <= {x for x in mapping if '/generated/' in '/'+x}, 'Only generated post-gate ELF additions')
        report.update(images=images, compute_static_end_max=max(x['low_memory_end'] for x in images if x['category']=='compute'),
                      memory_placement_caveat='Stored sections and PT_LOAD bounds only; p_paddr coordinate decoding, stack and complete solver fit are not certified.')
    if (evidence / 'trace-state.json').exists():
        trace = common.small_json(evidence / 'trace-state.json')
        require(trace['files'] == [] and trace['total_bytes'] == 0, 'No trace streams')
        require(not any('simfab_traces' in common.relative_name(n).parts for n in retrieval), 'No returned trace files')
        report['trace_state'] = trace
    # A failed operation's intact custody/process/static records can be audited,
    # but they never imply successful epochs or meaningful timing results.
    if operation['status'] != 'PASS_SCALAR_CUSTOM_SIX_EPOCHS':
        report['runtime_files'] = sorted(n for n in retrieval if n.startswith('runtime-output/'))
        return report
    require('images' in report and 'trace_state' in report, 'Successful operation static/trace evidence')
    for name in ('compile', 'runtime'):
        receipt = process[name]
        require(receipt['returncode'] == 0 and not any(receipt[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded')), 'Clean process completion')
        require(all(receipt[k] is None for k in ('monitor_error','termination_error','trace_inventory_error')), 'No monitor/cleanup error')
    require(operation['runtime_sessions_requested'] == 1, 'One runtime')
    capture = common.small_json(evidence / 'runtime-output/capture.json')
    result = common.small_json(evidence / 'runtime-output/result.json')
    require(capture['error'] is None and capture['stop_error'] is None, 'Successful capture/stop')
    require(result['status'] == 'PASS_SCALAR_CUSTOM_SIX_EPOCHS' and result['entrypoint_calls'] == 6
            and result['numerical_calls'] == 4 and result['output_scalars'] == 768, 'Runtime result counts')
    expected_ops, expected_records, expected_stages = expected_session(review.meta, review.a)
    require(capture['operations'] == expected_ops, 'Full exact operation order')
    require(len(capture['records']) == len(expected_records) == result['raw_record_count'], 'Raw record cardinality')
    loaded, raw_words = {}, 0
    output_names = {'capture.json', 'result.json'}
    for saved, spec in zip(capture['records'], expected_records):
        label, name, extent, kind = spec['label'], spec['name'], spec['n'], spec['kind']
        file = 'raw/' + label + '.npz'
        require(saved['label'] == label and saved['symbol'] == name and saved['file'] == file and saved['complete'] is True, 'Ordered complete raw identity')
        path = evidence / 'runtime-output' / file
        require(common.identity(path) == {k:saved[k] for k in ('bytes','sha256')}, 'Raw digest')
        with np.load(path, allow_pickle=False) as archive:
            require(archive.files == [name], 'Single raw symbol')
            value = archive[name].copy()
        require(value.shape == (8,8,extent) and value.dtype == np.dtype(kind), 'Actual raw ABI')
        require(saved['shape'] == list(value.shape) and saved['dtype'] == value.dtype.str, 'Raw metadata ABI')
        if spec['target'] is not None:
            require(np.array_equal(value.view('u4'), spec['target'].view('u4')), 'Immutable matrix/input echo')
        loaded[label] = value
        output_names.add(file)
        raw_words += value.size
    epochs = []
    require(result['epochs'] == capture['epochs'] and len(capture['epochs']) == 6, 'Epoch receipt cardinality')
    for index, (epoch, mode, label) in enumerate(SEQUENCE):
        raw = {k:loaded[f'epoch-{epoch:02d}-'+k] for k in review.meta['d2h_spec']}
        independent = review.model(epoch, mode, int(label=='t'))
        verdict = validate_epoch(raw, independent, model, review, epoch, mode, label)
        saved_name = f'epoch-{epoch:02d}-validation.json'
        saved = common.small_json(evidence / 'runtime-output' / saved_name)
        require(saved == result['epochs'][index] and saved['status']=='PASS_SCALAR_CUSTOM_EPOCH', 'Saved epoch receipt')
        for key in ('epoch','mode','input','start','end','cycles','split_reference_bit_differences'):
            require(saved[key] == verdict[key], 'Independent epoch result: '+key)
        if mode:
            require(all(saved['numerical'][k] == v for k,v in verdict['numerical'].items()), 'Independent reported exact error')
        else:
            require(saved['numerical'] is None, 'No-op has no numerical solve')
        output_names.add(saved_name)
        epochs.append(verdict)
    require({p.relative_to(evidence/'runtime-output').as_posix() for p in (evidence/'runtime-output').rglob('*') if p.is_file()} == output_names, 'No partial/missing/unlisted runtime output')
    stages=[]
    for line in (evidence/'logs/runtime.stderr').read_text().splitlines():
        if line.lstrip().startswith('{'):
            item=json.loads(line)
            if 'host_stage' in item:
                require(item['scope']=='Host orchestration marker only', 'Host marker scope')
                stages.append((item['host_stage'],item.get('field')))
    require(stages==expected_stages, 'Complete exact host stage order')
    report.update(status='PASS_INDEPENDENT_SCALAR_V2_ACTUAL_EVIDENCE', runtime_numerical_pass=True,
                  epochs=epochs, raw_records=len(loaded), raw_words=raw_words, host_operations=len(expected_ops),
                  host_stage_records=len(stages), numerical_scalars=768,
                  caveats=['One192-row principal kernel fixture, not a192-atom physical QEq workload.',
                           'No-op includes reset and INIT barrier; subtraction is not exact pure SpMV time.',
                           'One root clock per epoch; no cross-PE clock calibration, physical-frequency conversion, SDK speedup or solver performance claim.',
                           'Omitted file hashes are metadata-only; tmp paths were outside the launcher inventory.'])
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-complete',action='store_true',required=True)
    parser.add_argument('--evidence',type=Path,default=ROOT/'device-evidence-v1')
    args=parser.parse_args()
    require((args.evidence/'retrieval_manifest.json').is_file(), 'Completed capture prerequisite')
    out=HERE/'evidence';out.mkdir(exist_ok=False)
    record={'status':'FAIL_INDEPENDENT_SCALAR_V2_ACTUAL_AUDIT'}
    try:
        record.update(audit(args.evidence))
    except Exception as exc:
        record['error']=repr(exc)
    record['audit_source_sha256']=sha(Path(__file__))
    with (out/'result.json').open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)
    print(json.dumps({k:record[k] for k in ('status','error','raw_records','raw_words','host_operations','host_stage_records','epochs') if k in record},indent=2))
    return 0 if record['status']!='FAIL_INDEPENDENT_SCALAR_V2_ACTUAL_AUDIT' else 2


if __name__=='__main__':
    raise SystemExit(main())
