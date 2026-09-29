"""Minimal compile-only scalar SUM derivative; source generation is not launch."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'selective_exact_full_compile_v1'
DETACHED=HERE.parent/'strict_full_progress_compile_v1'
CANDIDATE=HERE.parent/'scalar_sum_40x25_v1'
CANDIDATE_SHA='e5287285eb0735769d05f2a17017f7c24896f8adcc32a56ab5e93366958610ca'
JOB='qeq-scalar-sum40x25-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v1'
STATUS='PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK'
PRIOR_JOB='qeq-row-owned1d-strict-full-progress-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1'
PRIOR=HERE.parent/'strict_full_progress_runtime_control_v1'
PINS={'control.py':'4fc98d7903ac2e88d3327f9c5cb2d60ff905feb4188b93e9346bb0dab0255615',
      'remote.py':'99f893f494160a6ef76ed2722d8745878fbac6c099163c9865b3ea18847e08f6'}
DETACHED_PINS={'lifecycle.py':'ebc13124ca5bd2b81dcbcd40dec52cf16b057df8220c0b6aa099f8c5022a06ac',
               'collector.py':'c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a',
               'control.py':'dd1d2c4631905d9deb1fe6200d7c24f8fcdfc062dee40cb636a675564bc37770'}
ADAPTER=HERE.parent/'disconnect_qualification_2200_v1/adapter.py'
ADAPTER_SHA='8c5fc261312358a89ce944397843243fa0ee246ed59ba4fd4830bb5d34b9e7e6'

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def readpin(path,pin):
    raw=Path(path).read_bytes();need(ident(raw)['sha256']==pin,'Pinned source '+str(path));return raw
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'Unique source anchor '+a[:90]);return s.replace(a,b,1)
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def replace_fn(s,name,new):return once(s,function(s,name),new.rstrip())
def assignment(s,name,value):
    nodes=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(nodes)==1,'One assignment '+name);n=nodes[0];lines=s.splitlines(True)
    return ''.join(lines[:n.lineno-1])+name+'='+repr(value)+'\n'+''.join(lines[n.end_lineno:])
def adapter():
    readpin(ADAPTER,ADAPTER_SHA)
    proof=json.loads(readpin(HERE.parent/'disconnect_qualification_2200_v1/capture-v1/result.json',
        '0e7302fe194f2654b965c535273e19a5e06b8581faa8c142aea2b7d00c8718e3'))
    need(proof['status']=='PASS_REAL_SSH_DISCONNECT_LINUX_TOY','Qualified real SSH disconnect')
    return load(ADAPTER,'scalar_detached_adapter').module()

def predecessor(receipt):
    need(isinstance(receipt,str) and len(receipt)==64 and all(v in '0123456789abcdef' for v in receipt),'Explicit actual preceding runtime receipt')
    prepared=json.loads((PRIOR/'preparation.json').read_text())
    for name,pin in prepared['outputs'].items():need(ident((PRIOR/name).read_bytes())==pin,'Frozen predecessor control '+name)
    for row in prepared['local_qualification'].values():need(ident(Path(row['path']).read_bytes())==row['identity'],'Frozen predecessor qualification')
    files={name:(PRIOR/path).read_bytes() for name,path in dict(result='runtime-v1/result.json',
        ack='acknowledgement-v1/result.json',intent='runtime-v1/intent.json',receipt='runtime-v1/retrieved/retrieval-manifest.json').items()}
    value={name:json.loads(raw) for name,raw in files.items()};result,ack=value['result'],value['ack']
    need(ident(files['receipt'])['sha256']==receipt and result['status']=='PASS_COMPLETE_RETRIEVAL'
        and result['receipt_sha256']==receipt and result['detached_launch_receipt_join_verified'] is True,
        'Actual complete detached predecessor retrieval')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,scientific_success_required=False)
    for name,w in expected.items():need(type(ack.get(name)) is type(w) and ack[name]==w,'Exact predecessor ACK '+name)
    need(ack['live_compiler_linker_container_simulator']==[],'No acknowledged live compute')
    need(value['receipt']['job']==PRIOR_JOB and value['intent']['manifest']['remote_namespace']==PRIOR_NAMESPACE,'Exact preceding job/namespace')
    sys.path.insert(0,str(PRIOR))
    try:ackmod=load(PRIOR/'acknowledge_once.py','scalar_predecessor_ack');proof=ackmod.verify_local(receipt)
    finally:sys.path.pop(0)
    op=proof['operation'];rc=proof['operation_returncode']
    stages={'FAIL_PREFLIGHT':0,'FAIL_RUNTIME':1,'FAIL_POSTRUNTIME_CUSTODY':1,
        'PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY':1}
    need(op['status'] in stages and type(op['compile_invocations']) is int and op['compile_invocations']==0
        and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==stages[op['status']],
        'One classified resolved predecessor operation')
    need(rc==(0 if op['status'].startswith('PASS_') else 2) and ack['acknowledged_operation_status']==op['status']
        and ack['acknowledged_operation_returncode']==rc and ack['acknowledged_runtime_sessions']==op['runtime_sessions_requested'],
        'Preserved predecessor outcome, including acknowledged failure')
    need(op['automatic_retry'] is False and op['cleanup'] is False,'No hidden retry or cleanup')
    if op['runtime_sessions_requested']:
        status=json.loads((PRIOR/'runtime-v1/retrieved/logs/runtime.status.json').read_text())
        need(status['known_terminated'] is True,'Resolved SDK process group')
        if status['termination'] is not None:need(status['termination']['known_terminated'] is True,'Resolved termination attempt')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status=op['status'],
        operation_returncode=rc,files={n:ident(v) for n,v in files.items()},scientific_success_required=False)

CONTRACT='''def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='scalar-sum-40x25-source-v1' and candidate['status']=='PASS_LOCAL_SOURCE_ONLY','Frozen scalar source')
    need(candidate['parameters']==dict(pcols=40,prows=25) and len(candidate['sources'])==4,'Fixed1000PE source geometry')
    need(set(candidate['sources'])=={'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'},'Closed four-source set')
    need(candidate['sequence']==[dict(case=i,width=i//4+1,warmup=i%4==0,repeat=i%4) for i in range(12)]
        and candidate['body_collectives']==12 and candidate['total_collectives']==37,'Fixed widths/repeats/protocol')
    need(candidate['native_fit_proven'] is False and candidate['QEq_speedup_claimed'] is False,'Source-only claims')
    for name,pin in candidate['library_pins'].items():need(candidate['sources'][name]['sha256']==pin,'Exact library source pin')
'''
VERIFY='''def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],'Exact scalar source manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text());verify_sources_contract(candidate)
    for name,pin in candidate['sources'].items():need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Exact source '+name)
    return None
'''
PACKAGE='''def package_paths():
    directory=CANDIDATE/'candidate-v1';raw=t.regular_bytes(directory/'manifest.json')
    need(t.sha(raw)==CANDIDATE_SHA,'Exact scalar source candidate');cm=json.loads(raw);verify_sources_contract(cm)
    need({p.relative_to(directory/'source').as_posix() for p in (directory/'source').rglob('*') if p.is_file()}==set(cm['sources']),'Closed authored source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);p=directory/'source'/name;need(t.item(t.regular_bytes(p))==pin,'Exact source '+name);paths['source/'+name]=p
    paths.update({'candidate-manifest.json':directory/'manifest.json','remote.py':HERE/'remote.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py','elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
        'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}.items():need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    return paths
'''

def common(raw):
    s=raw.decode().replace('row-owned1d-selective-exact-full-compile-v1','scalar-sum40x25-compile-v1')
    s=s.replace('/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1',NAMESPACE)
    s=s.replace('PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER',STATUS)
    s=s.replace('72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34',CANDIDATE_SHA)
    return replace_fn(s,'verify_sources_contract',CONTRACT)

def bootstrap_source():
    text=common(readpin(BASE/'control.py',PINS['control.py']))
    fn=function(text,'bootstrap').replace("r.BOUNDS['outer_seconds']==1440","r.BOUNDS['outer_seconds']==840")
    fn=fn.replace("need(time.time()+1500<deadline_epoch,'Compile-only deadline margin')","need(time.time()+1020<deadline_epoch,'Compile-only deadline margin')")
    transport=HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
    readpin(transport,'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335')
    t=load(transport,'scalar_compile_transport')
    custody=ast.literal_eval(next(n.value for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='CUSTODY_SOURCE' for v in n.targets)))
    scope=dict(t=t,r=types.SimpleNamespace(BOUNDS={'outer_seconds':840}),changed=once,need=need,CUSTODY_SOURCE=custody)
    exec(fn,scope)
    original=once(scope['bootstrap'](),'child.wait(timeout=1440)','child.wait(timeout=840)')
    return adapter().derive_bootstrap(original,'compile',840)

def outputs():
    control=common(readpin(BASE/'control.py',PINS['control.py']))
    control=once(control,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_source_v1'",
        "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_v1'")
    control=assignment(control,'PRIOR_JOB',PRIOR_JOB);control=assignment(control,'PRIOR_NAMESPACE',PRIOR_NAMESPACE)
    control=assignment(control,'INITIALIZER_SHA',None)
    control=replace_fn(control,'prior','def prior(receipt):\n    import derive\n    return derive.predecessor(receipt)')
    control=replace_fn(control,'bootstrap','def bootstrap():\n    import derive\n    return derive.bootstrap_source()[0]')
    control=replace_fn(control,'package_paths',PACKAGE)
    control=replace_fn(control,'qualification_paths','def qualification_paths():\n    import derive\n    return derive.qualification_paths()')
    control=once(control,"('tests-v1/result.json','candidate-source-tests','candidate-inner-tests')","('tests-v1/result.json','candidate-source-tests')")
    control=control.replace('initializer_manifest_sha256=INITIALIZER_SHA,predecessor=predecessor','predecessor=predecessor')
    control=replace_fn(control,'launch','def launch():\n    import lifecycle\n    return lifecycle.launch(sys.modules[__name__])')
    # Reuse the existing detached command front end exactly.
    parent_control=readpin(DETACHED/'control.py',DETACHED_PINS['control.py']).decode()
    control=control[:control.index("if __name__=='__main__':")]+parent_control[parent_control.index("if __name__=='__main__':"):]
    remote=common(readpin(BASE/'remote.py',PINS['remote.py']))
    remote=assignment(remote,'PARAMS',dict(pcols=40,prows=25))
    remote=assignment(remote,'BOUNDS',dict(compile_seconds=600,runner_seconds=780,outer_seconds=840,transport_seconds=1200,deadline_seconds=1500,trace_limit_bytes=1048576,hostlog_limit_bytes=16*1048576))
    remote=replace_fn(remote,'verify_sources',VERIFY)
    remote=once(remote,"        data=load(ROOT/'elf_initializers.py','compile_initializer_gate')\n        data.verify_manifest(initializer)\n",'')
    remote=once(remote,"        result['status']='FAIL_INITIALIZERS'\n        initializers=data.inspect_build(ROOT/'build',initializer)\n        support.write('initialized-memory.json',initializers)\n",'')
    remote=once(remote,"scientific_entrypoints=0,input_arrays_sha256='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',","scientific_entrypoints=0,matrix_operations=0,")
    remote=once(remote,"            matrix_initializer_status=initializers['status'],runtime_placement_verified=False,\n            resident_static_fit_proven=True,full_solver_accepted=False,static_reserve_bytes=1024)",
        "            runtime_placement_verified=False,operator_static_fit_proven=True,\n            full_solver_accepted=False,static_reserve_bytes=1024)")
    remote=adapter().derive_remote(remote,bootstrap_source()[1])
    lifecycle=readpin(DETACHED/'lifecycle.py',DETACHED_PINS['lifecycle.py']).decode()
    lifecycle=lifecycle.replace('row-owned1d-strict-full-progress-compile-v1','scalar-sum40x25-compile-v1').replace('time.time()+1440+180','time.time()+840+180')
    lifecycle=once(lifecycle,'        initializer_manifest_sha256=c.INITIALIZER_SHA,predecessor=predecessor,transport_contract=transport,','        predecessor=predecessor,transport_contract=transport,')
    lifecycle=once(lifecycle,"        prior_preserved=predecessor['preserved_remote_files'],deadline_epoch=manifest['deadline_epoch'],","        deadline_epoch=manifest['deadline_epoch'],")
    made={'control.py':control.encode(),'remote.py':remote.encode(),'lifecycle.py':lifecycle.encode(),
          'collector.py':readpin(DETACHED/'collector.py',DETACHED_PINS['collector.py'])}
    for n,raw in made.items():compile(raw,n,'exec')
    return made

def qualification_paths():
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md','lifecycle.py','collector.py')}|{
        'candidate-source-tests':CANDIDATE/'tests-v2/result.json','candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'candidate-generator':CANDIDATE/'prepare.py','candidate-tests':CANDIDATE/'test_control.py',
        'qualified-detach-adapter':ADAPTER,'qualified-detach-parent':HERE.parent/'disconnect_safe_launch_v1/derive.py',
        'real-disconnect-test':HERE.parent/'disconnect_qualification_2200_v1/capture-v1/result.json'}

def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','changes.diff')),'Exclusive new source controls')
    need(ident((CANDIDATE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen scalar candidate')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff((BASE/n).read_text().splitlines(True) if n in PINS else (DETACHED/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='parent/'+n,tofile='scalar/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,outputs={n:ident(v) for n,v in made.items()},compiler_calls=0,network_connections=0),f,indent=2)

if __name__=='__main__':generate()
