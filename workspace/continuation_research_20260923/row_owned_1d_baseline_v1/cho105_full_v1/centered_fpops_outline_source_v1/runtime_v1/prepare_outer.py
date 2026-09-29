"""Deferred detached ABI8 full solve. Actual compile and component qualification required."""
import argparse,hashlib,importlib.util,json,re,sys,types
from pathlib import Path
import contract as c
import driver
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2];ROOT=HERE.parents[4]
PARENT=BASE/'cho105_full_v1/runtime_tools/abi6/prepare_outer_v3.py'
PARENT_SHA='5213531964a0905fc1b35b15f01ed0b3e4b8592e6c2a7cdf8188a59218a344dd'
DETACHED=PARENT.parent/'detached.py'
DETACHED_SHA='dc9cd81bfe3f16046c04c57d294b801b566fc93c2524504bb91c4aa19c6a5604'
OUT=HERE.parent/'runtime_control_v1'
COMPILE_BASE=HERE.parent/'compile_control_v1';COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-cho105-centered-fpops-outline-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-compile-v1'
JOB='qeq-cho105-centered-fpops-outline-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-runtime-v1'
SCHEMA='cho105-centered-fpops-outline-runtime-v1'
RUNTIME_STATUS='PASS_CHO105_CENTERED_FPOPS_OUTLINE_TERMINAL_READBACK_ONLY'
need=c.need;identity=c.identity

def read(p):return c.closed_json(c.read(p,16*1024**2))
def write(p,v):return driver.write_json(p,v)
def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(identity(raw)['sha256']==pin,'Pinned source '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m
def driver_contract():return dict(status='PASS_ABI8_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
    matrix_h2d_operations=0,compiler_invocations=0,automatic_retry=False,cold_start=True,pilot_abi=8,
    sdk_stop_returned=True,readback_complete=True,numerical_correctness_proven=False,performance_claimed=False,
    full_solver_qualified=False,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False)
def parent():
    raw=c.read(PARENT,100000);need(identity(raw)['sha256']==PARENT_SHA,'Pinned qualified CHO outer')
    detached=load(DETACHED,'ABI8_qualified_detached',DETACHED_SHA);text=raw.decode()
    for line in ('import contract as c','import driver','import detached'):
        need(text.count(line)==1,'Exact dependency injection');text=text.replace(line,'# injected reviewed dependency')
    m=types.ModuleType('ABI8_parent_outer');m.__file__=str(PARENT);m.__dict__.update(c=c,driver=driver,detached=detached)
    exec(compile(text,str(PARENT)+':ABI8','exec'),m.__dict__)
    for name in ('HERE','BASE','ROOT','OUT','COMPILE_BASE','COMPILED','COMPILE_JOB','COMPILE_NAMESPACE','JOB','NAMESPACE','SCHEMA','RUNTIME_STATUS'):setattr(m,name,globals()[name])
    m.ABI=8;m.driver_contract=driver_contract
    return m
def bounds(seconds):return parent().bounds(seconds)
def component_gate():
    # The full compile adapter owns the evolving component receipt/final-audit
    # join. Runtime replays that same reviewed gate instead of inventing a second
    # accepted-component format. The method/source is frozen in preparation.
    path=COMPILE_BASE/'derive.py';need(path.is_file(),'Actual reviewed full compile adapter required')
    m=load(path,'ABI8_compile_component_admission','0a3919baf267b8442ae13e5c0334ca222ad46d0f537f2949da80f60490a734c9')
    recorded=read(COMPILE_BASE/'derivation.json')['predecessor']
    proof=m.predecessor(recorded['receipt_sha256'])
    need(proof==recorded,'Exact successful component qualification retained by full compile')
    return proof
def static_gate():
    path=HERE.parents[1]/'helper_outline_static_comparison_v1/result-B-v1/result.json'
    raw=c.read(path,16*1024**2);need(identity(raw)['sha256']=='f6119423d534e6b4e16d941cc033121c7723d52cdbf89b392a89cbe0b5a3c6e6','Fixed actual B static evidence')
    result=c.closed_json(raw)
    need(result['status']=='PASS_MATCHED_HELPER_OUTLINE_STATIC_COMPARISON' and result['variant']=='B'
        and result['variant_candidate_manifest_sha256']==c.CANDIDATE_SHA
        and result['variant_receipt_sha256']=='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289'
        and result['preset_static_target_met'] is True and result['required_saved_max_compute_text_bytes']==6144,'Prospective B capacity target met')
    return dict(path=str(path.resolve()),identity=identity(raw),static_gate_passed=True,dynamic_qualification_pending=True)

def compile_gate(receipt):
    need(receipt=='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289','Actual fixed B compile required')
    static=static_gate()
    proof=parent().compile_gate(receipt)
    proof['component_qualification']=component_gate()
    proof['static_helper_outline_eligibility']=static
    return proof
def sources(receipt,memory_end,pins,runtime_seconds=1200):
    m=parent();made=m.sources(receipt,memory_end,pins,runtime_seconds)
    remote=made['remote_once.py'].decode()
    changes=[("candidate['parameters']==PARAMS","candidate['params']==PARAMS and candidate['geometry']==[7,5]"),
        ("candidate['external_starts_max']==1","candidate['entrypoints']==['start'] and candidate['n']==105 and candidate['owners']==35 and candidate['capacity']==196"),
        ("candidate['abi_version']==8 and candidate['epoch_range']==[1,400] and candidate['ordinary_mode']==0",
         "candidate['abi_version']==8 and candidate['schema']=='cho105-centered-fpops-outline-source-v1' and candidate['max_H_traversals']==825 and candidate['max_updates_per_RHS']==400 and candidate['max_correction_rounds']==8 and candidate['final_online_eta']==5e-7 and candidate['final_neutrality']==2**-24"),
        ('h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1','h2d_calls=1,start_launch_calls=1,d2h_calls=32,stop_calls=1'),
        ('H_applications_max=400','H_applications_max=825'),("manifest['H_applications_max'] == 400","manifest['H_applications_max'] == 825"),
        ('One cold ABI5 selective/exact full P2 solve; no compiler.','One cold centered paired auxiliary ABI8 solve; no compiler.'),
        ('One cold full P2 solve scope','One cold paired auxiliary full solve scope')]
    for old,new in changes:
        need(old in remote,'Exact ABI8 remote anchor '+old);remote=remote.replace(old,new)
    remote=m.replace(remote,"elf.inspect_build(ROOT/'build', PARAMS, fabric_width=14, offset_x=4, offset_y=1)","elf.inspect_build(ROOT/'build', {'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'}, fabric_width=14, offset_x=4, offset_y=1)")
    remote=m.replace(remote,"elf.recheck(ROOT/'build', memory, PARAMS)","elf.recheck(ROOT/'build', memory, {'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'})")
    need(remote.count('os.getuid() == 1000')==1 and 'os.getuid() == 35' not in remote,'UID1000 separate from35 PEs')
    made['remote_once.py']=remote.encode()
    launch=made['launch_once.py'].decode()
    for old,new in [('WORKSPACE=HERE.parents[3]','WORKSPACE=HERE.parents[4]'),
        ("COMPILE=HERE.parent/'compile_tools/abi8'","COMPILE=HERE.parent/'compile_control_v1'"),
        ("CANDIDATE=HERE.parent/'source_tools/candidate-abi8-v1'","CANDIDATE=HERE.parent/'candidate-v1'"),
        ("old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi8'",
         "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/centered_fpops_outline_source_v1/compile_control_v1'")]:launch=m.replace(launch,old,new)
    launch=launch.replace('H_applications_max=400','H_applications_max=825');made['launch_once.py']=launch.encode()
    made['acknowledge_once.py']=m.replace(made['acknowledge_once.py'].decode(),'TRANSPORT = HERE.parents[3]','TRANSPORT = HERE.parents[4]').encode()
    made['collector.py']=m.replace(made['collector.py'].decode(),'Path(__file__).resolve().parents[2]','Path(__file__).resolve().parents[3]').encode()
    life=m.replace(made['lifecycle.py'].decode(),'cho105-abi6-full-runtime-v3',SCHEMA)
    life=life.replace('H_applications_max=400','H_applications_max=825').replace('one_cold_CHO105_ABI6_progress_solve','one_cold_CHO105_ABI8_centered_fpops_outline_solve')
    made['lifecycle.py']=life.encode()
    for n,b in made.items():compile(b,n,'exec')
    return made
def qualification_paths():
    out={n:HERE/n for n in ('prepare_outer.py','finalize_outer.py','derive.py','driver.py','contract.py','check_session.py','prepare_fixture.py','finalize.py',
        'test_runtime.py','tests-v1/result.json','PROTOCOL.md','validate_actual.py')}
    out.update({'unchanged-terminal-auditor':HERE.parents[1]/'paired_auxiliary_source_v1/audit_terminal.py','terminal-tests':HERE.parents[1]/'paired_auxiliary_source_v1/audit-tests-v2/result.json',
        'terminal-test-source':HERE.parents[1]/'paired_auxiliary_source_v1/test_audit_terminal.py','full-candidate':HERE.parent/'candidate-v1/manifest.json',
        'parent-CHO-prepare':PARENT,'parent-CHO-detached':DETACHED,'parent-CHO-finalizer':PARENT.parent/'finalize_outer_v3.py',
        'full-compile-deriver':COMPILE_BASE/'derive.py'})
    out.update({'preserved-v1-inner-tests':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v1/tests-v1/result.json','preserved-v1-outer-tests':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v1/outer-tests-v1/result.json'})
    out.update({'preserved-v2-freeze':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v2/FINAL_SOURCE_FREEZE.json','preserved-v2-tests':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v2/tests-v2/result.json'})
    out.update({'uncentered-final-source-freeze':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/FINAL_SOURCE_FREEZE.json','uncentered-actual-preparation-tests':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/tests-v2/result.json','real-ELF-SDK-standin-source':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/real_remote_main.py'})
    m=parent();out.update(m.detached.qualification_paths())
    for n in m.TEMPLATE_PINS:out['transport-parent-'+n]=m.TEMPLATES/n
    out.update({'accepted-centered-preparation':HERE.parents[1]/'centered_auxiliary_source_v1/runtime_control_v1/preparation.json',
        'accepted-centered-final-audit':HERE.parents[1]/'centered_auxiliary_source_v1/native-final-audit-v1/result.json',
        'fixed-B-static-comparison':HERE.parents[1]/'helper_outline_static_comparison_v1/result-B-v1/result.json',
        'accepted-centered-tests':HERE.parents[1]/'centered_auxiliary_source_v1/runtime_v1/tests-v1/result.json'})
    return out

def prepare(receipt,runtime_seconds,fixture_sha):
    need(type(runtime_seconds) is int and runtime_seconds==1200,'Fixed1200-second B runtime bound')
    b=bounds(runtime_seconds);need(not OUT.exists(),'Fresh future ABI8 operation controls')
    admission=compile_gate(receipt);m=parent();rec=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json',receipt)
    c.load_fixture(HERE/'fixture-v1',fixture_sha)
    paths={n:COMPILED/n for n in rec['files'] if n.startswith('build/')};paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,n in m.RECORDS.items():need(driver.file_id(COMPILED/n)==rec['files'][n],'Exact compile record');paths[target]=COMPILED/n
    paths.update({'simulator_driver.py':HERE/'driver.py','contract.py':HERE/'contract.py','fixture/manifest.json':HERE/'fixture-v1/manifest.json','fixture/driver-inputs.npz':HERE/'fixture-v1/driver-inputs.npz'})
    files={n:path.read_bytes() for n,path in paths.items()}
    pins=dict(cold_start=True,pilot_abi=8,geometry=[7,5],compile_records=m.RECORDS,nonbuild_files={n:identity(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=m.driver_cli(receipt,fixture_sha),driver_contract=driver_contract())
    made=sources(receipt,memory['max_low_memory_end'],pins,runtime_seconds);files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=identity(files['process_support.py'])
    made=sources(receipt,memory['max_low_memory_end'],pins,runtime_seconds);scope=dict(__name__='ABI8_local_package_preflight',__file__=str(OUT/'remote_once.py'))
    exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope);need(scope['BOUNDS']==b,'Fixed prospective bounds');files['remote_once.py']=made['remote_once.py'];proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','ABI8_memory_replay');ini=load(COMPILED/'elf_initializers.py','ABI8_CSR_replay')
    need(elf.inspect_build(COMPILED/'build',{'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'},fabric_width=14,offset_x=4,offset_y=1)==memory,'Complete35-ELF memory replay')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'Complete CSR initializer replay')
    qualified={}
    for n,path in qualification_paths().items():
        raw=path.read_bytes();qualified[n]=dict(path=str(path.resolve()),identity=identity(raw))
        if n.endswith('/result.json') or n=='terminal-tests':
            t=c.closed_json(raw);need(t['passed'] and t['known_terminated'] and t['returncode']==0 and t['failure'] is None,'Bounded source tests '+n)
    OUT.mkdir()
    for n,raw in made.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):paths[n]=OUT/n
    result=dict(status='PASS_LOCAL_CHO105_ABI8_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,fixture_manifest_sha256=fixture_sha,
        compile_admission=admission,outputs={n:identity(v) for n,v in made.items()},local_qualification=qualified,provenance=proof,
        package_sources={n:dict(path=str(path.resolve()),identity=identity(files[n])) for n,path in paths.items()},
        network_connections=0,runtime_sessions=0,compiler_calls=0,bounds=b,automatic_retry=False,requires_exact_ACK_and_terminal_audit=True)
    write(OUT/'preparation.json',result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-receipt-sha256',required=True);p.add_argument('--fixture-manifest-sha256',required=True);p.add_argument('--runtime-seconds',type=int,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.compile_receipt_sha256,a.runtime_seconds,a.fixture_manifest_sha256),indent=2))
