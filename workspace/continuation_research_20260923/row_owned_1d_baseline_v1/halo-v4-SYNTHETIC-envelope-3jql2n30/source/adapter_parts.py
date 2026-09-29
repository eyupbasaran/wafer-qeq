"""Small reviewed replacement bodies for the deferred successful-compile runtime."""
COMPILE_GATE='''def compile_gate(receipt):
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
    admission.REPLAY_SHA=item((json.dumps(wrapper,indent=2,allow_nan=False)+'\\n').encode())['sha256']
    return dict(receipt_sha256=receipt,job=c.COMPILE_JOB,namespace=c.COMPILE_NAMESPACE,original_status=c.COMPILE_STATUS,
        original_returncode=0,all_results_acknowledged=True,format_failure_exception_used=False,initializer_objects=72)
'''
VALIDATE='''def validate_provenance(files):
    need(PINS['geometry']==[4,3] and PINS['sequence']==[[1,1],[2,2],[3,1]],'Fixed three-entry transport')
    raw=files['provenance/retrieval-manifest.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compiler receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile required')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 13<=len(actual)<128,'Closed actual build')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed oracle-free package')
    for name,pin in extras.items():need(item(files[name])==pin,'Exact package '+name)
    for name,source in PINS['compile_records'].items():need(item(files[name])==receipt['files'][source],'Authenticated compiler record '+source)
    op=json.loads(files['provenance/operation.json']);candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['provenance/operation.json'])['sha256']==PINS['original_operation_sha256'] and op['status']=='PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT'
        and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'One genuinely successful compiler')
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256'] and candidate['parameters']==PARAMS
        and len(candidate['sources'])==16 and {n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'Exact corrected source')
    memory=json.loads(files['provenance/memory.json']);need(memory['stored_compute_images']==12 and memory['max_low_memory_end']==PINS['static_memory_end']<=48128,'All12 static reserve')
    raw=files['initializer-replay.json'];need(item(raw)['sha256']==PINS['initializer_replay_sha256'],'Exact initializer snapshot')
    initialized=json.loads(raw);need(initialized==dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        compile_ack_sha256=PINS['compile_ack_sha256'],initializer_proof=json.loads(files['provenance/initialized-memory.json'])),'Successful compiler initializer join')
    need(item(files['process_support.py'])['sha256']==PINS['fatal_supervisor_sha256'],'Explicit new scoped fatal supervisor')
    return dict(candidate_manifest_sha256=PINS['candidate_sha256'],compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        original_compile_status=op['status'],original_compile_returncode=0,initializer_replay_sha256=PINS['initializer_replay_sha256'],
        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],matrix_present=False,solver_qualified=False)
'''
PREPARE='''def prepare(receipt):
    need(not OUT.exists(),'Fresh runtime v4 controls only')
    compile_gate(receipt)
    wrapper=dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=receipt,compile_ack_sha256=admission.ACK_SHA,
        initializer_proof=read(COMPILED/'initialized-memory.json'))
    raw=(json.dumps(wrapper,indent=2,allow_nan=False)+'\\n').encode();need(item(raw)['sha256']==admission.REPLAY_SHA,'Exact prospective initializer bytes')
    proof_path=HERE/'initializer-replay.json'
    if proof_path.exists():need(proof_path.read_bytes()==raw,'Never overwrite another compiler proof')
    else:
        with proof_path.open('xb') as f:f.write(raw)
    out,ps,files,proof,admission_proof=prospective()
    qp={n:HERE/n for n in ('derive.py','adapter_parts.py','prepare_outer.py','finalize_outer.py','compile_admission.py','contract.py','driver.py',
        'elf_metadata.py','check_session.py','PROTOCOL.md','test_runtime.py','test_control.py','tests-v1/result.json','control-tests-v1/result.json')}
    qp.update({'actual-compile-result':COMPILE_BASE/'attempt-v1/result.json','actual-compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json',
        'actual-initializers':COMPILED/'initialized-memory.json','parent-runtime-deriver':PARENT,'new-fatal-supervisor':FATAL,
        'new-fatal-tests':FATAL.parent/'tests-v2/result.json','input-manifest':INPUTS/'manifest.json','initializer-snapshot':proof_path})
    for key in ('tests-v1/result.json','control-tests-v1/result.json','new-fatal-tests'):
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
'''
