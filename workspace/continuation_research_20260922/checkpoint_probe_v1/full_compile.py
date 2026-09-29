"""One bounded all-real compile pipeline, including retrieval and acknowledgement.

No simulator, automatic retry, cleanup, or VM lifecycle operation. Uses reviewed
compile supervision; changes only candidate/namespace and current host admission.
"""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
HERE=BASE/'full-compile-v1'
SCA=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_full_v2')
CANDIDATE_SHA='48d76d0771a58313a29192b62d8b13ae968600f0a253eca4a8062e5d1936786e'
OLD_SHA='2046e76b1c0b7fdce30f572685f7a5382641d76a11fff00311b24feea5742736'
PINS={'aws_compile.py':'cad0a44071b2b6348ac19b17fab5a5a8d913cd19767546be8e94b7373fc41a00',
      'remote_compile.py':'4074da3a82ca31ded4732fd784b8830a7cb8f408e21571873fb234b6fa1d073a',
      'host_admission.py':'931c228ea62874e8753c68a37737c00442dc4b7e7f1dbb70e57b769dd78e23a8',
      'process_support.py':'fcfb6eee85b5bf80e57762f61196999912c21547918c35df9e913eabb00620b2',
      'inspect_elf.py':'355707309246a6e72a1dff2208f4d510b4496e445da3450a5069f693a48bb0aa'}

def need(ok,label):
    if not ok:raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(path):
    need(path.is_file() and not path.is_symlink(),'Regular retained file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha(raw))
def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def change(raw,old,new):
    need(raw.count(old)==1,'Unique transformation: '+old[:80]);return raw.replace(old,new,1)

def artifacts():
    sources={}
    for name,pin in PINS.items():
        raw=(SCA/name).read_bytes();need(sha(raw)==pin,'Pinned full-compile helper: '+name)
        sources[name]=raw
    local=sources.pop('aws_compile.py').decode()
    local=change(local,'ubuntu@16.171.5.14','ubuntu@13.60.34.91')
    local=change(local,"CANDIDATE=HERE.parent/'resident_solver_v1/candidate-full-v3'",
                       "CANDIDATE=HERE.parent/'candidate-full-v1'")
    local=change(local,OLD_SHA,CANDIDATE_SHA)
    local=local.replace("version == 'v2'","version == 'v1'").replace("default='v2'","default='v1'")
    local=change(local,"namespace='/home/ubuntu/sca2027-resident-full-20260916-compile-'",
                       "namespace='/home/ubuntu/qeq-checkpoint-probe-full-20260922-compile-'")
    local=change(local,"job='sca2027-resident-full-compile-'+version+'-20260916'",
                       "job='qeq-checkpoint-probe-full-compile-'+version+'-20260922'")
    local=change(local,"root.name.startswith('sca2027-resident-full-')",
                       "root.name.startswith('qeq-checkpoint-probe-full-')")
    remote=sources['remote_compile.py'].decode()
    remote=change(remote,OLD_SHA,CANDIDATE_SHA)
    remote=change(remote,'ROOT.name.startswith("sca2027-resident-full-")',
                         'ROOT.name.startswith("qeq-checkpoint-probe-full-")')
    # Reboot invalidated the previous exact PID/start-tick infrastructure pins.
    # Only these three observed idle service identities are allowed. New children
    # remain unclassified/foreign; no broad executable-name exemption is added.
    monitor=sources['host_admission.py'].decode()
    start=monitor.index('INFRA_PINS = {');end=monitor.index('\n}',start)+2
    monitor=monitor[:start]+'''INFRA_PINS = {
    (599, 632, 1000, 'runsvc.sh'),
    (639, 646, 1000, 'node'),
    (860, 700, 1000, 'Runner.Listener'),
}'''+monitor[end:]
    monitor=change(monitor,'    records = []',
        "    if proc == PROC and Path('/proc/sys/kernel/random/boot_id').read_text().strip() != '41b13af5-1e8d-451a-95b9-897015cb561b':\n"
        "        raise ValueError('Admission pins belong to a different boot')\n    records = []")
    inspector=sources['inspect_elf.py'].decode()
    inspector=change(inspector,'scasia-resident-solver-source-v1','qeq-checkpoint-restart-probe-source-v1')
    sources.update({'transport.generated.py':local.encode(),'remote_compile.py':remote.encode(),
                    'host_admission.py':monitor.encode(),'inspect_elf.py':inspector.encode()})
    return sources

def preflight():
    need(identity(BASE/'candidate-full-v1/manifest.json')['sha256']==CANDIDATE_SHA,'Exact full probe candidate')
    selected=json.loads((BASE/'static-audit-v1.json').read_text())
    need(selected['status']=='PASS_SELECTED_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
         and selected['all_required_reserve_pass'] and selected['compiled_file_custody_rechecked'],
         'Selected memory/custody gate')
    ack=json.loads((BASE/'compile-v1/guard_ack.json').read_text())
    need(ack['returncode']==0 and json.loads(ack['stdout'])['status']=='PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED',
         'Previous compile guard closed')
    import compile_selected
    compile_selected.preflight()

def scope_for(files):
    scope={'__name__':'probe_full_transport','__file__':str(HERE/'transport.generated.py')}
    exec(compile(files['transport.generated.py'],scope['__file__'],'exec'),scope)
    return scope

def stage(name,fn):
    print(json.dumps(dict(stage=name,status='STARTING')),flush=True)
    with (HERE/(name+'.stdout.txt')).open('x') as out, (HERE/(name+'.stderr.txt')).open('x') as err:
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):fn()
    print(json.dumps(dict(stage=name,status='RETURNED')),flush=True)

def static_audit(files):
    retained=HERE/'compile-v1/retrieved'
    custody=json.loads((HERE/'compile-v1/retrieval.json').read_text())
    rpath=retained/'retrieval-manifest.json';r=json.loads(rpath.read_text())
    need(identity(rpath)['sha256']==custody['receipt_sha256'],'Compile receipt binding')
    paths={p.relative_to(retained).as_posix():p for p in retained.rglob('*') if p.is_file()}
    need(set(paths)==set(r['files'])|{'retrieval-manifest.json'},'Closed full build inventory')
    for name,pin in r['files'].items():need(identity(paths[name])==pin,'Full build output byte identity')
    need(r['candidate_manifest_sha256']==CANDIDATE_SHA,'Compiled probe identity')
    scope={'__name__':'probe_full_elf_inspector','__file__':str(HERE/'inspect_elf.py')}
    exec(compile(files['inspect_elf.py'],scope['__file__'],'exec'),scope)
    result=scope['inspect'](BASE/'candidate-full-v1',retained/'build')
    result['status']=result['status'].replace('SOLVER_STATIC_MEMORY_ONLY','CHECKPOINT_PROBE_STATIC_MEMORY_ONLY')
    result.update(compile_receipt_sha256=custody['receipt_sha256'],compiled_file_custody_rechecked=True,
                  full_solver_qualified=False,native_execution=False)
    save(HERE/'static-audit-v1.json',result)
    print(json.dumps({k:result[k] for k in ('status','max_static_end','minimum_headroom')},indent=2))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','run'])
    args=p.parse_args();preflight();files=artifacts()
    if args.action=='prepare':
        need(not HERE.exists(),'Fresh isolated full-compile directory')
        for name,raw in files.items():compile(raw,name,'exec')
        HERE.mkdir()
        for name,raw in files.items():
            with (HERE/name).open('xb') as f:f.write(raw)
        save(HERE/'plan.json',dict(candidate_sha256=CANDIDATE_SHA,parents=PINS,compiler_cap_seconds=2400,
             runtime_sessions=0,retries=0,old_infrastructure_pins_replaced_after_reboot=True,
             infrastructure_pins_boot='41b13af5-1e8d-451a-95b9-897015cb561b',
             generated={name:dict(bytes=len(raw),sha256=sha(raw)) for name,raw in files.items()}))
        scope_for(files)['prepare']('v1');return 0
    need(not (HERE/'pipeline-intent.json').exists(),'No repeated pipeline launch')
    for name,raw in files.items():need((HERE/name).read_bytes()==raw,'Exact reviewed generated helper')
    save(HERE/'pipeline-intent.json',dict(candidate_sha256=CANDIDATE_SHA,compiler_calls_at_most=1,
        runtime_sessions=0,automatic_retry=False,producer=identity(Path(__file__))))
    scope=scope_for(files);result=dict(status='FAIL_FULL_COMPILE_PIPELINE',runtime_sessions=0)
    retrieved=False
    try:
        stage('launch',lambda:scope['launch']('v1'))
        transport=json.loads((HERE/'compile-v1/transport.json').read_text())
        need(not transport['ssh_timed_out'],'Transport timeout; no retry, remote state must be checked')
        stage('retrieve',lambda:scope['retrieve']('v1'));retrieved=True
        operation=json.loads((HERE/'compile-v1/retrieval.json').read_text())['operation']
        result['operation']=operation
        if operation['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED':
            stage('static-audit',lambda:static_audit(files))
            result['status']=json.loads((HERE/'static-audit-v1.json').read_text())['status']
        else:result['status']=operation['status']
    except Exception as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    finally:
        if retrieved:
            try:
                stage('acknowledge',lambda:scope['acknowledge']('v1'))
                result['results_acknowledged']=True
            except Exception as exc:result.update(acknowledgement_error=repr(exc),results_acknowledged=False)
        save(HERE/'pipeline-result.json',result)
    print(json.dumps({k:result[k] for k in ('status','error','results_acknowledged') if k in result}),flush=True)
    return 0 if result['status'].startswith('PASS_FULL_') and result.get('results_acknowledged') else 2

if __name__=='__main__':raise SystemExit(main())
