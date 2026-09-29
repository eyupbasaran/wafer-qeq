"""Deferred full-solver outer preparation; actual compile/ACK and wall bound required."""
import argparse
import ast
import difflib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
import contract as c
import driver
import detached

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
ROOT=HERE.parents[4]
OUT=HERE.parents[1]/'runtime_control_abi5_v3'
COMPILE_BASE=HERE.parents[1]/'compile_tools/abi5'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-cho105-abi5-full-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-cho105-abi5-full-20260923-compile-v1'
JOB='qeq-cho105-abi5-full-runtime-v3-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v3'
RUNTIME_STATUS='PASS_CHO105_ABI5_FULL_TERMINAL_READBACK_ONLY'
TEMPLATES=BASE/'runtime_control_v1'
TEMPLATE_PINS={'remote_once.py':'bd14cfed4e645e1d9cf1356ec6715f2415404e17584187c1f73d49a04dffb8d4',
    'launch_once.py':'a9e8537c3674a1e4315496def58b37263e2995c04127227932beb3a6042e5d57',
    'acknowledge_once.py':'af8a1950d336e13c53f762e6ea4a7b7e6608fb23aaf20c560f4f85ed52a5c1c8',
    'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'}
RECORDS={'provenance/operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
    'provenance/memory.json':'memory.json','provenance/initialized-memory.json':'initialized-memory.json',
    'elf_gate.py':'elf_gate.py','elf_initializers.py':'elf_initializers.py',
    'initializer-manifest.json':'initializer-manifest.json','candidate-manifest.json':'candidate-manifest.json'}
ABI=5
SCHEMA='cho105-abi5-full-runtime-v3'
need=c.need
identity=c.identity


def read(path):return c.closed_json(c.read(path,16*1024**2))
def write(path,value):return driver.write_json(path,value)


def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(identity(raw)['sha256']==pin,'Pinned local helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m


def replace(s,a,b,count=1):need(s.count(a)==count,'Exact adapter anchor '+a[:80]);return s.replace(a,b)


def assignment(s,name,value):
    matches=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and len(n.targets)==1
        and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
    need(len(matches)==1,'One module assignment '+name);n=matches[0];lines=s.splitlines(True)
    return ''.join(lines[:n.lineno-1])+name+' = '+repr(value)+'\n'+''.join(lines[n.end_lineno:])


def bounds(seconds):
    need(type(seconds) is int and seconds==1200,'Frozen SDK runtime bound: 1200 seconds')
    return dict(runtime_seconds=seconds,runner_seconds=seconds+180,outer_seconds=seconds+240,
        transport_seconds=seconds+480,hostlog_limit_bytes=8*1024*1024,
        trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)


def compile_gate(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit actual CHO compile receipt')
    path=ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/compile_evidence.py'
    raw=path.read_bytes();need(identity(raw)['sha256']=='b36d2cfc864856489470b07d8e564b817176f0d02e4b7b49bb05284e4e960f28','Pinned complete compile/ACK admission')
    text=raw.decode()
    for old,new in [("operation['stored_compute_images']==1000","operation['stored_compute_images']==35"),
        ("memory['stored_compute_images']==1000","memory['stored_compute_images']==35"),
        ("initialized['compute_images']==1000","initialized['compute_images']==35"),
        ('stored_compute_images=1000','stored_compute_images=35'),
        ("len(candidate['sources'])==1009","len(candidate['sources'])==39"),
        ("initialized['logical_elements_checked']==3108000","initialized['logical_elements_checked']==13860"),
        ("initialized['matrix_bytes_checked']==8976000","initialized['matrix_bytes_checked']==41720"),
        ('PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS')]:
        need(text.count(old)==1,'Exact CHO admission field '+old);text=text.replace(old,new,1)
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


def driver_cli(receipt,fixture_sha):
    pairs=[('build','{ROOT}/build'),('fixture','{ROOT}/fixture'),('output','{ROOT}/output'),
        ('fixture-manifest-sha256',fixture_sha),('candidate-manifest','{ROOT}/candidate-manifest.json'),
        ('compile-receipt','{ROOT}/provenance/compile-receipt.json'),('compile-receipt-sha256',receipt)]
    return [v for k,x in pairs for v in ('--'+k,x)]


def driver_contract():return dict(status='PASS_ABI5_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,
    entrypoint_calls=1,matrix_h2d_operations=0,compiler_invocations=0,automatic_retry=False,cold_start=True,pilot_abi=5,
    sdk_stop_returned=True,readback_complete=True,numerical_correctness_proven=False,performance_claimed=False,
    full_solver_qualified=False,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False)


HOST_EVENT_HELPER='''def last_host_event(path):
    """Read at most8KiB of complete existing stderr events; diagnostic only."""
    try:
        path=Path(path)
        if not path.is_file() or path.is_symlink():return None
        with path.open('rb') as f:
            f.seek(0,2);size=f.tell();offset=max(0,size-8192);f.seek(offset);raw=f.read(8192)
        if offset:
            split=raw.find(b'\\n')
            raw=b'' if split<0 else raw[split+1:]
        lines=raw.split(b'\\n')[:-1]
        for line in reversed(lines):
            if len(line)>1024:continue
            try:v=json.loads(line)
            except (ValueError,UnicodeError):continue
            if not isinstance(v,dict) or v.get('stage') not in ('begin','end'):continue
            if v.get('operation') not in ('constructor','load','run','h2d','d2h','launch','stop'):continue
            elapsed=v.get('elapsed_seconds')
            if type(elapsed) not in (int,float) or not 0<=elapsed<float('inf'):continue
            if any(v.get(k) is not None and (not isinstance(v[k],str) or len(v[k])>100) for k in ('key','symbol')):continue
            return {k:v.get(k) for k in ('stage','operation','key','symbol','elapsed_seconds')}
    except (OSError,ValueError):pass
    return None


'''


def sources(receipt,memory_end,pins,runtime_seconds):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt) is not None,'Explicit compile SHA')
    need(type(memory_end) is int and 0<memory_end<=48128,'Actual admitted static memory end')
    b=bounds(runtime_seconds);out={}
    for n,pin in TEMPLATE_PINS.items():
        raw=(TEMPLATES/n).read_bytes();need(identity(raw)['sha256']==pin,'Pinned transport template '+n);out[n]=raw.decode()
    s=out['remote_once.py']
    for n,v in dict(PINS=pins,NAMESPACE=NAMESPACE,JOB=JOB,PRIOR_JOB=COMPILE_JOB,COMPILE_JOB=COMPILE_JOB,
        COMPILE_RECEIPT_SHA=receipt,BOUNDS=b).items():s=assignment(s,n,v)
    for old,new,count in [
        ('One complete-row 1D q55 accuracy-only product; no solver or compiler.','One cold ABI5 selective/exact full P2 solve; no compiler.',1),
        ("PINS.get('checkpoint_update') == 55","PINS.get('cold_start') is True and PINS.get('pilot_abi') == 5",1),
        ('Exactly one frozen q55 screen on retained geometry','One fixed cold full-solver input on retained geometry',1),
        ('PASS_COMPILED_ROW_OWNED1D_OPERATOR',driver.COMPILE_STATUS,1),
        ("memory['max_low_memory_end'] == 35952", "memory['max_low_memory_end'] == "+str(memory_end),1),
        ('3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98',c.CANDIDATE_SHA,1),
        ("candidate['epoch']==1 and candidate['ordinary_mode']==0","candidate['abi_version']==5 and candidate['epoch_range']==[1,400] and candidate['ordinary_mode']==0",1),
        ('checkpoint_update=55, geometry=[40,25], full_solver=False,','cold_start=True, pilot_abi=5, geometry=[40,25], full_solver_requested=True,',1),
        ("checkpoint_manifest=extras['checkpoint/native-manifest.json']","input_manifest=extras['fixture/manifest.json']",1),
        ('h2d_calls=3,start_launch_calls=1,d2h_calls=26,stop_calls=1','h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1',1),
        ('start_entrypoints_max=1, H_applications_max=1, checkpoint_update=55,','start_entrypoints_max=1, H_applications_max=400, cold_start=True, pilot_abi=5,',1),
        ('full_solver_executed=False,','full_solver_requested=True, full_solver_terminal_readback_complete=False,',1),
        ('row-owned1d-checkpoint55-runtime-v1','row-owned1d-strict-full-progress-P2-runtime-v1',1),
        ("manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 1","manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 400",1),
        ('Single ordinary product scope','One cold full P2 solve scope',1),
        ("status='PASS_ROW_OWNED1D_READBACK_ONLY', driver_result_status=driver['status']", "status="+repr(RUNTIME_STATUS)+", driver_result_status=driver['status'], full_solver_terminal_readback_complete=True",1)]:
        s=replace(s,old,new,count)
    out['remote_once.py']=s
    s=out['launch_once.py']
    s=assignment(s,'PRIOR_NAMESPACE',COMPILE_NAMESPACE);s=assignment(s,'PRIOR_RECEIPT_SHA',receipt)
    for old,new in [("old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/compile_control_v2'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_compile_v1'"),
        ('row-owned1d-checkpoint55-runtime-v1','row-owned1d-strict-full-progress-P2-runtime-v1'),
        ('start_entrypoints_max=1,H_applications_max=1,','start_entrypoints_max=1,H_applications_max=400,'),
        ('one_q55_complete_row_accuracy_screen','one_cold_full_P2_solve'),
        ('time.time()+5700<deadline_epoch','time.time()+'+str(runtime_seconds+300)+'<deadline_epoch'),
        ('child.wait(timeout=5640)','child.wait(timeout='+str(b['outer_seconds'])+')'),
        ('deadline_epoch=time.time()+6300','deadline_epoch=time.time()+'+str(runtime_seconds+900))]:s=replace(s,old,new)
    out['launch_once.py']=s
    s=out['acknowledge_once.py']
    s=s.replace('qeq-row-owned1d-checkpoint55-runtime-v1-20260923',JOB)
    s=s.replace('/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1',NAMESPACE)
    s=replace(s,'PASS_ROW_OWNED1D_READBACK_ONLY',RUNTIME_STATUS,2);out['acknowledge_once.py']=s
    s=replace(out['process_support.py'],'def command(label, args, limit, cwd, gate):',HOST_EVENT_HELPER+'def command(label, args, limit, cwd, gate):')
    s=replace(s,'process_group_rss_bytes=rss, live_process_count=len(live)))',
        "process_group_rss_bytes=rss, live_process_count=len(live), host_stage=last_host_event(ROOT/'logs'/(label+'.stderr'))))")
    out['process_support.py']=s
    s=out['remote_once.py']
    s=assignment(s,'PARAMS',c.PARAMS)
    for old,new in [('[40, 25]','[7, 5]'),('[40,25]','[7,5]'),("len(actual) >= 1000","len(actual) >= 35"),
        ("operation['stored_compute_images'] == 1000","operation['stored_compute_images'] == 35"),
        ("memory['stored_compute_images'] == 1000","memory['stored_compute_images'] == 35"),
        ("initialized['compute_images'] == 1000","initialized['compute_images'] == 35"),
        ("len(candidate['sources'])==1004","len(candidate['sources'])==39"),
        ("initialized['logical_elements_checked'] == 2624000","initialized['logical_elements_checked'] == 13860"),
        ("initialized['matrix_bytes_checked'] == 7876000","initialized['matrix_bytes_checked'] == 41720"),
        ('PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'),
        ('5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a','1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'),
        ('fabric_width=47','fabric_width=14'),('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA)]:
        need(old in s,'CHO geometry/provenance anchor '+old);s=s.replace(old,new)
    s=s.replace("candidate['abi_version']==5","candidate['abi_version']=="+str(ABI))
    s=s.replace("PINS.get('pilot_abi') == 5","PINS.get('pilot_abi') == "+str(ABI)).replace('pilot_abi=5','pilot_abi='+str(ABI))
    need(s.count('os.getuid() == 1000')==1 and 'os.getuid() == 35' not in s,'Unix UID1000 remains separate from35 compute PEs')
    out['remote_once.py']=s
    s=out['launch_once.py'].replace('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA)
    s=s.replace("old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_compile_v1'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi"+str(ABI)+"'")
    out['launch_once.py']=s
    for n,text in out.items():compile(text,n,'exec')
    result=detached.adapt_sources({n:text.encode() for n,text in out.items()})
    s=result['launch_once.py'].decode()
    s=replace(s,'WORKSPACE=HERE.parents[2]','WORKSPACE=HERE.parents[3]')
    s=replace(s,"COMPILE=HERE.parent/'full-compile-v2'","COMPILE=HERE.parent/'compile_tools/abi"+str(ABI)+"'")
    s=replace(s,"CANDIDATE=HERE.parent/'candidate-full-v1'","CANDIDATE=HERE.parent/'source_tools/candidate-abi"+str(ABI)+"-v1'")
    result['launch_once.py']=s.encode()
    s=result['acknowledge_once.py'].decode()
    s=replace(s,"TRANSPORT = HERE.parents[2] /","TRANSPORT = HERE.parents[3] /")
    result['acknowledge_once.py']=s.encode()
    result['lifecycle.py']=result['lifecycle.py'].replace(b'cho105-abi5-full-runtime-v1',b'cho105-abi5-full-runtime-v3')
    s=result['collector.py'].decode()
    s=replace(s,"Path(__file__).resolve().parents[3]/'strict_full_progress_compile_v1/collector.py'","Path(__file__).resolve().parents[2]/'strict_full_progress_compile_v1/collector.py'")
    result['collector.py']=s.encode()
    for n,raw in result.items():compile(raw,n,'exec')
    return result


def prepare(receipt,runtime_seconds,fixture_sha):
    b=bounds(runtime_seconds);need(not OUT.exists(),'Fresh full runtime controls; no overwrite')
    admission=compile_gate(receipt)
    rec=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json',receipt)
    c.load_fixture(HERE/'fixture-v1',fixture_sha)
    paths={n:COMPILED/n for n in rec['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in RECORDS.items():
        need(driver.file_id(COMPILED/name)==rec['files'][name],'Authenticated compile record '+name);paths[target]=COMPILED/name
    paths.update({'simulator_driver.py':HERE/'driver.py','contract.py':HERE/'contract.py',
        'fixture/manifest.json':HERE/'fixture-v1/manifest.json','fixture/driver-inputs.npz':HERE/'fixture-v1/driver-inputs.npz'})
    files={n:p.read_bytes() for n,p in paths.items()}
    pins=dict(cold_start=True,pilot_abi=5,geometry=[7,5],compile_records=RECORDS,
        nonbuild_files={n:identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt,fixture_sha),driver_contract=driver_contract())
    # Freeze the diagnostic support derivative first in memory, then include its identity in final PINS.
    outputs=sources(receipt,memory['max_low_memory_end'],pins,runtime_seconds)
    files['process_support.py']=outputs['process_support.py'];pins['nonbuild_files']['process_support.py']=identity(files['process_support.py'])
    outputs=sources(receipt,memory['max_low_memory_end'],pins,runtime_seconds)
    scope=dict(__name__='full_p2_local_preparation',__file__=str(OUT/'remote_once.py'))
    exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    need(scope['BOUNDS']==b,'Explicitly chosen runtime bounds')
    files['remote_once.py']=outputs['remote_once.py'];proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','full_p2_elf');ini=load(COMPILED/'elf_initializers.py','full_p2_initializer')
    need(elf.inspect_build(COMPILED/'build',c.PARAMS,fabric_width=14,offset_x=4,offset_y=1)==memory,'Every ELF replayed')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'Every initialized CSR word replayed')
    names=('prepare_outer_v3.py','finalize_outer_v3.py','driver.py','contract.py','check_session.py','finalize.py','prepare_fixture.py','test_runtime.py','audit.py','test_audit.py','native_reduce_model.py','detached.py','lifecycle.py','collector.py')
    qp={n:HERE/n for n in names}
    qp.update({'derivation-tests':HERE.parent/'abi5-tests-v2/result.json','runtime-tests':HERE.parent/'abi5-tests-v2/result.json','outer-tests':HERE.parent/'abi5-tests-v2/result.json',
        'terminal-tests':HERE.parent/'abi5-tests-v2/result.json','terminal-auditor':HERE/'audit.py',
        'terminal-test-source':HERE/'test_audit.py','terminal-spec':BASE/'FULL_SOLVER_AUDIT_SPEC.md',
        'compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json','compile-result':COMPILE_BASE/'attempt-v1/result.json',
        'compile-admission-parent':ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/compile_evidence.py'})
    qp.update({'cho-runtime-deriver':HERE.parent/'derive.py','cho-problem-loader':HERE.parent/'problem_loader.py',
        'cho-outer-deriver':HERE.parent/'outer_derive.py','cho-outer-tests':HERE.parent/'outer-tests-v1/result.json',
        'cho-outer-test-source':HERE.parent/'test_outer.py','cho-protocol':HERE.parent/'PROTOCOL.md'})
    qp.update({'cho-v2-path-correction':HERE.parent/'correct_outer_v2.py',
        'cho-v2-path-test-source':HERE.parent/'test_outer_v2.py',
        'cho-v2-path-regression-tests':HERE.parent/'outer-v2-tests-v2/result.json'})
    qp.update({'cho-v3-field-correction':HERE.parent/'correct_outer_v3.py',
        'cho-v3-preflight-test-source':HERE.parent/'test_outer_v3.py',
        'cho-v3-preflight-model':HERE.parent/'mock_remote_preflight.py',
        'cho-v3-preflight-tests':HERE.parent/'outer-v3-tests-v1/result.json'})
    for n in TEMPLATE_PINS:qp['transport-parent-'+n]=TEMPLATES/n
    qp.update(detached.qualification_paths())
    qualified={}
    for n,p in qp.items():
        raw=p.read_bytes();qualified[n]=dict(path=str(p.resolve()),identity=identity(raw))
        if n.endswith('tests'):
            r=c.closed_json(raw);need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Bounded tests '+n)
    OUT.mkdir()
    for n,raw in outputs.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):paths[n]=OUT/n
    diff=''.join(''.join(difflib.unified_diff(((TEMPLATES/n).read_text() if (TEMPLATES/n).is_file() else '').splitlines(True),raw.decode().splitlines(True),
        fromfile='standalone-q55/'+n,tofile='full-P2/'+n)) for n,raw in outputs.items())
    with (OUT/'changes.diff').open('x',encoding='utf8') as f:f.write(diff)
    result=dict(status='PASS_LOCAL_CHO105_ABI5_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,
        fixture_manifest_sha256=fixture_sha,compile_admission=admission,
        outputs={n:identity(raw) for n,raw in outputs.items()},local_qualification=qualified,
        provenance=proof,package_sources={n:dict(path=str(p.resolve()),identity=identity(files[n])) for n,p in paths.items()},
        network_connections=0,runtime_sessions=0,compiler_calls=0,bounds=b,deadline_seconds=runtime_seconds+900,
        automatic_retry=False,requires_external_raw_terminal_and_exact_ACK_audits=True)
    write(OUT/'preparation.json',result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compile-receipt-sha256',required=True);p.add_argument('--runtime-seconds',required=True,type=int)
    p.add_argument('--fixture-manifest-sha256',required=True)
    a=p.parse_args();print(json.dumps(prepare(a.compile_receipt_sha256,a.runtime_seconds,a.fixture_manifest_sha256),indent=2))
