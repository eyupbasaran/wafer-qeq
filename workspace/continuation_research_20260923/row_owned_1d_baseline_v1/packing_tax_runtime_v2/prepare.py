"""Deferred isolated packing runtime; actual successful compile+ACK required."""
import argparse,ast,contextlib,difflib,hashlib,importlib.util,json,re,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
OUT=BASE/'packing_tax_runtime_control_v2'
SOURCE=BASE/'packing_tax_falsifier_v1';CANDIDATE=SOURCE/'candidate-v1';FIXTURE=SOURCE/'fixture-v1'
CANDIDATE_SHA='883656d3a91b9a0f2b40d37cb25135deb69e918a0a18b47fe9d1852ea509183b'
COMPILE_BASE=BASE/'packing_tax_compile_v1';COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-packing-tax1pe-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_PACKING_TAX_ONE_PE'
JOB='qeq-packing-tax1pe-runtime-v2-20260923';NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v2'
SCHEMA='packing-tax1pe-runtime-v2';STATUS='PASS_PACKING_TAX_ONE_PE_READBACK_ONLY'
PARENT=BASE/'scalar_sum_40x25_runtime_v1/prepare.py'
PARENT_SHA='7f95fbe02641cf1b27dc37b91a3452661525360f258f11adc7c5d00e5eec2a0e'
PARAMS=dict(cases=14,capacity=1276)
BOUNDS=dict(runtime_seconds=1800,runner_seconds=1980,outer_seconds=2040,transport_seconds=2280,
    hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
RECORDS={'provenance/operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
    'provenance/memory.json':'memory.json','elf_gate.py':'elf_gate.py','candidate-manifest.json':'candidate-manifest.json'}
AUDITOR=SOURCE/'native_preview/audit_saved.py'
AUDITOR_SHA='d0b5f59eb68df429a5ed8e9ee15c4e857f53cd23c152b7254e2f079e8f47b5a8'

def need(v,label):
    if not bool(v):raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def pin(path,sha):
    raw=Path(path).read_bytes();need(item(raw)['sha256']==sha,'Pinned '+str(path));return raw
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
def sha_arg(sha):need(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha) is not None,'Explicit actual receipt SHA')
@contextlib.contextmanager
def bind(name,module):
    old=sys.modules.get(name);sys.modules[name]=module
    try:yield
    finally:
        if old is None:sys.modules.pop(name,None)
        else:sys.modules[name]=old
def parent():
    pin(PARENT,PARENT_SHA);return load(PARENT,'packing_scalar_runtime_parent')
def host():
    pin(CANDIDATE/'manifest.json',CANDIDATE_SHA);cm=read(CANDIDATE/'manifest.json')
    for name,value in cm['host_files'].items():need(item((CANDIDATE/name).read_bytes())==value,'Frozen local host '+name)
    c=load(CANDIDATE/'contract.py','contract');d=load(CANDIDATE/'driver.py','packing_driver')
    c.load_fixture(FIXTURE);return c,d

def compile_gate(receipt):
    sha_arg(receipt);prepared=read(COMPILE_BASE/'preparation.json')
    need(item((COMPILE_BASE/'control.py').read_bytes())==prepared['control'],'Frozen compiler control')
    deriver=load(COMPILE_BASE/'derive.py','packing_compiler_deriver')
    for name,path in deriver.qualification_paths().items():need(item(path.read_bytes())==prepared['local_qualification'][name],'Frozen compiler qualification '+name)
    with bind('derive',deriver):
        control=load(COMPILE_BASE/'control.py','packing_compile_gate');files,prior=control.payload()
    result=read(COMPILE_BASE/'attempt-v1/result.json');ack=read(COMPILE_BASE/'acknowledgement-v1/result.json')
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['operation_returncode']==0 and result['receipt_sha256']==receipt,'Successful closed compiler result')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=COMPILE_JOB,receipt_sha256=receipt,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        acknowledged_operation_status=COMPILE_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,scientific_success_required=False)
    for name,value in expected.items():need(type(ack.get(name)) is type(value) and ack[name]==value,'Exact compiler ACK '+name)
    need(ack['live_compiler_linker_container_simulator']==[],'No unresolved compute')
    intended=read(COMPILE_BASE/'attempt-v1/intent.json')['manifest']
    need(intended['remote_namespace']==COMPILE_NAMESPACE and intended['candidate_manifest_sha256']==CANDIDATE_SHA
        and intended['files']=={n:item(v) for n,v in files.items()} and intended['predecessor']==prior,'Exact compiler package/precedessor')
    proof=control.t.verify_return(COMPILED,intended,COMPILE_JOB,dict(job=COMPILE_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation']['status']==COMPILE_STATUS,'Successful exact source compilation')
    b=parent();scope={'dict':dict,'json':json}
    exec(b.function((COMPILE_BASE/'lifecycle.py').read_text(),'expected_launch_intent'),scope)
    need(read(COMPILED/'.transport/launch-intent.json')==scope['expected_launch_intent'](control,intended,(COMPILE_BASE/'attempt-v1/package.tar.gz').read_bytes()),'Detached compiler launch-to-receipt join')
    cm=read(CANDIDATE/'manifest.json');control.verify_sources_contract(cm)
    record=read(COMPILED/'retrieval-manifest.json')
    need({n:v for n,v in record['files'].items() if n.startswith('source/')}==cm['source_files'],'All source coefficient-free bytes')
    need(item((COMPILED/'candidate-manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Returned same candidate')
    elf=load(COMPILED/'elf_gate.py','packing_compile_all_ELFs');memory=read(COMPILED/'memory.json')
    need(elf.inspect_build(COMPILED/'build',PARAMS,fabric_width=8,offset_x=4,offset_y=1)==memory,'Actual complete one-PE/all-image ELF replay')
    need(memory['stored_compute_images']==1 and 0<memory['max_low_memory_end']<=48128,'One compute image and all-image reserve')
    return dict(receipt_sha256=receipt,job=COMPILE_JOB,namespace=COMPILE_NAMESPACE,compile_status=COMPILE_STATUS,
        candidate_manifest_sha256=CANDIDATE_SHA,all_ELFs_replayed=True,all_results_acknowledged=True,
        source_initializers_include_no_scientific_matrix=True,static_memory_end=memory['max_low_memory_end'])

VALIDATE='''def validate_provenance(files):
    need(PINS['geometry']==[1,1] and PINS['cases']==14 and PINS['entries']==350,'Fixed isolated packing experiment')
    raw=files['provenance/compile-receipt.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compiler receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful exact compiler')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 2<=len(actual)<5000 and not any(n.startswith(('build/generated/','build/sim')) for n in actual),'Closed original compiled build')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed packing runtime package')
    for n,w in extras.items():need(item(files[n])==w,'Exact nonbuild input '+n)
    need(not any('oracle' in n or 'audit' in n or 'DENSE' in n for n in files),'No expected output or local oracle remote')
    for n,source in PINS['compile_records'].items():need(item(files[n])==receipt['files'][source],'Authenticated compile evidence '+source)
    op=json.loads(files['provenance/operation.json']);status=json.loads(files['provenance/compile-status.json']);memory=json.loads(files['provenance/memory.json'])
    need(op['status']=='PASS_COMPILED_PACKING_TAX_ONE_PE' and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
        and op['scientific_entrypoints']==op['matrix_operations']==0 and op['stored_compute_images']==1,'Sole one-PE source compiler')
    need(status['known_terminated'] is True and status['status']=='PASS_COMMAND' and type(status['returncode']) is int and status['returncode']==0
        and status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),'Clean compiler custody')
    need(memory['stored_compute_images']==1 and 0<memory['max_low_memory_end']<=48128 and memory['max_low_memory_end']==PINS['static_memory_end'],'One PE/all-image memory gate')
    candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256']
        and candidate['schema']=='packing-tax-microkernel-source-v1' and candidate['params']==PARAMS,'Frozen one-PE source')
    need({n:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['source_files']
        and set(candidate['source_files'])=={'source/kernel.csl','source/layout.csl'},'Exact two CSL sources')
    for a,b in [('driver.py','simulator_driver.py'),('contract.py','contract.py')]:need(item(files[b])==candidate['host_files'][a],'Frozen host driver '+a)
    fixture=json.loads(files['fixture/manifest.json'])
    need(item(files['fixture/manifest.json'])['sha256']==candidate['fixture']['manifest_sha256']
        and item(files['fixture/inputs.npz'])['sha256']==candidate['fixture']['input_archive_sha256']
        and item(files['fixture/inputs.npz'])==fixture['input_archive'],'Exact input-only archive')
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA,candidate_manifest_sha256=PINS['candidate_sha256'],
        build_files=len(built),geometry=[1,1],cases=14,entries=350,scientific_products=0,NoC_measured=False)
'''
DRIVER_CHECK='''def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():need(type(value.get(n)) is type(w) and value[n]==w,'Exact packing driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
'''
def driver_contract():return dict(status='PASS_PACKING_TAX_SESSION_PROTOCOL_ONLY',completed_calls=350,completed_cases=14,
    sdk_stop_returned=True,fixture_sha256='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040',
    input_sha256='e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179',
    complete_expected_word_audit=False,NoC_measured=False,performance_qualified=False)
def driver_cli(receipt):return ['--build','{ROOT}/build','--fixture','{ROOT}/fixture','--output','{ROOT}/output']

def sources(receipt,memory_end,pins):
    b=parent()
    for name in ('OUT','CANDIDATE','CANDIDATE_SHA','COMPILE_BASE','COMPILED','COMPILE_JOB','COMPILE_NAMESPACE','COMPILE_STATUS','JOB','NAMESPACE','SCHEMA','STATUS','PARAMS','BOUNDS','VALIDATE','DRIVER_CHECK'):
        setattr(b,name,globals()[name])
    b.driver_cli=driver_cli;b.driver_contract=driver_contract
    fn=b.function(PARENT.read_text(),'sources')
    exec(compile(fn,str(PARENT)+'#packing-adapter','exec'),b.__dict__)
    made=b.sources(receipt,memory_end,pins)
    r=made['remote_once.py'].decode()
    r=b.once(r,'start_entrypoints_max=1, H_applications_max=0, body_collectives=12, total_collectives=37,',
        'start_entrypoints_max=350, H_applications_max=0, cases=14,')
    r=b.once(r,"manifest['start_entrypoints_max']==1 and manifest['H_applications_max']==0 and manifest['body_collectives']==12 and manifest['total_collectives']==37",
        "manifest['start_entrypoints_max']==350 and manifest['H_applications_max']==0 and manifest['cases']==14")
    r=b.once(r,'performance_claimed=False, geometry=[40,25]','performance_claimed=False, geometry=[1,1]')
    r=b.once(r,'fabric_width=47, offset_x=4, offset_y=1','fabric_width=8, offset_x=4, offset_y=1')
    r=r.replace('One fixed12-call scalar SUM benchmark; no QEq or compiler.','One session/350 fixed packing entries; no NoC, product or compiler.')
    made['remote_once.py']=r.encode()
    launch=made['launch_once.py'].decode();launch=b.once(launch,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_compile_v2'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_compile_v1'")
    made['launch_once.py']=launch.encode()
    life=made['lifecycle.py'].decode();life=b.once(life,'start_entrypoints_max=1,H_applications_max=0,body_collectives=12,total_collectives=37',
        'start_entrypoints_max=350,H_applications_max=0,cases=14')
    life=life.replace('one_fixed12call_scalar_SUM_benchmark','one_isolated350entry_packing_microkernel')
    made['lifecycle.py']=life.encode()
    import predecessor
    launch=made['launch_once.py'].decode()
    launch=b.assignment(launch,'PRIOR_NAMESPACE',predecessor.NAMESPACE)
    launch=b.assignment(launch,'PRIOR_RECEIPT_SHA',predecessor.RECEIPT)
    launch=b.once(launch,b.function(launch,'prior'),PRIOR_FUNCTION.strip())
    made['launch_once.py']=launch.encode()
    remote=made['remote_once.py'].decode()
    remote=b.assignment(remote,'PRIOR_JOB',predecessor.JOB)
    made['remote_once.py']=remote.encode()
    for name,raw in made.items():compile(raw,name,'exec')
    return made

PRIOR_FUNCTION="def prior():\n    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))\n    for name,pin in preparation['outputs'].items():\n        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen runtime helper: '+name)\n    for name,source in preparation['local_qualification'].items():\n        t.need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],'Frozen qualification: '+name)\n    source=preparation['local_qualification']['timeout-predecessor']['path']\n    proof=module(Path(source),'packing_v2_closed_predecessor').verify()\n    t.need(proof==dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA),'Exact prior timeout receipt')\n    return proof\n"

def qualification_paths():
    b=parent();cm=read(CANDIDATE/'manifest.json')
    paths={n:HERE/n for n in ('prepare.py','finalize.py','derive.py','test_control.py','PROTOCOL.md','tests-v1/result.json')}
    paths.update({'candidate-manifest':CANDIDATE/'manifest.json','candidate-native-tests':SOURCE/'native-tests-v2/result.json',
        'independent-packing-admission':SOURCE/'INDEPENDENT_MICROKERNEL_ADMISSION.md','local-raw-auditor':AUDITOR,
        'local-oracle':FIXTURE/'oracle-local-only.npz','parent-prepare':PARENT,
        'compile-result':COMPILE_BASE/'attempt-v1/result.json','compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json'})
    for name in b.TEMPLATE_PINS:paths['template-'+name]=b.TEMPLATE/name
    for name in b.DETACHED_PINS:paths['detached-'+name]=b.DETACHED/name
    for name,value in cm['qualification'].items():
        path=SOURCE/name;need(item(path.read_bytes())==value,'Exact candidate qualification '+name);paths['candidate-'+name]=path
    paths.update({'qualified-detach-adapter':BASE/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detach-parent':BASE/'disconnect_safe_launch_v1/derive.py','real-disconnect-proof':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    paths['timeout-predecessor']=HERE/'predecessor.py'
    paths['v1-integration-source']=BASE/'packing_tax_runtime_v1/test_integration.py'
    pin(AUDITOR,AUDITOR_SHA)
    pin(SOURCE/'INDEPENDENT_MICROKERNEL_ADMISSION.md','4e0b13f0c2d370464db6888c70c014520d7de484d83386fa180d6fe003ae7087')
    return paths

def prepare(receipt):
    need(not OUT.exists(),'Fresh packing runtime controls; no overwrite');admission=compile_gate(receipt);host()
    import predecessor
    predecessor.verify()
    record=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    paths={n:COMPILED/n for n in record['files'] if n.startswith('build/')};paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in RECORDS.items():need(item((COMPILED/name).read_bytes())==record['files'][name],'Exact compile record '+name);paths[target]=COMPILED/name
    paths.update({'simulator_driver.py':CANDIDATE/'driver.py','contract.py':CANDIDATE/'contract.py',
        'fixture/manifest.json':FIXTURE/'manifest.json','fixture/inputs.npz':FIXTURE/'inputs.npz'})
    files={n:path.read_bytes() for n,path in paths.items()}
    pins=dict(geometry=[1,1],cases=14,entries=350,static_memory_end=memory['max_low_memory_end'],candidate_sha256=CANDIDATE_SHA,
        compile_records=RECORDS,nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},driver_cli=driver_cli(receipt),driver_contract=driver_contract())
    outputs=sources(receipt,memory['max_low_memory_end'],pins)
    files['process_support.py']=outputs['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    outputs=sources(receipt,memory['max_low_memory_end'],pins);files['remote_once.py']=outputs['remote_once.py']
    scope={'__name__':'packing_local_provenance','__file__':str(OUT/'remote_once.py')};exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    proof=scope['validate_provenance'](files)
    launch_tree=ast.parse(outputs['launch_once.py'])
    launch_contract=ast.literal_eval(next(n.value for n in launch_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TRANSPORT_CONTRACT' for t in n.targets)))
    need(launch_contract==scope['DETACHED_CONTRACT'] and launch_contract['outer_seconds']==BOUNDS['outer_seconds'],'Exact lifecycle/remote source-bound detached contract')
    qp=qualification_paths()
    qualification={n:dict(path=str(path.resolve()),identity=item(path.read_bytes())) for n,path in qp.items()}
    for name in ('tests-v1/result.json','candidate-native-tests'):
        value=read(qp[name]);need(value['passed'] is True and value['known_terminated'] is True and value['returncode']==0 and value['failure'] is None,'Bounded source/tests '+name)
    OUT.mkdir()
    for name,raw in outputs.items():
        with (OUT/name).open('xb') as f:f.write(raw)
    for name in ('remote_once.py','process_support.py'):paths[name]=OUT/name
    b=parent();diff=''.join(''.join(difflib.unified_diff((b.pin(b.TEMPLATE/n,b.TEMPLATE_PINS[n]).decode() if n in b.TEMPLATE_PINS else b.pin(b.DETACHED/n,b.DETACHED_PINS[n]).decode()).splitlines(True),raw.decode().splitlines(True),fromfile='parent/'+n,tofile='packing/'+n)) for n,raw in outputs.items())
    with (OUT/'changes.diff').open('x') as f:f.write(diff)
    result=dict(status='PASS_LOCAL_PACKING_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,compile_admission=admission,
        outputs={n:item(v) for n,v in outputs.items()},local_qualification=qualification,provenance=proof,bounds=BOUNDS,
        package_sources={n:dict(path=str(path.resolve()),identity=item(files[n])) for n,path in paths.items()},
        network_connections=0,runtime_sessions=0,automatic_retry=False,word_audit_pending=True,NoC_measured=False,
        manual_fresh_operation_after_timeout=True,prior_timeout_receipt=predecessor.RECEIPT)
    write(OUT/'preparation.json',result);return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--compile-receipt-sha256',required=True)
    print(json.dumps(prepare(ap.parse_args().compile_receipt_sha256),indent=2))
