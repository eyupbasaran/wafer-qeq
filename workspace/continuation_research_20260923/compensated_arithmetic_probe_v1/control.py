"""Small guarded compile/runtime operation. No retries, cleanup or shutdown."""
import argparse, base64, hashlib, importlib.util, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PRIOR=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1'
TRANSPORT=ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
PRIOR_RECEIPT='75993cbda59cefdc70069118f7308cf69ce5f9faca3560ba4952029a375b592e'
PRIOR_JOB='qeq-parallel-checkpoint55-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']

def need(ok,label):
    if not ok:raise ValueError(label)

CUSTODY_SOURCE='''
def validate_custody(operation, lookup):
    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']
    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions in (0,1), 'Bounded compile/runtime count')
    stages={'FAIL_PREFLIGHT':(0,0),'FAIL_COMPILE':(1,0),'FAIL_MEMORY':(1,0),
            'FAIL_RUNTIME':(1,1),'FAIL_POSTRUN':(1,1),'PASS_MICROTEST_READBACK_ONLY':(1,1)}
    need(operation['status'] in stages and stages[operation['status']]==(count,sessions), 'Exact stage and command counts')
    def clean(status):
        return (status['status']=='PASS_COMMAND' and status['returncode']==0
            and status['known_terminated'] is True
            and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
                'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))
            and status['termination'] is None)
    if count:
        status=lookup('logs/compile.status.json')
        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')
        if operation['status']!='FAIL_COMPILE':need(clean(status), 'Later stages require successful compile')
    if sessions:
        status=lookup('logs/runtime.status.json')
        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Runtime custody')
        if operation['status']!='FAIL_RUNTIME':need(clean(status), 'Post-runtime stages require successful runtime')
    if operation['status']=='PASS_MICROTEST_READBACK_ONLY':
        need(clean(status), 'Success requires both commands')
'''
exec(CUSTODY_SOURCE)

def changed(source,old,new):
    need(source.count(old)==1,'Unique derivation anchor: '+old[:70]);return source.replace(old,new,1)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

raw=TRANSPORT.read_bytes();need(hashlib.sha256(raw).hexdigest()==TRANSPORT_SHA,'Pinned transport')
t=load(TRANSPORT,'micro_transport')
r=load(HERE/'remote.py','micro_remote')
# Retain the original receipt/path/hash verifier, extending only its command-custody check.
start=raw.decode().index('def verify_return(');end=raw.decode().index('\n\ndef launch(',start)
verify=raw.decode()[start:end]
a=verify.index("    need(operation['compile_invocations'] == 0")
b=verify.index('    return dict(',a)
verify=verify[:a]+"    validate_custody(operation,lambda name:json.loads((target/name).read_text()))\n"+\
    "    need(type(manifest['returncode']) is int and manifest['returncode']==(0 if operation['status']=='PASS_MICROTEST_READBACK_ONLY' else 2),'Outcome matches operation exit')\n"+\
    "    need(operation['compile_invocations'] or not (target/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
    "    need(operation['runtime_sessions_requested'] or not (target/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+verify[b:]
t.__dict__['validate_custody']=validate_custody
exec(compile(verify,str(TRANSPORT)+'#micro-custody','exec'),t.__dict__)

def prior():
    result=json.loads(t.regular_bytes(PRIOR/'runtime-v1/result.json'))
    ack=json.loads(t.regular_bytes(PRIOR/'acknowledgement-v1/result.json'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED'
         and ack['remote_completion_confirmed'] is True and ack['final_shutdown_requested'] is False
         and result['receipt_sha256']==ack['receipt_sha256']==PRIOR_RECEIPT
         and t.sha(t.regular_bytes(PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'))==PRIOR_RECEIPT,
         'Acknowledged previous q55 operation')

def bootstrap():
    code=t.BOOTSTRAP
    code=changed(code,"('cslc','simfab','simulator','apptainer','singularity')",
                 "('cslc','ld.lld','simfab','simulator','apptainer','singularity')")
    code=changed(code,"need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')",
        "need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')\n"
        "need(state['state']['jobs'].get(prior_job,{}).get('receipt_sha256')==prior_receipt,'Exact predecessor')\n"
        "old=P(prior_namespace)/'retrieval-manifest.json'\n"
        "need(old.is_file() and not old.is_symlink() and digest(old)==prior_receipt,'Preserved predecessor receipt')")
    code=changed(code,"need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
                 "need(time.time()+480<deadline_epoch,'Microprobe deadline margin')")
    code=changed(code,"subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)",
        "started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))\n"
        "need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False and started['state']['deadline_uptime'] is None,'Job disarms shutdown')\n"
        "need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Other jobs unchanged')")
    code=changed(code,"str(root/'runtime_remote.py')","str(root/'remote.py')")
    code=changed(code,'child.wait(timeout=1440)','child.wait(timeout=450)')
    a=code.index("need(operation['compile_invocations']==0")
    b=code.index("subprocess.run(guard+['finish'",a)
    code=code[:a]+CUSTODY_SOURCE+"\nvalidate_custody(operation,lambda name:json.loads((root/name).read_text()))\n"+\
        "need(rc==(0 if operation['status']=='PASS_MICROTEST_READBACK_ONLY' else 2),'Outcome matches operation exit')\n"+\
        "need(operation['compile_invocations'] or not (root/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
        "need(operation['runtime_sessions_requested'] or not (root/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+code[b:]
    compile(code,'micro-bootstrap','exec');return code

def prepare():
    prior();contract=json.loads(t.regular_bytes(HERE/'candidate/contract.json'))
    need(contract['compile_params']==r.PARAMS,'One-PE fixed parameters')
    files={}
    for name in contract['package_files']:
        t.safe_name(name);need(name.startswith(('candidate/','fixture/')),'Candidate or input only')
        source=contract.get('local_file_sources',{}).get(name,name);t.safe_name(source)
        files[name]=t.regular_bytes(HERE/source)
    files['remote.py']=t.regular_bytes(HERE/'remote.py')
    files['process_support.py']=t.regular_bytes(PRIOR/'process_support.py')
    files['elf_gate.py']=t.regular_bytes(ROOT/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py')
    need(t.sha(files['process_support.py'])=='944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'
         and t.sha(files['elf_gate.py'])=='49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
         'Preserved support identities')
    # Freeze local numerical audit/tests as well; none of those expected outputs go to the VM.
    audit={name:t.item(t.regular_bytes(HERE/name)) for name in contract['local_qualification_files']}
    pins=dict(files={name:t.item(v) for name,v in files.items()},local_qualification=audit,
              local_sources=contract.get('local_file_sources',{}),
              control=t.item(t.regular_bytes(Path(__file__))),contract=t.item(t.regular_bytes(HERE/'candidate/contract.json')))
    need(sum(map(len,files.values()))<=4*1024**2,'Small microprobe package')
    bootstrap();t.save(HERE/'preparation.json',pins)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=len(files),bytes=sum(map(len,files.values())))))

def payload():
    pins=json.loads(t.regular_bytes(HERE/'preparation.json'));prior()
    need(pins['control']==t.item(t.regular_bytes(Path(__file__))),'Frozen control')
    need(pins['contract']==t.item(t.regular_bytes(HERE/'candidate/contract.json')),'Frozen contract')
    contract=json.loads(t.regular_bytes(HERE/'candidate/contract.json'))
    paths={name:HERE/pins['local_sources'].get(name,name) for name in pins['files']}
    paths['process_support.py']=PRIOR/'process_support.py'
    paths['elf_gate.py']=ROOT/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py'
    files={name:t.regular_bytes(path) for name,path in paths.items()}
    need({name:t.item(v) for name,v in files.items()}==pins['files'],'Exact package bytes')
    for name,pin in pins['local_qualification'].items():need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen local qualification: '+name)
    return files,contract

def launch():
    out=HERE/'attempt-v1';need(not out.exists(),'Single fresh attempt; no retry')
    files,contract=payload()
    manifest=dict(schema='compensated-arithmetic-probe-v1',remote_namespace=r.NAMESPACE,
        deadline_epoch=time.time()+r.BOUNDS['deadline_seconds'],bounds=r.BOUNDS,params=r.PARAMS,
        compile_invocations=1,runtime_sessions=1,automatic_retry=False,driver_cli=contract['driver_cli'],
        driver_contract=contract['driver_contract'],files={n:t.item(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2).encode();packed=t.pack(files)
    code='\n'.join(['namespace='+repr(r.NAMESPACE),'job='+repr(r.JOB),'guard_sha='+repr(t.GUARD_SHA),
        'prior_job='+repr(PRIOR_JOB),'prior_receipt='+repr(PRIOR_RECEIPT),'prior_namespace='+repr(PRIOR_NAMESPACE),
        'deadline_epoch='+repr(manifest['deadline_epoch']),'package_sha='+repr(t.sha(packed)),
        'package64='+repr(base64.b64encode(packed).decode()),bootstrap()])
    out.mkdir();t.save(out/'intent.json',dict(manifest=manifest,command=SSH,ssh_processes_requested=1,automatic_retry=False))
    for name,data in (('package.tar.gz',packed),('bootstrap.py',code.encode())):
        with (out/name).open('xb') as f:f.write(data)
    result=dict(status='FAIL_TRANSPORT',automatic_retry=False,ssh_processes_requested=1)
    started=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=r.BOUNDS['transport_seconds'])
        result.update(returncode=p.returncode,ssh_known_terminated=True);need(p.returncode==0,'SSH failed; no retry')
        lines=(out/'stdout.txt').read_text().splitlines()
        frames=[json.loads(s[9:]) for s in lines if s.startswith('EVIDENCE ')]
        done=[json.loads(s[9:]) for s in lines if s.startswith('COMPLETE ')]
        need(len(frames)==len(done)==1 and [s[11:] for s in lines if s.startswith('REGISTERED ')]==[r.JOB],'One complete evidence frame')
        evidence=base64.b64decode(frames[0]['base64'],validate=True)
        need(t.item(evidence)=={k:frames[0][k] for k in ('bytes','sha256')},'Returned archive identity')
        with (out/'evidence.tar.gz').open('xb') as f:f.write(evidence)
        t.unpack_evidence(evidence,out/'retrieved')
        result.update(t.verify_return(out/'retrieved',manifest,r.JOB,done[0]));result['status']='PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-started;t.save(out/'result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_COMPLETE_RETRIEVAL' else 2

def ack_query(receipt):
    old=load(PRIOR/'acknowledge_once.py','micro_previous_ack').REMOTE
    old=old.replace(PRIOR_JOB,r.JOB).replace(PRIOR_NAMESPACE,r.NAMESPACE)
    a=old.index("need(type(op['compile_invocations'])")
    b=old.index('def census():',a)
    old=old[:a]+CUSTODY_SOURCE+"\nvalidate_custody(op,verified_record)\nsessions=op['runtime_sessions_requested']\n"+old[b:]
    old=changed(old,"validate_custody(op,verified_record)",
        "validate_custody(op,verified_record)\nneed(manifest['returncode']==(0 if op['status']=='PASS_MICROTEST_READBACK_ONLY' else 2),'Preserved operation exit matches outcome')")
    return 'expected='+repr(receipt)+'\n'+old

def acknowledge(receipt,review=False):
    out=HERE/'attempt-v1';result=json.loads(t.regular_bytes(out/'result.json'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Exact complete local retrieval')
    manifest=json.loads(t.regular_bytes(out/'intent.json'))['manifest']
    proof=t.verify_return(out/'retrieved',manifest,r.JOB,dict(job=r.JOB,returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt,'All returned files reverified')
    query=ack_query(receipt);compile(query,'micro-ack','exec')
    if review:print(json.dumps(dict(status='PASS_LOCAL_ACK_REVIEW',receipt_sha256=receipt)));return 0
    target=HERE/'acknowledgement-v1';target.mkdir()
    t.save(target/'intent.json',dict(receipt_sha256=receipt,command=SSH,retry=False))
    with (target/'remote-query.py').open('x') as f:f.write(query)
    answer=dict(status='FAIL_ACKNOWLEDGEMENT',retry=False)
    try:
        with (target/'stdout.txt').open('xb') as stdout,(target/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(SSH,input=query.encode(),stdout=stdout,stderr=stderr,timeout=100)
        answer.update(returncode=p.returncode,ssh_known_terminated=True);need(p.returncode==0,'No acknowledgement retry')
        got=json.loads((target/'stdout.txt').read_text())
        need(got['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and got['job']==r.JOB and got['receipt_sha256']==receipt
             and got['all_jobs_received'] is True and got['shutdown_timer_cancelled'] is True
             and got['final_shutdown_requested'] is False and got['final_deadline_uptime'] is None,'Exact ACK and cancelled countdown')
        need(got['acknowledged_operation_status']==proof['operation']['status']
             and got['acknowledged_operation_returncode']==proof['operation_returncode'],'Recorded outcome unchanged')
        answer.update(got);answer['remote_completion_confirmed']=True
    except BaseException as exc:answer.update(error=repr(exc),remote_completion_confirmed=False)
    t.save(target/'result.json',answer);print(json.dumps(answer,indent=2))
    return 0 if answer.get('remote_completion_confirmed') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','review','launch','ack-review','ack'))
    p.add_argument('--receipt');a=p.parse_args()
    if a.mode=='prepare':prepare()
    elif a.mode=='review':
        files,_=payload();bootstrap();print(json.dumps(dict(status='PASS_LOCAL_REVIEW',files=len(files),network_connections=0)))
    elif a.mode=='launch':raise SystemExit(launch())
    else:raise SystemExit(acknowledge(a.receipt,a.mode=='ack-review'))
