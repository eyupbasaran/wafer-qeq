"""Guarded complete-row 1D source compile control. No retries, runtime, cleanup or shutdown."""
import argparse, base64, hashlib, importlib.util, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_runtime_control_v1'
SUPPORT_ROOT=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'
ACK_TEMPLATE=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1/acknowledge_once.py'
CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_source_v1'
ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
CANDIDATE_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'
TRANSPORT=ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
INITIALIZER_HELPER_SHA='aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
PRIOR_JOB='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']

def need(ok,label):
    if not ok:raise ValueError(label)

CUSTODY_SOURCE="\ndef validate_custody(operation, lookup):\n    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']\n    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions==0, 'Compile-only bounded counts')\n    stages={'FAIL_PREFLIGHT':0,'FAIL_COMPILE':1,'FAIL_MEMORY':1,'FAIL_INITIALIZERS':1,\n            'FAIL_POSTCOMPILE':1,'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER':1}\n    need(operation['status'] in stages and stages[operation['status']]==count, 'Exact compile stage')\n    if count:\n        status=lookup('logs/compile.status.json')\n        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')\n        if operation['status']!='FAIL_COMPILE':\n            need(status['status']=='PASS_COMMAND' and status['returncode']==0\n                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',\n                     'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))\n                 and status['termination'] is None, 'Later stage requires successful clean compiler')\n"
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
    "    need(type(manifest['returncode']) is int and manifest['returncode']==(0 if operation['status']=='PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER' else 2),'Outcome matches operation exit')\n"+\
    "    need(operation['compile_invocations'] or not (target/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
    "    need(operation['runtime_sessions_requested'] or not (target/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+verify[b:]
t.__dict__['validate_custody']=validate_custody
exec(compile(verify,str(TRANSPORT)+'#micro-custody','exec'),t.__dict__)

PRIOR_EXPECTED_RECEIPT='89403aecb10791d1b0d8e588d8a66d1a7e0ed2181ddd3c15bb23ac97361b6549'
EXPECTED_FINAL_AUDIT_SHA='74e46fd10f4ace5b29191c555aed61be9fc086122d2df736470b626e69428f19'
PRIOR_PINS={'launch_once.py': '004597da882c09b99e2a36f2e2e9d97892b2b4c486d33b647fb85d3abafef6f6', 'remote_once.py': 'd2fadd29c2742a0498269add76bacd2e70f1ace8811dd68d5a87fb0ff2c29935', 'acknowledge_once.py': '04b1fe35b8b0626ed4d4d5a80b3fa0315a3ee6d4b57fb0d7a4437e09f58be0b0'}
FINAL_AUDIT_PATH=HERE.parent/'exact-gather-final-audit-v1/result.json'

def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64 and all(c in '0123456789abcdef' for c in receipt)
         and receipt==PRIOR_EXPECTED_RECEIPT,'Explicit actual q55 runtime receipt required')
    for name,pin in PRIOR_PINS.items():
        need(t.sha(t.regular_bytes(PRIOR/name))==pin,'Pinned current q55 transport '+name)
    paths={'result':PRIOR/'runtime-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'runtime-v1/intent.json','receipt':PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'}
    raw={name:t.regular_bytes(path) for name,path in paths.items()};records={name:json.loads(value) for name,value in raw.items()}
    result,ack,intent,record=(records[name] for name in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['job']==PRIOR_JOB
         and type(result['returncode']) is int and result['returncode']==0
         and type(result['operation_returncode']) is int and result['operation_returncode'] in (0,2)
         and result['receipt_sha256']==receipt,'Actual q55 transport completed and retrieval is complete')
    rc=result['operation_returncode']
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and type(ack['returncode']) is int and ack['returncode']==0 and ack['ssh_known_terminated'] is True
         and ack['all_jobs_received'] is True and ack['exact_received_transition_only'] is True
         and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
         and ack['final_deadline_uptime'] is None and ack['live_compiler_linker_container_simulator']==[],
         'Exact q55 ACK; no live compute process or armed shutdown')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE
         and intent['manifest']['schema']=='row-owned1d-exact-gather-checkpoint55-runtime-v1','Exact preserved q55 operation')
    rt=load(TRANSPORT,'full_p2_original_runtime_receipt_verifier')
    proof=rt.verify_return(PRIOR/'runtime-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation'];stages={'FAIL_PREFLIGHT':0,'FAIL_RUNTIME':1,'FAIL_POSTRUNTIME_CUSTODY':1,'PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY':1}
    need(proof['receipt_sha256']==receipt and op['status'] in stages
         and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==stages[op['status']]
         and op['automatic_retry'] is False and op['cleanup'] is False,'Recorded sole q55 runtime stage, no retry or compile')
    need(rc==(0 if op['status']=='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY' else 2),'Preserved runtime outcome agrees with process exit')
    path=PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'
    if stages[op['status']]:
        status=json.loads(t.regular_bytes(path))
        need(status['known_terminated'] is True and type(status['returncode']) is int
             and status['status'] in ('PASS_COMMAND','FAIL_COMMAND'),'Resolved runtime process-group custody')
        if op['status']!='FAIL_RUNTIME':
            need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['termination'] is None
                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded',
                    'monitor_error','spawn_error','descendants_after_leader_exit')),'Later runtime stage requires clean command completion')
        if status['termination'] is not None:need(status['termination']['known_terminated'] is True,'Any termination attempt resolved')
    else:need(not path.exists(),'No unrecorded runtime process')
    need(ack['acknowledged_operation_status']==op['status'] and ack['acknowledged_operation_returncode']==rc
         and type(ack['acknowledged_runtime_sessions']) is int
         and ack['acknowledged_runtime_sessions']==op['runtime_sessions_requested']
         and ack['scientific_success_required'] is False,'ACK preserves exact q55 outcome')
    need(rc==0 and op['status']=='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY'
         and op['runtime_sessions_requested']==1,'Successful exact-gather native readback predecessor required')
    final_raw=t.regular_bytes(FINAL_AUDIT_PATH)
    need(t.sha(final_raw)==EXPECTED_FINAL_AUDIT_SHA,'Explicit actual accepted final-audit identity')
    final=json.loads(final_raw)
    need(final['status']=='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN'
         and final['native_execution_proven'] is True and final['all_results_acknowledged'] is True
         and final['hardware_execution'] is False and final['full_solver_qualified'] is False
         and final['runtime_receipt_sha256']==receipt,'Accepted and acknowledged exact-gather q55 screen')
    bitwise=final['bitwise'];numerical=final['numerical']
    expected='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'
    need(bitwise['status']=='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL'
         and bitwise['all_3000_output_words_bitwise_equal'] is True and bitwise['output_words']==3000
         and bitwise['expected_output_bits_sha256']==bitwise['observed_output_bits_sha256']==expected
         and bitwise['criterion_frozen_before_exact_gather_native_run'] is True
         and numerical['status']=='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED'
         and numerical['all_cases_pass_screen'] is True and numerical['numerical_thresholds_changed'] is False
         and numerical['output_bits_sha256']==expected,'Unchanged numerical screen and prospective full-output equality')
    need(final['raw_session']['capture']==record['files']['output/capture.npz']
         and final['compile_receipt_sha256']==record['files']['provenance/compile-receipt.json']['sha256'],
         'Accepted audit bound to this actual capture and compile')
    raw['accepted-final-audit']=final_raw
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
        operation_status=op['status'],operation_returncode=rc,compile_invocations=0,
        runtime_sessions_requested=op['runtime_sessions_requested'],files={n:t.item(v) for n,v in raw.items()})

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
        "need(rc==(0 if operation['status']=='PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER' else 2),'Outcome matches operation exit')\n"+\
        "need(operation['compile_invocations'] or not (root/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
        "need(operation['runtime_sessions_requested'] or not (root/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+code[b:]
    compile(code,'micro-bootstrap','exec');return code

def verify_sources_contract(candidate,initializer):
    need(candidate['schema']=='row-owned1d-resident-P2-selective-exact-full-source-v1'
         and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Frozen source-only candidate')
    need(candidate['geometry']==dict(width=40,height=25,n=3000,owners=1000,rows_per_owner=3)
         and candidate['parameters']==dict(pcols=40,prows=25,nrows=3000,ncols=3000,max_row_group_nnz=1310),
         'Fixed complete-row geometry and capacity')
    need(candidate['source_file_count']==len(candidate['sources'])==1004,'Complete authored source inventory')
    need(set(candidate['sources'])=={'layout.csl','kernel.csl','third_party/cerebras_allreduce/pe.csl',
         'third_party/cerebras_allreduce/layout.csl'}|{'matrix/pe_%04d.csl'%i for i in range(1000)},
         'Closed 1000-owner CSR source set')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA
         and candidate['matrix_array_archive']['sha256']=='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',
         'Exact authored CSR initializer and array artifacts')
    for name,value in [('ordinary_mode',0),('abi_version',5),('external_starts_max',1),('matrix_h2d_operations',0),('maximum_H_calls',400),('maximum_completed_updates',200),('period',16)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed one-call source scope '+name)
    need(candidate['epoch_range']==[1,400] and 'epoch' not in candidate,'Monotone full-solver internal epochs')
    need(all(candidate[name]==2 for name in ('initial_projection_passes','search_projection_passes','residual_projection_passes','checkpoint_projection_passes')), 'Fixed full P2 policy')
    need(candidate['online_relative_residual']==5e-7 and candidate['neutrality']==2**-24
         and candidate['offline_relative_residual']==candidate['offline_charge_max']==1e-6,'Unchanged future solver gates')
    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed','full_solver_qualified','native_fullsolve_accepted'):
        need(candidate[name] is False,'No unearned source claim '+name)
    need(initializer['source_matrix_sha256']==candidate['source_matrix_sha256']
         =='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
         and initializer['permutation_sha256']==candidate['permutation_sha256']
         =='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Exact H32 and seed0 permutation')
    need(candidate['source_parent_manifest_sha256']=='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
         and candidate['source_review_manifest_sha256']=='728275a84fdc6585f521642d980a3b2b46147580b04f6a70c193b489618e471a'
         and candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003,
         'Reviewed full-P2 parent and exact selective kernel change')
    need(candidate['sources']['kernel.csl']==dict(bytes=46248,sha256='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626')
         and set(candidate['source_parent_sources'])==set(candidate['sources'])
         and all(candidate['sources'][n]==candidate['source_parent_sources'][n] for n in candidate['sources'] if n!='kernel.csl'),
         'Fixed reviewed kernel; all layout, SDK and 1000 matrix modules unchanged')
    for name,value in [('logical_Hp_mode',0),('logical_Hq_mode',1),('physical_transport_mode',0),('declared_selective_mode_snapshot_bytes',4)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed selective arithmetic contract '+name)
    need(candidate['exact_gather_engine_byte_identical_to_review'] is True
         and candidate['source_math_byte_identical_except_one_truthful_comment'] is True,'Preserved gather and resident math')
    for name in ('compiled_transport_qualified','complete_replica_native_proof','sdk_resource_reservations_qualified'):
        need(candidate[name] is False,'No unearned transport/source claim '+name)


def package_paths():
    directory=CANDIDATE/'candidate-v1'
    raw=t.regular_bytes(directory/'manifest.json');need(t.sha(raw)==CANDIDATE_SHA,'Frozen complete-row candidate')
    cm=json.loads(raw)
    raw=t.regular_bytes(directory/'initializer-manifest.json');need(t.sha(raw)==INITIALIZER_SHA,'Frozen CSR initializers')
    im=json.loads(raw);verify_sources_contract(cm,im)
    gate=load(HERE/'elf_initializers.py','local_csr_initializer_gate');gate.verify_manifest(im)
    actual={p.relative_to(directory/'source').as_posix() for p in (directory/'source').rglob('*') if p.is_file()}
    need(actual==set(cm['sources']),'Closed candidate source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);path=directory/'source'/name
        need(t.item(t.regular_bytes(path))==pin,'Exact source '+name);paths['source/'+name]=path
    paths.update({'candidate-manifest.json':directory/'manifest.json',
        'initializer-manifest.json':directory/'initializer-manifest.json',
        'permutation.npz':ORIGINAL/'permutation.npz','remote.py':HERE/'remote.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py',
        'elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py','elf_initializers.py':HERE/'elf_initializers.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
                    'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
                    'elf_initializers.py':INITIALIZER_HELPER_SHA}.items():
        need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    need(t.sha(t.regular_bytes(paths['permutation.npz']))=='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Pinned permutation')
    return paths

def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_derive.py','test_initializers.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'prepare-tests-v1/result.json',
        'candidate-inner-tests':CANDIDATE/'tests-v2/result.json',
        'candidate-preparer':CANDIDATE/'prepare.py','candidate-prepare-tests':CANDIDATE/'test_prepare.py',
        'candidate-source-deriver':CANDIDATE/'derive.py','candidate-source-test-file':CANDIDATE/'test_source.py',
        'candidate-source-review':CANDIDATE/'review-v1/manifest.json',
        'candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'accepted-prior-final-audit':FINAL_AUDIT_PATH}

def prepare(receipt):
    predecessor=prior(receipt);paths=package_paths();files={n:t.regular_bytes(p) for n,p in paths.items()}
    qualification={n:t.item(t.regular_bytes(p)) for n,p in qualification_paths().items()}
    for name in ('tests-v1/result.json','candidate-source-tests','candidate-inner-tests'):
        v=json.loads(t.regular_bytes(qualification_paths()[name]))
        need(type(v['returncode']) is int and v['returncode']==0 and v['known_terminated'] is True
             and v['passed'] is True and v['failure'] is None,'Local qualification succeeded: '+name)
    # Exact completed and acknowledged q55 predecessor is preserved; this operation only compiles ABI5.
    pins=dict(files={n:t.item(v) for n,v in files.items()},local_qualification=qualification,
        control=t.item(t.regular_bytes(Path(__file__))),candidate_manifest_sha256=CANDIDATE_SHA,
        initializer_manifest_sha256=INITIALIZER_SHA,predecessor=predecessor)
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
    manifest=dict(schema='row-owned1d-selective-exact-full-compile-v1',remote_namespace=r.NAMESPACE,
        deadline_epoch=time.time()+r.BOUNDS['deadline_seconds'],bounds=r.BOUNDS,params=r.PARAMS,
        compile_invocations=1,runtime_sessions=0,automatic_retry=False,
        candidate_manifest_sha256=CANDIDATE_SHA,initializer_manifest_sha256=INITIALIZER_SHA,
        predecessor=contract,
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
        "validate_custody(op,verified_record)\nneed(manifest['returncode']==(0 if op['status']=='PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER' else 2),'Preserved operation exit matches outcome')")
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
