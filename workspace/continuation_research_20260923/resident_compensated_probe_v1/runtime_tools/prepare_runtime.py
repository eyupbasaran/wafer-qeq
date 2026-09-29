"""Source-only ABI4 runtime preparation, gated by a future successful compile ACK."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[2]
OUT=BASE/'runtime_control_v1'
DRIVER=BASE/'driver_tools'
COMPILE_BASE=BASE/'compile_control_v1'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
CANDIDATE=BASE/'source_tools/candidate-v2'
CANDIDATE_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
COMPILE_JOB='qeq-resident-compensated-probe-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE'
JOB='qeq-resident-compensated-probe-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-resident-compensated-probe-20260923-runtime-v1'
RUNTIME_STATUS='PASS_RESIDENT_COMPENSATED_PROBE_READBACK_ONLY'
PARENT=BASE.parent/'compensated_repeat_v1/runtime_tools/prepare_runtime.py'
PARENT_SHA='974db6ccbc442eb484c38d82da795f55c4d440b5c0c87c3b1d24526fff72ce97'
DRIVER_SHA='23bdc0e99249a29effa44e4112599ed501fb26e03601a7f17e3681fb7dd1dc75'
HELPERS_SHA='04ff3481e4d48fb6955a0df460b6c240223bd53431a938a7d946dcfd4a1bc4d3'
INPUT_SHA='f6d63373e7b241afbedd86d0280a36d39798b89ec034110c718308350891c398'
BOUNDS=dict(runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640,transport_seconds=5880,
    hostlog_limit_bytes=8*1024*1024,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(raw):return dict(bytes=len(raw),sha256=sha(raw))
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def replace(s,a,b,count=1):
    need(s.count(a)==count,'Exact source anchor '+a[:80]);return s.replace(a,b)
def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(sha(raw)==pin,'Pinned local helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m
def repeat_parent():
    m=load(PARENT,'resident_parent_runtime',PARENT_SHA)
    m.JOB=JOB;m.NAMESPACE=NAMESPACE;m.COMPILE_BASE=COMPILE_BASE;m.COMPILED=COMPILED
    m.CANDIDATE_SHA=CANDIDATE_SHA;m.COMPILE_JOB=COMPILE_JOB;m.COMPILE_NAMESPACE=COMPILE_NAMESPACE;m.COMPILE_STATUS=COMPILE_STATUS
    return m
def compile_gate():return repeat_parent().compile_gate()
def driver_cli(receipt):
    pairs=[('build','{ROOT}/build'),('input','{ROOT}/fixture/native-inputs.npz'),('output','{ROOT}/output'),
        ('candidate-manifest','{ROOT}/candidate-manifest.json'),('expected-candidate-sha256',CANDIDATE_SHA),
        ('compile-receipt','{ROOT}/provenance/compile-receipt.json'),('expected-receipt-sha256',receipt)]
    return [v for a,b in pairs for v in ('--'+a,b)]
def driver_contract():
    return dict(status='PASS_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
        matrix_h2d_operations=0,compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,
        host_roundtrips_between_updates=0,sdk_stop_returned=True,readback_complete=True,
        input_terminal_echo_exact=True,numerical_correctness_proven=False,full_solver_qualified=False)

def sources(receipt_sha,memory_end,pins):
    need(re.fullmatch('[0-9a-f]{64}',receipt_sha) is not None,'Explicit actual compile receipt')
    need(type(memory_end) is int and 0<memory_end<=48128,'Prospective inspected static memory bound')
    parent=repeat_parent().parent()
    out=parent['sources'](receipt_sha,COMPILE_JOB,COMPILE_NAMESPACE,COMPILE_STATUS,memory_end,pins)
    s=out['remote_once.py'].decode()
    s=replace(s,"PINS.get('checkpoint_update') == 55","PINS.get('resident_abi') == 4 and PINS.get('H_applications_max') == 3")
    s=replace(s,"'Exactly one frozen q55 screen on retained geometry'","'One ABI4 resident start and at most three ordinary H applications'")
    anchor='    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),'
    s=replace(s,anchor,
        "    candidate=json.loads(files['candidate-manifest.json'])\n"
        "    need(item(files['candidate-manifest.json'])==receipt['files']['candidate-manifest.json']\n"
        "         and item(files['candidate-manifest.json'])['sha256']=="+repr(CANDIDATE_SHA)+",'Exact compiled ABI4 source manifest')\n"
        "    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources']\n"
        "         and len(candidate['sources'])==1009,'All ABI4 source identities')\n"
        "    need(candidate['abi_version']==4 and candidate['external_starts_max']==1 and candidate['max_h_epochs']==3\n"
        "         and candidate['physical_H_sequence']==[0,0,0] and candidate['logical_H_sequence']==[0,1,0],'Frozen resident scope')\n"+anchor)
    s=replace(s,'checkpoint_update=55, geometry=[40,25], full_solver=False,','resident_abi=4, H_applications_max=3, geometry=[40,25], full_solver=False,')
    s=replace(s,"checkpoint_manifest=extras['checkpoint/native-manifest.json']","input_manifest=extras['fixture/native-manifest.json']")
    a=s.index('def verify_driver_result(');b=s.index('def interrupt(',a)
    s=s[:a]+'''def verify_driver_result(value):
    for name,want in PINS['driver_contract'].items():
        need(type(value.get(name)) is type(want) and value[name]==want,'Exact resident driver outcome '+name)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,
        h2d_calls=1,start_launch_calls=1,d2h_calls=28,stop_calls=1),'One uninterrupted resident session')
    need(value['root']==dict(owner=999,x=39,y=24),'Exact diagnostic root')

'''+s[b:]
    for old,new,count in [
        ('start_entrypoints_max=1, H_applications_max=1, checkpoint_update=55,','start_entrypoints_max=1, H_applications_max=3, resident_abi=4,',1),
        ("manifest['schema'] == 'parallel-checkpoint55-screen-v1'","manifest['schema'] == 'resident-compensated-probe-runtime-v1'",1),
        ("manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 1","manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 3",1),
        ("'Single ordinary product scope'","'One-start resident three-H diagnostic scope'",1),
        ("status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'",'status='+repr(RUNTIME_STATUS),1),
        ('One ordinary product of a frozen CPU checkpoint; no solver or compiler.','One resident ABI4 three-H diagnostic; no compiler or full solve.',1)]:s=replace(s,old,new,count)
    launch=out['launch_once.py'].decode()
    for old,new in [
        ("old=WORKSPACE/'continuation_research_20260923/compensated_spmv_compile_v1'","old=WORKSPACE/'continuation_research_20260923/resident_compensated_probe_v1/compile_control_v1'"),
        ("schema='parallel-checkpoint55-screen-v1'","schema='resident-compensated-probe-runtime-v1'"),
        ('start_entrypoints_max=1,H_applications_max=1,','start_entrypoints_max=1,H_applications_max=3,'),
        ("action='one_q55_parallel_product_accuracy_screen'","action='resident_ABI4_three_H_diagnostic'")]:launch=replace(launch,old,new)
    ack=replace(out['acknowledge_once.py'].decode(),'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',RUNTIME_STATUS,2)
    out['remote_once.py']=s.encode();out['launch_once.py']=launch.encode();out['acknowledge_once.py']=ack.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out

def prepare(receipt_sha):
    need(not OUT.exists(),'Fresh runtime controls only; no overwrite')
    admission=compile_gate().require_completed_compile(receipt_sha)
    receipt=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    driver=load(DRIVER/'probe_driver.py','resident_prepared_driver',DRIVER_SHA)
    driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',CANDIDATE_SHA,
        COMPILED/'retrieval-manifest.json',receipt_sha)
    need(sha((DRIVER/'helpers.json').read_bytes())==HELPERS_SHA,'Frozen local helper derivation')
    for name,pin in read(DRIVER/'helpers.json')['files'].items():need(identity((DRIVER/name).read_bytes())==pin,'Frozen ABI/helper '+name)
    driver.load_input(DRIVER/'fixture-v1/native-inputs.npz')
    parent=repeat_parent().parent();records=dict(parent['RECORDS']);records['candidate-manifest.json']='candidate-manifest.json'
    paths={n:COMPILED/n for n in receipt['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in records.items():
        path=COMPILED/name;need(identity(path.read_bytes())==receipt['files'][name],'Bound compile record '+name);paths[target]=path
    paths['simulator_driver.py']=DRIVER/'probe_driver.py'
    for name in ('native-manifest.json','native-inputs.npz'):paths['fixture/'+name]=DRIVER/'fixture-v1'/name
    need(sha(paths['fixture/native-inputs.npz'].read_bytes())==INPUT_SHA,'Exact immutable input-only fixture')
    paths['process_support.py']=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1/process_support.py'
    files={n:p.read_bytes() for n,p in paths.items()}
    pins=dict(resident_abi=4,H_applications_max=3,geometry=[40,25],compile_records=records,
        nonbuild_files={n:identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt_sha),driver_contract=driver_contract())
    outputs=sources(receipt_sha,memory['max_low_memory_end'],pins)
    scope=dict(__file__=str(OUT/'remote_once.py'),__name__='resident_local_preflight')
    exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    need(scope['BOUNDS']==BOUNDS,'Fixed runtime bounds')
    files['remote_once.py']=outputs['remote_once.py'];proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','resident_elf_preflight');ini=load(COMPILED/'elf_initializers.py','resident_initializer_preflight')
    need(elf.inspect_build(COMPILED/'build',scope['PARAMS'],fabric_width=47,offset_x=4,offset_y=1)==memory,'All1000 ELF replay')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'All matrix coefficient replay')
    qp={'prepare_runtime.py':Path(__file__),'test_runtime.py':HERE/'test_runtime.py','runtime-tests':HERE/'tests-v2/result.json',
        'finalize.py':HERE/'finalize.py','test_finalize.py':HERE/'test_finalize.py','finalize-tests':HERE/'finalize-tests-v1/result.json',
        'runtime-protocol':HERE/'PROTOCOL.md',
        'driver-tests':DRIVER/'driver-tests-v1/result.json','session-tests':DRIVER/'session-tests-v2/result.json',
        'audit-tests':DRIVER/'audit-tests-v2/result.json','driver':DRIVER/'probe_driver.py','helpers':DRIVER/'helpers.json',
        'audit':DRIVER/'audit.py','raw-session-audit':DRIVER/'capture_session.py','protocol-adapter':DRIVER/'protocol_adapter.py',
        'source-manifest':CANDIDATE/'manifest.json','compile-ack':COMPILE_BASE/'acknowledgement-v1/result.json',
        'compile-result':COMPILE_BASE/'attempt-v1/result.json','parent':PARENT,
        'parent-prepare':BASE.parent/'compensated_checkpoint_screen_v1/prepare_runtime.py',
        'parent-derive':BASE.parent/'compensated_checkpoint_screen_v1/derive.py',
        'compile-gate':BASE.parent/'matched_ordinary_checkpoint_screen_v1/compile_evidence.py'}
    qualification={}
    for name,path in qp.items():
        raw=path.read_bytes();qualification[name]=dict(path=str(path.resolve()),identity=identity(raw))
        if name.endswith('tests'):
            r=json.loads(raw);need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Bounded local tests '+name)
    OUT.mkdir()
    for name,raw in outputs.items():
        with (OUT/name).open('xb') as f:f.write(raw)
    paths['remote_once.py']=OUT/'remote_once.py';paths['process_support.py']=OUT/'process_support.py'
    result=dict(status='PASS_LOCAL_RESIDENT_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt_sha,
        compile_admission=admission,outputs={n:identity(raw) for n,raw in outputs.items()},local_qualification=qualification,
        provenance=proof,package_sources={n:dict(path=str(p.resolve()),identity=identity(files[n])) for n,p in paths.items()},
        network_connections=0,runtime_sessions=0,compiler_calls=0,bounds=BOUNDS,deadline_seconds=6300,
        automatic_retry=False,requires_external_raw_session_numerical_and_ACK_audits=True)
    write(OUT/'preparation.json',result)
    print(json.dumps(dict(status=result['status'],compile_receipt_sha256=receipt_sha,bounds=BOUNDS),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-receipt-sha256',required=True)
    prepare(p.parse_args().compile_receipt_sha256)
