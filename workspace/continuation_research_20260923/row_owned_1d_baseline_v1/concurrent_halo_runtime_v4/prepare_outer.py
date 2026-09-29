"""Thin detached small-halo controller; local preparation never invokes SSH or SDK."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys,types
from pathlib import Path
import contract as c
import compile_admission as admission
import driver
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OUT=BASE/'concurrent_halo_runtime_control_v4'
COMPILE_BASE=BASE/'concurrent_halo_compile_v3'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
CANDIDATE=BASE/'concurrent_halo_native_v3/review-v1'
INPUTS=HERE/'inputs-v1'
JOB='qeq-concurrent-halo12-runtime-v4-20260923'
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v4'
SCHEMA='concurrent-halo12-three-entry-runtime-v4'
STATUS='PASS_SMALL_HALO_THREE_ENTRY_READBACK_ONLY'
PARENT=BASE/'scalar_sum_40x25_runtime_v1/prepare.py'
PARENT_SHA='7f95fbe02641cf1b27dc37b91a3452661525360f258f11adc7c5d00e5eec2a0e'
BOUNDS=dict(runtime_seconds=600,runner_seconds=780,outer_seconds=840,transport_seconds=1080,
    hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
PARAMS=dict(pcols=4,prows=3)
FATAL=BASE/'runtime_fatal_fastfail_v1/process_support.py'
FATAL_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
COUNTERS=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=6,start_launch_calls=3,d2h_calls=72,stop_calls=1)
RECORDS={'provenance/operation.json':'operation.json','provenance/logs/compile.status.json':'logs/compile.status.json',
    'provenance/initialized-memory.json':'initialized-memory.json','provenance/memory.json':'memory.json','provenance/initializer-manifest.json':'initializer-manifest.json',
    'elf_gate.py':'elf_gate.py','candidate-manifest.json':'candidate-manifest.json'}
HOST_PINS={'contract.py': 'c40af86e965c4d0245bd15278479ae7b36ce6e35f44c03e94144aba76ff2a999', 'driver.py': 'fb801cd5d9fdf59fefa553773f34a17d59a2a3c3013d5b63a93373145116f77a', 'elf_metadata.py': '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d', 'prepare_inputs.py': '7b3240da4b76b09862bcb26f31ee37c2707285a79528b2805f0384eaca11c2cc', 'check_session.py': '969e31eb10c891e36c26d264c6043ef4b5da4f841e65b74fd28e441ef6410ada', 'compile_admission.py': 'ba8689f8b7516bc15f472b8525be44967741a56417bda15e34dc94835add22e7'}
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
    need(type(receipt) is str and len(receipt)==64 and all(x in '0123456789abcdef' for x in receipt),'Explicit actual compile receipt')
    prepared=read(COMPILE_BASE/'preparation.json')
    need(item((COMPILE_BASE/'control.py').read_bytes())==prepared['control'],'Frozen compiler controller')
    d=load(COMPILE_BASE/'derive.py','halo_v4_compiler_deriver')
    for n,path in d.qualification_paths().items():need(item(path.read_bytes())==prepared['local_qualification'][n],'Frozen compiler qualification '+n)
    m=parent()
    with d.bind('derive',d):
        control=load(COMPILE_BASE/'control.py','halo_v4_compiler_controller');files,prior=control.payload()
    intended=read(COMPILE_BASE/'attempt-v1/intent.json')['manifest'];delivered=read(COMPILE_BASE/'attempt-v1/result.json')
    need(delivered['status']=='PASS_COMPLETE_RETRIEVAL' and delivered['receipt_sha256']==receipt and delivered['operation_returncode']==0,'Complete successful compiler delivery')
    need(intended['files']=={n:item(v) for n,v in files.items()} and intended['predecessor']==prior,'Closed actual compiler package')
    proof=control.t.verify_return(COMPILED,intended,c.COMPILE_JOB,dict(job=c.COMPILE_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation']['status']==c.COMPILE_STATUS,'Actual PASS compiler, no exception')
    scope=dict(json=json);exec(m.function((COMPILE_BASE/'lifecycle.py').read_text(),'expected_launch_intent'),scope)
    need(read(COMPILED/'.transport/launch-intent.json')==scope['expected_launch_intent'](control,intended,(COMPILE_BASE/'attempt-v1/package.tar.gz').read_bytes()),'Exact compiler detached launch')
    ack=read(COMPILE_BASE/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=c.COMPILE_JOB,receipt_sha256=receipt,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,acknowledged_operation_status=c.COMPILE_STATUS,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for key,value in expected.items():need(type(ack.get(key)) is type(value) and ack[key]==value,'Exact successful compiler ACK '+key)
    elf=load(COMPILED/'elf_gate.py','halo_v4_all_ELF_replay');memory=elf.inspect_build(COMPILED/'build',PARAMS,fabric_width=11,offset_x=4,offset_y=1)
    need(memory==read(COMPILED/'memory.json') and memory['stored_compute_images']==12 and memory['max_low_memory_end']<=48128,'Actual all-image reserve')
    data=load(HERE/'elf_metadata.py','halo_v4_metadata_replay');initialized=data.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))
    need(initialized==read(COMPILED/'initialized-memory.json') and initialized['initialized_objects_checked']==72,'All actual compiled metadata')
    admission.RECEIPT_SHA=receipt;admission.ACK_SHA=item((COMPILE_BASE/'acknowledgement-v1/result.json').read_bytes())['sha256']
    admission.OPERATION_SHA=item((COMPILED/'operation.json').read_bytes())['sha256']
    wrapper=dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=receipt,
        compile_ack_sha256=admission.ACK_SHA,initializer_proof=initialized)
    admission.REPLAY_SHA=item((json.dumps(wrapper,indent=2,allow_nan=False)+'\n').encode())['sha256']
    return dict(receipt_sha256=receipt,job=c.COMPILE_JOB,namespace=c.COMPILE_NAMESPACE,original_status=c.COMPILE_STATUS,
        original_returncode=0,all_results_acknowledged=True,format_failure_exception_used=False,initializer_objects=72)
VALIDATE="def validate_provenance(files):\n    need(PINS['geometry']==[4,3] and PINS['sequence']==[[1,1],[2,2],[3,1]],'Fixed three-entry transport')\n    raw=files['provenance/retrieval-manifest.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compiler receipt')\n    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile required')\n    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}\n    need(actual==built and 13<=len(actual)<128,'Closed actual build')\n    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed oracle-free package')\n    for name,pin in extras.items():need(item(files[name])==pin,'Exact package '+name)\n    for name,source in PINS['compile_records'].items():need(item(files[name])==receipt['files'][source],'Authenticated compiler record '+source)\n    op=json.loads(files['provenance/operation.json']);candidate=json.loads(files['candidate-manifest.json'])\n    need(item(files['provenance/operation.json'])['sha256']==PINS['original_operation_sha256'] and op['status']=='PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT'\n        and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'One genuinely successful compiler')\n    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256'] and candidate['parameters']==PARAMS\n        and len(candidate['sources'])==16 and {n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'Exact corrected source')\n    memory=json.loads(files['provenance/memory.json']);need(memory['stored_compute_images']==12 and memory['max_low_memory_end']==PINS['static_memory_end']<=48128,'All12 static reserve')\n    raw=files['initializer-replay.json'];need(item(raw)['sha256']==PINS['initializer_replay_sha256'],'Exact initializer snapshot')\n    initialized=json.loads(raw);need(initialized==dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=COMPILE_RECEIPT_SHA,\n        compile_ack_sha256=PINS['compile_ack_sha256'],initializer_proof=json.loads(files['provenance/initialized-memory.json'])),'Successful compiler initializer join')\n    need(item(files['process_support.py'])['sha256']==PINS['fatal_supervisor_sha256'],'Explicit new scoped fatal supervisor')\n    return dict(candidate_manifest_sha256=PINS['candidate_sha256'],compile_receipt_sha256=COMPILE_RECEIPT_SHA,\n        original_compile_status=op['status'],original_compile_returncode=0,initializer_replay_sha256=PINS['initializer_replay_sha256'],\n        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],matrix_present=False,solver_qualified=False)\n"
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
    out=m.sources(admission.RECEIPT_SHA,pins['static_memory_end'],pins)
    raw=FATAL.read_bytes();need(item(raw)['sha256']==FATAL_SHA,'Pinned scoped fatal supervisor')
    out['process_support.py']=raw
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
    s=out['launch_once.py'].decode();s=m.once(s,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_compile_v2'","old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_compile_v3'")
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
    out['remote_once.py']=s.encode()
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
    pins=dict(geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],static_memory_end=read(COMPILED/'memory.json')['max_low_memory_end'],candidate_sha256=c.CANDIDATE_SHA,fatal_supervisor_sha256=FATAL_SHA,
        compile_records=RECORDS,nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},
        original_operation_sha256=admission.OPERATION_SHA,initializer_replay_sha256=admission.REPLAY_SHA,
        inputs_manifest_sha256=inputs_sha,compile_ack_sha256=admission.ACK_SHA,driver_cli=driver_cli(inputs_sha),driver_contract=driver_contract(),driver_proof=driver_proof(inputs_sha))
    out=sources(pins);files['process_support.py']=out['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    out=sources(pins);files['remote_once.py']=out['remote_once.py']
    scope=dict(__name__='prospective_halo_remote',__file__=str(OUT/'remote_once.py'));exec(compile(out['remote_once.py'],scope['__file__'],'exec'),scope);proof=scope['validate_provenance'](files)
    return out,ps,files,proof,admission_proof

def prepare(receipt):
    need(not OUT.exists(),'Fresh runtime v4 controls only')
    compile_gate(receipt)
    wrapper=dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=receipt,compile_ack_sha256=admission.ACK_SHA,
        initializer_proof=read(COMPILED/'initialized-memory.json'))
    raw=(json.dumps(wrapper,indent=2,allow_nan=False)+'\n').encode();need(item(raw)['sha256']==admission.REPLAY_SHA,'Exact prospective initializer bytes')
    proof_path=HERE/'initializer-replay.json'
    if proof_path.exists():need(proof_path.read_bytes()==raw,'Never overwrite another compiler proof')
    else:
        with proof_path.open('xb') as f:f.write(raw)
    out,ps,files,proof,admission_proof=prospective()
    qp={n:HERE/n for n in ('derive.py','adapter_parts.py','prepare_outer.py','finalize_outer.py','compile_admission.py','contract.py','driver.py',
        'elf_metadata.py','check_session.py','PROTOCOL.md','test_runtime.py','test_control.py','tests-v1/result.json','control-tests-v2/result.json')}
    qp.update({'actual-compile-result':COMPILE_BASE/'attempt-v1/result.json','actual-compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json',
        'actual-initializers':COMPILED/'initialized-memory.json','parent-runtime-deriver':PARENT,'new-fatal-supervisor':FATAL,
        'new-fatal-tests':FATAL.parent/'tests-v2/result.json','input-manifest':INPUTS/'manifest.json','initializer-snapshot':proof_path})
    for key in ('tests-v1/result.json','control-tests-v2/result.json','new-fatal-tests'):
        value=read(qp[key]);need(value['passed'] is True and value['known_terminated'] is True and value['returncode']==0 and value['failure'] is None,'Passed bounded tests '+key)
    qualified={name:dict(path=str(path.resolve()),identity=item(path.read_bytes())) for name,path in qp.items()}
    OUT.mkdir()
    for name,raw in out.items():
        with (OUT/name).open('xb') as f:f.write(raw)
    for name in ('remote_once.py','process_support.py'):ps[name]=OUT/name
    value=dict(status='PASS_LOCAL_SMALL_HALO_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,compile_admission=admission_proof,
        outputs={name:item(raw) for name,raw in out.items()},local_qualification=qualified,provenance=proof,bounds=BOUNDS,
        package_sources={name:dict(path=str(path.resolve()),identity=item(files[name])) for name,path in ps.items()},
        network_connections=0,runtime_sessions=0,automatic_retry=False,fatal_supervisor_sha256=FATAL_SHA)
    write(OUT/'preparation.json',value);return value
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--compile-receipt-sha256',required=True)
    print(json.dumps(prepare(ap.parse_args().compile_receipt_sha256),indent=2))
