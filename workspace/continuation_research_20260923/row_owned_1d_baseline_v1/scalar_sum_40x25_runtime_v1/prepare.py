"""One deferred scalar SUM runtime; source construction never starts the SDK."""
import argparse,ast,difflib,hashlib,importlib.util,json,re,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OUT=BASE/'scalar_sum_40x25_runtime_control_v1'
CANDIDATE=BASE/'scalar_sum_40x25_v1/candidate-v2'
CANDIDATE_SHA='5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59'
COMPILE_BASE=BASE/'scalar_sum_40x25_compile_v2'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-scalar-sum40x25-compile-v2-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v2'
COMPILE_STATUS='PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK'
JOB='qeq-scalar-sum40x25-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-scalar-sum40x25-20260923-runtime-v1'
SCHEMA='scalar-sum40x25-runtime-v1'
STATUS='PASS_40X25_SCALAR_SUM_READBACK_ONLY'
TEMPLATE=BASE/'runtime_control_v1'
TEMPLATE_PINS={'remote_once.py':'bd14cfed4e645e1d9cf1356ec6715f2415404e17584187c1f73d49a04dffb8d4',
 'launch_once.py':'a9e8537c3674a1e4315496def58b37263e2995c04127227932beb3a6042e5d57',
 'acknowledge_once.py':'af8a1950d336e13c53f762e6ea4a7b7e6608fb23aaf20c560f4f85ed52a5c1c8',
 'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'}
DETACHED=BASE/'strict_full_progress_runtime_v1'
DETACHED_PINS={'detached.py':'91355805dbf231cbc221bd55dc132dd6a86e7579acaa7f8d8de55067a75316c4',
 'lifecycle.py':'eaeddf2f42114361576e8047b2938db92971a22a3ef7d135b34df34f8d054141',
 'collector.py':'01e9ec97adf7846aed9ba5ac029a35cbcae346f85ad9d27f6f78ddd8cfe273b9'}
RECORDS={'provenance/operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
 'provenance/memory.json':'memory.json','elf_gate.py':'elf_gate.py','candidate-manifest.json':'candidate-manifest.json'}
PARAMS=dict(pcols=40,prows=25)
BOUNDS=dict(runtime_seconds=1800,runner_seconds=1980,outer_seconds=2040,transport_seconds=2280,
 hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
COUNTERS=dict(constructors=1,loads=1,runs=1,h2d=1,starts=1,d2h=13,stops=1)

def need(v,label):
    if not bool(v):raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def pin(path,expected):
    raw=Path(path).read_bytes();need(item(raw)['sha256']==expected,'Pinned source '+str(path));return raw
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'One source anchor '+a[:80]);return s.replace(a,b,1)
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def replace_fn(s,name,new):return once(s,function(s,name),new.rstrip())
def assignment(s,name,value):
    a=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(a)==1,'One assignment '+name);n=a[0];lines=s.splitlines(True)
    return ''.join(lines[:n.lineno-1])+name+'='+repr(value)+'\n'+''.join(lines[n.end_lineno:])
def sha_arg(value):need(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None,'Explicit actual receipt SHA')

def host():
    manifest=read(CANDIDATE/'manifest.json');pin(CANDIDATE/'manifest.json',CANDIDATE_SHA)
    for n,w in manifest['host_files'].items():need(item((CANDIDATE/n).read_bytes())==w,'Frozen benchmark host '+n)
    c=load(CANDIDATE/'contract.py','contract');d=load(CANDIDATE/'driver.py','scalar_benchmark_driver')
    return c,d

def compile_gate(receipt):
    sha_arg(receipt)
    preparation=read(COMPILE_BASE/'preparation.json')
    need(item((COMPILE_BASE/'control.py').read_bytes())==preparation['control'],'Frozen compiler controller')
    # These local source qualifications are checked again before the next native operation.
    deriv=load(COMPILE_BASE/'derive.py','scalar_compile_admission_deriver')
    for n,path in deriv.qualification_paths().items():need(item(path.read_bytes())==preparation['local_qualification'][n],'Frozen compile qualification '+n)
    control=load(COMPILE_BASE/'control.py','scalar_compiler_gate')
    result=read(COMPILE_BASE/'attempt-v1/result.json');ack=read(COMPILE_BASE/'acknowledgement-v1/result.json')
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['operation_returncode']==0 and result['receipt_sha256']==receipt,'Successful complete compile retrieval')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=COMPILE_JOB,receipt_sha256=receipt,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,acknowledged_operation_status=COMPILE_STATUS,acknowledged_operation_returncode=0,
        acknowledged_runtime_sessions=0,scientific_success_required=False)
    for n,w in expected.items():need(type(ack.get(n)) is type(w) and ack[n]==w,'Exact compile ACK '+n)
    need(ack['live_compiler_linker_container_simulator']==[],'No unresolved compute')
    intended=read(COMPILE_BASE/'attempt-v1/intent.json')['manifest']
    need(intended['remote_namespace']==COMPILE_NAMESPACE and intended['candidate_manifest_sha256']==CANDIDATE_SHA,'Compile namespace/candidate')
    proof=control.t.verify_return(COMPILED,intended,COMPILE_JOB,dict(job=COMPILE_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation']['status']==COMPILE_STATUS,'Actual successful compiler custody')
    retained=read(COMPILED/'.transport/launch-intent.json')
    scope={'dict':dict,'json':json};exec(function((COMPILE_BASE/'lifecycle.py').read_text(),'expected_launch_intent'),scope)
    need(retained==scope['expected_launch_intent'](control,intended,(COMPILE_BASE/'attempt-v1/package.tar.gz').read_bytes()),'Compile detached launch-to-receipt binding')
    c,d=host();driver_proof=d.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',CANDIDATE_SHA,COMPILED/'retrieval-manifest.json',receipt)
    return dict(receipt_sha256=receipt,job=COMPILE_JOB,namespace=COMPILE_NAMESPACE,
        compile_status=COMPILE_STATUS,driver_proof=driver_proof,all_results_acknowledged=True)

VALIDATE='''def validate_provenance(files):
    need(PINS['geometry']==[40,25] and PINS['body_collectives']==12 and PINS['total_collectives']==37,'Fixed SUM experiment')
    raw=files['provenance/compile-receipt.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compile receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful exact compile')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')}
    actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 2<=len(actual)<5000,'Closed complete compiled build allowing shared images')
    need(not any(n.startswith(('build/generated/','build/sim')) for n in actual),'No prior simulator materialization')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed runtime package')
    for n,w in extras.items():need(item(files[n])==w,'Exact nonbuild input '+n)
    for n,source in PINS['compile_records'].items():need(item(files[n])==receipt['files'][source],'Authenticated compile evidence '+source)
    op=json.loads(files['provenance/operation.json']);status=json.loads(files['provenance/compile-status.json']);memory=json.loads(files['provenance/memory.json'])
    need(op['status']=='PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK' and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
        and op['scientific_entrypoints']==op['matrix_operations']==0 and 1<=op['stored_compute_images']<=1000,'Sole scalar benchmark compiler')
    need(status['known_terminated'] is True and status['status']=='PASS_COMMAND' and type(status['returncode']) is int and status['returncode']==0
        and status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),'Clean compiler custody')
    need(1<=memory['stored_compute_images']<=1000 and memory['stored_compute_images']==op['stored_compute_images']
        and 0<memory['max_low_memory_end']<=48128 and memory['max_low_memory_end']==PINS['static_memory_end'],'Every stored image memory/reserve; logical coverage requires runtime readback')
    candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256']
        and candidate['schema']=='scalar-sum-40x25-source-v1' and candidate['parameters']==PARAMS,'Frozen scalar source')
    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'] and len(candidate['sources'])==4,'All scalar sources')
    for original,destination in [('driver.py','simulator_driver.py'),('contract.py','contract.py'),('native_reduce_model.py','native_reduce_model.py'),('inputs.npz','inputs.npz')]:
        need(item(files[destination])==candidate['host_files'][original],'Frozen scalar fixture/driver '+original)
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA,candidate_manifest_sha256=PINS['candidate_sha256'],
        build_files=len(built),geometry=[40,25],body_collectives=12,total_collectives=37,QEq_speedup_claimed=False)
'''
DRIVER_CHECK='''def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():need(type(value.get(n)) is type(w) and value[n]==w,'Exact scalar driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(constructors=1,loads=1,runs=1,h2d=1,starts=1,d2h=13,stops=1),'One fixed scalar session')
'''

def driver_contract():return dict(status='PASS_SUM_SESSION_READBACK_ONLY',runtime_sessions_requested=1,
    entrypoint_calls=1,matrix_uploads=0,compiler_invocations=0,automatic_retry=False,sdk_stop_returned=True,
    numerical_correctness_proven=False,QEq_speedup_claimed=False,native_execution_proven=False,
    independent_array_audit_required=True,external_receipt_and_ACK_required=True)
def driver_cli(receipt):return [v for k,x in [('build','{ROOT}/build'),('output','{ROOT}/output'),
    ('candidate','{ROOT}/candidate-manifest.json'),('candidate-sha256',CANDIDATE_SHA),
    ('compile-receipt','{ROOT}/provenance/compile-receipt.json'),('compile-receipt-sha256',receipt)] for v in ('--'+k,x)]

def sources(receipt,memory_end,pins):
    sha_arg(receipt);need(type(memory_end) is int and 0<memory_end<=48128,'Qualified actual memory end')
    out={n:pin(TEMPLATE/n,h).decode() for n,h in TEMPLATE_PINS.items()}
    s=out['remote_once.py']
    for n,v in dict(PINS=pins,NAMESPACE=NAMESPACE,JOB=JOB,PRIOR_JOB=COMPILE_JOB,COMPILE_JOB=COMPILE_JOB,COMPILE_RECEIPT_SHA=receipt,PARAMS=PARAMS,BOUNDS=BOUNDS).items():s=assignment(s,n,v)
    s=replace_fn(s,'validate_provenance',VALIDATE);s=replace_fn(s,'verify_driver_result',DRIVER_CHECK)
    s=s.replace('One complete-row 1D q55 accuracy-only product; no solver or compiler.','One fixed12-call scalar SUM benchmark; no QEq or compiler.')
    s=once(s,'start_entrypoints_max=1, H_applications_max=1, checkpoint_update=55,','start_entrypoints_max=1, H_applications_max=0, body_collectives=12, total_collectives=37,')
    s=once(s,'row-owned1d-checkpoint55-runtime-v1',SCHEMA)
    s=once(s,"manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 1","manifest['start_entrypoints_max']==1 and manifest['H_applications_max']==0 and manifest['body_collectives']==12 and manifest['total_collectives']==37")
    s=once(s,"        initializer = module(ROOT/'elf_initializers.py', 'screen_elf_initializers')\n",'')
    s=once(s,"        initialized = initializer.inspect_build(ROOT/'build', json.loads(files['initializer-manifest.json']))\n        need(initialized == json.loads(files['provenance/initialized-memory.json']), 'All matrix initializer replay')\n",'')
    s=once(s,"        support.write('preruntime-initialized-memory.json', initialized)\n",'')
    s=once(s,"        need(initializer.inspect_build(ROOT/'build', json.loads(files['initializer-manifest.json'])) == initialized,\n             'Original matrix initializer files preserved')\n",'')
    s=once(s,'PASS_ROW_OWNED1D_READBACK_ONLY',STATUS);out['remote_once.py']=s
    s=out['launch_once.py'];s=assignment(s,'PRIOR_NAMESPACE',COMPILE_NAMESPACE);s=assignment(s,'PRIOR_RECEIPT_SHA',receipt)
    s=once(s,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/compile_control_v2'","old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_compile_v2'")
    s=once(s,'time.time()+5700<deadline_epoch','time.time()+2100<deadline_epoch')
    s=once(s,'child.wait(timeout=5640)','child.wait(timeout=2040)');out['launch_once.py']=s
    s=out['acknowledge_once.py'].replace('qeq-row-owned1d-checkpoint55-runtime-v1-20260923',JOB).replace('/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1',NAMESPACE)
    out['acknowledge_once.py']=s.replace('PASS_ROW_OWNED1D_READBACK_ONLY',STATUS)
    # Same qualified disconnect implementation, only the fixed runtime bound changes.
    raw=pin(DETACHED/'detached.py',DETACHED_PINS['detached.py']).decode().replace('6840','2040')
    module=types.ModuleType('scalar_detached');module.__file__=str(DETACHED/'detached.py');exec(compile(raw,module.__file__,'exec'),module.__dict__)
    out=module.adapt_sources({n:v.encode() for n,v in out.items()})
    for n in ('lifecycle.py','collector.py'):need(item(out[n])['sha256']==DETACHED_PINS[n],'Pinned detached output '+n)
    lifecycle=out['lifecycle.py'].decode()
    for a,b in [('6600','1800'),('6780','1980'),('6840','2040'),('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA),
        ('H_applications_max=400','H_applications_max=0,body_collectives=12,total_collectives=37'),
        ('one_cold_strict_P2_progress_solve','one_fixed12call_scalar_SUM_benchmark')]:lifecycle=lifecycle.replace(a,b)
    out['lifecycle.py']=lifecycle.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out

def prepare(receipt):
    need(not OUT.exists(),'Fresh scalar runtime controls; no overwrite');admission=compile_gate(receipt)
    c,d=host();record=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    paths={n:COMPILED/n for n in record['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in RECORDS.items():need(item((COMPILED/name).read_bytes())==record['files'][name],'Exact compile record '+name);paths[target]=COMPILED/name
    for original,target in [('driver.py','simulator_driver.py'),('contract.py','contract.py'),('native_reduce_model.py','native_reduce_model.py'),('inputs.npz','inputs.npz')]:paths[target]=CANDIDATE/original
    files={n:p.read_bytes() for n,p in paths.items()}
    pins=dict(geometry=[40,25],body_collectives=12,total_collectives=37,static_memory_end=memory['max_low_memory_end'],
        candidate_sha256=CANDIDATE_SHA,compile_records=RECORDS,nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt),driver_contract=driver_contract())
    outputs=sources(receipt,memory['max_low_memory_end'],pins)
    files['process_support.py']=outputs['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    outputs=sources(receipt,memory['max_low_memory_end'],pins);files['remote_once.py']=outputs['remote_once.py']
    scope={'__name__':'local_scalar_provenance','__file__':str(OUT/'remote_once.py')};exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','scalar_runtime_elf')
    need(elf.inspect_build(COMPILED/'build',PARAMS,fabric_width=47,offset_x=4,offset_y=1)==memory,'Replay all1000 static ELF images')
    qp={n:HERE/n for n in ('prepare.py','finalize.py','test_control.py','PROTOCOL.md','tests-v2/result.json')}
    qp.update({'source-tests':BASE/'scalar_sum_40x25_v1/tests-v2/result.json','candidate-manifest':CANDIDATE/'manifest.json',
        'compile-result':COMPILE_BASE/'attempt-v1/result.json','compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json'})
    for n in TEMPLATE_PINS:qp['template-'+n]=TEMPLATE/n
    for n in DETACHED_PINS:qp['detached-'+n]=DETACHED/n
    qp.update({'qualified-detach-adapter':BASE/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detach-parent':BASE/'disconnect_safe_launch_v1/derive.py','real-disconnect-proof':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    qualified={n:dict(path=str(path.resolve()),identity=item(path.read_bytes())) for n,path in qp.items()}
    for n in ('tests-v2/result.json','source-tests'):
        v=read(qp[n]);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Bounded local tests '+n)
    OUT.mkdir()
    for n,raw in outputs.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):paths[n]=OUT/n
    diff=''.join(''.join(difflib.unified_diff((pin(TEMPLATE/n,TEMPLATE_PINS[n]).decode() if n in TEMPLATE_PINS else pin(DETACHED/n,DETACHED_PINS[n]).decode()).splitlines(True),raw.decode().splitlines(True),fromfile='parent/'+n,tofile='scalar/'+n)) for n,raw in outputs.items())
    with (OUT/'changes.diff').open('x') as f:f.write(diff)
    result=dict(status='PASS_LOCAL_SCALAR_SUM_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,compile_admission=admission,
        outputs={n:item(v) for n,v in outputs.items()},local_qualification=qualified,provenance=proof,bounds=BOUNDS,
        package_sources={n:dict(path=str(path.resolve()),identity=item(files[n])) for n,path in paths.items()},
        network_connections=0,runtime_sessions=0,automatic_retry=False,numerical_acceptance_pending=True)
    write(OUT/'preparation.json',result);return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--compile-receipt-sha256',required=True)
    print(json.dumps(prepare(parser.parse_args().compile_receipt_sha256),indent=2))
