"""Source-only CHO detached runtime adaptation; actual compile/ACK gate stays deferred."""
import ast,difflib,hashlib,json
from pathlib import Path
import derive as d
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
PARENT=BASE/'strict_full_progress_runtime_v1'
FILES=('prepare_outer.py','finalize_outer.py','detached.py','lifecycle.py','collector.py')

def identity(raw):return d.identity(raw)
def once(s,a,b):
    d.need(s.count(a)==1,'One source anchor '+a[:100]);return s.replace(a,b,1)
def assign(s,n,value):
    node=next(x for x in ast.parse(s).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id==n for t in x.targets))
    return once(s,ast.get_source_segment(s,node),n+'='+value)

COMPILE_GATE='''def compile_gate(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit actual CHO compile receipt')
    path=ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/compile_evidence.py'
    raw=path.read_bytes();need(identity(raw)['sha256']=='b36d2cfc864856489470b07d8e564b817176f0d02e4b7b49bb05284e4e960f28','Pinned complete compile/ACK admission')
    text=raw.decode()
    for old,new in [('==1000','==35'),('stored_compute_images=1000','stored_compute_images=35'),
        ('==1009','==39'),('==3108000','==13860'),('==8976000','==41720'),
        ('PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS')]:
        need(old in text,'Exact CHO admission anchor '+old);text=text.replace(old,new)
    scope=dict(__name__='cho_compile_admission',__file__=str(path));exec(compile(text,str(path)+':CHO','exec'),scope)
    scope.update(BASE=COMPILE_BASE,ROOT=COMPILED,CANDIDATE_SHA=c.CANDIDATE_SHA,JOB=COMPILE_JOB,NAMESPACE=COMPILE_NAMESPACE,STATUS=driver.COMPILE_STATUS)
    result=scope['require_completed_compile'](expected)
    op=read(COMPILED/'operation.json');ack=read(COMPILE_BASE/'acknowledgement-v1/result.json')
    need(op['scientific_entrypoints']==0 and op['resident_static_fit_proven'] is True
        and op['full_solver_accepted'] is False and op['static_reserve_bytes']==1024
        and op['input_arrays_sha256']=='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
        and op['matrix_initializer_status']=='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'
        and not op['automatic_retry'] and not op['cleanup'] and not op['shutdown_requested'],'Exact compile-only complete CHO scope')
    need(ack['acknowledged_runtime_sessions']==0 and ack['retry'] is False and ack['live_compiler_linker_container_simulator']==[],'No unresolved compiler or runtime')
    preparation=read(COMPILE_BASE/'preparation.json')
    need(identity((COMPILE_BASE/'control.py').read_bytes())==preparation['control'],'Frozen compiler control')
    deriver=load(COMPILE_BASE/'derive.py','cho_compile_qualified_deriver')
    for name,path in deriver.qualification_paths().items():need(identity(path.read_bytes())==preparation['local_qualification'][name],'Frozen compile qualification '+name)
    control=load(COMPILE_BASE/'control.py','cho_compile_complete_custody')
    intended=read(COMPILE_BASE/'attempt-v1/intent.json')['manifest']
    proof=control.t.verify_return(COMPILED,intended,COMPILE_JOB,dict(job=COMPILE_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==expected and proof['operation']['status']==driver.COMPILE_STATUS,'Closed successful compile receipt custody')
    source=detached.function((COMPILE_BASE/'lifecycle.py').read_text(),'expected_launch_intent')
    scope={'json':json};exec(source,scope)
    need(read(COMPILED/'.transport/launch-intent.json')==scope['expected_launch_intent'](control,intended,(COMPILE_BASE/'attempt-v1/package.tar.gz').read_bytes()),'Actual detached compile launch-to-receipt join')
    result.update(status='PASS_EXACT_CHO105_COMPILE_AND_ACK',resident_static_fit_proven=True,full_solver_accepted=False,numerical_correctness_proven=False)
    return result
'''

GEOMETRY_ADAPT='''    s=out['remote_once.py']
    s=assignment(s,'PARAMS',c.PARAMS)
    for old,new in [('[40, 25]','[7, 5]'),('[40,25]','[7,5]'),('>= 1000','>= 35'),('== 1000','== 35'),
        ('==1004','==39'),('== 2624000','== 13860'),('== 7876000','== 41720'),
        ('PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'),
        ('5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a','1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'),
        ('fabric_width=47','fabric_width=14'),('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA)]:
        need(old in s,'CHO geometry/provenance anchor '+old);s=s.replace(old,new)
    s=s.replace("candidate['abi_version']==5","candidate['abi_version']=="+str(ABI))
    s=s.replace("PINS.get('pilot_abi') == 5","PINS.get('pilot_abi') == "+str(ABI)).replace('pilot_abi=5','pilot_abi='+str(ABI))
    out['remote_once.py']=s
    s=out['launch_once.py'].replace('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA)
    s=s.replace("old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_compile_v1'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi"+str(ABI)+"'")
    out['launch_once.py']=s
'''

def outputs(abi):
    d.need(abi in (5,6),'Fixed reviewed ABI')
    prep=json.loads(d.pinned(d.PREPARATION,d.PREP_SHA));out={}
    for n in FILES:
        raw=(PARENT/n).read_bytes();d.need(identity(raw)==prep['local_qualification'][n]['identity'],'Frozen parent '+n);out[n]=raw.decode()
    s=out['prepare_outer.py']
    for n,value in dict(BASE='HERE.parents[2]',ROOT='HERE.parents[4]',OUT="HERE.parents[1]/'runtime_control_abi%d_v1'"%abi,
        COMPILE_BASE="HERE.parents[1]/'compile_tools/abi%d'"%abi,
        COMPILE_JOB=repr('qeq-cho105-abi%d-full-compile-v1-20260923'%abi),
        COMPILE_NAMESPACE=repr('/home/ubuntu/qeq-cho105-abi%d-full-20260923-compile-v1'%abi),
        JOB=repr('qeq-cho105-abi%d-full-runtime-v1-20260923'%abi),
        NAMESPACE=repr('/home/ubuntu/qeq-cho105-abi%d-full-20260923-runtime-v1'%abi),
        RUNTIME_STATUS=repr('PASS_CHO105_ABI%d_FULL_TERMINAL_READBACK_ONLY'%abi)).items():s=assign(s,n,value)
    s=once(s,'need=c.need',"ABI=%d\nSCHEMA='cho105-abi%d-full-runtime-v1'\nneed=c.need"%(abi,abi))
    s=d.replace_function(s,'compile_gate',COMPILE_GATE.strip())
    s=s.replace("seconds==6600,'Frozen SDK runtime bound: 6600 seconds'","seconds==1200,'Frozen SDK runtime bound: 1200 seconds'")
    s=s.replace("status='PASS_ABI5_TERMINAL_READBACK_ONLY'","status='PASS_ABI%d_TERMINAL_READBACK_ONLY'"%abi)
    s=once(s,'automatic_retry=False,cold_start=True,pilot_abi=5,','automatic_retry=False,cold_start=True,pilot_abi=%d,'%abi)
    s=once(s,"    for n,text in out.items():compile(text,n,'exec')",GEOMETRY_ADAPT+"    for n,text in out.items():compile(text,n,'exec')")
    s=once(s,'pins=dict(cold_start=True,pilot_abi=5,geometry=[40,25],','pins=dict(cold_start=True,pilot_abi=%d,geometry=[7,5],'%abi)
    s=s.replace('fabric_width=47,offset_x=4,offset_y=1','fabric_width=14,offset_x=4,offset_y=1')
    old="names=('prepare_outer.py','test_outer.py','finalize_outer.py','driver.py','contract.py','check_session.py','finalize.py','prepare_fixture.py','test_runtime.py','PROTOCOL.md','derive.py','test_derivation.py','READINESS.md','detached.py','lifecycle.py','collector.py')"
    new="names=('prepare_outer.py','finalize_outer.py','driver.py','contract.py','check_session.py','finalize.py','prepare_fixture.py','test_runtime.py','audit.py','test_audit.py','native_reduce_model.py','detached.py','lifecycle.py','collector.py')"
    s=once(s,old,new)
    s=s.replace("HERE/'tests-v2/result.json'","HERE.parent/'abi%d-tests-v2/result.json'"%abi)
    s=once(s,"'compile-admission-parent':BASE/'runtime_tools/compile_admission.py'","'compile-admission-parent':ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/compile_evidence.py'")
    s=once(s,'    for n in TEMPLATE_PINS:qp',"    qp.update({'cho-runtime-deriver':HERE.parent/'derive.py','cho-problem-loader':HERE.parent/'problem_loader.py',\n        'cho-outer-deriver':HERE.parent/'outer_derive.py','cho-outer-tests':HERE.parent/'outer-tests-v1/result.json',\n        'cho-outer-test-source':HERE.parent/'test_outer.py','cho-protocol':HERE.parent/'PROTOCOL.md'})\n    for n in TEMPLATE_PINS:qp")
    s=s.replace('PASS_LOCAL_STRICT_FULL_PROGRESS_P2_RUNTIME_PREPARATION_ONLY','PASS_LOCAL_CHO105_ABI%d_RUNTIME_PREPARATION_ONLY'%abi)
    out['prepare_outer.py']=s
    s=out['detached.py'].replace('BASE=HERE.parent','BASE=HERE.parents[2]').replace('TRANSPORT=HERE.parents[2]','TRANSPORT=HERE.parents[4]').replace("(),'runtime',6840)","(),'runtime',1440)")
    out['detached.py']=s
    s=out['collector.py'].replace("Path(__file__).resolve().parent.parent/'strict_full_progress_compile_v1/collector.py'","Path(__file__).resolve().parents[3]/'strict_full_progress_compile_v1/collector.py'")
    out['collector.py']=s
    s=out['lifecycle.py'].replace('==6600','==1200').replace('==6780','==1380').replace('==6840','==1440').replace('time.time()+6840+180','time.time()+1440+180')
    s=s.replace('row-owned1d-strict-full-progress-P2-runtime-v1','cho105-abi%d-full-runtime-v1'%abi).replace('one_cold_strict_P2_progress_solve','one_cold_CHO105_ABI%d_progress_solve'%abi)
    out['lifecycle.py']=s
    s=out['finalize_outer.py'].replace("p.BASE/'strict-full-progress-final-audit-v1'","p.HERE.parents[1]/'abi%d-native-final-audit-v1'"%abi)
    s=s.replace('ROW_OWNED_STRICT_FULL_PROGRESS_P2','CHO105_ABI%d'%abi).replace('STRICT_FULL_PROGRESS_P2','CHO105_ABI%d'%abi)
    s=s.replace('One frozen frame997 cold P2 solve: forward naive Hp, Neumaier Hq, exact gather, unchanged strict gates',
        'One complete CHO105 frame0 cold ABI%d solve: forward naive Hp, Neumaier Hq, exact gather, unchanged strict gates'%abi)
    s=once(s,'complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,',
        'complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,\n        actual_progress_root=[6,4],inherited_source_manifest_progress_root_metadata=[39,24],')
    out['finalize_outer.py']=s
    for n,s in out.items():compile(s,n,'exec')
    return {n:s.encode() for n,s in out.items()}

def generate():
    report={}
    for abi in (5,6):
        folder=HERE/('abi%d'%abi);made=outputs(abi)
        for n in made:d.need(not(folder/n).exists(),'Exclusive added outer source '+n)
        for n,raw in made.items():
            with(folder/n).open('xb') as f:f.write(raw)
        diff=''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='qualified-parent/'+n,tofile='cho105/'+n)) for n,raw in made.items())
        with(folder/'outer-changes.diff').open('x') as f:f.write(diff)
        report[abi]={n:identity(raw) for n,raw in made.items()}
    with(HERE/'outer-derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY',outputs=report,actual_controls_generated=False),f,indent=2)
    print(json.dumps(dict(status='PASS_SOURCE_ONLY',variants=list(report),runtime_seconds=1200)))
if __name__=='__main__':generate()
