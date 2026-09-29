"""Thin detached small-halo controller; local preparation never invokes SSH or SDK."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys,types
from pathlib import Path
import contract as c
import compile_admission as admission
import driver
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OUT=BASE/'concurrent_halo_runtime_control_v3'
COMPILE_BASE=BASE/'concurrent_halo_compile_v2'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
CANDIDATE=BASE/'concurrent_halo_native_v2/review-v1'
INPUTS=HERE/'inputs-v1'
JOB='qeq-concurrent-halo12-runtime-v3-20260923'
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v3'
SCHEMA='concurrent-halo12-three-entry-runtime-v3'
STATUS='PASS_SMALL_HALO_THREE_ENTRY_READBACK_ONLY'
PARENT=BASE/'scalar_sum_40x25_runtime_v1/prepare.py'
PARENT_SHA='7f95fbe02641cf1b27dc37b91a3452661525360f258f11adc7c5d00e5eec2a0e'
BOUNDS=dict(runtime_seconds=600,runner_seconds=780,outer_seconds=840,transport_seconds=1080,
    hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
PARAMS=dict(pcols=4,prows=3)
COUNTERS=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=6,start_launch_calls=3,d2h_calls=72,stop_calls=1)
RECORDS={'provenance/operation.json':'operation.json','provenance/logs/compile.status.json':'logs/compile.status.json',
    'provenance/memory.json':'memory.json','provenance/initializer-manifest.json':'initializer-manifest.json',
    'elf_gate.py':'elf_gate.py','candidate-manifest.json':'candidate-manifest.json'}
HOST_PINS={'contract.py':'cf1fa327065f3a18e3ebd44d713cf47d02be1c537b23dadd16c4dcea0a65eb32',
    'driver.py':'18e49593b346d6ede02a75d7b86e0d41dea17126bce17ba2573408b065e81a9b',
    'compile_admission.py':'474f612f1cd006ccd7369945cc7ba458aa949835ed1a224e90caab38bf8a9c08',
    'elf_metadata.py':admission.INSPECTOR_SHA,'initializer-replay.json':admission.REPLAY_SHA,
    'prepare_inputs.py':'e635675dd837824221bbd7b870a7141d6b1664911b95cad69cc0e865729f5df4',
    'check_session.py':'969e31eb10c891e36c26d264c6043ef4b5da4f841e65b74fd28e441ef6410ada'}
need=c.need;item=c.identity
def read(p):return c.closed_json(c.read(p,32*1024**2))
def write(p,v):
    with Path(p).open('x') as f:json.dump(v,f,indent=2,allow_nan=False)
def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def parent():
    need(item(PARENT.read_bytes())['sha256']==PARENT_SHA,'Pinned detached runtime deriver');return load(PARENT,'halo_runtime_parent')
def driver_contract():return dict(status='PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=3,
    compiler_invocations=0,matrix_h2d_operations=0,expected_output_h2d_operations=0,automatic_retry=False,sdk_stop_returned=True,
    readback_complete=True,native_execution_proven=False,transport_qualified=False,solver_qualified=False,performance_claimed=False)
def driver_proof(inputs_sha):
    proof=driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json',admission.RECEIPT_SHA,
        COMPILE_BASE/'acknowledgement-v1/result.json',admission.ACK_SHA)
    _,m=c.load_inputs(INPUTS,inputs_sha);proof.update(inputs_manifest_sha256=inputs_sha,inputs_archive=m['archive']);return proof
def compile_gate(receipt):
    need(receipt==admission.RECEIPT_SHA,'Exact actual acknowledged compiler receipt')
    replay=BASE/'concurrent_halo_initializer_replay_v1';mod=load(replay/'admit.py','halo_saved_compile_admission')
    expected=read(replay/'result-v1.json');actual=mod.evaluate();need(actual==expected,'Exact saved compile/custody/initializer replay')
    preparation=read(COMPILE_BASE/'preparation.json');need(item((COMPILE_BASE/'control.py').read_bytes())==preparation['control'],'Frozen compiler controller')
    d=load(COMPILE_BASE/'derive.py','halo_frozen_compile_deriver')
    for n,p in d.qualification_paths().items():need(item(p.read_bytes())==preparation['local_qualification'][n],'Compiler qualification '+n)
    control=load(COMPILE_BASE/'control.py','halo_frozen_compile_control');intent=read(COMPILE_BASE/'attempt-v1/intent.json')['manifest']
    scope=dict(json=json);m=parent();exec(m.function((COMPILE_BASE/'lifecycle.py').read_text(),'expected_launch_intent'),scope)
    need(read(COMPILED/'.transport/launch-intent.json')==scope['expected_launch_intent'](control,intent,(COMPILE_BASE/'attempt-v1/package.tar.gz').read_bytes()),'Compiler detached launch join')
    return dict(receipt_sha256=receipt,job=c.COMPILE_JOB,namespace=c.COMPILE_NAMESPACE,original_status='FAIL_INITIALIZERS',original_returncode=2,
        additive_initializer_replay_sha256=admission.REPLAY_SHA,all_results_acknowledged=True,preserved_failure_relabelled=False)
VALIDATE='''def validate_provenance(files):
    need(PINS['geometry']==[4,3] and PINS['sequence']==[[1,1],[2,2],[3,1]],'Fixed three-entry small transport')
    raw=files['provenance/retrieval-manifest.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Actual preserved compile receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==2,'Preserved FAIL_INITIALIZERS returncode')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 13<=len(actual)<128,'Closed original build inventory')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed oracle-free package')
    for n,w in extras.items():need(item(files[n])==w,'Exact packaged source/input '+n)
    for n,original in PINS['compile_records'].items():need(item(files[n])==receipt['files'][original],'Compiled evidence '+original)
    op=json.loads(files['provenance/operation.json']);candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['provenance/operation.json'])['sha256']==PINS['original_operation_sha256'] and op['status']=='FAIL_INITIALIZERS'
        and op['error']=="ValueError('NOBITS fully inside PT_LOAD zero-fill tail')" and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'Only exact saved format-check failure')
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256'] and candidate['parameters']==PARAMS
        and len(candidate['sources'])==16 and {n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'All frozen transport sources')
    memory=json.loads(files['provenance/memory.json']);need(memory['stored_compute_images']==12 and memory['max_low_memory_end']==PINS['static_memory_end']<=48128,'All12 static reserve')
    need(item(files['initializer-replay.json'])['sha256']==PINS['initializer_replay_sha256'],'Separate reviewed actual-byte proof')
    return dict(candidate_manifest_sha256=PINS['candidate_sha256'],compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        original_compile_status='FAIL_INITIALIZERS',original_compile_returncode=2,initializer_replay_sha256=PINS['initializer_replay_sha256'],
        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],matrix_present=False,solver_qualified=False)
'''
DRIVER_CHECK='''def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():need(type(value.get(n)) is type(w) and value[n]==w,'Exact transport outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=6,start_launch_calls=3,d2h_calls=72,stop_calls=1),'One fixed three-entry session')
    need(value['provenance']==PINS['driver_proof'],'Actual source/input/compile binding')
'''
def driver_cli(inputs_sha):
    values=[('build','{ROOT}/build'),('inputs','{ROOT}/inputs'),('output','{ROOT}/output'),('candidate-manifest','{ROOT}/candidate-manifest.json'),
        ('compile-receipt','{ROOT}/provenance/retrieval-manifest.json'),('compile-ack','{ROOT}/provenance/compile-ack.json'),
        ('inputs-manifest-sha256',inputs_sha),('compile-receipt-sha256',admission.RECEIPT_SHA),('compile-ack-sha256',admission.ACK_SHA)]
    return [v for k,x in values for v in ('--'+k,x)]
def sources(pins):
    m=parent()
    for n,v in dict(JOB=JOB,NAMESPACE=NAMESPACE,SCHEMA=SCHEMA,STATUS=STATUS,COMPILE_JOB=c.COMPILE_JOB,COMPILE_NAMESPACE=c.COMPILE_NAMESPACE,
        PARAMS=PARAMS,BOUNDS=BOUNDS,VALIDATE=VALIDATE,DRIVER_CHECK=DRIVER_CHECK).items():setattr(m,n,v)
    out=m.sources(admission.RECEIPT_SHA,35952,pins)
    s=out['remote_once.py'].decode()
    s=m.once(s,'def interrupt(signum, frame):',"def host_preflight(root,files):\n    # Ubuntu /usr/bin/python3 has no NumPy. Never import simulator_driver here.\n    # Full NPZ semantics and driver.preflight run in cs_python before SdkRuntime.\n    manifest_raw=files['inputs/manifest.json'];manifest=json.loads(manifest_raw)\n    need(item(manifest_raw)['sha256']==PINS['inputs_manifest_sha256'],'Exact input manifest bytes')\n    need(manifest['schema']=='small-halo-input-only-v1' and manifest['candidate_manifest_sha256']==PINS['candidate_sha256']\n        and manifest['numerical_outputs_in_archive'] is False,'Input-only source contract')\n    need(item(files['inputs/inputs.npz'])==manifest['archive']==PINS['driver_proof']['inputs_archive'],'Exact input archive bytes')\n    initialized=module(root/'elf_metadata.py','host_halo_initializer').inspect_build(root/'build',json.loads(files['provenance/initializer-manifest.json']))\n    need(initialized==json.loads(files['initializer-replay.json'])['initializer_proof'],'Actual all72 ELF metadata bytes before container')\n    return dict(status='PASS_STDLIB_HOST_ELF_AND_INPUT_IDENTITIES_ONLY',candidate_manifest_sha256=PINS['candidate_sha256'],\n        compile_receipt_sha256=COMPILE_RECEIPT_SHA,initializer_replay_sha256=PINS['initializer_replay_sha256'],\n        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],inputs_archive=manifest['archive'],initializer_objects=72,\n        host_numpy_imported=False,input_array_semantics_checked_here=False,full_driver_preflight_required_before_SDK=True,\n        native_execution_proven=False)\n\ndef interrupt(signum, frame):")
    s=m.once(s,'start_entrypoints_max=1, H_applications_max=0, body_collectives=12, total_collectives=37,','start_entrypoints_max=3, H_applications_max=0, transport_entries=3, guard_collectives=9,')
    s=m.once(s,"manifest['start_entrypoints_max']==1 and manifest['H_applications_max']==0 and manifest['body_collectives']==12 and manifest['total_collectives']==37","manifest['start_entrypoints_max']==3 and manifest['H_applications_max']==0 and manifest['transport_entries']==3 and manifest['guard_collectives']==9")
    s=m.once(s,'performance_claimed=False, geometry=[40,25])','performance_claimed=False, geometry=[4,3])')
    s=m.once(s,'fabric_width=47, offset_x=4, offset_y=1','fabric_width=11, offset_x=4, offset_y=1')
    s=m.once(s,"        support.write('preruntime-memory.json', memory)","""        support.write('preruntime-memory.json', memory)
        support.write('preruntime-admission.json', host_preflight(ROOT, files))""")
    s=m.once(s,"        driver = json.loads((ROOT/'output/result.json').read_text())","""        initialized = module(ROOT/'elf_metadata.py', 'post_halo_initializer').inspect_build(ROOT/'build', json.loads(files['provenance/initializer-manifest.json']))
        need(initialized == json.loads(files['initializer-replay.json'])['initializer_proof'], 'All original compiled metadata payload bytes preserved')
        driver = json.loads((ROOT/'output/result.json').read_text())""")
    out['remote_once.py']=s.encode()
    s=out['launch_once.py'].decode();s=m.once(s,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_compile_v2'","old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_compile_v2'")
    s=m.once(s,"result['operation_returncode']==0","result['operation_returncode']==2 and result['operation']['status']=='FAIL_INITIALIZERS'")
    s=s.replace("'outer_seconds': 2040","'outer_seconds': 840").replace('time.time()+2100<deadline_epoch','time.time()+1020<deadline_epoch').replace('child.wait(timeout=2040)','child.wait(timeout=840)')
    out['launch_once.py']=s.encode()
    s=out['lifecycle.py'].decode()
    for a,b in [("['runtime_seconds']==1800","['runtime_seconds']==600"),("['runner_seconds']==1980","['runner_seconds']==780"),("==2040","==840"),('time.time()+2040+180','time.time()+840+180'),
        ('start_entrypoints_max=1,H_applications_max=0,body_collectives=12,total_collectives=37','start_entrypoints_max=3,H_applications_max=0,transport_entries=3,guard_collectives=9'),
        ('one_fixed12call_scalar_SUM_benchmark','one_small_halo_three_entry_transport')]:s=m.once(s,a,b)
    out['lifecycle.py']=s.encode()

    # Correct the remote receiver from the actual launcher contract, not a second literal.
    launch_tree=ast.parse(out['launch_once.py'].decode())
    transport=ast.literal_eval(next(n.value for n in launch_tree.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='TRANSPORT_CONTRACT' for t in n.targets)))
    need(transport['outer_seconds']==BOUNDS['outer_seconds']==840,'Exact agreed transport bound')
    s=out['remote_once.py'].decode();s=m.assignment(s,'DETACHED_CONTRACT',transport)
    s=m.assignment(s,'PRIOR_JOB','qeq-concurrent-halo12-runtime-v2-20260923');out['remote_once.py']=s.encode()
    s=out['launch_once.py'].decode()
    s=m.assignment(s,'PRIOR_NAMESPACE','/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v2')
    s=m.assignment(s,'PRIOR_RECEIPT_SHA',FAILED_RECEIPT)
    s=m.once(s,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_compile_v2'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_runtime_control_v2'")
    s=s.replace("old/'attempt-v1/","old/'runtime-v1/")
    s=m.once(s,"result['operation']['status']=='FAIL_INITIALIZERS'","result['operation']['status']=='FAIL_PREFLIGHT' and result['operation']['runtime_sessions_requested']==0")
    out['launch_once.py']=s.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out
def paths():
    for n,h in HOST_PINS.items():need(item((HERE/n).read_bytes())['sha256']==h,'Frozen reviewed host '+n)
    receipt=read(COMPILED/'retrieval-manifest.json');result={n:COMPILED/n for n in receipt['files'] if n.startswith('build/')}
    result['provenance/retrieval-manifest.json']=COMPILED/'retrieval-manifest.json'
    result['provenance/compile-ack.json']=COMPILE_BASE/'acknowledgement-v1/result.json'
    for to,fr in RECORDS.items():result[to]=COMPILED/fr
    for n in ('driver.py','contract.py','compile_admission.py','elf_metadata.py','initializer-replay.json'):result['simulator_driver.py' if n=='driver.py' else n]=HERE/n
    for n in ('manifest.json','inputs.npz'):result['inputs/'+n]=INPUTS/n
    need(not any('oracle' in n or 'check_session' in n or 'fixture.py' in n for n in result),'No expected payload packaged')
    return result
def prospective():
    admission_proof=compile_gate(admission.RECEIPT_SHA);ps=paths();files={n:p.read_bytes() for n,p in ps.items()};inputs_sha=item((INPUTS/'manifest.json').read_bytes())['sha256']
    pins=dict(geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],static_memory_end=35952,candidate_sha256=c.CANDIDATE_SHA,
        compile_records=RECORDS,nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},
        original_operation_sha256=admission.OPERATION_SHA,initializer_replay_sha256=admission.REPLAY_SHA,
        inputs_manifest_sha256=inputs_sha,compile_ack_sha256=admission.ACK_SHA,driver_cli=driver_cli(inputs_sha),driver_contract=driver_contract(),driver_proof=driver_proof(inputs_sha))
    out=sources(pins);files['process_support.py']=out['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    out=sources(pins);files['remote_once.py']=out['remote_once.py']
    scope=dict(__name__='prospective_halo_remote',__file__=str(OUT/'remote_once.py'));exec(compile(out['remote_once.py'],scope['__file__'],'exec'),scope);proof=scope['validate_provenance'](files)
    return out,ps,files,proof,admission_proof

FAILED=BASE/'concurrent_halo_runtime_control_v2'
FAILED_RECEIPT='e5ea5e867ea4dd62a60f5d6d4858ae7b3391ec2b48ee328b995eef1e4a9229d6'
FAILED_ACK='32ff60ed4da911899655c65be6f2b412171e015c8b66324bcd8ba1e0e5360206'
FAILED_OPERATION='52d84142e6fa55875295023560f0593b52535dd8ccad12c7b0f16afa59a89040'
FAILED_ACK_HELPER='5170468b93800714827ae7364befd2d7954003fa7db65024636a9dad725090e6'
def failed_prior():
    need(item((FAILED/'acknowledge_once.py').read_bytes())['sha256']==FAILED_ACK_HELPER,'Pinned prior failure verifier')
    a=load(FAILED/'acknowledge_once.py','halo_v1_failure_ack_verifier');proof=a.verify_local(FAILED_RECEIPT)
    need(proof['operation_returncode']==2 and proof['operation']['status']=='FAIL_PREFLIGHT'
        and proof['operation']['runtime_sessions_requested']==0 and proof['operation']['compile_invocations']==0
        and proof['operation']['error']=='ModuleNotFoundError("No module named \'numpy\'")','Exact pre-SDK failure')
    need(item((FAILED/'runtime-v1/retrieved/operation.json').read_bytes())['sha256']==FAILED_OPERATION,'Unchanged original operation')
    ack=read(FAILED/'acknowledgement-v1/result.json');need(item((FAILED/'acknowledgement-v1/result.json').read_bytes())['sha256']==FAILED_ACK,'Exact preserved failure ACK')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=FAILED_RECEIPT,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,acknowledged_operation_status='FAIL_PREFLIGHT',acknowledged_operation_returncode=2,
        acknowledged_runtime_sessions=0,all_jobs_received=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Closed prior failure '+n)
    return dict(receipt_sha256=FAILED_RECEIPT,original_status='FAIL_PREFLIGHT',runtime_sessions=0,original_failure_preserved=True)

def prepare():
    need(not OUT.exists(),'Fresh runtime controls only');failed=failed_prior();out,ps,files,proof,admission_proof=prospective()
    qp={n:HERE/n for n in ('prepare_outer.py','finalize_outer.py','test_outer.py','PROTOCOL.md','tests-v2/result.json','admission-tests-v1/result.json','outer-tests-v1/result.json')}
    qp.update({'compile-result':COMPILE_BASE/'attempt-v1/result.json','compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json',
        'saved-initializer-replay':BASE/'concurrent_halo_initializer_replay_v1/result-v1.json','parent-runtime-deriver':PARENT})
    for n in HOST_PINS:qp['host-'+n]=HERE/n
    qp.update({'v3-derivation':HERE/'derive.py','v3-regression':HERE/'test_stdlib.py',
        'v3-tests':HERE/'stdlib-tests-v1/result.json','prior-failure-receipt':FAILED/'runtime-v1/retrieved/retrieval-manifest.json',
        'prior-failure-ACK':FAILED/'acknowledgement-v1/result.json','prior-failure-operation':FAILED/'runtime-v1/retrieved/operation.json',
        'prior-failure-verifier':FAILED/'acknowledge_once.py'})
    t=read(qp['v3-tests']);need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Passed v3 stdlib and transport integration')
    m=parent()
    for n in m.TEMPLATE_PINS:qp['template-'+n]=m.TEMPLATE/n
    for n in m.DETACHED_PINS:qp['detached-'+n]=m.DETACHED/n
    for n in ('tests-v2/result.json','admission-tests-v1/result.json','outer-tests-v1/result.json'):
        t=read(qp[n]);need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Passing bounded tests '+n)
    qualified={n:dict(path=str(p.resolve()),identity=item(p.read_bytes())) for n,p in qp.items()}
    OUT.mkdir()
    for n,raw in out.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):ps[n]=OUT/n
    result=dict(status='PASS_LOCAL_SMALL_HALO_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=admission.RECEIPT_SHA,compile_admission=admission_proof,
        outputs={n:item(v) for n,v in out.items()},closed_prior_failure=failed,local_qualification=qualified,provenance=proof,bounds=BOUNDS,
        package_sources={n:dict(path=str(p.resolve()),identity=item(files[n])) for n,p in ps.items()},network_connections=0,runtime_sessions=0,automatic_retry=False)
    write(OUT/'preparation.json',result);return result
if __name__=='__main__':print(json.dumps(prepare(),indent=2))
