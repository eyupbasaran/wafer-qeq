"""Compile-only controls for the separately instrumented checkpoint diagnostic.

Reuse retained bounded transports; no simulator, cleanup or automatic retry.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'checkpoint_probe_v1'
PINS={'compile_selected.py':'7591819a5fdb78e0acbf53ce24885eee35a0ca016d1b5413e19c799300035b1f',
      'full_compile_v2.py':'4c394c4368cdfed77a8add9bbd5e9855940091ef444a6e0eaf2b53c9dc8fa172',
      'static_review.py':'db5dae74a77e0bfd521f98739c014bf1ccaefe036d33e87d553c1eddadd85990'}


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    need(path.is_file() and not path.is_symlink(),'Regular source/evidence: '+str(path))
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load(name):
    path=PARENT/name
    need(identity(path)['sha256']==PINS[name],'Retained control source unchanged')
    spec=importlib.util.spec_from_file_location('trace_parent_'+name.replace('.','_'),path)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return mod


def change(text,old,new):
    need(text.count(old)==1,'Unique adapter anchor: '+old[:80])
    return text.replace(old,new,1)


def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)


def candidate(kind):
    path=HERE/('candidate-'+kind+'-v1')
    manifest=json.loads((path/'manifest.json').read_text())
    actual={}
    for p in path.rglob('*'):
        need(not p.is_symlink(),'No candidate symlinks')
        if p.is_file(): actual[p.relative_to(path).as_posix()]=identity(p)
    need(actual==dict(manifest['files'],**{'manifest.json':identity(path/'manifest.json')}),
         'Closed generated candidate')
    return path,manifest


def preflight(kind):
    path,m=candidate(kind)
    need(m['reserve_bytes']==1024 and m['static_limit_bytes']==48128,'Unchanged static reserve')
    need(m['max_h_epochs']==3 and m['probe_abi']==2,'Three-H diagnostic only')
    need(m['stub_grid_must_never_run']==(kind=='selected'),'Explicit stub prohibition')
    tests=json.loads((HERE/'tests-v2/result.json').read_text())
    need(tests['passed'] is True and tests['known_terminated'] is True,'Bounded offline derivation tests')
    environment=json.loads((HERE.parent/'checkpoint-trace-vm-probe-v1/result.json').read_text())
    need(environment['returncode']==0 and environment['busy']==[] and environment['pending_jobs']=={}
         and environment['boot_id']=='41b13af5-1e8d-451a-95b9-897015cb561b','Reviewed idle VM boot')
    old=json.loads((PARENT/'runtime_control_v1/pipeline-result.json').read_text())
    need(old['status']=='FAIL_RUNTIME' and old['operation']['known_terminated'] is True
         and old['results_acknowledged'] is True,'Prior timeout preserved and delivered')
    if kind=='full':
        selected=json.loads((HERE/'selected-pipeline-result.json').read_text())
        need(selected['status']=='PASS_SELECTED_CHECKPOINT_TRACE_STATIC_MEMORY_ONLY'
             and selected['results_acknowledged'] is True,'Selected compile/static/custody gate')
    return path,m


def selected_artifacts():
    mod=load('compile_selected.py')
    files=mod.artifacts()
    return {name:raw.replace(b'qeq-checkpoint-probe-selected-',b'qeq-checkpoint-trace-selected-')
            for name,raw in files.items()}


def selected_scope(files):
    scope={'__name__':'checkpoint_trace_selected_transport','__file__':str(HERE/'transport.generated.py')}
    exec(compile(files['transport.generated.py'],scope['__file__'],'exec'),scope)
    return scope


def stage(name,fn):
    print(json.dumps(dict(stage=name,status='STARTING')),flush=True)
    with (HERE/(name+'.stdout.txt')).open('x') as out,(HERE/(name+'.stderr.txt')).open('x') as err:
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):value=fn()
    print(json.dumps(dict(stage=name,status='RETURNED')),flush=True)
    return value


def selected_audit():
    mod=load('static_review.py')
    mod.HERE=HERE
    # Preserve inspector logic and bind the new explicit trace schema only.
    raw=(PARENT/'static_review.py').read_text()
    schema=json.loads((HERE/'candidate-selected-v1/manifest.json').read_text())['schema']
    raw=change(raw,"new=b'qeq-checkpoint-restart-probe-source-v1'","new="+repr(schema.encode()))
    raw=raw.replace('CHECKPOINT_PROBE_STATIC','CHECKPOINT_TRACE_STATIC')
    scope={'__name__':'trace_selected_auditor','__file__':str(HERE/'static_review.generated.py')}
    exec(compile(raw,scope['__file__'],'exec'),scope)
    scope['HERE']=HERE
    with (HERE/'static_review.generated.py').open('x') as f:f.write(raw)
    return scope['main']()


def selected(action):
    preflight('selected');files=selected_artifacts()
    if action=='prepare':
        for name,raw in files.items():
            compile(raw,name,'exec')
            with (HERE/name).open('xb') as f:f.write(raw)
        save(HERE/'selected-plan.json',dict(parents=PINS,compiler_cap_seconds=240,runtime_sessions=0,
             generated={n:identity(HERE/n) for n in files}))
        selected_scope(files)['prepare']('v1')
        return 0
    for name,raw in files.items():need((HERE/name).read_bytes()==raw,'Exact generated selected control')
    save(HERE/'selected-pipeline-intent.json',dict(compiler_calls_at_most=1,runtime_sessions=0,retry=False))
    scope=selected_scope(files);result=dict(status='FAIL_SELECTED_PIPELINE',runtime_sessions=0)
    retrieved=False
    try:
        stage('selected-launch',lambda:scope['launch']('v1'))
        transport=json.loads((HERE/'compile-v1/transport.json').read_text())
        need(not transport['ssh_timed_out'],'Transport uncertain; no automatic retry')
        stage('selected-retrieve',lambda:scope['retrieve']('v1'));retrieved=True
        result['operation']=json.loads((HERE/'compile-v1/retrieval.json').read_text())['operation']
        if result['operation']['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED':
            stage('selected-static-audit',selected_audit)
            result['status']=json.loads((HERE/'static-audit-v1.json').read_text())['status']
        else: result['status']=result['operation']['status']
    except Exception as exc:result['error']=repr(exc)
    finally:
        if retrieved:
            try:
                stage('selected-acknowledge',lambda:scope['acknowledge']('v1'))
                result['results_acknowledged']=True
            except Exception as exc:result.update(results_acknowledged=False,acknowledgement_error=repr(exc))
        save(HERE/'selected-pipeline-result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='operation'},indent=2),flush=True)
    return 0 if result['status']=='PASS_SELECTED_CHECKPOINT_TRACE_STATIC_MEMORY_ONLY' and result.get('results_acknowledged') else 2


def configure_full():
    mod=load('full_compile_v2.py').configure()
    _,m=candidate('full')
    old=mod.artifacts
    mod.BASE=HERE;mod.HERE=HERE/'full-compile-v1'
    mod.CANDIDATE_SHA=identity(HERE/'candidate-full-v1/manifest.json')['sha256']
    def artifacts():
        files=old()
        files={n:raw.replace(b'qeq-checkpoint-probe-full-20260922-attempt2-',b'qeq-checkpoint-trace-full-20260922-')
                   .replace(b'qeq-checkpoint-probe-full-attempt2-',b'qeq-checkpoint-trace-full-')
                   .replace(b'qeq-checkpoint-probe-full-',b'qeq-checkpoint-trace-full-') for n,raw in files.items()}
        files['inspect_elf.py']=files['inspect_elf.py'].replace(b'qeq-checkpoint-restart-probe-source-v1',m['schema'].encode())
        return files
    mod.artifacts=artifacts
    mod.preflight=lambda:preflight('full')
    return mod


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['selected','full']);p.add_argument('action',choices=['prepare','run'])
    a=p.parse_args()
    if a.kind=='selected':return selected(a.action)
    mod=configure_full();sys.argv=[sys.argv[0],a.action]
    return mod.main()


if __name__=='__main__':raise SystemExit(main())
