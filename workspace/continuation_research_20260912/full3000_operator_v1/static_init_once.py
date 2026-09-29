"""One recorded compile/runtime static-init smoke, with durable no-shutdown handoff."""
import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import time
import runtime_once as t
import io_diagnostic_once as d

HERE=Path(__file__).resolve().parent
PRIOR='io-diagnostic-v1'
RECEIPT='665ce7b6b476c96533a2d615b77587412746ffbbe1cdbd73f3947b574b449bb7'


def bootstrap():
    code=d.bootstrap()
    code=d.replace_once(code,"str(root/'io_diagnostic_remote.py')","str(root/'static_init_remote.py')")
    code=d.replace_once(code,'child.wait(timeout=300)','child.wait(timeout=420)')
    code=d.replace_once(code,"need(time.time()+360<deadline_epoch,'Diagnostic arrived with operation margin')",
                        "need(time.time()+480<deadline_epoch,'Smoke arrived with operation margin')")
    code=d.replace_once(code,"need(operation['compile_invocations']==0,'Runtime-only scope')",
                        "need(operation['compile_invocations'] in (0,1),'At most one compiler')\nif operation['compile_invocations']:\n    need(json.loads((root/'logs/compile.status.json').read_text())['known_terminated'] is True,'Compiler custody')")
    return code


def prior():
    root=HERE/PRIOR;r=json.loads((root/'result.json').read_text());i=json.loads((root/'intent.json').read_text())
    t.need(r['status']=='PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256']==RECEIPT,'Prior verified receipt')
    complete=dict(job=r['job'],returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    verified=t.verify_return(root/'retrieved',i['manifest'],r['job'],complete)
    t.need(verified['receipt_sha256']==RECEIPT,'Prior evidence bytes')
    return dict(job=r['job'],namespace=i['manifest']['remote_namespace'],receipt=RECEIPT)


def freeze(attempt):
    old=prior();project=HERE/'static_init_v1'
    files={'source/'+p.relative_to(project/'source').as_posix():p.read_bytes() for p in (project/'source').rglob('*') if p.is_file()}
    for name in ('fixture.json','smoke_driver.py','elf_initializers.py'):files[name]=(project/name).read_bytes()
    fixture=json.loads(files['fixture.json'])
    t.need({n[7:] for n in files if n.startswith('source/')}==set(fixture['sources']),'Closed fixture source list')
    t.need(all(t.item(files['source/'+n])==e for n,e in fixture['sources'].items()),'Exact generated fixture sources')
    files['static_init_remote.py']=(HERE/'static_init_remote.py').read_bytes()
    proof_raw=(t.COMPILED/'retrieval-manifest.json').read_bytes()
    t.need(t.sha(proof_raw)==t.COMPILE_RECEIPT,'Original compile receipt')
    proof=json.loads(proof_raw)
    data=(t.COMPILED/'process_support.py').read_bytes()
    t.need(t.item(data)==proof['files']['process_support.py'],'Pinned process support')
    files['process_support.py']=data
    for n,data in files.items():
        if n.endswith('.py'):compile(data,n,'exec')
    manifest=dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-'+attempt.name,
                  deadline_epoch=time.time()+900,compile_seconds=120,runtime_seconds=120,
                  prior_receipt_sha256=RECEIPT,files={n:t.item(data) for n,data in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2).encode();raw=t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt/'package.tar.gz').open('xb') as f:f.write(raw)
    t.save(attempt/'intent.json',dict(action='two_PE_static_initializer_smoke',manifest=manifest,
                                    package_sha256=t.sha(raw),prior=old,shutdown_armed=False))
    return raw,manifest,old


def verify_return(target,manifest,job,completion):
    r=json.loads((target/'retrieval-manifest.json').read_text())
    t.need(r['job']==job==completion['job'] and r['returncode']==completion['returncode'],'Capture identity')
    t.need(completion['guard_phase']=='awaiting_results' and completion['shutdown_armed'] is False,'Guard held')
    actual=set()
    for p in target.rglob('*'):
        t.need(not p.is_symlink(),'No output links')
        if p.is_file():actual.add(p.relative_to(target).as_posix())
    t.need(actual==set(r['files'])|{'retrieval-manifest.json'},'Closed return')
    for n,e in r['files'].items():
        t.safe_name(n);t.need(t.item(t.regular_bytes(target/n))==e,'Returned bytes '+n)
    t.need(json.loads((target/'package-manifest.json').read_text())==manifest,'Frozen package manifest')
    t.need(all(r['files'].get(n)==e for n,e in manifest['files'].items()),'Source persistence')
    op=json.loads((target/'operation.json').read_text())
    for label,countkey in [('compile','compile_invocations'),('runtime','runtime_sessions_requested')]:
        t.need(op[countkey] in (0,1),'Bounded invocations')
        if op[countkey]:t.need(json.loads((target/f'logs/{label}.status.json').read_text())['known_terminated'] is True,'Process custody')
    return dict(files=len(actual),receipt_sha256=t.sha((target/'retrieval-manifest.json').read_bytes()),
                operation=op,operation_returncode=r['returncode'],job=job)


def launch(attempt):
    raw,m,old=freeze(attempt);job=attempt.name+'-full3000-operator'
    code='\n'.join(['namespace='+repr(m['remote_namespace']),'job='+repr(job),
        'prior_job='+repr(old['job']),'prior_namespace='+repr(old['namespace']),'prior_receipt='+repr(old['receipt']),
        'guard_sha='+repr(t.GUARD_SHA),'deadline_epoch='+repr(m['deadline_epoch']),
        'package_sha='+repr(t.sha(raw)),'package64='+repr(base64.b64encode(raw).decode()),bootstrap()])
    compile(code,'static-smoke-bootstrap','exec')
    with (attempt/'bootstrap.py').open('x',encoding='utf8') as f:f.write(code)
    for name,path in [('launch-source.py',Path(__file__)),('transport-source.py',Path(t.__file__)),('handoff-source.py',Path(d.__file__))]:
        with (attempt/name).open('xb') as f:f.write(path.read_bytes())
    start=time.monotonic();r=dict(status='FAIL_TRANSPORT',ssh_processes_requested=1,returncode=None)
    try:
        with (attempt/'stdout.txt').open('xb') as out,(attempt/'stderr.txt').open('xb') as err:
            p=subprocess.run(t.SSH,input=code.encode(),stdout=out,stderr=err,timeout=600)
        r['returncode']=p.returncode;t.need(p.returncode==0,'SSH failed, no retry')
        lines=(attempt/'stdout.txt').read_text().splitlines()
        frames=[json.loads(s[9:]) for s in lines if s.startswith('EVIDENCE ')]
        complete=[json.loads(s[9:]) for s in lines if s.startswith('COMPLETE ')]
        t.need(len(frames)==len(complete)==1,'One evidence frame')
        payload=frames[0];data=base64.b64decode(payload['base64'],validate=True)
        t.need(t.item(data)==dict(bytes=payload['bytes'],sha256=payload['sha256']),'Archive hash')
        with (attempt/'evidence.tar.gz').open('xb') as f:f.write(data)
        target=attempt/'retrieved';t.unpack_evidence(data,target)
        r.update(verify_return(target,m,job,complete[0]));r['status']='PASS_COMPLETE_RETRIEVAL'
    except BaseException as e:r['error']=repr(e)
    r['wall_seconds']=time.monotonic()-start;t.save(attempt/'result.json',r);print(json.dumps(r,indent=2))
    return 0 if r['status']=='PASS_COMPLETE_RETRIEVAL' else 2


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--attempt',default='static-init-smoke-v1');a=ap.parse_args()
    if not re.fullmatch(r'static-init-smoke-v[1-9][0-9]*',a.attempt):ap.error('Fresh static-init-smoke-vN')
    raise SystemExit(launch(HERE/a.attempt))
