"""Local-only preparation of the fixed q55/q48/q55 reset screen.

Actual successful repeat compilation and its exact acknowledged receipt are
required. This file never connects, compiles, invokes SDK, or runs a source case.
"""
import argparse
import ast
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
COMPILE_BASE=BASE/'compile_control_v1'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
DRIVER=BASE/'driver_tools'
OLD=BASE.parent/'parallel_checkpoint_screen_v1'
PARENT=BASE.parent/'compensated_checkpoint_screen_v1'
FIXTURE=OLD/'numerics/fixture-v1'
FIXTURE_SHA='1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'
CANDIDATE_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
COMPILE_JOB='qeq-compensated-repeat-spmv-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-compensated-repeat-spmv-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_COMPENSATED_REPEAT_OPERATOR'
JOB='qeq-compensated-repeat-checkpoint-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-compensated-repeat-checkpoint-20260923-runtime-v1'
BOUNDS=dict(runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640,transport_seconds=5880,
    hostlog_limit_bytes=8*1024*1024,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)
PINS={
    'parent-derive':'054827acd3f9766bf6c27826261acbcb44ca06733b2f5b58b36c91119f5948bb',
    'parent-prepare':'6f88883d7e6b9a29c1b1e58fca4878d72d96dc8f5dfd01894a4396cc74ddf69d',
    'compile-evidence':'b36d2cfc864856489470b07d8e564b817176f0d02e4b7b49bb05284e4e960f28',
    'numerics':'6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6',
    'driver':'61b07744f7cd20ddc24e40054dd6f2a79de6138a264dbaf3ffb6c91df9e9e3bc',
    'audit':'ad6c0f6c58d2d893df276889bf7f42b44bbb34942dd49bd010728949670865d6',
}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(raw):return dict(bytes=len(raw),sha256=sha(raw))
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def replace(raw,old,new,count=1):
    need(raw.count(old)==count,'Exact adaptation anchor: '+old[:70]);return raw.replace(old,new)
def load(path,name,pin=None):
    path=Path(path)
    if pin:need(sha(path.read_bytes())==pin,'Pinned local helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod;spec.loader.exec_module(mod);return mod

def compile_gate():
    path=BASE.parent/'matched_ordinary_checkpoint_screen_v1/compile_evidence.py'
    m=load(path,'repeat_compile_evidence',PINS['compile-evidence'])
    m.BASE=COMPILE_BASE;m.ROOT=COMPILED;m.CANDIDATE_SHA=CANDIDATE_SHA
    m.JOB=COMPILE_JOB;m.NAMESPACE=COMPILE_NAMESPACE;m.STATUS=COMPILE_STATUS
    return m

def parent():
    path=PARENT/'prepare_runtime.py';raw=path.read_bytes()
    need(sha(raw)==PINS['parent-prepare'],'Pinned runtime preparation parent')
    d=load(PARENT/'derive.py','repeat_parent_derivation',PINS['parent-derive'])
    d.JOB=JOB;d.NAMESPACE=NAMESPACE
    scope=dict(__name__='repeat_parent_preparation',__file__=str(path),d=d)
    exec(compile(replace(raw.decode(),'import derive as d','# exact parent derivation injected'),str(path),'exec'),scope)
    return scope

def sources(receipt_sha,memory_end,pins):
    need(re.fullmatch('[0-9a-f]{64}',receipt_sha) is not None,'Explicit actual compile hash')
    p=parent()
    out=p['sources'](receipt_sha,COMPILE_JOB,COMPILE_NAMESPACE,COMPILE_STATUS,memory_end,pins)
    remote=out['remote_once.py'].decode()
    remote=replace(remote,"PINS.get('checkpoint_update') == 55","PINS.get('checkpoint_updates') == [55,48,55]")
    remote=replace(remote,"'Exactly one frozen q55 screen on retained geometry'","'Exactly the three frozen reset-screen inputs on retained geometry'")
    remote=replace(remote,"    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),",
        "    candidate=json.loads(files['candidate-manifest.json'])\n"
        "    need(item(files['candidate-manifest.json'])==receipt['files']['candidate-manifest.json']\n"
        "         and item(files['candidate-manifest.json'])['sha256']=="+repr(CANDIDATE_SHA)+",'Exact compiled repeat source manifest')\n"
        "    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources']\n"
        "         and len(candidate['sources'])==1009,'Complete repeat source identity')\n"
        "    need(candidate['sequence']==[dict(epoch=e,mode=0,input='q'+str(s)) for e,s in enumerate([55,48,55],1)],'Exact source admission sequence')\n"
        "    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),")
    remote=replace(remote,'checkpoint_update=55, geometry=[40,25], full_solver=False,','checkpoint_updates=[55,48,55], geometry=[40,25], full_solver=False,')
    remote=replace(remote,'runtime_sessions=1, entrypoint_calls=1, matrix_h2d_operations=0,','runtime_sessions=1, entrypoint_calls=3, matrix_h2d_operations=0,')
    remote=replace(remote,'start_entrypoints_max=1, H_applications_max=1, checkpoint_update=55,','start_entrypoints_max=3, H_applications_max=3, checkpoint_updates=[55,48,55],')
    remote=replace(remote,"manifest['schema'] == 'parallel-checkpoint55-screen-v1'","manifest['schema'] == 'compensated-repeat-screen-v1'")
    remote=replace(remote,"manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 1","manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 3")
    remote=replace(remote,"status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'","status='PASS_REPEAT_CHECKPOINT_READBACK_ONLY'")
    remote=replace(remote,'One ordinary product of a frozen CPU checkpoint; no solver or compiler.','Three ordinary products of frozen CPU checkpoints; no solver or compiler.')
    launch=out['launch_once.py'].decode()
    launch=replace(launch,"old=WORKSPACE/'continuation_research_20260923/compensated_spmv_compile_v1'",
        "old=WORKSPACE/'continuation_research_20260923/compensated_repeat_v1/compile_control_v1'")
    launch=replace(launch,"schema='parallel-checkpoint55-screen-v1'","schema='compensated-repeat-screen-v1'")
    launch=replace(launch,'start_entrypoints_max=1,H_applications_max=1,','start_entrypoints_max=3,H_applications_max=3,')
    launch=replace(launch,"action='one_q55_parallel_product_accuracy_screen'","action='three_call_compensated_reset_screen'")
    ack=replace(out['acknowledge_once.py'].decode(),'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY','PASS_REPEAT_CHECKPOINT_READBACK_ONLY',2)
    out['remote_once.py']=remote.encode();out['launch_once.py']=launch.encode();out['acknowledge_once.py']=ack.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out

def numeric_source(receipt):
    raw=(OLD/'numerics/screen_numerics.py').read_bytes()
    need(sha(raw)==PINS['numerics'],'Pinned numerical auditor')
    edited=replace(raw.decode(),"COMPILED_RECEIPT_SHA = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'","COMPILED_RECEIPT_SHA = "+repr(receipt)).encode()
    functions=lambda s:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
    need(functions(raw)==functions(edited),'Every numerical function and gate unchanged')
    return edited

def driver_cli(receipt):
    result=[]
    for flag,value in [('build','{ROOT}/build'),('matrix-fixture','{ROOT}/fixture'),('checkpoint-fixture','{ROOT}/checkpoint'),
        ('compile-receipt','{ROOT}/provenance/compile-receipt.json'),('candidate-manifest','{ROOT}/candidate-manifest.json'),
        ('output','{ROOT}/output'),('fixture-manifest-sha256',FIXTURE_SHA),('compile-receipt-sha256',receipt),('candidate-manifest-sha256',CANDIDATE_SHA)]:
        result+=['--'+flag,value]
    return result

def prepare(receipt_sha):
    need(not OUT.exists() and not (HERE/'screen_numerics.py').exists(),'Fresh preparation; no retry/overwrite')
    gate=compile_gate();admission=gate.require_completed_compile(receipt_sha)
    receipt=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    helper=load(DRIVER/'driver.py','repeat_driver_preparation',PINS['driver']);helper.helpers()
    need(sha((DRIVER/'audit_capture.py').read_bytes())==PINS['audit'],'Pinned independent repeated protocol audit')
    helper.verify_build(COMPILED/'build',COMPILED/'retrieval-manifest.json',receipt_sha,
        COMPILED/'candidate-manifest.json',CANDIDATE_SHA)
    p=parent();records=dict(p['RECORDS']);records['candidate-manifest.json']='candidate-manifest.json'
    paths={n:COMPILED/n for n in receipt['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in records.items():
        path=COMPILED/name;need(identity(path.read_bytes())==receipt['files'][name],'Receipt-bound '+name);paths[target]=path
    for name in ('driver.py','operator_driver.py','protocol_validation.py','input_reader.py','capture_reader.py','helpers.json'):
        paths['simulator_driver.py' if name=='driver.py' else name]=DRIVER/name
    for name in ('native-manifest.json','native-inputs.npz'):paths['checkpoint/'+name]=FIXTURE/name
    need(sha((FIXTURE/'native-manifest.json').read_bytes())==FIXTURE_SHA,'Frozen checkpoint fixture')
    fm=read(FIXTURE/'native-manifest.json')
    need(identity((FIXTURE/'native-inputs.npz').read_bytes())=={k:fm['input_archive'][k] for k in ('bytes','sha256')},'Frozen input-only vectors')
    matrix=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1'
    for name in ('arrays.npz','manifest.json'):paths['fixture/'+name]=matrix/name
    helper.helpers()[0]['operator_driver'].load_fixture(matrix)
    paths['process_support.py']=OLD/'runtime_control_v1/process_support.py'
    files={n:path.read_bytes() for n,path in paths.items()}
    pins=dict(checkpoint_updates=[55,48,55],geometry=[40,25],compile_records=records,
        nonbuild_files={n:identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt_sha),driver_contract=dict(status='PASS_REPEAT_CHECKPOINT_PROTOCOL_ONLY',
        runtime_sessions_requested=1,full_solver_executed=False,performance_claim=False))
    outputs=sources(receipt_sha,memory['max_low_memory_end'],pins)
    scope=dict(__file__=str(OUT/'remote_once.py'),__name__='repeat_local_preflight')
    exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    need(scope['BOUNDS']==BOUNDS,'Approved runtime bounds')
    files['remote_once.py']=outputs['remote_once.py'];provenance=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','repeat_elf_preflight');ini=load(COMPILED/'elf_initializers.py','repeat_initializer_preflight')
    need(elf.inspect_build(COMPILED/'build',scope['PARAMS'],fabric_width=47,offset_x=4,offset_y=1)==memory,'All1000 ELF images replayed')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'Every matrix coefficient replayed')
    qualification={}
    qp={'prepare_runtime.py':Path(__file__),'finalize.py':HERE/'finalize.py','test_runtime.py':HERE/'test_runtime.py',
        'PROTOCOL.md':HERE/'PROTOCOL.md','runtime-tests':HERE/'tests-v1/result.json','driver-tests':DRIVER/'tests-v2/result.json',
        'driver-audit':DRIVER/'audit_capture.py','driver-source':DRIVER/'driver.py',
        'source-manifest':BASE/'source_tools/candidate-v1/manifest.json','compile-adapter':COMPILE_BASE/'control.py',
        'compile-ack':COMPILE_BASE/'acknowledgement-v1/result.json',
        'compile-retrieval-result':COMPILE_BASE/'attempt-v1/result.json',
        'numerics-parent':OLD/'numerics/screen_numerics.py','numerical-gates':OLD/'numerics/PROSPECTIVE_GATES.md',
        'compile-gate-parent':BASE.parent/'matched_ordinary_checkpoint_screen_v1/compile_evidence.py',
        'prepare-parent':PARENT/'prepare_runtime.py','derive-parent':PARENT/'derive.py'}
    for name,path in qp.items():
        raw=path.read_bytes();qualification[name]=dict(path=str(path.resolve()),identity=identity(raw))
        if name.endswith('tests'):
            v=json.loads(raw);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Bounded offline tests '+name)
    numeric=numeric_source(receipt_sha)
    OUT.mkdir(exist_ok=False)
    for name,raw in outputs.items():
        with (OUT/name).open('xb') as f:f.write(raw)
    with (HERE/'screen_numerics.py').open('xb') as f:f.write(numeric)
    qualification['numerics']=dict(path=str((HERE/'screen_numerics.py').resolve()),identity=identity(numeric))
    paths['remote_once.py']=OUT/'remote_once.py';paths['process_support.py']=OUT/'process_support.py'
    result=dict(status='PASS_LOCAL_REPEAT_PREPARATION_ONLY',compile_receipt_sha256=receipt_sha,compile_admission=admission,
        outputs={n:identity(raw) for n,raw in outputs.items()},local_qualification=qualification,provenance=provenance,
        package_sources={n:dict(path=str(path.resolve()),identity=identity(files[n])) for n,path in paths.items()},
        network_connections=0,runtime_sessions=0,compiler_calls=0,bounds=BOUNDS,deadline_seconds=6300,
        source_parent_pins=PINS,repeat_driver_arithmetic_unchanged=True,automatic_retry=False)
    write(OUT/'preparation.json',result);print(json.dumps({k:result[k] for k in ('status','compile_receipt_sha256','bounds')},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--compile-receipt-sha256',required=True)
    prepare(parser.parse_args().compile_receipt_sha256)
