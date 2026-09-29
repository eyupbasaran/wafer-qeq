"""Fresh full compile after identifying one pre-existing read-only SDK mount.

Preserve the failed pre-compiler attempt, all source, and every prior output.
No automatic retry, simulator, signal to foreign processes, or cleanup.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True

BASE=Path(__file__).resolve().parent
PARENT_SHA='4b41eaa4baa8fdaff5f1bdf4b458bc9b73be4fb55da507d5789bec7458389968'
FIX_SHA='c118a3b4559a4b78ed6ac4309b1dec86d1bc898bcd47e3dbc33b27a13070a660'
DIAG_SHA='0b4d1e75f90307d5b31dc51830bddbb63ce26f9263d28d7821b16f06c709b91e'
RECEIPT='924344e1e7a92255e97ac2a977f3cc29c3b0fcf8a49ff47ff045c38778807cc8'


def need(ok,label):
    if not ok:raise ValueError(label)


def ident(path):
    need(path.is_file() and not path.is_symlink(),'Regular evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,sha):
    need(ident(path)['sha256']==sha,'Pinned source/evidence '+str(path));return path.read_bytes()


def load(path,sha,name):
    raw=pinned(path,sha)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def verify_prior():
    prior=BASE/'full-compile-v1'
    result=json.loads((prior/'pipeline-result.json').read_text())
    op=result['operation']
    need(result['status']=='FAIL_SHARED_HOST_CONFLICT' and op['known_terminated'] is True
        and op['compiler_invocations']==op['runtime_sessions']==0
        and op['guard_phase']=='not_started' and op['guard_unresolved'] is False,
        'Prior operation rejected before compiler and guard registration')
    conflict=op['shared_host_conflict']
    need(len(conflict['processes'])==1 and not conflict['jobs']
        and conflict['processes'][0]['pid']==5277 and conflict['phase']=='before',
        'Exact inspected mount conflict')
    root=prior/'compile-v1/retrieved'
    receipt=json.loads(pinned(root/'retrieval-manifest.json',RECEIPT))
    custody=json.loads((prior/'compile-v1/retrieval.json').read_text())
    need(custody['status']=='PASS_COMPLETE_RETRIEVAL' and custody['receipt_sha256']==RECEIPT,
        'Prior complete authenticated retrieval')
    paths={p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file()}
    need(set(paths)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed prior inventory')
    for name,pin in receipt['files'].items():need(ident(paths[name])==pin,'Preserved prior bytes')
    # No job was registered, so no guard acknowledgement exists or is fabricated.
    diag=json.loads(pinned(BASE/'mount-inspection-v1/result.json',DIAG_SHA))
    need(diag['status']=='PASS_READ_ONLY_MOUNT_IDENTIFICATION' and diag['remote_writes']==0,
         'Read-only process identification')
    tests=json.loads((BASE/'mount-admission-tests-v2/result.json').read_text())
    need(tests['passed'] is True and tests['known_terminated'] is True,'Adversarial admission tests')


def configure():
    verify_prior()
    parent=load(BASE/'compile_control.py',PARENT_SHA,'trace2_compile_parent')
    module=parent.configure_full()
    fix=load(BASE/'mount_admission_adapter.py',FIX_SHA,'trace2_mount_adapter')
    old=module.artifacts
    module.HERE=BASE/'full-compile-v2'
    def artifacts():
        files=old()
        files={name:raw.replace(b'qeq-checkpoint-trace2-full-20260922-compile-',
                              b'qeq-checkpoint-trace2-full-20260922-attempt2-compile-')
            .replace(b'qeq-checkpoint-trace2-full-compile-',
                     b'qeq-checkpoint-trace2-full-attempt2-compile-') for name,raw in files.items()}
        files['host_admission.py']=fix.adapt(files['host_admission.py'])
        return files
    module.artifacts=artifacts
    return module


def main():
    module=configure()
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='run':
        tests=json.loads((BASE/'full-v2-control-tests-v1/result.json').read_text())
        need(tests['passed'] is True and tests['known_terminated'] is True,'Full adapter tests')
        module.save(module.HERE/'adapter-launch-intent.json',dict(adapter=ident(Path(__file__)),
            previous_receipt=RECEIPT,admission_fix_sha256=FIX_SHA,scientific_source_unchanged=True))
    result=module.main()
    if action=='prepare':
        module.save(module.HERE/'adapter-provenance.json',dict(adapter=ident(Path(__file__)),
            parent_sha256=PARENT_SHA,admission_fix_sha256=FIX_SHA,diagnostic_sha256=DIAG_SHA,
            previous_receipt=RECEIPT,scientific_source_unchanged=True,automatic_retry=False))
    return result


if __name__=='__main__':raise SystemExit(main())
