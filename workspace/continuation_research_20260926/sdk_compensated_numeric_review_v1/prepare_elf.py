"""Fresh, exact-anchor adaptation of the retained local ELF/admission gates."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
OLD = WINDOW / 'sdk_bridge_elf_audit_v1'
SOURCE = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
COMPILE_SHA = '7061dc08ccdbf0f5ff9344bb06b34e31431cd7b1991b05f285b203b7feb83486'


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('Exact adaptation anchor: ' + old)
    return text.replace(old, new)


def pinned(name, sha):
    raw = (OLD / name).read_bytes()
    if identity(raw)['sha256'] != sha:
        raise ValueError('Pinned original ' + name)
    return raw.decode()


def prepare():
    target = HERE / 'elf'
    if target.exists():
        raise ValueError('Exclusive new ELF audit directory')
    audit = pinned('audit.py', 'd6ee142a51e0d424a1bedffa9b3e9309e90c4d559670e6cb0bb1131df52c8687')
    audit = replace(audit, 'ROOT = HERE.parents[1]', 'ROOT = HERE.parents[2]\nWINDOW = HERE.parents[1]')
    audit = replace(audit, "CANDIDATE = HERE.parent/'sdk_bridge_source_v1/candidate-v2'", "CANDIDATE = WINDOW/'sdk_compensated_bridge_v1/candidate-v1'")
    audit = replace(audit, '4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8', SOURCE)
    audit = replace(audit, "ADAPTER = HERE.parent/'sdk_bridge_compile_tools_v2/adapter.py'", "ADAPTER = WINDOW/'sdk_compensated_transport_v1/compile_adapter.py'")
    audit = replace(audit, 'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1', COMPILE_SHA)
    audit = replace(audit, "cm['source_changes']==['kernel.csl','layout.csl']", "cm['source_changes']==['kernel.csl','layout.csl','hypersparse_spmv/pe.csl']")
    admission = pinned('admission.py', '87df86debb11896269913665ec00a6a0355958a9023876946b673f319eafbbaf')
    admission = replace(admission, 'HERE=Path(__file__).resolve().parent',
        "HERE=Path(__file__).resolve().parent\nOLD_TESTS=HERE.parents[1]/'sdk_bridge_elf_audit_v1'")
    admission = replace(admission, 'd6ee142a51e0d424a1bedffa9b3e9309e90c4d559670e6cb0bb1131df52c8687', identity(audit.encode())['sha256'])
    admission = replace(admission, "tests=record(HERE/'tests-capture-v2/result.json')", "tests=record(OLD_TESTS/'tests-capture-v2/result.json')")
    admission = replace(admission, 'a.ident(record(HERE/name))', 'a.ident(record(OLD_TESTS/name))')
    admission = replace(admission, "fixture=a.HERE.parent/'sdk_bridge_fixture_v1/fixture-v1'", "fixture=a.WINDOW/'sdk_bridge_fixture_v1/fixture-v1'")
    admission = replace(admission, 'sdk-ordinary-two-h-compile-admission-v1', 'sdk-parallel-neumaier-two-h-compile-admission-v1')
    # Retain old negative regressions as old evidence, and require a new bounded
    # adaptation test report which explicitly binds both newly generated sources.
    hook = '''    new_tests_path=HERE.parent/'test_adapters.py'
    new_test_capture=HERE.parent/'adapter-tests-v1'
    new_test_identity=a.ident(record(new_tests_path))
    a.need(new_test_identity['sha256']==NEW_TEST_SOURCE_SHA,'Exact new adapter test source')
    test_capture=json.loads(record(new_test_capture/'result.json'))
    a.need(test_capture['passed'] is True and test_capture['known_terminated'] is True and
           test_capture['returncode']==0 and test_capture['failure'] is None,'New bounded adapter tests passed')
    new_report=json.loads(record(new_test_capture/'stdout.txt'))
    a.need(new_report==dict(status='PASS_LOCAL_COMPENSATED_ADAPTER_TESTS',
           audit=a.ident(record(HERE/'audit.py')),admission=a.ident(record(HERE/'admission.py')),
           tests=new_test_identity),'New adapter tests bind actual current producer bytes')
    record(new_test_capture/'stderr.txt');record(new_test_capture/'intent.json')
'''
    admission = replace(admission, "    init=a.module('admission_sdk_initializer',a.INIT,a.INIT_SHA)",
        hook + "    init=a.module('admission_sdk_initializer',a.INIT,a.INIT_SHA)")
    test_sha = identity((HERE / 'test_adapters.py').read_bytes())['sha256']
    admission = replace(admission, "PROOF_SCOPE='authenticated-source-replay-not-direct-ELF-plan-proof'",
        "PROOF_SCOPE='authenticated-source-replay-not-direct-ELF-plan-proof'\nNEW_TEST_SOURCE_SHA='" + test_sha + "'")
    target.mkdir()
    for name, text in [('audit.py', audit), ('admission.py', admission)]:
        with (target / name).open('xb') as f:
            f.write(text.encode())
    print(json.dumps({p.name:identity(p.read_bytes()) for p in target.iterdir()}, indent=2))


if __name__ == '__main__':
    prepare()
