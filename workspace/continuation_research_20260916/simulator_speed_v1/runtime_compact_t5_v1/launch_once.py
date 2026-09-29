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
COMPILE=HERE.parents[1]/'clock_fix_v1/compile_transport_v1'
COMPILE_LAUNCH_SHA='ab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef'
ACK_SHA='ea70b68a46f06bb66abdceda397e8e467d02fe58d6933884d8ea1770fed46879'
DRIVER_RELATIVE='simulator_speed_v1/compact_driver_t5.py'
AUDIT_RELATIVE='clock_fix_v1/linked-audit-v1/result.json'
SUPPORT=WORKSPACE/'continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py'
ELF_GATE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py'
CANDIDATE=HERE.parents[1]/'clock_fix_v1/candidate-full-v1'
PRIOR_NAMESPACE='/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1'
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
    reference_raw=t.regular_bytes(HERE.parent/'compact5-reference-v1/result.json')
    t.need(t.sha(reference_raw)=='ca1051dc3b79ec5ce9b86adce97a04ccd10302ecee50f31c23d5042e062933b7','Exact reverified full five-thread reference')
    reference=json.loads(reference_raw)
    t.need(reference['status']=='PASS_REVERIFIED_5THREAD_FULL_REFERENCE'
           and reference['receipt_sha256']=='dbfdf5bb3b14691e77e894da1bf2e710e6820333c07065e65fc1cef63753c75a','Completed full reference, not an aborted screen')
    ack_raw=t.regular_bytes(HERE.parents[1]/'clock_fix_v1/runtime_launch_v1/acknowledgement-v1/result.json')
    t.need(t.sha(ack_raw)=='5b4e0823f780d56ac725880cc211fb29c735177945a9b6852bb25360a44e2c19','Exact acknowledged full reference')
    ack=json.loads(ack_raw)
    t.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==reference['receipt_sha256'],
           'Reference custody closed')
    remote.pins_ready()
    t.need(re.fullmatch('[0-9a-f]{64}',ACK_SHA) is not None,'Reviewed completed acknowledgment pin required')
    for relative in (DRIVER_RELATIVE,AUDIT_RELATIVE): t.safe_name(relative)
    t.need(t.sha(t.regular_bytes(COMPILE/'launch_once.py'))==COMPILE_LAUNCH_SHA,'Exact compile-return verifier')
    compiler=module(COMPILE/'launch_once.py','grid_runtime_compile_verifier')
    root=COMPILE/'compile-v1'
    result=json.loads(t.regular_bytes(root/'result.json'))
    intended=json.loads(t.regular_bytes(root/'intent.json'))['manifest']
    t.need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==remote.COMPILE_RECEIPT_SHA
           and result['job']==remote.PRIOR_JOB,'Exact complete full compile retrieval')
    completion=dict(job=remote.PRIOR_JOB,returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=compiler.verify_return(root/'retrieved',intended,completion)
    t.need(proof['receipt_sha256']==remote.COMPILE_RECEIPT_SHA and proof['operation_returncode']==0
           and proof['operation']['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED','Reverified successful full compile')
    raw=t.regular_bytes(COMPILE/'acknowledgement-v1/result.json')
    t.need(t.sha(raw)==ACK_SHA,'Exact full compile acknowledgment')
    ack=json.loads(raw)
    t.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==remote.PRIOR_JOB
           and ack['receipt_sha256']==remote.COMPILE_RECEIPT_SHA and ack['all_jobs_received'] is True
           and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
           and ack['final_deadline_uptime'] is None,'Full compile custody closed and countdown cancelled')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=remote.COMPILE_RECEIPT_SHA,
                acknowledgement_sha256=ACK_SHA)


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
    audit_raw=t.regular_bytes(HERE.parents[1]/AUDIT_RELATIVE)
    t.need(len(audit_raw)<=128*1024*1024 and t.sha(audit_raw)==remote.STATIC_AUDIT_SHA,'Exact bounded full static PASS evidence')
    files['provenance/full-static-audit.json.gz']=gzip.compress(audit_raw,mtime=0)
    files['input/arrays.npz']=t.regular_bytes(CANDIDATE/'input/arrays.npz')
    for name,path,pin in [('simulator_driver.py',HERE.parents[1]/DRIVER_RELATIVE,remote.DRIVER_SHA),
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
    manifest=dict(schema='resident-clockfix50x30-compact5-runtime-v1',remote_namespace=remote.NAMESPACE,
        deadline_epoch=time.time()+4800,bounds=remote.BOUNDS,params=remote.PARAMS,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,H_applications_max=2,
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


