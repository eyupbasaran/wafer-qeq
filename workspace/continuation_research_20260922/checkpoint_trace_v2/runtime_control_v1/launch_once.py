"""Fresh runtime-only operation; one connection, no retries or automatic receipt acknowledgment."""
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
WORKSPACE=HERE.parents[2]
TRANSPORT=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
COMPILE=HERE.parent/'full-compile-v2'
COMPILE_LAUNCH_SHA='ab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef'
ACK_SHA='ea70b68a46f06bb66abdceda397e8e467d02fe58d6933884d8ea1770fed46879'
DRIVER_RELATIVE='probe_driver.py'
AUDIT_RELATIVE='full-compile-v2/static-audit-v1.json'
SUPPORT=HERE/'process_support.py'
ELF_GATE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py'
CANDIDATE=HERE.parent/'candidate-full-v1'
PRIOR_NAMESPACE='/home/ubuntu/qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']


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
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Reviewed runtime helper unchanged: '+name)
    for name,pin in preparation['provenance']['compile_files'].items():
        t.need(t.item(t.regular_bytes(COMPILE/name))==pin,'Compile gate unchanged: '+name)
    pipeline=json.loads(t.regular_bytes(COMPILE/'pipeline-result.json'))
    t.need(pipeline['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
           and pipeline['results_acknowledged'] is True,'Full compile/static/custody gate')
    root=COMPILE/'compile-v1/retrieved'
    raw=t.regular_bytes(root/'retrieval-manifest.json')
    t.need(t.sha(raw)==remote.COMPILE_RECEIPT_SHA,'Reviewed full compile receipt')
    receipt=json.loads(raw)
    t.need(receipt['job']==remote.PRIOR_JOB and receipt['namespace']==PRIOR_NAMESPACE
           and receipt['candidate_manifest_sha256']==remote.CANDIDATE_SHA,'Exact full compile identity')
    paths={}
    for path in root.rglob('*'):
        t.need(not path.is_symlink(),'No retained compile symlinks')
        if path.is_file(): paths[path.relative_to(root).as_posix()]=path
    t.need(set(paths)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed full compile inventory')
    for name,pin in receipt['files'].items():
        t.need(t.item(t.regular_bytes(paths[name]))==pin,'Preserved compile output: '+name)
    op=json.loads(t.regular_bytes(root/'operation.json'))
    t.need(op['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED','Successful compiler operation')
    ack=json.loads(t.regular_bytes(COMPILE/'compile-v1/guard_ack.json'))
    answer=json.loads(ack['stdout'])
    t.need(ack['returncode']==0 and answer['status']=='PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED',
           'Full compile received and shutdown cancelled')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=remote.COMPILE_RECEIPT_SHA,
                acknowledgement_sha256=t.sha(t.regular_bytes(COMPILE/'compile-v1/guard_ack.json')))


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
     and state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Exact acknowledged full compile')
oldroot=P(prior_namespace)
need(oldroot.is_dir() and not oldroot.is_symlink() and oldroot.stat().st_uid==1000,'Preserved compile namespace')
oldreceipt=oldroot/'retrieval-manifest.json'
need(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,'Preserved full compile receipt')
""")
    code=replace_once(code,"subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)","""
started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))
need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False
     and started['state']['deadline_uptime'] is None and started['would_request_poweroff'] is False,'Runtime job disarms shutdown')
need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Old jobs unchanged')
""")
    code=replace_once(code,"str(root/'runtime_remote.py')","str(root/'remote_once.py')")
    code=replace_once(code,"need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
        "need(time.time()+3900<deadline_epoch,'Clock-fixed runtime operation margin')")
    code=replace_once(code,'child.wait(timeout=1440)','child.wait(timeout=3840)')
    compile(code,'grid-runtime-bootstrap','exec')
    return code


def verify_return(target,intended,complete):
    return t.verify_return(target,intended,remote.JOB,complete)


def launch():
    attempt=HERE/'runtime-v1'
    t.need(not attempt.exists(),'Fresh sole runtime attempt; no overwrite or retry')
    predecessor=prior()
    files,provenance=payload()
    manifest=dict(schema='qeq-checkpoint-trace2-runtime-v1',remote_namespace=remote.NAMESPACE,
        deadline_epoch=time.time()+4500,bounds=remote.BOUNDS,params=remote.PARAMS,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,H_applications_max=3,
        automatic_retry=False,provenance=provenance,files={n:t.item(raw) for n,raw in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=t.pack(files)
    code='\n'.join(['namespace='+repr(remote.NAMESPACE),'job='+repr(remote.JOB),
        'prior_job='+repr(remote.PRIOR_JOB),'prior_namespace='+repr(PRIOR_NAMESPACE),
        'prior_receipt='+repr(remote.COMPILE_RECEIPT_SHA),'guard_sha='+repr(t.GUARD_SHA),
        'deadline_epoch='+repr(manifest['deadline_epoch']),'package_sha='+repr(t.sha(packed)),
        'package64='+repr(base64.b64encode(packed).decode()),bootstrap()])
    compile(code,'grid-runtime-launch','exec')
    attempt.mkdir(exist_ok=False)
    t.save(attempt/'intent.json',dict(action='one_resident_runtime_only',command=SSH,manifest=manifest,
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


