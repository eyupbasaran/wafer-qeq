"""Prepare a receipt-bound compensated q55 screen; no network or SDK calls.

Reuse the completed ordinary-screen controls with only build/operation bindings
changed. The original numerical outcome and every original source are preserved.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import derive as d

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = d.OLD / 'runtime_control_v1'
COMPILE_BASE = HERE.parent / 'matched_ordinary_compile_v1'
COMPILED = COMPILE_BASE / 'attempt-v1/retrieved'
OUT = HERE / 'runtime_control_v1'
PARENTS = {
    'launch_once.py': '0fe5fde410a3b0da3f43b0ea7bab120b3f345db8ab81c4522a4cf017e6cf22eb',
    'remote_once.py': 'eb7594e26f513c289df223f4778551daeaa02734af9722f4023e6aa972f7c951',
    'acknowledge_once.py': 'dcd40cb321072f99c216788dccbdcaae073cb153f55ff42f706beda44f36adcc',
    'process_support.py': '944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
}
RECORDS = {
    'provenance/compile-operation.json': 'operation.json',
    'provenance/compile-status.json': 'logs/compile.status.json',
    'provenance/compile-memory.json': 'memory.json',
    'provenance/initialized-memory.json': 'initialized-memory.json',
    'elf_gate.py': 'elf_gate.py', 'elf_initializers.py': 'elf_initializers.py',
    'initializer-manifest.json': 'initializer-manifest.json', 'permutation.npz': 'permutation.npz',
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_parent(name):
    raw = (OLD / name).read_bytes()
    d.need(d.sha(raw) == PARENTS[name], 'Pinned parent control: ' + name)
    return raw.decode()


def change(text, before, after):
    return d.replace_once(text.encode(), before, after).decode()


def sources(receipt_sha, compile_job, compile_namespace, operation_status, memory_end, pins):
    """Pure source transform, available before compilation for offline tests."""
    remote = read_parent('remote_once.py')
    node = next(n for n in ast.parse(remote).body if isinstance(n, ast.Assign)
                and any(isinstance(x, ast.Name) and x.id == 'PINS' for x in n.targets))
    lines = remote.splitlines(keepends=True)
    remote = ''.join(lines[:node.lineno-1]) + 'PINS = ' + repr(pins) + '\n' + ''.join(lines[node.end_lineno:])
    for before, after in (
        ('runtime_seconds=1800, runner_seconds=1980, outer_seconds=2040', 'runtime_seconds=5400, runner_seconds=5580, outer_seconds=5640'),
        ('transport_seconds=2280', 'transport_seconds=5880'),
        ("NAMESPACE = '/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1'", 'NAMESPACE = ' + repr(d.NAMESPACE)),
        ("JOB = 'qeq-parallel-checkpoint55-runtime-v1-20260923'", 'JOB = ' + repr(d.JOB)),
        ("PRIOR_JOB = 'qeq-checkpoint-trace2-runtime-v1-20260922'", 'PRIOR_JOB = ' + repr(compile_job)),
        ("COMPILE_JOB = 'permutation-compile-v1-full3000-operator'", 'COMPILE_JOB = ' + repr(compile_job)),
        ("COMPILE_RECEIPT_SHA = '" + d.OLD_RECEIPT + "'", 'COMPILE_RECEIPT_SHA = ' + repr(receipt_sha)),
        ("operation['status'] == 'PASS_COMPILED_PERMUTED_OPERATOR'", "operation['status'] == " + repr(operation_status)),
        ("memory['max_low_memory_end'] == 43616", "memory['max_low_memory_end'] == " + str(memory_end) + " <= 48128"),
    ):
        remote = change(remote, before, after)
    launch = read_parent('launch_once.py')
    start = launch.index('def prior():')
    end = launch.index('\n\ndef payload():', start)
    prior = '''def prior():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen runtime helper: '+name)
    for name,source in preparation['local_qualification'].items():
        t.need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],'Frozen qualification: '+name)
    old=WORKSPACE/'continuation_research_20260923/matched_ordinary_compile_v1'
    receipt=t.regular_bytes(old/'attempt-v1/retrieved/retrieval-manifest.json')
    result=json.loads(t.regular_bytes(old/'attempt-v1/result.json'))
    ack=json.loads(t.regular_bytes(old/'acknowledgement-v1/result.json'))
    t.need(t.sha(receipt)==PRIOR_RECEIPT_SHA==result['receipt_sha256']==ack['receipt_sha256'],
           'Exact acknowledged compensated compile receipt')
    t.need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['operation_returncode']==0
           and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['remote_completion_confirmed'] is True
           and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,
           'Compile evidence delivered and shutdown disabled')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA)
'''
    launch = launch[:start] + prior + launch[end:]
    for before, after in (
        ("PRIOR_NAMESPACE='/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1'", 'PRIOR_NAMESPACE=' + repr(compile_namespace)),
        ("PRIOR_RECEIPT_SHA='688c62d758c50847b14482b22869a08ca479ee9abe12458826b648f19d92c432'", 'PRIOR_RECEIPT_SHA=' + repr(receipt_sha)),
        ('time.time()+2100<deadline_epoch', 'time.time()+5700<deadline_epoch'),
        ('child.wait(timeout=2040)', 'child.wait(timeout=5640)'),
        ('deadline_epoch=time.time()+2700', 'deadline_epoch=time.time()+6300'),
    ):
        launch = change(launch, before, after)
    ack = read_parent('acknowledge_once.py')
    # The two strings recur in local and embedded remote code; change every exact occurrence.
    for before, after, count in (
        ('qeq-parallel-checkpoint55-runtime-v1-20260923', d.JOB, 2),
        ('/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1', d.NAMESPACE, 1),
    ):
        d.need(ack.count(before) == count, 'Exact ACK identity occurrence count')
        ack = ack.replace(before, after)
    outputs = {'remote_once.py': remote.encode(), 'launch_once.py': launch.encode(),
               'acknowledge_once.py': ack.encode(), 'process_support.py': read_parent('process_support.py').encode()}
    for name, raw in outputs.items():
        compile(raw, name, 'exec')
    return outputs


def prepare(expected_receipt_sha):
    d.require_completed_compile(expected_receipt_sha)
    d.need(not OUT.exists(), 'Fresh runtime-control namespace')
    derivation = json.loads((HERE / 'derivation.json').read_bytes())
    receipt_raw = (COMPILED / 'retrieval-manifest.json').read_bytes()
    receipt_sha = d.sha(receipt_raw)
    d.need(receipt_sha == expected_receipt_sha, 'Explicit preparation compile binding')
    d.need(receipt_sha == derivation['compile_receipt_sha256'], 'Derived driver matches actual compiler receipt')
    receipt = json.loads(receipt_raw)
    result = json.loads((COMPILE_BASE / 'attempt-v1/result.json').read_bytes())
    ack = json.loads((COMPILE_BASE / 'acknowledgement-v1/result.json').read_bytes())
    d.need(receipt['returncode'] == result['operation_returncode'] == 0
           and result['status'] == 'PASS_COMPLETE_RETRIEVAL'
           and result['receipt_sha256'] == ack['receipt_sha256'] == receipt_sha
           and ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED'
           and ack['remote_completion_confirmed'] is True and ack['final_shutdown_requested'] is False,
           'Successful compiled custody and acknowledgement')
    compile_package = json.loads((COMPILED / 'package-manifest.json').read_bytes())
    operation = json.loads((COMPILED / 'operation.json').read_bytes())
    memory = json.loads((COMPILED / 'memory.json').read_bytes())
    d.need(operation['status'].startswith('PASS_COMPILED') and operation['stored_compute_images'] == 1000
           and operation['runtime_sessions_requested'] == 0 and memory['stored_compute_images'] == 1000
           and memory['max_low_memory_end'] <= 48128, 'All-image successful static qualification')
    paths = {}
    expected = {n: pin for n, pin in receipt['files'].items() if n.startswith('build/')}
    actual = {p.relative_to(COMPILED).as_posix(): p for p in (COMPILED / 'build').rglob('*') if p.is_file()}
    d.need(set(actual) == set(expected), 'Closed compiled build')
    for name, path in actual.items():
        d.need(not path.is_symlink() and d.identity(path.read_bytes()) == expected[name], 'Exact compiled file: ' + name)
        paths[name] = path
    paths['provenance/compile-receipt.json'] = COMPILED / 'retrieval-manifest.json'
    for target, source in RECORDS.items():
        path = COMPILED / source
        d.need(d.identity(path.read_bytes()) == receipt['files'][source], 'Receipt-bound compile record: ' + source)
        paths[target] = path
    for target, source in (('simulator_driver.py', 'driver/driver.py'),
                           ('operator_driver.py', 'driver/operator_driver.py'),
                           ('protocol_validation.py', 'driver/protocol_validation.py')):
        path = HERE / source
        d.need(d.identity(path.read_bytes()) == derivation['files'][source], 'Frozen derived driver')
        paths[target] = path
    for name in ('native-manifest.json', 'native-inputs.npz'):
        paths['checkpoint/' + name] = d.OLD / 'numerics/fixture-v1' / name
    matrix = ROOT / 'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1'
    for name in ('arrays.npz', 'manifest.json'):
        paths['fixture/' + name] = matrix / name
    raw_files = {n: p.read_bytes() for n, p in paths.items()}
    raw_files['process_support.py'] = (OLD / 'process_support.py').read_bytes()
    contract = json.loads((d.OLD / 'control/contract.json').read_bytes())
    pins = dict(checkpoint_update=55, geometry=[40,25], compile_records=RECORDS,
                nonbuild_files={n: d.identity(v) for n, v in raw_files.items() if not n.startswith('build/')},
                driver_cli=contract['driver_cli'], driver_contract=contract['driver_contract'])
    outputs = sources(receipt_sha, receipt['job'], compile_package['remote_namespace'],
                      operation['status'], memory['max_low_memory_end'], pins)
    scope = {'__file__': str(OUT / 'remote_once.py'), '__name__': 'local_screen_preflight'}
    exec(compile(outputs['remote_once.py'], scope['__file__'], 'exec'), scope)
    raw_files['remote_once.py'] = outputs['remote_once.py']
    provenance = scope['validate_provenance'](raw_files)
    elf = load(COMPILED / 'elf_gate.py', 'compensated_screen_memory')
    initializer = load(COMPILED / 'elf_initializers.py', 'compensated_screen_initializers')
    d.need(elf.inspect_build(COMPILED / 'build', scope['PARAMS'], fabric_width=47, offset_x=4, offset_y=1) == memory,
           'All-image memory replay')
    d.need(initializer.inspect_build(COMPILED / 'build', json.loads(raw_files['initializer-manifest.json']))
           == json.loads(raw_files['provenance/initialized-memory.json']), 'All matrix coefficients replay')
    qualification = {}
    for name, path in {
        'derive.py': HERE / 'derive.py', 'derivation.json': HERE / 'derivation.json',
        'adapter': HERE / 'adapt.py', 'adapter-lineage': HERE / 'adapter-lineage.json',
        'compile-evidence': HERE / 'compile_evidence.py',
        'adapter-tests': HERE / 'adapter-tests-v1/result.json',
        'prepare_runtime.py': Path(__file__), 'PROTOCOL.md': HERE / 'PROTOCOL.md',
        'derivation-tests': HERE / 'derivation-tests-v1/result.json',
        'control-tests': HERE / 'control-tests-v1/result.json',
        'driver-custody-tests': HERE / 'driver-custody-tests-v1/result.json',
        'screen_numerics.py': HERE / 'numerics/screen_numerics.py',
        'audit_capture.py': HERE / 'driver/audit_capture.py',
        'prospective_gates': HERE / 'numerics/PROSPECTIVE_GATES.md',
    }.items():
        raw = path.read_bytes()
        qualification[name] = {'path': str(path.resolve()), 'identity': d.identity(raw)}
        if name.endswith('tests'):
            status = json.loads(raw)
            d.need(status['passed'] is True and status['known_terminated'] is True and status['returncode'] == 0,
                   'Bounded local tests passed: ' + name)
    OUT.mkdir(exist_ok=False)
    for name, raw in outputs.items():
        with (OUT / name).open('xb') as stream:
            stream.write(raw)
    paths['remote_once.py'] = OUT / 'remote_once.py'
    paths['process_support.py'] = OUT / 'process_support.py'
    preparation = dict(status='PASS_LOCAL_SCREEN_PREPARATION_ONLY', outputs={n: d.identity(v) for n,v in outputs.items()},
        local_qualification=qualification, parent_pins=PARENTS, provenance=provenance,
        package_sources={n: {'path': str(p.resolve()), 'identity': d.identity(raw_files[n])} for n,p in paths.items()},
        network_connections=0, runtime_sessions=0, compile_receipt_sha256=receipt_sha)
    with (OUT / 'preparation.json').open('x') as stream:
        json.dump(preparation, stream, indent=2, allow_nan=False)
    print(json.dumps({'status': preparation['status'], 'files': len(paths), 'provenance': provenance}, indent=2))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('--compile-receipt-sha256', required=True)
    prepare(parser.parse_args().compile_receipt_sha256)
