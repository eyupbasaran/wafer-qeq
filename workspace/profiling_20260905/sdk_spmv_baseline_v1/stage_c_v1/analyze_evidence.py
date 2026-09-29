"""Independent offline raw verification of a completed Stage-C correctness run.

Never imports SDK, controller, adapter, stock driver or native_harness; never
executes a simulator. Only authenticated frozen host input/numerical modules
are loaded, after custody and completion gates. Failure evidence is read-only
and rejected without creating a successful analysis artifact.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
STAGE_A_SHA = 'ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0'
STAGE_B_SHA = 'b85c42855ae6aafa0d0de2a58df31dd8e624581f43b7d0d6b6a21a1ee06b2c1c'
SDK_SHA = '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
HOST_PINS = {'inputs': 'd84a3a0ca4be0ab93e49e93cb571c00cdb5acbc681ddab9189a94a4276480691',
             'numerics': '40d060e56387841d88aee3fe5f0ca81c5a4714336f28e4f9fbaca96d5135a817',
             'native_harness': '75be07138ad8880431397d550064d957ce14a07e4fa0d1a2db7639091cb14824'}
MATRIX = ('mat_vals_buf','mat_rows_buf','mat_col_loc_buf','mat_col_len_buf',
          'mat_col_idx_buf','y_rows_init_buf','local_nnz','local_nnz_cols','local_nnz_rows')
CALLS = tuple((label,rhs) for label in ('event_001','event_023','event_046','event_001') for rhs in range(2))
PARAMS = {'nrows':105,'ncols':105,'pcols':15,'prows':7,'max_local_nnz':105,
          'max_local_nnz_cols':7,'max_local_nnz_rows':15,'local_vec_sz':1,
          'local_out_vec_sz':1,'y_pad_start_row_idx':15}
RUNTIME_ADDITIONS = {'generated/MEMCPY_XY_ROUTES.elf','generated/coord.elf','generated/default.elf'}


def require(condition, message):
    if not bool(condition): raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()


def read_json(path):
    def unique(pairs):
        value = {}
        for key,item in pairs:
            require(key not in value, 'Duplicate JSON key: ' + key)
            value[key] = item
        return value
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON constant')))


def relative(name):
    require(isinstance(name,str), 'Non-string path')
    path = PurePosixPath(name)
    require(path.parts and not path.is_absolute() and '..' not in path.parts
            and ':' not in name and '\\' not in name and path.as_posix() == name, 'Unsafe relative path')
    return path


def inventory(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Invalid evidence directory')
    result = {}
    for path in sorted(root.rglob('*')):
        require(not path.is_symlink(), 'Symlink in evidence')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = {'bytes':path.stat().st_size,'sha256':digest(path)}
    return result


def verify_records(root, records):
    require(isinstance(records,dict), 'Invalid file inventory')
    for name, record in records.items():
        path = Path(root).joinpath(*relative(name).parts)
        require(path.is_file() and not path.is_symlink(), 'Missing authenticated file: ' + name)
        require(record == {'bytes':path.stat().st_size,'sha256':digest(path)}, 'File identity mismatch: ' + name)


def authenticate(root, package_report):
    trust = read_json(package_report)
    require(trust['status'] == 'packaged-local-numerical-inputs-revalidated', 'Unqualified package report')
    pin = trust['manifest_sha256']
    require(re.fullmatch('[0-9a-f]{64}', pin) is not None, 'Bad manifest pin')
    retrieval = read_json(root/'retrieval-manifest.json')
    require(retrieval['excluded'] == ['input-package.tar.gz','tmp/**'], 'Different retrieval exclusions')
    actual = inventory(root)
    require(set(actual) == set(retrieval['files']) | {'retrieval-manifest.json'}, 'Retrieved file set differs')
    require({name:record for name,record in actual.items() if name != 'retrieval-manifest.json'} == retrieval['files'],
            'Retrieved file bytes or hashes changed')
    require(digest(root/'package_manifest.json') == pin, 'Package manifest differs from local trusted pin')
    manifest = read_json(root/'package_manifest.json')
    require(manifest['schema'] == 'qeq-sdk-native-stage-c-package-v1', 'Wrong package schema')
    require(manifest['scope'] == {'builds':1,'scalar_calls':8,'physical_endpoint':None,
            'candidate_is_unmodified_sdk':False,'automatic_retry':False,'performance_measurement':False}, 'Wrong scope')
    require(manifest['sdk_image_sha256'] == SDK_SHA and manifest['stage_a_sha256'] == STAGE_A_SHA
            and manifest['stage_b_sha256'] == STAGE_B_SHA, 'Parent or SDK identity differs')
    verify_records(root, manifest['files'])
    require(digest(root/'preparation/preparation.json') == STAGE_B_SHA, 'Stage-B preparation changed')
    require(digest(root/'stage_a/qualification.json') == STAGE_A_SHA, 'Stage-A qualification changed')
    verify_records(root/'preparation', read_json(root/'preparation/preparation.json')['files'])
    for name,pinned in HOST_PINS.items():
        require(digest(root/'preparation/sources'/f'{name}.py') == pinned, 'Frozen host contract changed: ' + name)
    return manifest, pin, actual


def completed_build(root, manifest, pin):
    # Reject retained failures before importing any host numerical modules.
    require(not (root/'failure.json').exists() and not (root/'capture/failure.json').exists(),
            'Campaign has preserved failure evidence; no completed correctness result is accepted')
    require((root/'completed.json').is_file() and (root/'capture/result.json').is_file(),
            'Missing completed campaign or runtime result; partial evidence is not success')
    completed, result = read_json(root/'completed.json'), read_json(root/'capture/result.json')
    require(completed == {'status':'one-build-eight-call-correctness-complete',
            'result_sha256':digest(root/'capture/result.json'),'package_manifest_sha256':pin,
            'performance_result':None,'physical_endpoint':None,'automatic_retry':False}, 'Completion binding differs')
    require(result['schema'] == 'qeq-sdk-native-stage-c-result-v1'
            and result['status'] == 'eight-native-spmv-calls-numerically-validated', 'Runtime did not complete')
    require(result['package_manifest_sha256'] == pin and result['candidate_is_unmodified_sdk'] is False
            and result['source_variant'] == manifest['source_variant'] and result['physical_endpoint'] is None
            and result['performance_result'] is None, 'Runtime identity or scope differs')
    qualification, post = read_json(root/'build-qualification.json'), read_json(root/'capture/postload.json')
    require(qualification['status'] == 'compiled-allocated-sections-qualified'
            and qualification['params'] == PARAMS and qualification['package_manifest_sha256'] == pin,
            'Build was not qualified for this package/fixture')
    preload = qualification['preload_inventory']
    observed = inventory(root/'build')
    require(post == {'preload_inventory':preload,'postload_inventory':observed}, 'Postload binding differs')
    require(all(observed.get(name) == value for name,value in preload.items()), 'Preloaded build file changed')
    require(set(observed)-set(preload) <= RUNTIME_ADDITIONS, 'Unexpected materialized build file')
    expected_elfs = {f'bin/out_{x}_{y}.elf' for x in range(15) for y in range(7)}
    require({name for name in preload if name.startswith('bin/out_') and name.endswith('.elf')} == expected_elfs,
            'Compute ELF coordinate set differs')
    params = {key:int(value) for key,value in read_json(root/'build/out.json')['params'].items()}
    require(params == PARAMS, 'Compiled parameter echo differs')
    launch = read_json(root/'launch.json')
    require(launch['manifest_sha256'] == pin and launch['automatic_retry'] is False, 'Launch identity differs')
    remote = launch['root']
    sdk = '/home/ubuntu/software/cerebras/sdk/cs_sdk'
    expected_commands = {
        'compile-candidate': ([sdk+'/cslc','./layout.csl','--arch=wse3','--fabric-dims=22,9','--fabric-offsets=4,1',
            '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--memcpy','--channels=1',
            '--width-west-buf=0','--width-east-buf=0','-o',remote+'/build','--out-routes'],900),
        'native-correctness': ([sdk+'/cs_python',remote+'/runtime_cli.py','--root',remote,'--manifest-sha256',pin],600)}
    for label,(argv,timeout) in expected_commands.items():
        log = read_json(root/'logs'/f'{label}.json')
        require(log['label'] == label and log['argv'] == argv and log['timeout_seconds'] == timeout
                and log['exit_code'] == 0 and log['automatic_retry'] is False
                and 'error' not in log and 'timeout' not in log, 'Command did not complete unchanged: ' + label)
        require(log['log_sha256'] == digest(root/'logs'/f'{label}.log'), 'Command log changed')
    return result, qualification


def load_host(root, name):
    path = root/'preparation/sources'/f'{name}.py'
    require(name in ('inputs','numerics'), 'Host module is not allowed')
    source = path.read_bytes()
    require(hashlib.sha256(source).hexdigest() == HOST_PINS[name], 'Host module identity differs')
    module_name = '_stage_c_offline_' + name
    spec = importlib.util.spec_from_file_location(module_name,path)
    module = importlib.util.module_from_spec(spec)
    prior = sys.modules.get(module_name)
    sys.modules[module_name] = module
    # Execute only the captured, authenticated bytes. Avoid import loaders that
    # could write __pycache__ into preserved evidence when analyze() is called
    # programmatically without Python's -B option.
    try: exec(compile(source,str(path),'exec'),module.__dict__)
    finally:
        if prior is None: sys.modules.pop(module_name,None)
        else: sys.modules[module_name] = prior
    return module


def same_bits(actual, expected, label, *, low16=False):
    require(isinstance(actual,np.ndarray) and actual.dtype == expected.dtype and actual.shape == expected.shape,
            'Array schema differs: ' + label)
    value = actual & np.uint32(65535) if low16 else actual
    require(value.tobytes() == expected.tobytes(), 'Array bits differ: ' + label)


def raw_records(root, result, operations):
    records = result['raw_records']
    require(records == operations['completed_raw_records'] and len(records) == 123, 'Raw record ledger differs')
    captures, labels = {}, []
    for record in records:
        label = record['label']
        require(re.fullmatch('[a-z0-9-]{1,80}',label) is not None and label not in captures, 'Duplicate/invalid raw label')
        require(record['file'] == label+'.npz', 'Raw filename differs')
        path = root/'capture/raw'/record['file']
        require(path.stat().st_size == record['bytes'] and digest(path) == record['sha256'], 'Raw archive changed')
        require(read_json(path.with_suffix('.json')) == record, 'Raw sidecar differs')
        with np.load(path,allow_pickle=False) as archive:
            require(len(archive.files) == len(set(archive.files)), 'Duplicate NPZ key')
            arrays = {key:archive[key].copy() for key in archive.files}
        schemas = {key:{'shape':list(value.shape),'dtype':str(value.dtype)} for key,value in arrays.items()}
        require(schemas == record['arrays'] and all(value.dtype in (np.dtype(np.float32),np.dtype(np.uint32))
                for value in arrays.values()), 'Raw array metadata or type differs')
        labels.append(label); captures[label] = arrays
    require(set(inventory(root/'capture/raw')) == {label+suffix for label in labels for suffix in ('.npz','.json')},
            'Unexpected or missing raw file')
    return captures, labels


def verify_raw_sequence(root, result, inputs, numerics):
    bundle = inputs.load_inputs(root/'stage_a')
    require(tuple(bundle['matrix']) == MATRIX, 'Matrix upload order differs')
    oracles = {label:numerics.build_oracle(bundle['h'],case['p'],case['mask']) for label,case in bundle['cases'].items()}
    require({label:o.report() for label,o in oracles.items()} == read_json(root/'preparation/numerical-oracles.json'),
            'Recomputed a-priori oracle differs')
    ledger = read_json(root/'capture/operations.json')
    require(ledger['failure'] is None, 'Operation ledger records a failure')
    captures, labels = raw_records(root,result,ledger)
    expected_operations, expected_labels = [], []
    transfer_count = 0
    def operation(kind,name):
        nonlocal transfer_count
        item = {'operation':kind,'name':name,'status':'completed'}
        raw = None
        if kind == 'download':
            capture = f'transfer-{transfer_count:03d}'
            transfer_count += 1
            item['capture'] = capture
            require(set(captures[capture]) == {'raw_words'}, 'Transfer array set differs')
            raw = captures[capture]['raw_words']
            expected_labels.append(capture)
        expected_operations.append(item)
        return raw
    def group(label, arrays):
        require(set(captures[label]) == set(arrays), 'Grouped capture keys differ: ' + label)
        for name,array in arrays.items(): same_bits(captures[label][name],array,label+'/'+name)
        expected_labels.append(label)
    def echo(raw, expected, name):
        same_bits(raw,expected,name,low16=expected.dtype == np.uint32)
    operation('launch','f_enable_tsc')
    for name in MATRIX: operation('upload',name)
    operation('upload','y_local_buf')
    initial = {name:operation('download',name) for name in MATRIX}
    initial['y_sentinel'] = operation('download','y_local_buf')
    group('matrix-input-echo',initial)
    for name in MATRIX: echo(initial[name],bundle['matrix'][name],'initial/'+name)
    echo(initial['y_sentinel'],np.full(105,123.25,np.float32),'initial/sentinel')
    outputs, pair_checks = [], []
    for index,(label,rhs) in enumerate(CALLS):
        expected_x = bundle['cases'][label]['x_wire'][rhs]
        operation('upload','x_tx_buf')
        before = operation('download','x_tx_buf')
        group(f'call-{index:02d}-input',{'x_wire':before})
        echo(before,expected_x,f'call{index}/x-before')
        operation('launch','f_spmv')
        after = {'y_wire':operation('download','y_local_buf'),'x_wire_after':operation('download','x_tx_buf')}
        after.update({name:operation('download',name) for name in MATRIX})
        group(f'call-{index:02d}-output',after)
        echo(after['x_wire_after'],expected_x,f'call{index}/x-after')
        for name in MATRIX: echo(after[name],bundle['matrix'][name],f'call{index}/'+name)
        wire = after['y_wire']
        require(wire.dtype == np.float32 and wire.shape == (105,) and np.isfinite(wire).all(), 'Bad output wire')
        # Independent inverse map: native y is row-owned, transport is y-fastest.
        y = wire.reshape((7,15),order='F').reshape(105).copy()
        outputs.append(y)
        if rhs == 1:
            check = oracles[label].validate_output(np.column_stack(outputs[-2:]))
            require(check['passed'] is True, 'Exact rational numerical gate failed')
            saved = read_json(root/'capture'/f'validation-pair-{index//2:02d}.json')
            require(saved == {'event':label,'validation':check}, 'Saved numerical pair report differs')
            pair_checks.append({'label':label,'validation':dict(check,accepted=True)})
    require(ledger['operations'] == expected_operations and len(expected_operations) == 133, 'Operation sequence differs')
    require(labels == expected_labels and transfer_count == 106, 'Raw chronological ledger differs')
    repeated = [outputs[rhs].tobytes() == outputs[6+rhs].tobytes() for rhs in range(2)]
    require(not np.any(outputs[4].view(np.uint32)), 'Inactive event046 RHS0 output is not exact positive zero')
    protocol = result['protocol']
    require(protocol['schema'] == 'qeq-sdk-native-correctness-protocol-v1'
            and protocol['status'] == 'protocol-finished-numerical-checks-accepted'
            and protocol['scalar_calls'] == 8 and protocol['pair_checks'] == pair_checks
            and protocol['first_pair_repeat_bitwise_equal_by_rhs'] == repeated
            and protocol['repeat_bits_are_acceptance_gate'] is False and protocol['performance_result'] is None,
            'Protocol report differs from independently replayed raw sequence')
    pair_files = [f'validation-pair-{i:02d}.json' for i in range(4)]
    require(result['numerical_records'] == pair_files, 'Numerical file ledger differs')
    require({p.name for p in (root/'capture').glob('validation-pair-*.json')} == set(pair_files), 'Numerical file set differs')
    return {'operations':133,'uploads':18,'downloads':106,'launches':9,'scalar_spmv_calls':8,
            'raw_records':123,'pair_checks':pair_checks,'repeat_bitwise_equal_by_rhs':repeated,
            'repeat_equality_is_acceptance_gate':False,'inactive_event046_rhs0_positive_zero':True,
            'all_grouped_captures_match_individual_download_bits':True,
            'all_frozen_matrix_and_x_echoes_match':True,
            'output_sha256_by_call':[hashlib.sha256(y.tobytes()).hexdigest() for y in outputs]}


def analyze(evidence, package_report=None):
    root = Path(evidence).resolve(strict=True)
    package_report = Path(package_report or HERE/'package-v1.json').resolve(strict=True)
    manifest, pin, files = authenticate(root,package_report)
    result, qualification = completed_build(root,manifest,pin)
    inputs, numerics = load_host(root,'inputs'), load_host(root,'numerics')
    checks = verify_raw_sequence(root,result,inputs,numerics)
    return {'schema':'qeq-sdk-native-stage-c-independent-analysis-v1',
        'status':'completed-eight-call-evidence-independently-validated',
        'scope':'Empirical simulator correctness for eight selected native scalar SpMV calls only.',
        'source_variant':manifest['source_variant'],'candidate_is_unmodified_sdk':False,
        'package_manifest_sha256':pin,'local_package_report_sha256':digest(package_report),
        'retrieval_manifest_sha256':digest(root/'retrieval-manifest.json'),
        'runtime_result_sha256':digest(root/'capture/result.json'),
        'authenticated_file_count':len(files),'frozen_host_module_sha256':HOST_PINS,
        'compiled_parameters':qualification['params'],'checks':checks,
        'physical_endpoint':None,'performance_result':None,'formal_fp32_rounding_mode_proof':False,
        'chemistry_or_full_pcg_validation':False,'device_resident_input_redistribution_implemented':False,
        'qualification_note':'Raw arithmetic acceptance is recomputed using the unchanged conditional forward-error policy; no timing, generality or novelty claim follows.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--package-report',type=Path,default=HERE/'package-v1.json')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'Analysis output already exists')
    evidence = args.evidence.resolve(strict=True)
    output = args.output.resolve(strict=False)
    require(output != evidence and evidence not in output.parents, 'Analysis must be outside preserved evidence')
    try: report = analyze(evidence,args.package_report)
    except Exception as error:
        print(json.dumps({'status':'evidence-rejected','error':repr(error),
                          'analysis_output_created':False,'evidence_modified':False}),flush=True)
        raise SystemExit(2)
    data = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with output.open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    require(output.read_bytes() == data, 'Analysis output verification failed')
    print(json.dumps({'status':report['status'],'output':str(output),'sha256':digest(output)}))


if __name__ == '__main__': main()
