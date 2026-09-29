"""Fresh manual full compile after the evidence-backed guard attribution fix.

Reuses the previous bounded pipeline without modifying it. No scientific source
change, automatic retry, simulator, cleanup, or VM lifecycle action.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
HERE=BASE/'full-compile-v2'
PARENT_SHA='e4b063e43c0e8059f1e617a3913df14b2899b728604ad4dda4484ca79fd30964'
FIX_SHA='adb8943444fc89db2a54354d606e49bc5f8d5fc2189572fe07e37c27fad220ae'
TEST_SHA='1c0ebb161adea181cff1a45e2c4145c7c78106c90363cc18ebaad6390bd0e967'
DIAG_SHA='54fb32e5b47da3bb17b66ba9f16136f037b04b0c6c4c0a94beb97a81e776f177'
RECEIPT='5e5275e87fbd731a36710791b651669c19bb0add7fa5cbd9db0022cb17140404'

def need(ok,label):
    if not ok:raise ValueError(label)
def ident(path):
    need(path.is_file() and not path.is_symlink(),'Regular evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pinned(path,sha):
    need(ident(path)['sha256']==sha,'Frozen dependency '+str(path));return path.read_bytes()

def verify_prior():
    prior=BASE/'full-compile-v1'
    result=json.loads((prior/'pipeline-result.json').read_text())
    need(result['status']=='FAIL_SHARED_HOST_CONFLICT' and result['results_acknowledged']
         and result['operation']['known_terminated'] and result['operation']['runtime_sessions']==0,
         'Previous compiler terminated; no runtime; results received')
    conflict=result['operation']['shared_host_conflict']
    need(len(conflict['processes'])==1 and conflict['processes'][0]['pid']==3329
         and conflict['processes'][0]['comm']=='(python3)' and not conflict['jobs'],
         'Exact reviewed guard-recognition failure')
    root=prior/'compile-v1/retrieved'
    receipt=pinned(root/'retrieval-manifest.json',RECEIPT);r=json.loads(receipt)
    paths={p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file()}
    need(set(paths)==set(r['files'])|{'retrieval-manifest.json'},'Previous closed output inventory')
    for name,pin in r['files'].items():need(ident(paths[name])==pin,'Preserved previous output')
    ack=json.loads((prior/'compile-v1/guard_ack.json').read_text())
    need(ack['returncode']==0,'Previous guard acknowledgement succeeded')
    state=json.loads(ack['stdout'])['after']['state']
    need(state['jobs'][r['job']]['phase']=='received'
         and state['jobs'][r['job']]['receipt_sha256']==RECEIPT,'Exact previous receipt acknowledged')
    diagnosis=json.loads(pinned(BASE/'monitor-diagnosis-v1/result.json',DIAG_SHA))
    need(diagnosis['status']=='PASS_GUARD_PROCESS_ATTRIBUTION' and len(diagnosis['records'])==6,
         'Preserved independent journal attribution')
    pinned(BASE/'test_guard_recognition.py',TEST_SHA)
    need(json.loads((BASE/'guard-tests-v1/result.json').read_text())['passed'],'Adversarial guard tests passed')

def configure():
    verify_prior()
    raw=pinned(BASE/'full_compile.py',PARENT_SHA)
    spec=importlib.util.spec_from_file_location('full_compile_v1_reused',BASE/'full_compile.py')
    module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(BASE/'full_compile.py'),'exec'),module.__dict__)
    original_artifacts=module.artifacts
    fragment=pinned(BASE/'guard_recognition.py',FIX_SHA).decode()
    def repaired_artifacts():
        files=original_artifacts()
        local=files['transport.generated.py'].decode()
        local=module.change(local,'qeq-checkpoint-probe-full-20260922-compile-',
                                  'qeq-checkpoint-probe-full-20260922-attempt2-compile-')
        local=module.change(local,"job='qeq-checkpoint-probe-full-compile-'",
                                  "job='qeq-checkpoint-probe-full-attempt2-compile-'")
        monitor=files['host_admission.py'].decode()
        lo=monitor.index('def verified_guard_probe(');hi=monitor.index('def process_inventory(',lo)
        monitor=monitor[:lo]+fragment+'\n\n'+monitor[hi:]
        files.update({'transport.generated.py':local.encode(),'host_admission.py':monitor.encode()})
        return files
    module.HERE=HERE;module.artifacts=repaired_artifacts
    return module

def main():
    module=configure()
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='run':
        need(json.loads((BASE/'v2-transport-tests-v1/result.json').read_text())['passed'],
             'Changed transport tests passed before launch')
        module.save(HERE/'adapter-launch-intent.json',dict(adapter=ident(Path(__file__)),
                    previous_receipt=RECEIPT,recognition_fix_sha256=FIX_SHA,scientific_source_unchanged=True))
    result=module.main()
    if action=='prepare':
        module.save(HERE/'adapter-provenance.json',dict(parent=PARENT_SHA,guard_fix=FIX_SHA,
                    diagnostic=DIAG_SHA,previous_receipt=RECEIPT,adapter=ident(Path(__file__)),
                    scientific_source_unchanged=True,runtime_sessions=0,automatic_retry=False))
    return result

if __name__=='__main__':raise SystemExit(main())
