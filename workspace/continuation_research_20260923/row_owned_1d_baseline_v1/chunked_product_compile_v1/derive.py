"""Deferred standalone chunked-product compile adapter; no run on import."""
import argparse
import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'exact_gather_compile_v1'
PRIOR = HERE.parent / 'selective_exact_full_runtime_control_v1'
CANDIDATE = HERE.parent / 'chunked_product_source_v1'
SOURCE_PARENT = HERE.parent / 'exact_gather_operator_v1/candidate-v1'
CANDIDATE_SHA = 'cbc3c64b1a156761974d2a7e106a47296753a2a11e21b404c085317fb84b0208'
PARENT_SHA = 'efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
REVIEW_SHA = '486b3c44bcff6008271be75f3e7e03d0ebfc169c69ec00fb2bf399442495c59a'
KERNEL = dict(bytes=26459, sha256='991a11d43d456c1dbb999ff7c54fb1d9ee4992625a43b9534d9c3abe73dc8a45')
SCHEMA = 'row-owned1d-exact-gather-chunked-product-operator-source-v1'
JOB = 'qeq-row-owned1d-chunked-product-compile-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-row-owned1d-chunked-product-20260923-compile-v1'
STATUS = 'PASS_COMPILED_ROW_OWNED1D_CHUNKED_PRODUCT_OPERATOR'
PRIOR_JOB = 'qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
PRIOR_SCHEMA = 'row-owned1d-selective-exact-full-P2-runtime-v1'
PRIOR_STATUS = 'PASS_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_TERMINAL_READBACK_ONLY'
PRIOR_PREPARATION_SHA = 'a7bc69a9e0ae606d7dffe2694952e86fa5b7ccb07953c47e67a62248ffd1f852'
PRIOR_PINS = {
    'launch_once.py': '137f37016b479f2d44d073f4d57249dcef00379066273a12581bcb20e087972d',
    'remote_once.py': 'f124e266c18c7393865bd63ecb28f9d3faee9cc20ad8b01b3cbc2d836de775d8',
    'acknowledge_once.py': '10a087cf50cf7eec1a0e69472c8570b63d62b61df93e4be964b854ee109e9f5d'}
PINS = {
    'control.py': 'a2760a510623df1e204f1decca7230046966419bb0306fb1a38e827f0604b459',
    'remote.py': '98429d090e4e95cad7e996afc8003e5bfad3dcd8447e18300acac4487927d2d1',
    'elf_initializers.py': 'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
    'test_initializers.py': 'b7a8134746f58b8285e04cdd87716e73ce2a4572ad9afb5f82590d84ff73677b'}
PRIOR_ADAPTER = HERE.parent / 'full_compile_v2/control.py'
PRIOR_ADAPTER_SHA = 'f7da983e47a361c504816df5a8f6fe5e81c0234eb9e5e5e33c86d3db1fadac00'
TRANSPORT = HERE.parents[2] / 'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA = 'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16 * 1024**2,
         'Bounded regular preserved artifact ' + str(path))
    return path.read_bytes()


def pin(value):
    need(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None,
         'Explicit actual SHA-256 required')


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def once(text, old, new):
    need(text.count(old) == 1, 'Unique source adapter anchor ' + old[:85])
    return text.replace(old, new, 1)


def original(name):
    raw = read(BASE / name)
    need(item(raw)['sha256'] == PINS[name], 'Pinned exact-gather compile parent ' + name)
    return raw


SOURCE_EXTENSION = '''    need(candidate['source_review_manifest_sha256']=='486b3c44bcff6008271be75f3e7e03d0ebfc169c69ec00fb2bf399442495c59a'
         and candidate['sources']['kernel.csl']==dict(bytes=26459,sha256='991a11d43d456c1dbb999ff7c54fb1d9ee4992625a43b9534d9c3abe73dc8a45'),
         'Reviewed standalone chunked-product kernel')
    for name,value in [('product_chunk_words',64),('declared_added_product_payload_bytes',256)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Exact chunked source parameter '+name)
    for name in ('exact_gather_engine_unchanged','accumulation_association_unchanged',
                 'every_product_checked_in_original_order','compiled_memory_requires_independent_measurement'):
        need(candidate[name] is True,'Preserved chunked arithmetic contract '+name)
    for name in ('native_arithmetic_equivalence_proven','compiled_fit_proven','numerical_qualification',
                 'numerical_thresholds_changed','automatic_retry'):
        need(candidate[name] is False,'No unqualified arithmetic or expanded scope '+name)
'''


QUALIFICATION = '''def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_derive.py','test_initializers.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json',
        'candidate-freezer-tests':CANDIDATE/'prepare-tests-v1/result.json',
        'candidate-freeze-capture':CANDIDATE/'freeze-capture-v1/result.json',
        'candidate-freezer':CANDIDATE/'prepare.py','candidate-freeze-test-source':CANDIDATE/'test_prepare.py',
        'candidate-deriver':CANDIDATE/'derive.py','candidate-source-test-file':CANDIDATE/'test_source.py',
        'candidate-review':CANDIDATE/'review-v1/manifest.json',
        'candidate-manifest':CANDIDATE/'candidate-v1/manifest.json'}

'''


def prior_function():
    raw = read(PRIOR_ADAPTER)
    need(item(raw)['sha256'] == PRIOR_ADAPTER_SHA, 'Pinned completed-runtime custody adapter')
    text = raw.decode()
    text = text[text.index('def prior('):text.index('def bootstrap(')]
    a = text.index('    for name,pin in {')
    b = text.index('}.items():', a) + len('}.items():')
    text = text[:a] + '    for name,pin in PRIOR_PINS.items():' + text[b:]
    text = text.replace('PASS_ROW_OWNED1D_READBACK_ONLY', PRIOR_STATUS)
    text = text.replace('row-owned1d-checkpoint55-runtime-v1', PRIOR_SCHEMA)
    text = text.replace('q55', 'current full-solver')
    text = once(text, "    paths={'result':PRIOR/'runtime-v1/result.json'", """    preparation_raw=t.regular_bytes(PRIOR/'preparation.json')
    need(t.sha(preparation_raw)==PRIOR_PREPARATION_SHA,'Frozen current full-runtime preparation')
    preparation=json.loads(preparation_raw)
    for name,identity in preparation['outputs'].items():
        need(t.item(t.regular_bytes(PRIOR/name))==identity,'Preserved current runtime helper '+name)
    for name,source in preparation['local_qualification'].items():
        need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],'Preserved current runtime qualification '+name)
    paths={'preparation':PRIOR/'preparation.json','result':PRIOR/'runtime-v1/result.json'""")
    text = once(text, "    rc=result['operation_returncode']", """    need(intent['manifest']['files']=={name:source['identity'] for name,source in preparation['package_sources'].items()},
         'Current runtime intent joined to exact frozen package preparation')
    rc=result['operation_returncode']""")
    return text


def transform(name, raw, receipt):
    pin(receipt)
    need(item(raw)['sha256'] == PINS[name], 'Pinned exact-gather compile source ' + name)
    if name not in ('control.py', 'remote.py'):
        return raw
    text = raw.decode().replace('row-owned1d-exact-gather-compile-v1', 'row-owned1d-chunked-product-compile-v1')
    text = text.replace('/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1', NAMESPACE)
    text = text.replace(PARENT_SHA, CANDIDATE_SHA)
    text = text.replace('row-owned1d-exact-gather-operator-source-v1', SCHEMA)
    text = text.replace('PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR', STATUS)
    text = once(text,
        "candidate['source_parent_manifest_sha256']=='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'",
        "candidate['source_parent_manifest_sha256']=='" + PARENT_SHA + "'")
    text = text.replace('Exact standalone parent and one transport-kernel change', 'Exact standalone parent and one product-materialization change')
    a = text.index('def verify_sources_contract(')
    b = text.index('\ndef ', a + 1)
    text = text[:b] + SOURCE_EXTENSION + '\n' + text[b:]
    if name == 'control.py':
        text = once(text, "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/full_compile_v2'",
            "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_runtime_control_v1'")
        text = once(text, "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_operator_v1'",
            "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/chunked_product_source_v1'")
        text = text.replace('qeq-row-owned1d-full-p2-compile-v2-20260923', PRIOR_JOB)
        text = text.replace('/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v2', PRIOR_NAMESPACE)
        a = text.index('EXPECTED_PRIOR_RECEIPT=')
        b = text.index('def bootstrap(', a)
        header = ('PRIOR_EXPECTED_RECEIPT=' + repr(receipt) + '\nPRIOR_PINS=' + repr(PRIOR_PINS)
            + '\nPRIOR_PREPARATION_SHA=' + repr(PRIOR_PREPARATION_SHA) + '\n\n')
        text = text[:a] + header + prior_function() + text[b:]
        a = text.index('def qualification_paths(')
        b = text.index('def prepare(', a)
        text = text[:a] + QUALIFICATION + text[b:]
        text = once(text, "('tests-v4/result.json','candidate-source-tests','candidate-derivation-capture')",
            "('tests-v1/result.json','candidate-source-tests','candidate-freezer-tests','candidate-freeze-capture')")
        text = text.replace('Complete acknowledged preceding full-compile outcome is preserved, including a failure.',
            'Complete acknowledged preceding full-runtime outcome is preserved, including a classified failure.')
    compile(text, name, 'exec')
    return text.encode()


def outputs(receipt):
    return {name: transform(name, original(name), receipt) for name in PINS}


def admit_actual(receipt):
    pin(receipt)
    need(item(read(TRANSPORT))['sha256'] == TRANSPORT_SHA, 'Pinned original runtime receipt verifier')
    transport = load(TRANSPORT, 'chunked_compile_runtime_predecessor_verifier')
    scope = dict(need=need, t=transport, json=json, Path=Path, PRIOR=PRIOR, PRIOR_PINS=PRIOR_PINS,
        PRIOR_JOB=PRIOR_JOB, PRIOR_NAMESPACE=PRIOR_NAMESPACE, PRIOR_EXPECTED_RECEIPT=receipt,
        PRIOR_PREPARATION_SHA=PRIOR_PREPARATION_SHA, TRANSPORT=TRANSPORT, load=load)
    exec(compile(prior_function(), 'actual-current-full-runtime-admission', 'exec'), scope)
    return scope['prior'](receipt)


def admit_candidate():
    directory = CANDIDATE / 'candidate-v1'
    raw = read(directory / 'manifest.json')
    need(item(raw)['sha256'] == CANDIDATE_SHA, 'Exact already frozen standalone chunked manifest')
    cm = json.loads(raw)
    parent_raw = read(SOURCE_PARENT / 'manifest.json')
    need(item(parent_raw)['sha256'] == PARENT_SHA, 'Frozen exact-gather operator parent')
    parent = json.loads(parent_raw)
    need(cm['source_parent_sources'] == parent['sources'], 'Exact source ancestry')
    need(cm['generator'] == item(read(CANDIDATE/'prepare.py')) and cm['deriver'] == item(read(CANDIDATE/'derive.py')),
         'Frozen source producer identities')
    need(cm['pre_generation_tests'] == item(read(CANDIDATE/'prepare-tests-v1/result.json'))
         and cm['freeze_test_source'] == item(read(CANDIDATE/'test_prepare.py'))
         and cm['source_tests'] == item(read(CANDIDATE/'tests-v1/result.json')), 'Source qualification identities')
    paths = list((directory/'source').rglob('*'))
    need(not (directory/'source').is_symlink() and not any(p.is_symlink() for p in paths), 'No source links')
    need({p.relative_to(directory/'source').as_posix() for p in paths if p.is_file()} == set(cm['sources']), 'Closed source inventory')
    for name, identity in cm['sources'].items():
        need(item(read(directory/'source'/name)) == identity, 'Frozen source '+name)
    im_raw = read(directory/'initializer-manifest.json')
    need(item(im_raw) == parent['initializer_manifest'] == cm['initializer_manifest'], 'Exact preserved CSR initializer manifest')
    need(item(read(directory/'matrix-arrays.npz')) == parent['matrix_array_archive'] == cm['matrix_array_archive'], 'Exact CSR arrays')
    # Extract only a pure source-contract function; no receipt placeholder or controls.
    text = original('remote.py').decode()
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == 'verify_sources_contract')
    fn = ast.get_source_segment(text, node).replace('row-owned1d-exact-gather-operator-source-v1', SCHEMA)
    fn = fn.replace('3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98', PARENT_SHA)
    scope = dict(need=need, INITIALIZER_SHA=cm['initializer_manifest']['sha256'])
    exec(compile(fn+'\n'+SOURCE_EXTENSION, 'pure-chunked-source-contract', 'exec'), scope)
    scope['verify_sources_contract'](cm, json.loads(im_raw))
    return dict(candidate_manifest_sha256=CANDIDATE_SHA, source_files=1004, kernel=KERNEL,
        standalone_one_H_operator=True, full_solver_implemented=False, native_arithmetic_equivalence_proven=False)


def generate(receipt):
    pin(receipt)
    need(not any((HERE/name).exists() for name in (*PINS, 'changes.diff', 'derivation.json', 'preparation.json', 'attempt-v1')),
         'Exclusive future controls; preserve every prior artifact')
    predecessor = admit_actual(receipt)
    candidate = admit_candidate()
    test_raw = read(HERE/'tests-v1/result.json')
    test = json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and type(test['returncode']) is int
         and test['returncode'] == 0 and test['failure'] is None, 'Bounded local generator tests passed')
    generated = outputs(receipt)
    diff = ''.join(''.join(difflib.unified_diff(original(name).decode().splitlines(True), value.decode().splitlines(True),
        fromfile='exact_gather_compile_v1/'+name, tofile='chunked_product_compile_v1/'+name)) for name, value in generated.items()).encode()
    for name, raw in {**generated, 'changes.diff':diff}.items():
        with (HERE/name).open('xb') as stream:
            stream.write(raw)
    result = dict(status='PASS_LOCAL_CHUNKED_PRODUCT_COMPILE_DERIVATION_ONLY', predecessor=predecessor, candidate=candidate,
        parent_sources=PINS, prior_controls=PRIOR_PINS, generator=item(read(Path(__file__))), tests=item(test_raw),
        outputs={name:item(raw) for name,raw in generated.items()}, diff=item(diff), job=JOB, namespace=NAMESPACE,
        compile_success_status=STATUS, network_connections=0, compiler_invocations=0, runtime_sessions=0,
        prepared=False, launched=False, automatic_retry=False)
    with (HERE/'derivation.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior-receipt', required=True)
    generate(parser.parse_args().prior_receipt)
