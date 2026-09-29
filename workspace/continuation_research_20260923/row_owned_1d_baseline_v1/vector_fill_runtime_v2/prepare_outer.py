"""Deferred detached one-H preparation; actual successful compile and ACK required."""
import argparse,ast,hashlib,importlib.util,json,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
import contract as c
import driver
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OUT=BASE/'vector_fill_runtime_control_v2'
COMPILE_BASE=BASE/'vector_fill_compile_v2'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
CANDIDATE=BASE/'vector_fill_source_v1/candidate-v1'
CANDIDATE_SHA=c.CANDIDATE_SHA
COMPILE_JOB='qeq-vector-fill-profile-compile-v2-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v2'
COMPILE_STATUS='PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR'
JOB='qeq-vector-fill-profile-runtime-v2-20260923'
NAMESPACE='/home/ubuntu/qeq-vector-fill-profile-20260923-runtime-v2'
SCHEMA='vector-fill-profile-runtime-v2'
STATUS='PASS_VECTOR_FILL_PROFILE_READBACK_ONLY'
OLD=BASE/'exact_gather_runtime_tools_v1/prepare_runtime.py'
OLD_SHA='0c8a0993306cffe4a0657fc4af8d3aef9f415713a240496c7e65beadeb8ee080'
SUM=BASE/'scalar_sum_40x25_runtime_v1/prepare.py'
SUM_SHA='7f95fbe02641cf1b27dc37b91a3452661525360f258f11adc7c5d00e5eec2a0e'
DETACHED=BASE/'strict_full_progress_runtime_v1'
DETACHED_SHA='91355805dbf231cbc221bd55dc132dd6a86e7579acaa7f8d8de55067a75316c4'
FIXTURE=BASE.parent/'parallel_checkpoint_screen_v1/numerics/fixture-v1'
PREFIX_BASE=BASE/'runtime_tools/fixture-v1'
PREFIX_SHA='4e15f3c4fb23a16799ed37b740aaf94943a51773231217935340cf48e6d11a2e'
BOUNDS=dict(runtime_seconds=2400,runner_seconds=2580,outer_seconds=2640,transport_seconds=2880,
    hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
need=c.need;item=c.identity
def read(path):return c.closed_json(c.read(path,16*1024**2))
def write(path,value):return driver.write_json(path,value)
def pin(path,sha):
    raw=Path(path).read_bytes();need(item(raw)['sha256']==sha,'Pinned adapter '+str(path));return raw
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def once(s,a,b):need(s.count(a)==1,'Unique outer anchor '+a[:75]);return s.replace(a,b,1)

def parent():
    pin(OLD,OLD_SHA);p=load(OLD,'profile_original_prepare')
    for k,v in dict(OUT=OUT,COMPILE_BASE=COMPILE_BASE,COMPILED=COMPILED,COMPILE_JOB=COMPILE_JOB,
        COMPILE_NAMESPACE=COMPILE_NAMESPACE,COMPILE_STATUS=COMPILE_STATUS,JOB=JOB,NAMESPACE=NAMESPACE,
        RUNTIME_STATUS=STATUS).items():setattr(p,k,v)
    return p

def compile_gate(receipt):
    # Reuse the qualified detached compile/ACK verifier, changing only the driver signature.
    pin(SUM,SUM_SHA);p=load(SUM,'profile_actual_compile_admission')
    for k,v in dict(COMPILE_BASE=COMPILE_BASE,COMPILED=COMPILED,COMPILE_JOB=COMPILE_JOB,
        COMPILE_NAMESPACE=COMPILE_NAMESPACE,COMPILE_STATUS=COMPILE_STATUS,CANDIDATE_SHA=CANDIDATE_SHA).items():setattr(p,k,v)
    p.host=lambda:(c,driver)
    code=function(pin(SUM,SUM_SHA).decode(),'compile_gate')
    code=once(code,"COMPILED/'candidate-manifest.json',CANDIDATE_SHA,COMPILED/'retrieval-manifest.json'",
        "COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json'")
    scope=dict(p.__dict__);exec(code,scope);return scope['compile_gate'](receipt)

def driver_contract():
    v=parent().driver_contract();v.update(status='PASS_NAIVE_HP_PROFILE_READBACK_ONLY',gather_replica_reads=0,omitted_optional_replica_reads=8);return v

def sources(receipt,memory_end,pins):
    p=parent();out=p.sources(receipt,memory_end,pins)
    remote=out['remote_once.py'].decode()
    node=next(n for n in ast.parse(remote).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BOUNDS' for t in n.targets))
    remote=once(remote,ast.get_source_segment(remote,node),'BOUNDS='+repr(BOUNDS))
    out['remote_once.py']=remote.encode()
    launch=out['launch_once.py'].decode().replace('child.wait(timeout=5640)','child.wait(timeout=2640)').replace('time.time()+5700<deadline_epoch','time.time()+2700<deadline_epoch')
    out['launch_once.py']=launch.encode()
    for n in out:
        s=out[n].decode().replace('row-owned1d-exact-gather-checkpoint55-runtime-v1',SCHEMA)
        s=s.replace('/row_owned_1d_baseline_v1/exact_gather_compile_v1','/row_owned_1d_baseline_v1/vector_fill_compile_v2')
        if n=='remote_once.py':
            s=once(s,'d2h_calls=26','d2h_calls=19')
            s=s.replace('One exact-gather complete-row q55 matched product; no solver or compiler.',
                'One instrumented naive complete-row q55 product; not an observed solver Hp or endpoint.')
        out[n]=s.encode()
    raw=pin(DETACHED/'detached.py',DETACHED_SHA).decode().replace('6840','2640')
    d=types.ModuleType('profile_detached');d.__file__=str(DETACHED/'detached.py');exec(compile(raw,d.__file__,'exec'),d.__dict__)
    out=d.adapt_sources(out)
    life=out['lifecycle.py'].decode()
    for a,b in [('6600','2400'),('6780','2580'),('6840','2640'),
        ('row-owned1d-strict-full-progress-P2-runtime-v1',SCHEMA),('H_applications_max=400','H_applications_max=1'),
        ('one_cold_strict_P2_progress_solve','one_input_specific_naive_Hp_profile')]:life=life.replace(a,b)
    out['lifecycle.py']=life.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out

def prepare(receipt):
    need(not OUT.exists(),'Fresh future profiling controls; no overwrite')
    admission=compile_gate(receipt);p=parent();record=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    c.load_q(FIXTURE/'native-inputs.npz');c.load_prefixes(PREFIX_BASE/'matrix-prefixes.npz',PREFIX_SHA)
    paths={n:COMPILED/n for n in record['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,n in p.RECORDS.items():need(driver.file_id(COMPILED/n)==record['files'][n],'Authenticated compile record '+n);paths[target]=COMPILED/n
    paths.update({'simulator_driver.py':HERE/'driver.py','contract.py':HERE/'contract.py','timestamps.py':HERE/'timestamps.py',
        'checkpoint/native-manifest.json':FIXTURE/'native-manifest.json','checkpoint/native-inputs.npz':FIXTURE/'native-inputs.npz',
        'fixture/manifest.json':PREFIX_BASE/'manifest.json','fixture/matrix-prefixes.npz':PREFIX_BASE/'matrix-prefixes.npz',
        'process_support.py':BASE.parent/'parallel_checkpoint_screen_v1/runtime_control_v1/process_support.py'})
    files={n:path.read_bytes() for n,path in paths.items()}
    pins=dict(checkpoint_update=55,geometry=[40,25],compile_records=p.RECORDS,
        nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=p.driver_cli(receipt),driver_contract=driver_contract())
    made=sources(receipt,memory['max_low_memory_end'],pins)
    files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    made=sources(receipt,memory['max_low_memory_end'],pins);files['remote_once.py']=made['remote_once.py']
    scope={'__name__':'local_profile_provenance','__file__':str(OUT/'remote_once.py')};exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope)
    need(scope['BOUNDS']==BOUNDS,'Reviewed fixed one-H bounds');proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','profile_elf');ini=load(COMPILED/'elf_initializers.py','profile_csr')
    need(elf.inspect_build(COMPILED/'build',driver.PARAMS,fabric_width=47,offset_x=4,offset_y=1)==memory,'Every ELF memory replay')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'Every CSR initializer replay')
    qp={n:HERE/n for n in ('derive.py','driver.py','contract.py','timestamps.py','check_session.py','audit.py','prepare_outer.py',
        'finalize_outer.py','test_derivation.py','test_runtime.py','test_outer.py','test_integration.py','READINESS.md','tests-v1/result.json','outer-tests-v1/result.json','integration-tests-v2/result.json')}
    qp.update({'candidate':CANDIDATE/'manifest.json','compile-result':COMPILE_BASE/'attempt-v1/result.json',
        'compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json','parent-one-H':OLD,'parent-compile-admission':SUM,
        'detached-source':DETACHED/'detached.py','detached-lifecycle':DETACHED/'lifecycle.py','detached-collector':DETACHED/'collector.py',
        'qualified-deadline':BASE/'disconnect_qualification_2200_v1/adapter.py','qualified-disconnect':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    qp['preserved-vector-v1-runtime-deriver']=BASE/'vector_fill_runtime_v1/derive.py'
    qp['preserved-profile-v3-deriver']=BASE/'naive_hp_subphase_runtime_v3/derive.py'
    qp['mock-Linux-helper']=BASE/'cho105_full_v1/runtime_tools/mock_remote_preflight.py'
    qp['preserved-v2-integration-test']=BASE/'naive_hp_subphase_runtime_v2/test_integration.py'
    qp['preserved-v2-integration-capture']=BASE/'naive_hp_subphase_runtime_v2/integration-tests-v2/result.json'
    qp.update({'preserved-v2-'+n:BASE/'naive_hp_subphase_runtime_v2'/n for n in ('test_runtime.py','test_outer.py')})
    for n in ('tests-v1/result.json','outer-tests-v1/result.json','integration-tests-v2/result.json'):
        t=read(qp[n]);need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Bounded source tests '+n)
    qualified={n:dict(path=str(path.resolve()),identity=item(path.read_bytes())) for n,path in qp.items()}
    OUT.mkdir()
    for n,raw in made.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):paths[n]=OUT/n
    result=dict(status='PASS_LOCAL_VECTOR_FILL_PROFILE_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,compile_admission=admission,
        outputs={n:item(v) for n,v in made.items()},local_qualification=qualified,provenance=proof,bounds=BOUNDS,
        package_sources={n:dict(path=str(path.resolve()),identity=item(files[n])) for n,path in paths.items()},
        runtime_sessions=0,network_connections=0,automatic_retry=False,instrumented_input_specific_diagnostic=True)
    write(OUT/'preparation.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-receipt-sha256',required=True);print(json.dumps(prepare(p.parse_args().compile_receipt_sha256),indent=2))
