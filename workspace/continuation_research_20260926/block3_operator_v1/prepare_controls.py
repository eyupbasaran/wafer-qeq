"""Derive explicit block3 admission/runtime bindings; never connect or launch."""
import argparse
import json
from pathlib import Path
import prepare as p
from prepare_harness import once

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parent
OLD=WINDOW/'operator_harness_v1'
RUNTIME=WINDOW/'runtime_control_tools_v2'
FIXTURE_SHA='c2cf85aaf22cabd0d7cb4d085bdf3fcc4d2ab412a4f50f9f4f47eb35605e17b8'
INIT_SHA='6a8a76558324727b75b198bc8a10ec2c469741f169e060b62b12f9b749e57175'
AUDIT_SHA='a6a9a3ed46fc9ecb96bf252d186c5b2b18eb75a59eec38cca750af6910ec9d31'
CONTRACT_SHA='359f705c8e0a91f169b656a6c3cc23290139ba8a72f3052231c03cf1523ab7b7'


def read(path, sha):
    raw=path.read_bytes(); p.need(p.ident(raw)['sha256']==sha, 'Pinned dependency '+str(path))
    return raw.decode()


def fixture_pins(text):
    return once(once(text, p.MANIFEST, FIXTURE_SHA), p.INIT, INIT_SHA)


def main(output):
    output=Path(output).resolve()
    p.need(output.parent==HERE and not output.exists(), 'Fresh direct controls')
    p.need(p.ident((HERE/'fixture-audit-v1.json').read_bytes())['sha256']==AUDIT_SHA, 'Exact passed independent fixture audit')
    files={}
    text=read(OLD/'contract.py','49d88cba34417802073da98ea825e3109409c384c1319e062910a8417ea8064a')
    files['admission/contract.py']=fixture_pins(text)
    text=read(OLD/'compile_admission_v2.py','3166166750f158a976c3d0371e44aadbf860d1c18a829b8d51e2fe5d9a6ce53f')
    # This directory has one additional nesting level. Preserve every compiled
    # ELF/object/receipt/headroom check; substitute only explicit fixture paths.
    text=once(text, 'ROOT=HERE.parents[1]', 'ROOT=HERE.parents[3]')
    text=once(text, "REPLAY_SOURCE=HERE.parent/'operator_source_v1/elf_audit_v1/audit.py'",
        "REPLAY_SOURCE=HERE.parents[2]/'operator_source_v1/elf_audit_v1/audit.py'")
    text=once(text, "c.load_inputs(HERE/'fixture-v1')", "c.load_inputs(HERE.parents[1]/'candidate-v1/fixture')")
    text=once(text, "fixture=Path(__file__).resolve().parent/'fixture-v1'", "fixture=HERE.parents[1]/'candidate-v1/fixture'")
    text=once(text, "fixture_audit=c.closed_json(record(fixture.parent/'fixture-audit-v1.json'))",
        "fixture_audit_raw=record(HERE.parents[1]/'fixture-audit-v1.json')\n    c.need(c.identity(fixture_audit_raw)['sha256']=='"+AUDIT_SHA+"','Exact independent block3 fixture audit')\n    fixture_audit=c.closed_json(fixture_audit_raw)")
    text=once(text, "fixture_audit['status']=='PASS_INDEPENDENT_ALL3000_FIXTURE_AUDIT'", "fixture_audit['status']=='PASS_INDEPENDENT_BLOCK3_FIXTURE_AUDIT'")
    files['admission/compile_admission.py']=text
    files['admission/test_admission.py']=(OLD/'test_admission.py').read_text()

    parent=HERE/'harness-v1'
    freeze=json.loads((parent/'FREEZE.json').read_bytes())['files']
    bare={name:freeze[name] for name in ('driver.py','contract.py')}
    for name,pin in bare.items():
        raw=(parent/name).read_bytes(); p.need(p.ident(raw)==pin,'Exact block3 portable '+name)
        files['portable/'+name]=raw.decode()
    files['portable/FREEZE.json']=json.dumps(bare,indent=2)+'\n'
    text=read(RUNTIME/'adapter.py','8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b')
    text=once(text,'WINDOW=HERE.parent','WINDOW=HERE.parents[2]')
    files['runtime/adapter.py']=text
    text=read(RUNTIME/'provenance.py','8b0fd7e0d109a6d31693207501d42cce0fdb13915d0dc08ef4a39295a776fd95')
    text=fixture_pins(text)
    text=once(text,'844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8',CONTRACT_SHA)
    files['runtime/provenance.py']=text
    files['runtime/remote_runtime.py']=read(RUNTIME/'remote_runtime.py','bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc')
    text=read(RUNTIME/'test_adapter.py','a36e4ffb57a59124d0978b834f5c2e7affb7832a60c3b126e5e4a44429127da3')
    text=once(text,"folder=a.WINDOW/'operator_harness_v2'","folder=a.HERE.parent/'portable'")
    text=once(text,"for name in ('remote_runtime.py','provenance.py'):","for name in ('remote_runtime.py',):")
    files['runtime/test_adapter.py']=text
    output.mkdir()
    for name,text in files.items():
        if name.endswith('.py'):
            compile(text,name,'exec')
        p.save(output/name,text.encode())
    p.jsonsave(output/'FREEZE.json',dict(schema='block3-admission-runtime-controls-v1',
        files={k:p.ident(v.encode()) for k,v in files.items()}, fixture_manifest_sha256=FIXTURE_SHA,
        initializer_archive_sha256=INIT_SHA, independent_fixture_audit_sha256=AUDIT_SHA,
        runtime_seconds=5400, native_admission_exists=False, connection_attempts=0,
        remote_driver_unchanged=True, receipt_and_all_object_checks_retained=True))
    print(json.dumps(dict(status='PASS_LOCAL_BLOCK3_CONTROLS_PREPARED', files=len(files))))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output)
