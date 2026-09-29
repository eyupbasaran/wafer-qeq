"""Conditional fresh runtime v2; never an automatic retry or in-flight extension."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
TRANSPORT=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
COMPILE=HERE.parent/'fullgrid_compile_v1'
COMPILE_LAUNCH_SHA='7c7f1433b1b9da5dc85b5658b48b46cac9186f01038c80902ee5b30c3380438f'
ACK_SHA='4cecad70e944ef00fdb7ba275d769527d749f60204420f08ea28e8b8c926a9e8'
DRIVER_RELATIVE='grid_pilot_v1/pilot_driver.py'
AUDIT_RELATIVE='grid_pilot_v1/full-audit-v1/result.json'
SUPPORT=WORKSPACE/'continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py'
ELF_GATE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py'
CANDIDATE=HERE.parent/'grid_pilot_v1/full-candidate-50x30-v1'
V1=HERE.parent/'grid_runtime_v1'
PRIOR_JOB='resident-grid50x30-runtime-v1-20260916'
PRIOR_RECEIPT_SHA='d3e786ddeb9692e812670bdcf645f786d604b04461954e0526dba592b30b5b64'
PRIOR_NAMESPACE='/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v1'
RAW_RECORDS={f'output/raw/{name}.npz' for name in
    ('pilot_input_bits','pilot_status','pilot_vectors','pilot_sums','pilot_scalars','pilot_h_trace','pilot_time')}
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@16.171.5.14','/usr/bin/python3 -B -']


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    spec.loader.exec_module(value)
    return value


if hashlib.sha256(TRANSPORT.read_bytes()).hexdigest()!=TRANSPORT_SHA:
    raise ValueError('Preserved transport identity changed')
t=module(TRANSPORT,'grid_runtime_transport')
remote=module(HERE/'remote_once.py','grid_runtime_remote')


def prior():
    remote.pins_ready()
    t.need(re.fullmatch('[0-9a-f]{64}',PRIOR_RECEIPT_SHA) is not None,'Reviewed timed-out v1 receipt pin required')
    t.need(re.fullmatch('[0-9a-f]{64}',ACK_SHA) is not None,'Reviewed completed acknowledgment pin required')
    for relative in (DRIVER_RELATIVE,AUDIT_RELATIVE): t.safe_name(relative)
    root=V1/'runtime-v1'
    result=json.loads(t.regular_bytes(root/'result.json'))
    intended=json.loads(t.regular_bytes(root/'intent.json'))['manifest']
    t.need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==PRIOR_RECEIPT_SHA
           and result['job']==PRIOR_JOB,'Exact complete v1 retrieval before any fresh operation')
    completion=dict(job=PRIOR_JOB,returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=t.verify_return(root/'retrieved',intended,PRIOR_JOB,completion)
    t.need(proof['receipt_sha256']==PRIOR_RECEIPT_SHA,'Every preserved v1 returned byte reverified')
    status=json.loads(t.regular_bytes(root/'retrieved/logs/runtime.status.json'))
    driver_path=root/'retrieved/output/result.json'
    capture_path=root/'retrieved/output/capture.json'
    driver=json.loads(t.regular_bytes(driver_path)) if driver_path.exists() else None
    capture=json.loads(t.regular_bytes(capture_path)) if capture_path.exists() else None
    preserved=json.loads(t.regular_bytes(root/'retrieved/retrieval-manifest.json'))
    validate_timeout_admission(proof,status,driver,capture,set(preserved['files']))
    raw=t.regular_bytes(V1/'acknowledgement-v1/result.json')
    t.need(t.sha(raw)==ACK_SHA,'Exact completed v1 acknowledgment')
    ack=json.loads(raw)
    t.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
           and ack['receipt_sha256']==PRIOR_RECEIPT_SHA and ack['all_jobs_received'] is True
           and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
           and ack['final_deadline_uptime'] is None,'Timed-out v1 custody closed and countdown cancelled')
    return dict(job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA,
                acknowledgement_sha256=ACK_SHA,admission='explicit timeout, known termination, no complete terminal capture')


def validate_timeout_admission(proof,status,driver,capture,returned_names):
    operation=proof['operation']
    t.need(type(proof['operation_returncode']) is int and proof['operation_returncode']!=0
           and operation['status']=='FAIL_RUNTIME' and operation['compile_invocations']==0
           and operation['runtime_sessions_requested']==1,'Only failed v1 runtime can be considered')
    t.need(status['timeout'] is True and status['known_terminated'] is True
           and type(status['returncode']) is int,'Explicit timeout and known process termination required')
    t.need(status['spawn_error'] is None and status['monitor_error'] is None
           and status['trace_limit_exceeded'] is False and status['simlog_limit_exceeded'] is False
           and status['descendants_after_leader_exit']==[],
           'Budget-only timeout cannot hide another process or logging fault')
    t.need(not RAW_RECORDS.issubset(returned_names),
           'All seven terminal raw records already exist; require diagnosis instead of budget repeat')
    for record in (driver,None if capture is None else capture.get('result')):
        if record is not None:
            t.need(record.get('readback_complete') is not True
                   and record.get('status')!='PASS_TERMINAL_READBACK_ONLY',
                   'No repeat after complete terminal capture, including scientific failure')


def require_same_payload(files):
    original=json.loads(t.regular_bytes(V1/'runtime-v1/intent.json'))['manifest']['files']
    actual={name:t.item(raw) for name,raw in files.items()}
    t.need(set(actual)==set(original),'Identical v1 payload paths')
    t.need(all(pin==original[name] for name,pin in actual.items() if name!='remote_once.py'),
           'All build, driver, input and qualification bytes unchanged from v1')


def payload():
    remote.pins_ready()
    for relative in (DRIVER_RELATIVE,AUDIT_RELATIVE): t.safe_name(relative)
    root=COMPILE/'compile-v1/retrieved'
    receipt_raw=t.regular_bytes(root/'retrieval-manifest.json')
    t.need(t.sha(receipt_raw)==remote.COMPILE_RECEIPT_SHA,'Pinned full compile receipt')
    receipt=json.loads(receipt_raw)
    expected={n:p for n,p in receipt['files'].items() if n.startswith('build/')}
    paths={}
    for path in (root/'build').rglob('*'):
        t.need(not path.is_symlink(),'No original build symlinks')
        if path.is_file(): paths[path.relative_to(root).as_posix()]=path
    t.need(set(paths)==set(expected),'Exact closed compiled build inventory')
    files={name:t.regular_bytes(path) for name,path in paths.items()}
    t.need(all(t.item(raw)==expected[name] for name,raw in files.items()),'All original compiled bytes authenticated')
    files['provenance/compile-receipt.json']=receipt_raw
    files['provenance/full-candidate-manifest.json']=t.regular_bytes(CANDIDATE/'manifest.json')
    audit_raw=t.regular_bytes(HERE.parent/AUDIT_RELATIVE)
    t.need(len(audit_raw)<=128*1024*1024 and t.sha(audit_raw)==remote.STATIC_AUDIT_SHA,'Exact bounded full static PASS evidence')
    files['provenance/full-static-audit.json.gz']=gzip.compress(audit_raw,mtime=0)
    files['input/arrays.npz']=t.regular_bytes(CANDIDATE/'input/arrays.npz')
    for name,path,pin in [('simulator_driver.py',HERE.parent/DRIVER_RELATIVE,remote.DRIVER_SHA),
                          ('process_support.py',SUPPORT,remote.SUPPORT_SHA),('elf_gate.py',ELF_GATE,remote.ELF_GATE_SHA)]:
        raw=t.regular_bytes(path);t.need(t.sha(raw)==pin,'Reviewed runtime support identity: '+name)
        compile(raw,name,'exec');files[name]=raw
    files['remote_once.py']=t.regular_bytes(HERE/'remote_once.py')
    elf=module(ELF_GATE,'grid_runtime_elf_gate')
    memory=elf.inspect_build(root/'build',remote.PARAMS,fabric_width=57,offset_x=4,offset_y=1)
    t.need(memory['stored_compute_images']==1500,'Complete real-owner preruntime images')
    files['provenance/preruntime-memory.json']=json.dumps(memory,indent=2,allow_nan=False).encode()
    provenance=remote.validate_provenance(files)
    require_same_payload(files)
    t.need(len(files)+1<=2048 and sum(map(len,files.values()))<t.MAX_PAYLOAD,'Unchanged input archive caps')
    return files,provenance


def replace_once(text,before,after):
    t.need(text.count(before)==1,'Exact reviewed bootstrap anchor')
    return text.replace(before,after,1)


def bootstrap():
    code=t.BOOTSTRAP
    code=replace_once(code,"('cslc','simfab','simulator','apptainer','singularity')",
        "('cslc','ld.lld','simfab','simulator','apptainer','singularity')")
    code=replace_once(code,"need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')","""
need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')
need(state['state']['jobs'].get(prior_job,{}).get('phase')=='received'
     and state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Exact acknowledged timed-out v1')
oldroot=P(prior_namespace)
need(oldroot.is_dir() and not oldroot.is_symlink() and oldroot.stat().st_uid==1000,'Preserved v1 namespace')
oldreceipt=oldroot/'retrieval-manifest.json'
need(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,'Preserved v1 receipt')
oldmanifest=json.loads(oldreceipt.read_text())
need(oldmanifest['job']==prior_job and type(oldmanifest['returncode']) is int
     and oldmanifest['returncode']!=0,'Failed preserved v1 receipt')
def previous_record(name):
    p=oldroot/name
    if name not in oldmanifest['files']:
        need(not p.exists() and not p.is_symlink(),'No unreceipted v1 record')
        return None
    pin=oldmanifest['files'][name]
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==pin['bytes'] and digest(p)==pin['sha256'],
         'Exact preserved v1 custody record')
    return json.loads(p.read_text())
oldop=previous_record('operation.json');oldstatus=previous_record('logs/runtime.status.json')
need(oldop['status']=='FAIL_RUNTIME' and oldop['compile_invocations']==0 and oldop['runtime_sessions_requested']==1,
     'Only failed one-session v1, no compiler')
need(oldstatus['timeout'] is True and oldstatus['known_terminated'] is True and type(oldstatus['returncode']) is int,
     'Preserved explicit timeout and known termination')
need(oldstatus['spawn_error'] is None and oldstatus['monitor_error'] is None
     and oldstatus['trace_limit_exceeded'] is False and oldstatus['simlog_limit_exceeded'] is False
     and oldstatus['descendants_after_leader_exit']==[],'No hidden non-budget fault in v1')
raw_records={f'output/raw/{name}.npz' for name in
    ('pilot_input_bits','pilot_status','pilot_vectors','pilot_sums','pilot_scalars','pilot_h_trace','pilot_time')}
need(not raw_records.issubset(oldmanifest['files']),'Seven existing terminal raw records require diagnosis, not repeat')
oldcapture=previous_record('output/capture.json')
for record in (previous_record('output/result.json'),None if oldcapture is None else oldcapture.get('result')):
    if record is not None:
        need(record.get('readback_complete') is not True and record.get('status')!='PASS_TERMINAL_READBACK_ONLY',
             'No repeat of complete terminal capture')
""")
    code=replace_once(code,"subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)","""
started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))
need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False
     and started['state']['deadline_uptime'] is None and started['would_request_poweroff'] is False,'Runtime job disarms shutdown')
need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Old jobs unchanged')
""")
    code=replace_once(code,"str(root/'runtime_remote.py')","str(root/'remote_once.py')")
    code=replace_once(code,"need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
        "need(time.time()+5700<deadline_epoch,'Fresh extended operation margin')")
    code=replace_once(code,'child.wait(timeout=1440)','child.wait(timeout=5640)')
    compile(code,'grid-runtime-bootstrap','exec')
    return code


def verify_return(target,intended,complete):
    return t.verify_return(target,intended,remote.JOB,complete)


def launch():
    attempt=HERE/'runtime-v2'
    t.need(not attempt.exists(),'Fresh sole runtime attempt; no overwrite or retry')
    predecessor=prior()
    files,provenance=payload()
    manifest=dict(schema='resident-grid50x30-runtime-v1',remote_namespace=remote.NAMESPACE,
        deadline_epoch=time.time()+6600,bounds=remote.BOUNDS,params=remote.PARAMS,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,H_applications_max=2,
        automatic_retry=False,provenance=provenance,files={n:t.item(raw) for n,raw in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=t.pack(files)
    code='\n'.join(['namespace='+repr(remote.NAMESPACE),'job='+repr(remote.JOB),
        'prior_job='+repr(PRIOR_JOB),'prior_namespace='+repr(PRIOR_NAMESPACE),
        'prior_receipt='+repr(PRIOR_RECEIPT_SHA),'guard_sha='+repr(t.GUARD_SHA),
        'deadline_epoch='+repr(manifest['deadline_epoch']),'package_sha='+repr(t.sha(packed)),
        'package64='+repr(base64.b64encode(packed).decode()),bootstrap()])
    compile(code,'grid-runtime-launch','exec')
    attempt.mkdir(exist_ok=False)
    t.save(attempt/'intent.json',dict(action='one_manual_conditional_runtime_v2',command=SSH,manifest=manifest,
        predecessor=predecessor,package_sha256=t.sha(packed),ssh_processes_requested=1,
        automatic_retry=False,acknowledge_guard=False,arm_shutdown=False))
    for name,raw in [('package.tar.gz',packed),('bootstrap.py',code.encode()),
                     ('launch-source.py',t.regular_bytes(Path(__file__))),('transport-source.py',t.regular_bytes(TRANSPORT))]:
        with (attempt/name).open('xb') as stream:stream.write(raw)
    result=dict(status='FAIL_TRANSPORT',ssh_processes_requested=1,automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)
    tick=time.monotonic()
    try:
        t.need(time.time()+remote.BOUNDS['transport_seconds']<manifest['deadline_epoch'],'Fresh transport deadline')
        with (attempt/'stdout.txt').open('xb') as stdout,(attempt/'stderr.txt').open('xb') as stderr:
            child=subprocess.run(SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=remote.BOUNDS['transport_seconds'])
        result['returncode']=child.returncode
        t.need(child.returncode==0,'Sole SSH failed; no retry')
        frames,completion,registered=[],[],[]
        for line in (attempt/'stdout.txt').read_text().splitlines():
            if line.startswith('EVIDENCE '):frames.append(json.loads(line[9:]))
            elif line.startswith('COMPLETE '):completion.append(json.loads(line[9:]))
            elif line.startswith('REGISTERED '):registered.append(line[11:])
        t.need(len(frames)==len(completion)==1 and registered==[remote.JOB],'One complete registered runtime evidence frame')
        frame=frames[0];raw=base64.b64decode(frame['base64'],validate=True)
        t.need(t.item(raw)==dict(bytes=frame['bytes'],sha256=frame['sha256']),'Exact returned archive')
        with (attempt/'evidence.tar.gz').open('xb') as stream:stream.write(raw)
        target=attempt/'retrieved';t.unpack_evidence(raw,target)
        result.update(verify_return(target,manifest,completion[0]));result['status']='PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick
    t.save(attempt/'result.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_COMPLETE_RETRIEVAL' else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review',action='store_true');mode.add_argument('--launch-approved',action='store_true')
    args=parser.parse_args()
    if args.review:
        predecessor=prior();files,provenance=payload();bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_RUNTIME_PAYLOAD_REVIEW_ONLY',package_files=len(files)+1,
            unpacked_bytes=sum(map(len,files.values())),provenance=provenance,prior=predecessor,
            network_connections=0,runtime_sessions=0),indent=2))
    else:raise SystemExit(launch())
