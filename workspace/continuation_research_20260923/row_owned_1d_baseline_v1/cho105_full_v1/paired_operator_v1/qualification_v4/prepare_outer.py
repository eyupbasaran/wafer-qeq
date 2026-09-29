"""Deferred paired component runtime; actual compile+ACK before operational writes."""
import argparse,hashlib,importlib.util,json,sys,types
from pathlib import Path
import contract as c
import driver
import compile_metadata as metadata
HERE=Path(__file__).resolve().parent
ROW=HERE.parents[2];WORKSPACE=HERE.parents[4]
PARENT=ROW/'cho105_full_v1/runtime_tools/abi6/prepare_outer_v3.py'
PARENT_SHA='5213531964a0905fc1b35b15f01ed0b3e4b8592e6c2a7cdf8188a59218a344dd'
DETACHED=PARENT.parent/'detached.py'
DETACHED_SHA='dc9cd81bfe3f16046c04c57d294b801b566fc93c2524504bb91c4aa19c6a5604'
FIXTURE=HERE.parent/'qualification_v3/fixture-v1'
FIXTURE_SHA='11e2221514f35ccc3af1f1d7575b0d1856afd31f828f1bc75d030cb87a51151a'
OUT=HERE.parent/'runtime_control_v4'
COMPILE_BASE=HERE.parent/'compile_control_v3';COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-cho105-paired-operator-compile-v3-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-compile-v3'
JOB='qeq-cho105-paired-operator-runtime-v4-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v4'
SCHEMA='cho105-paired-operator-runtime-v4'
RUNTIME_STATUS='PASS_CHO105_PAIRED_COMPONENT_READBACK_ONLY'
need=c.need;identity=c.identity
def read(path):return c.closed_json(c.read(path,16*1024**2))
def write(path,value):return driver.write_json(path,value)
def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(identity(raw)['sha256']==pin,'Pinned helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m
def driver_contract():return dict(status='PASS_ABI7_COMPONENT_READBACK_ONLY',runtime_sessions_requested=1,
    entrypoint_calls=16,H_calls=8,SUM_calls=8,matrix_h2d_operations=0,compiler_invocations=0,automatic_retry=False,
    cold_start=True,pilot_abi=7,sdk_stop_returned=True,readback_complete=True,numerical_correctness_proven=False,
    performance_claimed=False,full_solver_qualified=False,complete_gather_verified=False)
def parent():
    raw=c.read(PARENT,100000);need(identity(raw)['sha256']==PARENT_SHA,'Pinned qualified CHO-v3 outer')
    detached=load(DETACHED,'paired_detached',DETACHED_SHA)
    text=raw.decode()
    for old in ('import contract as c','import driver','import detached'):
        need(text.count(old)==1,'Exact import injection');text=text.replace(old,'# dependency injected by reviewed paired adapter')
    m=types.ModuleType('paired_parent_outer');m.__file__=str(PARENT);m.__dict__.update(c=c,driver=driver,detached=detached)
    exec(compile(text,str(PARENT)+':paired','exec'),m.__dict__)
    for key in ('HERE','OUT','COMPILE_BASE','COMPILED','COMPILE_JOB','COMPILE_NAMESPACE','JOB','NAMESPACE','SCHEMA','RUNTIME_STATUS'):
        setattr(m,key,globals()[key])
    m.BASE=ROW;m.ROOT=WORKSPACE;m.ABI=7;m.driver_contract=driver_contract
    # This component proves operator static fit, not resident solver static fit.
    code=detached.function(text,'compile_gate').replace("op['resident_static_fit_proven']", "op['operator_static_fit_proven']").replace('resident_static_fit_proven=True','operator_static_fit_proven=True')
    code=code.replace("and op['input_arrays_sha256']=='"+metadata.ACTUAL+"'", "and metadata.admit_record(op,expected,c.CANDIDATE_SHA)")
    need('metadata.admit_record' in code and metadata.ACTUAL not in code,'Replace only metadata hash equality')
    code=code.replace('    return result', '    result["preserved_compile_metadata_defect"]=metadata.independent_join(COMPILED,load,read)\n    return result')
    m.metadata=metadata
    exec(code,m.__dict__)
    return m
def bounds(seconds=1200):return parent().bounds(seconds)
def compile_gate(receipt):return parent().compile_gate(receipt)
def sources(receipt,memory_end,pins,runtime_seconds=1200):
    m=parent();made=m.sources(receipt,memory_end,pins,runtime_seconds)
    remote=made['remote_once.py'].decode()
    replacements=[
        ("candidate['parameters']==PARAMS", "candidate['params']==dict(pcols=7,prows=5) and candidate['geometry']==[7,5]"),
        ("candidate['external_starts_max']==1", "candidate['rows']==105 and candidate['owners']==35 and candidate['capacity']==196"),
        ("candidate['abi_version']==7 and candidate['epoch_range']==[1,400] and candidate['ordinary_mode']==0",
         "candidate['abi_version']==7 and candidate['schema']=='cho105-paired-operator-source-v1' and candidate['entrypoints']==['start','start_sum'] and candidate['solver_implemented'] is False"),
        ('h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1','h2d_calls=24,start_launch_calls=8,sum_launch_calls=8,d2h_calls=113,stop_calls=1'),
        ('start_entrypoints_max=1, H_applications_max=400','start_entrypoints_max=16, H_applications_max=8'),
        ("manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 400","manifest['start_entrypoints_max'] == 16 and manifest['H_applications_max'] == 8"),
        ('One cold ABI5 selective/exact full P2 solve; no compiler.','One ABI7 paired-component qualification; eight H and eight SUM calls, no solver.'),
        ('One fixed cold full-solver input on retained geometry','One fixed eight-H/eight-SUM component session'),
        ('full_solver_requested=True','full_solver_requested=False'),
        ('full_solver_terminal_readback_complete=True','component_readback_complete=True'),
        ('One cold full P2 solve scope','One eight-H/eight-SUM component scope')]
    for old,new in replacements:
        need(old in remote,'Exact paired remote anchor '+old);remote=remote.replace(old,new)
    # This exact recorded field is malformed; never treat it as a matrix SHA.
    old="and operation['input_arrays_sha256'] == '"+metadata.ACTUAL+"'"
    new="and operation['input_arrays_sha256'] == '"+metadata.MALFORMED+"' and COMPILE_RECEIPT_SHA == '"+metadata.RECEIPT+"' and item(files['provenance/operation.json'])['sha256'] == '"+metadata.OP_SHA+"'"
    need(remote.count(old)==1,'One preserved operation metadata check');remote=remote.replace(old,new)
    old="'Qualified original represented matrix'"
    need(remote.count(old)==1,'One metadata scope label');remote=remote.replace(old,"'Exact preserved malformed compile metadata; matrix established independently'")
    old="    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),"
    new="    need(candidate['carried_parent_files']['matrix-arrays.npz']==dict(bytes=14680,sha256='"+metadata.ACTUAL+"'),'Correct matrix identity in exact candidate')\n"+old
    need(remote.count(old)==1,'Candidate matrix provenance insertion');remote=remote.replace(old,new)
    remote=remote.replace('cold_start=True, pilot_abi=7, geometry=[7,5], full_solver_requested=False,',
        "cold_start=True, pilot_abi=7, geometry=[7,5], full_solver_requested=False, compile_operation_metadata_defect_disclosed=True, recorded_matrix_field_valid_sha256=False,")
    made['remote_once.py']=remote.encode()
    launch=made['launch_once.py'].decode()
    launch=m.replace(launch,'WORKSPACE=HERE.parents[3]','WORKSPACE=HERE.parents[4]')
    launch=m.replace(launch,"COMPILE=HERE.parent/'compile_tools/abi7'","COMPILE=HERE.parent/'compile_control_v3'")
    old="old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi7'"
    launch=m.replace(launch,old,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/paired_operator_v1/compile_control_v3'")
    launch=m.replace(launch,"CANDIDATE=HERE.parent/'source_tools/candidate-abi7-v1'","CANDIDATE=HERE.parent/'candidate-v2'")
    launch=launch.replace('start_entrypoints_max=1,H_applications_max=400','start_entrypoints_max=16,H_applications_max=8')
    made['launch_once.py']=launch.encode()
    made['acknowledge_once.py']=m.replace(made['acknowledge_once.py'].decode(),'TRANSPORT = HERE.parents[3]','TRANSPORT = HERE.parents[4]').encode()
    made['collector.py']=m.replace(made['collector.py'].decode(),'Path(__file__).resolve().parents[2]','Path(__file__).resolve().parents[3]').encode()
    life=m.replace(made['lifecycle.py'].decode(),'cho105-abi6-full-runtime-v3',SCHEMA)
    life=m.replace(life,'start_entrypoints_max=1,H_applications_max=400','start_entrypoints_max=16,H_applications_max=8')
    life=life.replace('one_cold_CHO105_ABI6_progress_solve','one_CHO105_ABI7_paired_component_session')
    made['lifecycle.py']=life.encode()
    for name,raw in made.items():compile(raw,name,'exec')
    return made
def qualification_paths():
    m=parent();paths={n:HERE/n for n in ('prepare_outer.py','finalize_outer.py','contract.py','fixture.py','driver.py','audit.py',
        'check_session.py','compile_metadata.py','derive.py','test_actual.py','tests-v1/result.json','PLAN.md','METADATA_DEFECT.md','changes.diff')}
    paths.update({'prior-core-freeze':HERE.parent/'qualification_v3/CORE_SOURCE_FREEZE.json',
        'prior-core-tests':HERE.parent/'qualification_v3/core-tests-v1/result.json',
        'prior-outer-tests':HERE.parent/'qualification_v3/outer-tests-v1/result.json',
        'prior-prepare-failure':HERE.parent/'qualification_v3/prepare-bound-v1/result.json',
        'parent-CHO-v3-prepare':PARENT,'parent-detached':DETACHED,'compile-deriver':COMPILE_BASE/'derive.py',
        'paired-candidate':HERE.parent/'candidate-v2/manifest.json','actual-matrix-archive':HERE.parent/'candidate-v2/matrix-arrays.npz',
        'parent-CHO-v3-finalizer':PARENT.parent/'finalize_outer_v3.py','preserved-input-manifest':FIXTURE/'manifest.json',
        'mock-main-helper':PARENT.parent.parent/'mock_remote_preflight.py'})
    for n in m.TEMPLATE_PINS:paths['transport-parent-'+n]=m.TEMPLATES/n
    paths.update(m.detached.qualification_paths());return paths

def prepare(receipt,fixture_sha):
    need(not OUT.exists(),'Fresh component runtime controls');need(fixture_sha==FIXTURE_SHA,'Exact preserved input-only fixture');m=parent();b=bounds();admission=compile_gate(receipt)
    rec=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json',receipt)
    c.load_fixture(FIXTURE,fixture_sha)
    paths={n:COMPILED/n for n in rec['files'] if n.startswith('build/')};paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in m.RECORDS.items():need(driver.file_id(COMPILED/name)==rec['files'][name],'Compile record '+name);paths[target]=COMPILED/name
    paths.update({'simulator_driver.py':HERE/'driver.py','contract.py':HERE/'contract.py',
        'fixture/manifest.json':FIXTURE/'manifest.json','fixture/driver-inputs.npz':FIXTURE/'driver-inputs.npz'})
    files={n:p.read_bytes() for n,p in paths.items()}
    pins=dict(cold_start=True,pilot_abi=7,geometry=[7,5],compile_records=m.RECORDS,
        nonbuild_files={n:identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=m.driver_cli(receipt,fixture_sha),driver_contract=driver_contract())
    made=sources(receipt,memory['max_low_memory_end'],pins);files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=identity(files['process_support.py'])
    made=sources(receipt,memory['max_low_memory_end'],pins);scope=dict(__name__='paired_local_preparation',__file__=str(OUT/'remote_once.py'))
    exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope);need(scope['BOUNDS']==b,'Fixed component watchdogs')
    files['remote_once.py']=made['remote_once.py'];proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','paired_elf');ini=load(COMPILED/'elf_initializers.py','paired_initializers')
    need(elf.inspect_build(COMPILED/'build',c.PARAMS,fabric_width=14,offset_x=4,offset_y=1)==memory,'Every ELF replayed')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'Every CSR initializer replayed')
    qualified={}
    for name,p in qualification_paths().items():
        raw=p.read_bytes();qualified[name]=dict(path=str(p.resolve()),identity=identity(raw))
        if name.endswith('/result.json'):
            t=c.closed_json(raw);need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Bounded passing tests '+name)
    OUT.mkdir()
    for name,raw in made.items():
        with (OUT/name).open('xb') as f:f.write(raw)
    for name in ('remote_once.py','process_support.py'):paths[name]=OUT/name
    result=dict(status='PASS_LOCAL_PAIRED_COMPONENT_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,fixture_manifest_sha256=fixture_sha,
        compile_admission=admission,outputs={n:identity(raw) for n,raw in made.items()},local_qualification=qualified,provenance=proof,
        package_sources={n:dict(path=str(p.resolve()),identity=identity(files[n])) for n,p in paths.items()},network_connections=0,
        runtime_sessions=0,compiler_calls=0,bounds=b,deadline_seconds=2100,automatic_retry=False,requires_external_component_and_exact_ACK_audits=True)
    write(OUT/'preparation.json',result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-receipt-sha256',required=True);p.add_argument('--fixture-manifest-sha256',required=True)
    a=p.parse_args();print(json.dumps(prepare(a.compile_receipt_sha256,a.fixture_manifest_sha256),indent=2))
