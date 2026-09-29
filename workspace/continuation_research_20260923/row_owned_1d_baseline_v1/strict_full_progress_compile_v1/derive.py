"""Additive compile-only derivation with qualified detached transport; no launch."""
import argparse, ast, difflib, hashlib, importlib.util, json, sys, types
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'selective_exact_full_compile_v1'
CANDIDATE=HERE.parent/'strict_full_progress_source_v1'
TOY=HERE.parent/'disconnect_qualification_2200_v1'
CLOSURE=HERE.parent/'failure_closure_v1'
CANDIDATE_SHA='2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
KERNEL=dict(bytes=47266,sha256='e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f')
DIAGNOSTIC_SHA='8b3cdacdfc8c74a00ead6818f9df39a768f4eb7295da60a1cf5a6298c0d4f01d'
CLOSURE_SHA='c650be55c6d4d35169b38179c192b1f76b54479cee57f15687c9bac922f14762'
TOY_SHA='0e7302fe194f2654b965c535273e19a5e06b8581faa8c142aea2b7d00c8718e3'
JOB='qeq-row-owned1d-strict-full-progress-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-compile-v1'
STATUS='PASS_COMPILED_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_SOLVER'
PRIOR_JOB='qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
PINS={'control.py':'4fc98d7903ac2e88d3327f9c5cb2d60ff905feb4188b93e9346bb0dab0255615',
      'remote.py':'99f893f494160a6ef76ed2722d8745878fbac6c099163c9865b3ea18847e08f6',
      'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
      'test_initializers.py':'51e4546c9960b2de73eca9b9255010e8545ce9910a8fddab8aaa7b3dfec6ada6'}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=16*1024**2,'Bounded regular source/evidence')
    return path.read_bytes()
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def original(name):
    raw=read(BASE/name);need(item(raw)['sha256']==PINS[name],'Pinned original compile '+name);return raw
def once(s,old,new):need(s.count(old)==1,'Exact source anchor '+old[:80]);return s.replace(old,new,1)
def function(s,name):
    n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(s,n)
def replace_function(s,name,new):return once(s,function(s,name),new.rstrip())

def adapter():
    need(item(read(TOY/'adapter.py'))['sha256']=='8c5fc261312358a89ce944397843243fa0ee246ed59ba4fd4830bb5d34b9e7e6','Qualified deadline adapter')
    return load(TOY/'adapter.py','compile_detach_deadline').module()

def predecessor(receipt=DIAGNOSTIC_SHA):
    need(receipt==DIAGNOSTIC_SHA,'Actual diagnostic predecessor; never native canonical receipt')
    need(item(read(CLOSURE/'close_failure.py'))['sha256']=='323974658acbf18efd65cd08b30156357dfa319d08de0f7c83d5a050d3df40a6','Reviewed closure verifier')
    closed=read(CLOSURE/'capture-v1/result.json');need(item(closed)['sha256']==CLOSURE_SHA,'Actual successful failure closure')
    m=load(CLOSURE/'close_failure.py','strict_progress_failure_custody')
    command,diagnostic,proof=m.admit(receipt);m.verify_answer(json.loads(closed),receipt)
    toy_raw=read(TOY/'capture-v1/result.json');need(item(toy_raw)['sha256']==TOY_SHA,'Actual real SSH disconnect qualification')
    toy=json.loads(toy_raw)
    need(toy['status']=='PASS_REAL_SSH_DISCONNECT_LINUX_TOY' and toy['ssh_processes']==2
         and toy['deliberate_owned_ssh_termination'] is True and toy['launch_ssh_known_terminated'] is True
         and toy['linux_transport_qualified'] is True and toy['sdk_runtime_qualified'] is False,'Qualified Linux transport, not SDK')
    # Independently rejoin every returned toy byte using its frozen verifier.
    need(item(read(TOY/'control.py'))['sha256']=='ea42ba43f20df4c1d257bf5f916c4385038b48c36e6d57b4d43a53704ec36220','Frozen toy controller')
    sys.path.insert(0,str(TOY))
    try:tc=load(TOY/'control.py','strict_progress_toy_verifier')
    finally:sys.path.pop(0)
    plan=json.loads(read(TOY/'plan.json'))
    need(plan==tc.prospective(plan['nonce']),'Qualified toy source plan')
    # verify_delivery imports only the FILES tuple from its local remote helper.
    sys.path.insert(0,str(TOY));old_remote=sys.modules.pop('remote',None)
    try:files,answer=tc.verify_delivery(json.loads(read(TOY/'capture-v1/collect.stdout')),plan,toy['ready'])
    finally:
        sys.path.pop(0);sys.modules.pop('remote',None)
        if old_remote is not None:sys.modules['remote']=old_remote
    need(answer==toy['toy_result'],'Exact qualified toy result')
    for name,raw in files.items():need(read(TOY/'capture-v1/retrieved'/name)==raw,'All retained toy evidence')
    record=json.loads(diagnostic)
    names=('package-manifest.json','operation.json','logs/runtime.status.json','logs/runtime.owner.json')
    return dict(receipt_sha256=receipt,receipt_kind='diagnostic_failure_bundle',job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
        original_transport_status='FAIL_TRANSPORT',operation_status='FAIL_RUNTIME',operation_returncode=-9,
        guard_exit_code=120,closure=item(closed),disconnect_qualification=item(toy_raw),
        preserved_remote_files={n:record['files'][n] for n in names},all_results_delivered_and_closed=True)

def source_contract():
    text=function(original('remote.py').decode(),'verify_sources_contract')
    text=text[:text.index("    need(candidate['source_parent_manifest_sha256']")]
    text=text.replace('row-owned1d-resident-P2-selective-exact-full-source-v1','row-owned1d-strict-full-progress-source-v1')
    text+='''    need(candidate['source_parent_manifest_sha256']=='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
         and candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003,
         'Only root progress instrumentation on frozen strict solver')
    need(candidate['sources']['kernel.csl']==dict(bytes=47266,sha256='e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f')
         and set(candidate['source_parent_sources'])==set(candidate['sources'])
         and all(candidate['sources'][n]==candidate['source_parent_sources'][n] for n in candidate['sources'] if n!='kernel.csl'),
         'Exact reviewed kernel and byte-identical remaining 1003 sources')
    need(candidate['scientific_source_recovers_exact_parent_after_removing_markers'] is True
         and candidate['simulator_progress']['prefix']=='QFP R'
         and candidate['simulator_progress']['root']==[39,24]
         and candidate['simulator_progress']['maximum_normal_path_markers']==1603
         and candidate['instrumentation_timing_overhead_unmeasured'] is True,'Bounded diagnostic instrumentation only')
    need(candidate['logical_Hp_mode']==0 and candidate['logical_Hq_mode']==1
         and candidate['physical_transport_mode']==0,'Unchanged selective arithmetic')
'''
    return text

def common(raw):
    text=raw.decode().replace('row-owned1d-selective-exact-full-compile-v1','row-owned1d-strict-full-progress-compile-v1')
    text=text.replace('/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1',NAMESPACE)
    text=text.replace('PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER',STATUS)
    text=text.replace('72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34',CANDIDATE_SHA)
    return replace_function(text,'verify_sources_contract',source_contract())

def bootstrap_source():
    control=common(original('control.py'))
    code=function(control,'bootstrap')
    old="        \"old=P(prior_namespace)/'retrieval-manifest.json'\\n\"\n        \"need(old.is_file() and not old.is_symlink() and digest(old)==prior_receipt,'Preserved predecessor receipt')\")"
    new="        \"need(state['state']['jobs'][prior_job]['exit_code']==120,'Closed failed predecessor exit retained')\\n\"\n        \"old=P(prior_namespace)\\n\"\n        \"need(old.is_dir() and not old.is_symlink() and old.stat().st_uid==1000,'Preserved failed namespace')\\n\"\n        \"for name,pin in prior_preserved.items():\\n\"\n        \"    p=old/name\\n\"\n        \"    need(p.is_file() and not p.is_symlink() and p.stat().st_size==pin['bytes'] and digest(p)==pin['sha256'],'Preserved failure artifact '+name)\")"
    code=once(code,old,new)
    # Run the pure source-builder function only; no transport import side effects.
    transport=HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
    need(item(read(transport))['sha256']=='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335','Pinned bootstrap template')
    oldt=load(transport,'strict_progress_bootstrap_template')
    tree=ast.parse(control);assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='CUSTODY_SOURCE' for v in n.targets))
    scope=dict(t=oldt,r=types.SimpleNamespace(BOUNDS={'outer_seconds':1440}),need=need,changed=once,CUSTODY_SOURCE=ast.literal_eval(assignment.value))
    exec(compile(code,'compile-bootstrap-source-builder','exec'),scope)
    return adapter().derive_bootstrap(scope['bootstrap'](),'compile',1440)

def outputs():
    control=common(original('control.py'))
    control=once(control,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_source_v1'",
        "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_source_v1'")
    control=control.replace("PRIOR_JOB='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923'",'PRIOR_JOB='+repr(PRIOR_JOB))
    control=control.replace("PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1'",'PRIOR_NAMESPACE='+repr(PRIOR_NAMESPACE))
    control=replace_function(control,'prior',"def prior(receipt):\n    import derive\n    return derive.predecessor(receipt)\n")
    control=replace_function(control,'bootstrap',"def bootstrap():\n    import derive\n    return derive.bootstrap_source()[0]\n")
    control=replace_function(control,'qualification_paths',"def qualification_paths():\n    import derive\n    return derive.qualification_paths()\n")
    control=once(control,"('tests-v1/result.json','candidate-source-tests','candidate-inner-tests')","('tests-v1/result.json','candidate-source-tests')")
    control=replace_function(control,'launch',"def launch():\n    import lifecycle\n    return lifecycle.launch(sys.modules[__name__])\n")
    a=control.index("if __name__=='__main__':")
    control=control[:a]+'''if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','review','launch','collect','progress','ack-review','ack'))
    p.add_argument('--receipt');p.add_argument('--prior-receipt');p.add_argument('--wait-seconds',type=int,default=900)
    a=p.parse_args()
    if a.mode=='prepare':prepare(a.prior_receipt)
    elif a.mode=='review':
        files,_=payload();bootstrap();print(json.dumps(dict(status='PASS_LOCAL_REVIEW',files=len(files),network_connections=0)))
    elif a.mode=='launch':raise SystemExit(launch())
    elif a.mode in ('collect','progress'):
        import lifecycle
        raise SystemExit(lifecycle.collect(sys.modules[__name__],a.wait_seconds,a.mode=='progress'))
    else:raise SystemExit(acknowledge(a.receipt,a.mode=='ack-review'))
'''
    remote=common(original('remote.py'))
    remote=adapter().derive_remote(remote,bootstrap_source()[1])
    result={'control.py':control.encode(),'remote.py':remote.encode(),
            'elf_initializers.py':original('elf_initializers.py'),'test_initializers.py':original('test_initializers.py')}
    for name,raw in result.items():compile(raw,name,'exec')
    return result

def qualification_paths():
    return {n:HERE/n for n in ('derive.py','lifecycle.py','collector.py','test_derive.py','test_collector.py','run_tests.py','READINESS.md',
        'test_initializers.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json','candidate-source-deriver':CANDIDATE/'derive.py',
        'candidate-source-test-file':CANDIDATE/'test_source.py','candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'actual-failure-closure':CLOSURE/'capture-v1/result.json','real-disconnect-result':TOY/'capture-v1/result.json',
        'deadline-adapter':TOY/'adapter.py'}

def generate():
    need(not any((HERE/n).exists() for n in (*PINS,'derivation.json','changes.diff')),'Fresh source generation only')
    predecessor();need(item(read(CANDIDATE/'candidate-v1/manifest.json'))['sha256']==CANDIDATE_SHA,'Frozen progress candidate')
    made=outputs()
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),v.decode().splitlines(True),
        fromfile='selective_exact_full_compile_v1/'+n,tofile='strict_full_progress_compile_v1/'+n)) for n,v in made.items())
    for n,v in dict(made,**{'changes.diff':diff.encode()}).items():
        with (HERE/n).open('xb') as f:f.write(v)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_LOCAL_DETACHED_COMPILE_SOURCE_GENERATION',
        parent_sources=PINS,candidate_manifest_sha256=CANDIDATE_SHA,outputs={n:item(v) for n,v in made.items()},
        namespace=NAMESPACE,job=JOB,compile_seconds=1200,runtime_sessions=0,network_connections=0),f,indent=2)

if __name__=='__main__':generate()
