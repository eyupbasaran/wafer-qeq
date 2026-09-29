"""Freeze one q55 runtime package locally; never connects or imports the SDK."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
WORKSPACE = BASE.parents[1]
PARENT = WORKSPACE/'continuation_research_20260922/checkpoint_trace_v2/runtime_control_v1'
COMPILED = WORKSPACE/'continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved'
ORIGINAL = COMPILED.parent.parent
PRIOR_NAMESPACE = '/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1'
PRIOR_RECEIPT = '688c62d758c50847b14482b22869a08ca479ee9abe12458826b648f19d92c432'
COMPILE_RECEIPT = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
PARENT_PINS = {'launch_once.py': 'b898c8b7cb59cd90dbcc7d4457f397ac26850e806dc2d9c27493ce403c6fe680',
               'acknowledge_once.py': '7e08bce809f1a9b79eefdc560d45efa8b29b1bb4fad1f812a0aec154d73a3322'}
COMPILE_RECORDS = {'provenance/compile-operation.json': 'operation.json',
                   'provenance/compile-status.json': 'logs/compile.status.json',
                   'provenance/compile-memory.json': 'memory.json',
                   'provenance/initialized-memory.json': 'initialized-memory.json',
                   'elf_gate.py': 'elf_gate.py', 'elf_initializers.py': 'elf_initializers.py',
                   'initializer-manifest.json': 'initializer-manifest.json',
                   'permutation.npz': 'permutation.npz'}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def read_parent(name):
    raw = (PARENT/name).read_bytes()
    need(item(raw)['sha256'] == PARENT_PINS[name], 'Pinned retained control ' + name)
    return raw.decode()


def change(text, old, new):
    need(text.count(old) == 1, 'Unique generation anchor: ' + old[:80])
    return text.replace(old, new, 1)


def support_source():
    path = WORKSPACE/'continuation_research_20260922/checkpoint_probe_v1/runtime_builder.py'
    raw = path.read_bytes()
    need(item(raw)['sha256'] == '01be632716ddf8dedf248815c36c345b300e130419f0d96e90d0b67cef21072b',
         'Pinned process-support builder')
    return load(path, 'screen_support_builder').support_source()


PRIOR_FUNCTION = '''def prior():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen runtime helper: '+name)
    for name,source in preparation['local_qualification'].items():
        t.need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],
               'Prospective local audit or test changed: '+name)
    old=WORKSPACE/'continuation_research_20260922/checkpoint_trace_v2/runtime_control_v1'
    receipt=t.regular_bytes(old/'runtime-v1/retrieved/retrieval-manifest.json')
    result=json.loads(t.regular_bytes(old/'pipeline-result.json'))
    ack=json.loads(t.regular_bytes(old/'acknowledgement-v1/result.json'))
    t.need(t.sha(receipt)==PRIOR_RECEIPT_SHA==result['receipt_sha256']==ack['receipt_sha256'],
           'Exact acknowledged preceding runtime receipt')
    t.need(result['results_acknowledged'] is True and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED'
           and ack['remote_completion_confirmed'] is True and ack['final_shutdown_requested'] is False,
           'Prior runtime fully delivered, no pending shutdown')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA)
'''

PAYLOAD_FUNCTION = '''def payload():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    files={}
    for name,source in preparation['package_sources'].items():
        t.safe_name(name)
        path=Path(source['path'])
        raw=t.regular_bytes(path)
        t.need(t.item(raw)==source['identity'],'Frozen package source: '+name)
        files[name]=raw
    provenance=remote.validate_provenance(files)
    t.need(len(files)+1<=2048 and sum(map(len,files.values()))<t.MAX_PAYLOAD,'Bounded archive')
    return files,provenance
'''


def launch_source():
    text = read_parent('launch_once.py')
    start = text.index('def prior():')
    end = text.index('\n\ndef payload():', start)
    text = text[:start]+PRIOR_FUNCTION+text[end:]
    start = text.index('def payload():')
    end = text.index('\n\ndef replace_once(', start)
    text = text[:start]+PAYLOAD_FUNCTION+text[end:]
    text = change(text, "PRIOR_NAMESPACE='/home/ubuntu/qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1'",
                  'PRIOR_NAMESPACE='+repr(PRIOR_NAMESPACE)+'\nPRIOR_RECEIPT_SHA='+repr(PRIOR_RECEIPT))
    text = change(text, "'prior_receipt='+repr(remote.COMPILE_RECEIPT_SHA)", "'prior_receipt='+repr(PRIOR_RECEIPT_SHA)")
    text = text.replace('time.time()+3900<deadline_epoch', 'time.time()+2100<deadline_epoch')
    text = text.replace('child.wait(timeout=3840)', 'child.wait(timeout=2040)')
    text = change(text, "schema='qeq-checkpoint-trace2-runtime-v1'", "schema='parallel-checkpoint55-screen-v1'")
    text = change(text, 'deadline_epoch=time.time()+4500', 'deadline_epoch=time.time()+2700')
    text = change(text, 'H_applications_max=3', 'H_applications_max=1')
    text = change(text, "action='one_resident_runtime_only'", "action='one_q55_parallel_product_accuracy_screen'")
    return text.encode()


def ack_source():
    text = read_parent('acknowledge_once.py')
    text = text.replace('qeq-checkpoint-trace2-runtime-v1-20260922', 'qeq-parallel-checkpoint55-runtime-v1-20260923')
    text = text.replace('/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1',
                        '/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1')
    text = text.replace('PASS_CHECKPOINT_TRACE_READBACK_ONLY', 'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY')
    return text.encode()


def prepare(contract_path):
    contract_raw = Path(contract_path).read_bytes()
    contract = json.loads(contract_raw)
    need(contract['checkpoint_update'] == 55 and contract['geometry'] == [40,25], 'Initial q55 only')
    out = BASE/'runtime_control_v1'
    need(not out.exists(), 'Fresh exclusive control directory')
    receipt_raw = (COMPILED/'retrieval-manifest.json').read_bytes()
    need(item(receipt_raw)['sha256'] == COMPILE_RECEIPT, 'Original compiled receipt')
    receipt = json.loads(receipt_raw)
    expected = {n: pin for n, pin in receipt['files'].items() if n.startswith('build/')}
    actual = {}
    for path in (COMPILED/'build').rglob('*'):
        need(not path.is_symlink(), 'No original build links')
        if path.is_file():
            actual[path.relative_to(COMPILED).as_posix()] = path
    need(set(expected) == set(actual), 'Closed original compiled build')
    sources = {name: path for name, path in actual.items()}
    for name, path in sources.items():
        need(item(path.read_bytes()) == expected[name], 'Original compiled bytes: ' + name)
    sources['provenance/compile-receipt.json'] = COMPILED/'retrieval-manifest.json'
    for dest, name in COMPILE_RECORDS.items():
        path = COMPILED/name
        need(item(path.read_bytes()) == receipt['files'][name], 'Original qualification evidence: '+name)
        sources[dest] = path
    for dest, relative in contract['package_sources'].items():
        need(dest not in sources and not dest.startswith('build/'), 'No package source replacement')
        path = (BASE/relative).resolve()
        need(path.is_relative_to(BASE.resolve()) and not path.is_symlink(), 'New local screen source')
        sources[dest] = path
    for dest, path in {'fixture/arrays.npz': ORIGINAL/'partition_candidate_v1/input-v1/arrays.npz',
                       'fixture/manifest.json': ORIGINAL/'partition_candidate_v1/input-v1/manifest.json'}.items():
        need(dest not in sources, 'One original matrix fixture binding')
        sources[dest] = path
    support = support_source()
    files = {name: path.read_bytes() for name, path in sources.items()}
    files['process_support.py'] = support
    pins = dict(checkpoint_update=55, geometry=[40,25], compile_records=COMPILE_RECORDS,
                nonbuild_files={n: item(raw) for n, raw in files.items() if not n.startswith('build/')},
                driver_cli=contract['driver_cli'], driver_contract=contract['driver_contract'])
    remote = change((HERE/'remote_template.py').read_text(),
        'PINS = {}  # Replaced once by the local, no-network preparation program.', 'PINS = '+repr(pins)).encode()
    outputs = {'remote_once.py': remote, 'launch_once.py': launch_source(),
               'acknowledge_once.py': ack_source(), 'process_support.py': support}
    for name, raw in outputs.items():
        compile(raw, name, 'exec')
    scope = {'__file__': str(out/'remote_once.py'), '__name__': 'prepared_screen_remote'}
    exec(compile(remote, scope['__file__'], 'exec'), scope)
    files['remote_once.py'] = remote
    provenance = scope['validate_provenance'](files)
    elf = load(COMPILED/'elf_gate.py', 'screen_local_elf')
    initializer = load(COMPILED/'elf_initializers.py', 'screen_local_initializers')
    memory = elf.inspect_build(COMPILED/'build', scope['PARAMS'], fabric_width=47, offset_x=4, offset_y=1)
    need(memory == json.loads(files['provenance/compile-memory.json']), 'Local all-image replay')
    initialized = initializer.inspect_build(COMPILED/'build', json.loads(files['initializer-manifest.json']))
    need(initialized == json.loads(files['provenance/initialized-memory.json']), 'Local initialized matrix replay')
    qualification = {}
    for relative in ('numerics/screen_numerics.py', 'numerics/PROSPECTIVE_GATES.md',
                     'numerics/fixture-v1/manifest.json', 'numerics/tests-v2/result.json',
                     'driver/tests-v2/result.json', 'control/test_control.py', 'control/remote_template.py',
                     'control/prepare.py', 'control/contract.json'):
        path = BASE/relative
        raw = path.read_bytes()
        qualification[relative] = dict(path=str(path.resolve()), identity=item(raw))
        if relative.endswith('result.json'):
            result = json.loads(raw)
            need(result['passed'] is True and result['known_terminated'] is True and result['returncode'] == 0,
                 'Completed offline qualification tests: '+relative)
    # No writes occur before all package, provenance and image checks above pass.
    out.mkdir(exist_ok=False)
    for name, raw in outputs.items():
        with (out/name).open('xb') as stream:
            stream.write(raw)
    sources['process_support.py'] = out/'process_support.py'
    sources['remote_once.py'] = out/'remote_once.py'
    preparation = dict(status='PASS_LOCAL_SCREEN_PREPARATION_ONLY', network_connections=0, runtime_sessions=0,
        outputs={n: item(raw) for n, raw in outputs.items()}, parent_pins=PARENT_PINS,
        local_qualification=qualification,
        contract=dict(path=str(Path(contract_path).resolve()), identity=item(contract_raw)),
        package_sources={name: dict(path=str(path.resolve()), identity=item(files[name])) for name, path in sources.items()},
        provenance=provenance, native_performance_claimed=False, full_solver_qualified=False)
    with (out/'preparation.json').open('x') as stream:
        json.dump(preparation, stream, indent=2, allow_nan=False)
    print(json.dumps(dict(status=preparation['status'], files=len(sources), provenance=provenance), indent=2))


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--contract', required=True, type=Path)
    prepare(ap.parse_args().contract)
