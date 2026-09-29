"""Local-only runtime preparation: actual 1D compile/ACK, one q55 product."""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import sys
import contract as c
import driver
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[2]
OUT=BASE/'exact_gather_runtime_control_v1'
COMPILE_BASE=BASE/'exact_gather_compile_v1'
COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-row-owned1d-exact-gather-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR'
JOB='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1'
RUNTIME_STATUS='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY'
PARENT=BASE.parent/'compensated_repeat_v1/runtime_tools/prepare_runtime.py'
PARENT_SHA='974db6ccbc442eb484c38d82da795f55c4d440b5c0c87c3b1d24526fff72ce97'
FIXTURE=BASE.parent/'parallel_checkpoint_screen_v1/numerics/fixture-v1'
PREFIX_BASE=BASE/'runtime_tools/fixture-v1'
PREFIX_SHA='4e15f3c4fb23a16799ed37b740aaf94943a51773231217935340cf48e6d11a2e'
RECORDS={'provenance/operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
    'provenance/memory.json':'memory.json','provenance/initialized-memory.json':'initialized-memory.json',
    'elf_gate.py':'elf_gate.py','elf_initializers.py':'elf_initializers.py',
    'initializer-manifest.json':'initializer-manifest.json','candidate-manifest.json':'candidate-manifest.json'}
BOUNDS=dict(runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640,transport_seconds=5880,
    hostlog_limit_bytes=8*1024*1024,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)
need=c.need
identity=c.identity
def read(path):return c.closed_json(c.read(path,16*1024**2))
def write(path,value):return driver.write_json(path,value)
def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(identity(raw)['sha256']==pin,'Pinned helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m
def replace(s,a,b,count=1):need(s.count(a)==count,'Unique source adaptation '+a[:70]);return s.replace(a,b)
def compile_gate():return load(HERE/'compile_admission.py','row_owned_compile_admission')
def parent():
    m=load(PARENT,'row_owned_parent',PARENT_SHA);m.JOB=JOB;m.NAMESPACE=NAMESPACE
    return m.parent()
def driver_cli(receipt):
    args=[('build','{ROOT}/build'),('input','{ROOT}/checkpoint/native-inputs.npz'),
        ('prefixes','{ROOT}/fixture/matrix-prefixes.npz'),('prefix-sha256',PREFIX_SHA),('output','{ROOT}/output'),
        ('candidate-manifest','{ROOT}/candidate-manifest.json'),('compile-receipt','{ROOT}/provenance/compile-receipt.json'),
        ('compile-receipt-sha256',receipt)]
    return [v for k,x in args for v in ('--'+k,x)]
def driver_contract():return dict(status='PASS_1D_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
    matrix_h2d_operations=0,compiler_invocations=0,automatic_retry=False,checkpoint_update=55,
    sdk_stop_returned=True,readback_complete=True,numerical_correctness_proven=False,
    performance_claimed=False,full_solver_qualified=False,complete_gather_verified=False,
    complete_runtime_matrix_persistence_verified=False)

def sources(receipt,memory_end,pins):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt) is not None
        and type(memory_end) is int and 0<memory_end<=48128,'Explicit admitted exact-gather compile')
    out=parent()['sources'](receipt,COMPILE_JOB,COMPILE_NAMESPACE,COMPILE_STATUS,memory_end,pins)
    s=out['remote_once.py'].decode()
    a=s.index('PARAMS = dict(');b=s.index('\nBOUNDS =',a)
    s=s[:a]+'PARAMS = '+repr(driver.PARAMS)+s[b:]
    for a,b,count in [
        ('provenance/compile-operation.json','provenance/operation.json',1),
        ('provenance/compile-memory.json','provenance/memory.json',2),
        ('9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1',c.MATRIX_ARCHIVE_SHA,1),
        ('PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS','PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS',1),
        ("initialized['logical_elements_checked'] == 3108000","initialized['logical_elements_checked'] == 2624000",1),
        ("initialized['matrix_bytes_checked'] == 8976000","initialized['matrix_bytes_checked'] == 7876000",1),
        ("manifest['schema'] == 'parallel-checkpoint55-screen-v1'","manifest['schema'] == 'row-owned1d-exact-gather-checkpoint55-runtime-v1'",1),
        ("status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'",'status='+repr(RUNTIME_STATUS),1),
        ('One ordinary product of a frozen CPU checkpoint; no solver or compiler.','One exact-gather complete-row q55 matched product; no solver or compiler.',1)]:
        s=replace(s,a,b,count)
    anchor='    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),'
    s=replace(s,anchor,
        "    candidate=json.loads(files['candidate-manifest.json'])\n"
        "    need(item(files['candidate-manifest.json'])==receipt['files']['candidate-manifest.json']\n"
        "         and item(files['candidate-manifest.json'])['sha256']=="+repr(c.CANDIDATE_SHA)+",'Frozen complete-row candidate')\n"
        "    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources']\n"
        "         and len(candidate['sources'])==1004,'All complete-row source hashes')\n"
        "    need(candidate['parameters']==PARAMS and candidate['epoch']==1 and candidate['ordinary_mode']==0\n"
        "         and candidate['external_starts_max']==1,'Fixed one-call 1D ABI')\n"+anchor)
    a=s.index('def verify_driver_result(');b=s.index('def interrupt(',a)
    s=s[:a]+'''def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():
        need(type(value.get(n)) is type(w) and value[n]==w,'Exact 1D driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,
        h2d_calls=3,start_launch_calls=1,d2h_calls=26,stop_calls=1),'One bounded 1D session')

'''+s[b:]
    launch=out['launch_once.py'].decode()
    for a,b in [("old=WORKSPACE/'continuation_research_20260923/compensated_spmv_compile_v1'",
                 "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_compile_v1'"),
                ("schema='parallel-checkpoint55-screen-v1'","schema='row-owned1d-exact-gather-checkpoint55-runtime-v1'"),
                ("action='one_q55_parallel_product_accuracy_screen'","action='one_q55_exact_gather_matched_screen'")]:
        launch=replace(launch,a,b)
    ack=replace(out['acknowledge_once.py'].decode(),'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',RUNTIME_STATUS,2)
    out.update({'remote_once.py':s.encode(),'launch_once.py':launch.encode(),'acknowledge_once.py':ack.encode()})
    for n,raw in out.items():compile(raw,n,'exec')
    return out

def prepare(receipt):
    need(not OUT.exists(),'Fresh controls, no overwrite')
    admission=compile_gate().require_completed_compile(receipt)
    rec=read(COMPILED/'retrieval-manifest.json');memory=read(COMPILED/'memory.json')
    driver.preflight(COMPILED/'build',COMPILED/'candidate-manifest.json',COMPILED/'retrieval-manifest.json',receipt)
    c.load_q(FIXTURE/'native-inputs.npz');c.load_prefixes(PREFIX_BASE/'matrix-prefixes.npz',PREFIX_SHA)
    paths={n:COMPILED/n for n in rec['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,name in RECORDS.items():
        need(driver.file_id(COMPILED/name)==rec['files'][name],'Authenticated compile record '+name);paths[target]=COMPILED/name
    paths.update({'simulator_driver.py':HERE/'driver.py','contract.py':HERE/'contract.py',
        'checkpoint/native-manifest.json':FIXTURE/'native-manifest.json','checkpoint/native-inputs.npz':FIXTURE/'native-inputs.npz',
        'fixture/manifest.json':PREFIX_BASE/'manifest.json','fixture/matrix-prefixes.npz':PREFIX_BASE/'matrix-prefixes.npz',
        'process_support.py':BASE.parent/'parallel_checkpoint_screen_v1/runtime_control_v1/process_support.py'})
    files={n:p.read_bytes() for n,p in paths.items()}
    pins=dict(checkpoint_update=55,geometry=[40,25],compile_records=RECORDS,
        nonbuild_files={n:identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt),driver_contract=driver_contract())
    outputs=sources(receipt,memory['max_low_memory_end'],pins)
    scope=dict(__name__='row_owned_local_preparation',__file__=str(OUT/'remote_once.py'))
    exec(compile(outputs['remote_once.py'],scope['__file__'],'exec'),scope)
    need(scope['BOUNDS']==BOUNDS,'Fixed5400s runtime bounds')
    files['remote_once.py']=outputs['remote_once.py'];proof=scope['validate_provenance'](files)
    elf=load(COMPILED/'elf_gate.py','row_owned_elf');ini=load(COMPILED/'elf_initializers.py','row_owned_initializer')
    need(elf.inspect_build(COMPILED/'build',driver.PARAMS,fabric_width=47,offset_x=4,offset_y=1)==memory,'All ELF memory replay')
    need(ini.inspect_build(COMPILED/'build',read(COMPILED/'initializer-manifest.json'))==read(COMPILED/'initialized-memory.json'),'All CSR initializer replay')
    qp={n:HERE/n for n in ('derive.py','test_derivation.py','test_adapter.py','test_driver.py','driver.py','contract.py',
        'check_session.py','audit.py','compile_admission.py','prepare_runtime.py','finalize.py','PROTOCOL.md')}
    qp.update({'derivation-tests':HERE/'derivation-tests-v2/result.json','adapter-tests':HERE/'adapter-tests-v1/result.json',
        'driver-tests':HERE/'driver-tests-v1/result.json','compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json',
        'compile-result':COMPILE_BASE/'attempt-v1/result.json','candidate-source':BASE/'exact_gather_operator_v1/candidate-v1/manifest.json',
        'parent':PARENT,'parent-prepare':BASE.parent/'compensated_checkpoint_screen_v1/prepare_runtime.py',
        'parent-derive':BASE.parent/'compensated_checkpoint_screen_v1/derive.py',
        'original-numerics':BASE.parent/'parallel_checkpoint_screen_v1/numerics/screen_numerics.py',
        'original-prefix-manifest':PREFIX_BASE/'manifest.json','baseline-final-audit':BASE/'final-audit-v1/result.json'})
    qualified={}
    for n,p in qp.items():
        raw=p.read_bytes();qualified[n]=dict(path=str(p.resolve()),identity=identity(raw))
        if n.endswith('tests'):
            r=c.closed_json(raw);need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Bounded tests '+n)
    OUT.mkdir()
    for n,raw in outputs.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    paths['remote_once.py']=OUT/'remote_once.py';paths['process_support.py']=OUT/'process_support.py'
    result=dict(status='PASS_LOCAL_ROW_OWNED_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,
        compile_admission=admission,outputs={n:identity(raw) for n,raw in outputs.items()},local_qualification=qualified,
        provenance=proof,package_sources={n:dict(path=str(p.resolve()),identity=identity(files[n])) for n,p in paths.items()},
        network_connections=0,runtime_sessions=0,compiler_calls=0,bounds=BOUNDS,deadline_seconds=6300,
        automatic_retry=False,requires_external_raw_session_numerical_and_ACK_audits=True)
    write(OUT/'preparation.json',result);print(json.dumps(dict(status=result['status'],compile_receipt_sha256=receipt,bounds=BOUNDS),indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-receipt-sha256',required=True);prepare(p.parse_args().compile_receipt_sha256)
