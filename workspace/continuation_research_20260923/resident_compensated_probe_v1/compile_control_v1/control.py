"""Guarded resident ABI4 diagnostic source compile control. No retries, runtime, cleanup or shutdown."""
import argparse, base64, hashlib, importlib.util, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIOR=ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/runtime_control_v1'
SUPPORT_ROOT=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'
COMPENSATED=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools'
ACK_TEMPLATE=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1/acknowledge_once.py'
CANDIDATE=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/source_tools'
ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
CANDIDATE_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
COMPENSATED_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
INITIALIZER_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
TRANSPORT=ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
PRIOR_JOB='qeq-matched-ordinary-checkpoint55-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']

def need(ok,label):
    if not ok:raise ValueError(label)

CUSTODY_SOURCE="\ndef validate_custody(operation, lookup):\n    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']\n    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions==0, 'Compile-only bounded counts')\n    stages={'FAIL_PREFLIGHT':0,'FAIL_COMPILE':1,'FAIL_MEMORY':1,'FAIL_INITIALIZERS':1,\n            'FAIL_POSTCOMPILE':1,'PASS_COMPILED_RESIDENT_COMPENSATED_PROBE':1}\n    need(operation['status'] in stages and stages[operation['status']]==count, 'Exact compile stage')\n    if count:\n        status=lookup('logs/compile.status.json')\n        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')\n        if operation['status']!='FAIL_COMPILE':\n            need(status['status']=='PASS_COMMAND' and status['returncode']==0\n                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',\n                     'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))\n                 and status['termination'] is None, 'Later stage requires successful clean compiler')\n"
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
    "    need(type(manifest['returncode']) is int and manifest['returncode']==(0 if operation['status']=='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE' else 2),'Outcome matches operation exit')\n"+\
    "    need(operation['compile_invocations'] or not (target/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
    "    need(operation['runtime_sessions_requested'] or not (target/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+verify[b:]
t.__dict__['validate_custody']=validate_custody
exec(compile(verify,str(TRANSPORT)+'#micro-custody','exec'),t.__dict__)

def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64
         and all(c in '0123456789abcdef' for c in receipt),'Explicit actual predecessor SHA-256 required')
    paths={'result':PRIOR/'runtime-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'runtime-v1/intent.json',
           'receipt':PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'}
    raw={n:t.regular_bytes(p) for n,p in paths.items()}
    records={n:json.loads(v) for n,v in raw.items()}
    result,ack,intent,record=(records[n] for n in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and type(result['operation_returncode']) is int
         and result['operation_returncode']==0 and result['receipt_sha256']==receipt,
         'Successful complete predecessor runtime retrieval')
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,
         'Actual predecessor receipt acknowledged with shutdown disabled')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE,
         'Exact preserved predecessor receipt and namespace')
    # Fresh original runtime verifier, not this module's compile-only adapted verifier.
    rt=load(TRANSPORT,'matched_predecessor_runtime_transport')
    proof=rt.verify_return(PRIOR/'runtime-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation']
    need(proof['receipt_sha256']==receipt and op['status']=='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'
         and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==1,
         'Completed single runtime predecessor; numerical outcome is separately audited')
    need(ack['acknowledged_operation_status']==op['status']
         and ack['acknowledged_operation_returncode']==0,'Acknowledged predecessor outcome unchanged')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
                files={n:t.item(v) for n,v in raw.items()})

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
                 "need(time.time()+1500<deadline_epoch,'Compile-only deadline margin')")
    code=changed(code,"subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)",
        "started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))\n"
        "need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False and started['state']['deadline_uptime'] is None,'Job disarms shutdown')\n"
        "need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Other jobs unchanged')")
    code=changed(code,"str(root/'runtime_remote.py')","str(root/'remote.py')")
    need(r.BOUNDS['outer_seconds']==1440,'Pinned bootstrap wait')
    a=code.index("need(operation['compile_invocations']==0")
    b=code.index("subprocess.run(guard+['finish'",a)
    code=code[:a]+CUSTODY_SOURCE+"\nvalidate_custody(operation,lambda name:json.loads((root/name).read_text()))\n"+\
        "need(rc==(0 if operation['status']=='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE' else 2),'Outcome matches operation exit')\n"+\
        "need(operation['compile_invocations'] or not (root/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
        "need(operation['runtime_sessions_requested'] or not (root/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+code[b:]
    compile(code,'micro-bootstrap','exec');return code

def verify_pair(candidate,reference,initializer):
    need(candidate['original_sources']==reference['original_sources']==initializer['sources'],
         'Resident and repeat parent bind the exact original initializer inventory')
    need(candidate['parent_manifest_sha256']==COMPENSATED_SHA
         and candidate['parent_sources']==reference['sources'], 'Exact repeat source parent')
    names=set(candidate['sources'])
    need(len(names)==1009 and names==set(reference['sources'])==set(initializer['sources']),
         'Complete resident source inventories')
    need({n for n in names if candidate['sources'][n]!=reference['sources'][n]}
         =={'layout.csl','kernel.csl'}, 'Only wrapper and ABI differ from repeat operator')
    need({n for n in names if candidate['sources'][n]!=initializer['sources'][n]}
         =={'hypersparse_spmv/pe.csl','layout.csl','kernel.csl'}, 'Exact resident changes from original')
    need(type(candidate['abi_version']) is int and candidate['abi_version']==4
         and candidate['source_parent_manifest_sha256']=='622467f3bc87e408764e30277936c864b8e1413b263e14c155209fff7e0c205c',
         'Exact frozen ABI4 snapshot derivative')
    for name,expected in [('external_starts_max',1),('max_h_epochs',3),('forced_checkpoint_update',1),
                          ('captured_snapshot_words',9),('declared_pilot_total_excluding_pointers_DSD_code_alignment_stack',364)]:
        need(type(candidate[name]) is int and candidate[name]==expected, 'Fixed resident bound '+name)
    need(candidate['logical_H_sequence']==[0,1,0] and candidate['physical_H_sequence']==[0,0,0],
         'Fixed logical Hp/Hq/Hp and compensated ordinary transport')
    for name in ('all1000_matrix_initializers_byte_identical','native_compensated_operator_byte_identical',
                 'routes_ownership_and_allreduce_byte_identical','checkpoint_residual_must_use_actual_Hq'):
        need(candidate[name] is True, 'Preserved source invariant '+name)
    need(candidate['capture_arithmetic_added'] is False and candidate['full_solver_qualified'] is False,
         'Capture-only snapshots and diagnostic scope')

def package_paths():
    manifest_raw=t.regular_bytes(CANDIDATE/'candidate-v2/manifest.json')
    need(t.sha(manifest_raw)==CANDIDATE_SHA,'Exact reviewed resident ABI4 candidate')
    cm=json.loads(manifest_raw)
    initializer_raw=t.regular_bytes(ORIGINAL/'initializer-manifest.json')
    need(t.sha(initializer_raw)==INITIALIZER_SHA,'Preserved original initializer manifest')
    im=json.loads(initializer_raw)
    reference_raw=t.regular_bytes(COMPENSATED/'candidate-v1/manifest.json')
    need(t.sha(reference_raw)==COMPENSATED_SHA,'Exact compensated reference manifest')
    verify_pair(cm,json.loads(reference_raw),im)
    need(cm['original_sources']==im['sources'],'Candidate binds original source inventory')
    need(len(cm['sources'])==1009 and set(cm['sources'])==set(im['sources']),'Complete candidate source inventory')
    changed_names={n for n in cm['sources'] if cm['sources'][n]!=im['sources'][n]}
    need(changed_names=={'hypersparse_spmv/pe.csl','kernel.csl','layout.csl'},'Exactly the reviewed operator/wrapper/ABI changes')
    actual={p.relative_to(CANDIDATE/'candidate-v2/source').as_posix() for p in (CANDIDATE/'candidate-v2/source').rglob('*') if p.is_file()}
    need(actual==set(cm['sources']),'Closed candidate source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);path=CANDIDATE/'candidate-v2/source'/name
        need(t.item(t.regular_bytes(path))==pin,'Exact candidate source: '+name)
        paths['source/'+name]=path
    paths.update({'candidate-manifest.json':CANDIDATE/'candidate-v2/manifest.json',
        'initializer-manifest.json':ORIGINAL/'initializer-manifest.json',
        'changes.diff':CANDIDATE/'candidate-v2/changes.diff',
        'compensated-reference-manifest.json':COMPENSATED/'candidate-v1/manifest.json',
        'permutation.npz':ORIGINAL/'permutation.npz',
        'remote.py':HERE/'remote.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py',
        'elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py',
        'elf_initializers.py':ROOT/'continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved/elf_initializers.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
                     'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
                     'elf_initializers.py':'6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'}.items():
        need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned unchanged helper: '+name)
    need(t.sha(t.regular_bytes(paths['permutation.npz']))=='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Pinned permutation')
    need(t.item(t.regular_bytes(paths['changes.diff']))==cm['diff'],'Exact reviewed repeat source diff')
    return paths

def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_control.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json',
        'candidate-derivation-capture':CANDIDATE/'generation-v1/result.json',
        'candidate-snapshot-tests':CANDIDATE/'snapshot-tests-v1/result.json',
        'candidate-snapshot-capture':CANDIDATE/'snapshot-generation-v1/result.json'}

def prepare(receipt):
    predecessor=prior(receipt);paths=package_paths();files={n:t.regular_bytes(p) for n,p in paths.items()}
    qualification={n:t.item(t.regular_bytes(p)) for n,p in qualification_paths().items()}
    for name in ('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture','candidate-snapshot-tests','candidate-snapshot-capture'):
        v=json.loads(t.regular_bytes(qualification_paths()[name]))
        need(type(v['returncode']) is int and v['returncode']==0 and v['known_terminated'] is True
             and v['passed'] is True and v['failure'] is None,'Local qualification succeeded: '+name)
    # A matched ordinary numerical rejection remains a valid acknowledged predecessor; this operation only compiles.
    pins=dict(files={n:t.item(v) for n,v in files.items()},local_qualification=qualification,
        control=t.item(t.regular_bytes(Path(__file__))),candidate_manifest_sha256=CANDIDATE_SHA,
        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=predecessor)
    need(sum(map(len,files.values()))<=64*1024**2,'Bounded source-only compile package')
    bootstrap();t.save(HERE/'preparation.json',pins)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=len(files),
        bytes=sum(map(len,files.values())),network_connections=0)))

def payload():
    pins=json.loads(t.regular_bytes(HERE/'preparation.json'))
    predecessor=prior(pins['predecessor']['receipt_sha256'])
    need(predecessor==pins['predecessor'],'Frozen predecessor receipt, ACK and custody files')
    need(pins['control']==t.item(t.regular_bytes(Path(__file__))),'Frozen control')
    files={name:t.regular_bytes(path) for name,path in package_paths().items()}
    need({name:t.item(v) for name,v in files.items()}==pins['files'],'Exact package bytes')
    for name,path in qualification_paths().items():
        need(t.item(t.regular_bytes(path))==pins['local_qualification'][name],'Frozen local qualification: '+name)
    return files,predecessor

def launch():
    out=HERE/'attempt-v1';need(not out.exists(),'Single fresh attempt; no retry')
    files,contract=payload()
    manifest=dict(schema='resident-compensated-probe-compile-v1',remote_namespace=r.NAMESPACE,
        deadline_epoch=time.time()+r.BOUNDS['deadline_seconds'],bounds=r.BOUNDS,params=r.PARAMS,
        compile_invocations=1,runtime_sessions=0,automatic_retry=False,
        candidate_manifest_sha256=CANDIDATE_SHA,initializer_manifest_sha256=INITIALIZER_SHA,
        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=contract,
        files={n:t.item(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2).encode();packed=t.pack(files)
    code='\n'.join(['namespace='+repr(r.NAMESPACE),'job='+repr(r.JOB),'guard_sha='+repr(t.GUARD_SHA),
        'prior_job='+repr(PRIOR_JOB),'prior_receipt='+repr(contract['receipt_sha256']),'prior_namespace='+repr(PRIOR_NAMESPACE),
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
    need(t.sha(t.regular_bytes(ACK_TEMPLATE))=='dcd40cb321072f99c216788dccbdcaae073cb153f55ff42f706beda44f36adcc','Pinned acknowledgement template')
    old=load(ACK_TEMPLATE,'compile_previous_ack').REMOTE
    old=old.replace('qeq-parallel-checkpoint55-runtime-v1-20260923',r.JOB).replace('/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1',r.NAMESPACE)
    a=old.index("need(type(op['compile_invocations'])")
    b=old.index('def census():',a)
    old=old[:a]+CUSTODY_SOURCE+"\nvalidate_custody(op,verified_record)\nsessions=op['runtime_sessions_requested']\n"+old[b:]
    old=changed(old,"validate_custody(op,verified_record)",
        "validate_custody(op,verified_record)\nneed(manifest['returncode']==(0 if op['status']=='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE' else 2),'Preserved operation exit matches outcome')")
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
    p.add_argument('--receipt');p.add_argument('--prior-receipt');a=p.parse_args()
    if a.mode=='prepare':prepare(a.prior_receipt)
    elif a.mode=='review':
        files,_=payload();bootstrap();print(json.dumps(dict(status='PASS_LOCAL_REVIEW',files=len(files),network_connections=0)))
    elif a.mode=='launch':raise SystemExit(launch())
    else:raise SystemExit(acknowledge(a.receipt,a.mode=='ack-review'))
