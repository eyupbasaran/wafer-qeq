"""Prepare a compile-only adapter after the actual q55 runtime receipt and ACK exist."""
import argparse
import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'compile_control_v2'
PRIOR=HERE.parent/'runtime_control_v1'
CANDIDATE=HERE.parent/'full_source_v1'
CANDIDATE_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
PINS={'control.py':'52c821a603c291596c605d37581a746e26872c606ec22f9a428becf9217bcbe4',
      'remote.py':'47fafcbc2587f881284f6f60cbf91982a594331d56f1caa7d13017429dd37d10',
      'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
      'test_initializers.py':'b7a8134746f58b8285e04cdd87716e73ce2a4572ad9afb5f82590d84ff73677b'}
PRIOR_JOB='qeq-row-owned1d-checkpoint55-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1'
JOB='qeq-row-owned1d-full-p2-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v1'
PASS='PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER'
TRANSPORT=HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def item(raw):return dict(bytes=len(raw),sha256=sha(raw))

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved file')
    return path.read_bytes()

def replace(text,old,new,count=1):
    need(text.count(old)==count,'Exact adapter anchor '+old[:90]);return text.replace(old,new)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

PRIOR_SOURCE='''def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64 and all(c in '0123456789abcdef' for c in receipt)
         and receipt==PRIOR_EXPECTED_RECEIPT,'Explicit actual q55 runtime receipt required')
    for name,pin in {'launch_once.py':'a9e8537c3674a1e4315496def58b37263e2995c04127227932beb3a6042e5d57',
                     'remote_once.py':'bd14cfed4e645e1d9cf1356ec6715f2415404e17584187c1f73d49a04dffb8d4',
                     'acknowledge_once.py':'af8a1950d336e13c53f762e6ea4a7b7e6608fb23aaf20c560f4f85ed52a5c1c8'}.items():
        need(t.sha(t.regular_bytes(PRIOR/name))==pin,'Pinned current q55 transport '+name)
    paths={'result':PRIOR/'runtime-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'runtime-v1/intent.json','receipt':PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'}
    raw={name:t.regular_bytes(path) for name,path in paths.items()};records={name:json.loads(value) for name,value in raw.items()}
    result,ack,intent,record=(records[name] for name in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['job']==PRIOR_JOB
         and type(result['returncode']) is int and result['returncode']==0
         and type(result['operation_returncode']) is int and result['operation_returncode'] in (0,2)
         and result['receipt_sha256']==receipt,'Actual q55 transport completed and retrieval is complete')
    rc=result['operation_returncode']
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and type(ack['returncode']) is int and ack['returncode']==0 and ack['ssh_known_terminated'] is True
         and ack['all_jobs_received'] is True and ack['exact_received_transition_only'] is True
         and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
         and ack['final_deadline_uptime'] is None and ack['live_compiler_linker_container_simulator']==[],
         'Exact q55 ACK; no live compute process or armed shutdown')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE
         and intent['manifest']['schema']=='row-owned1d-checkpoint55-runtime-v1','Exact preserved q55 operation')
    rt=load(TRANSPORT,'full_p2_original_runtime_receipt_verifier')
    proof=rt.verify_return(PRIOR/'runtime-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation'];stages={'FAIL_PREFLIGHT':0,'FAIL_RUNTIME':1,'FAIL_POSTRUNTIME_CUSTODY':1,'PASS_ROW_OWNED1D_READBACK_ONLY':1}
    need(proof['receipt_sha256']==receipt and op['status'] in stages
         and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==stages[op['status']]
         and op['automatic_retry'] is False and op['cleanup'] is False,'Recorded sole q55 runtime stage, no retry or compile')
    need(rc==(0 if op['status']=='PASS_ROW_OWNED1D_READBACK_ONLY' else 2),'Preserved runtime outcome agrees with process exit')
    path=PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'
    if stages[op['status']]:
        status=json.loads(t.regular_bytes(path))
        need(status['known_terminated'] is True and type(status['returncode']) is int
             and status['status'] in ('PASS_COMMAND','FAIL_COMMAND'),'Resolved runtime process-group custody')
        if op['status']!='FAIL_RUNTIME':
            need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['termination'] is None
                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded',
                    'monitor_error','spawn_error','descendants_after_leader_exit')),'Later runtime stage requires clean command completion')
        if status['termination'] is not None:need(status['termination']['known_terminated'] is True,'Any termination attempt resolved')
    else:need(not path.exists(),'No unrecorded runtime process')
    need(ack['acknowledged_operation_status']==op['status'] and ack['acknowledged_operation_returncode']==rc
         and type(ack['acknowledged_runtime_sessions']) is int
         and ack['acknowledged_runtime_sessions']==op['runtime_sessions_requested']
         and ack['scientific_success_required'] is False,'ACK preserves exact q55 outcome')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
        operation_status=op['status'],operation_returncode=rc,compile_invocations=0,
        runtime_sessions_requested=op['runtime_sessions_requested'],files={n:t.item(v) for n,v in raw.items()})
'''

def admit_actual(receipt):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt) is not None,'Explicit receipt, never inferred or invented')
    need(sha(read(TRANSPORT))==TRANSPORT_SHA,'Pinned original receipt verifier')
    t=load(TRANSPORT,'full_p2_actual_runtime_transport')
    scope=dict(need=need,t=t,json=json,load=load,TRANSPORT=TRANSPORT,PRIOR=PRIOR,
        PRIOR_EXPECTED_RECEIPT=receipt,PRIOR_JOB=PRIOR_JOB,PRIOR_NAMESPACE=PRIOR_NAMESPACE)
    exec(compile(PRIOR_SOURCE,'full-p2-prior-admission','exec'),scope)
    return scope['prior'](receipt)

def transform(name,raw,receipt):
    need(sha(raw)==PINS[name],'Pinned 1D compile parent '+name)
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt) is not None,'Explicit prospective receipt argument')
    source=raw.decode()
    if name=='elf_initializers.py':return raw
    if name=='test_initializers.py':
        source=replace(source,"CANDIDATE=HERE.parent/'source_tools/candidate-v1'","CANDIDATE=HERE.parent/'full_source_v1/candidate-v1'")
        compile(source,name,'exec');return source.encode()
    source=source.replace('3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98',CANDIDATE_SHA)
    source=source.replace('row-owned1d-spmv-compile-v2','row-owned1d-full-p2-compile-v1')
    source=source.replace('/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2',NAMESPACE)
    source=source.replace('PASS_COMPILED_ROW_OWNED1D_OPERATOR',PASS)
    source=source.replace("candidate['schema']=='row-owned1d-replicated-vector-source-v1'","candidate['schema']=='row-owned1d-resident-P2-full-source-v1'")
    source=replace(source,"[('ordinary_mode',0),('epoch',1),('external_starts_max',1),('matrix_h2d_operations',0)]",
        "[('ordinary_mode',0),('abi_version',5),('external_starts_max',1),('matrix_h2d_operations',0),('maximum_H_calls',400),('maximum_completed_updates',200),('period',16)]")
    source=replace(source,"    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed'):",
        "    need(candidate['epoch_range']==[1,400] and 'epoch' not in candidate,'Monotone full-solver internal epochs')\n"
        "    need(all(candidate[name]==2 for name in ('initial_projection_passes','search_projection_passes','residual_projection_passes','checkpoint_projection_passes')), 'Fixed full P2 policy')\n"
        "    need(candidate['online_relative_residual']==5e-7 and candidate['neutrality']==2**-24\n"
        "         and candidate['offline_relative_residual']==candidate['offline_charge_max']==1e-6,'Unchanged future solver gates')\n"
        "    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed','full_solver_qualified','native_fullsolve_accepted'):")
    if name=='control.py':
        source=replace(source,"PRIOR=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/compile_control_v1'",
            "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/runtime_control_v1'")
        source=replace(source,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/source_tools'",
            "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/full_source_v1'")
        source=source.replace('qeq-resident-compensated-probe-compile-v1-20260923',PRIOR_JOB)
        source=source.replace('/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1',PRIOR_NAMESPACE)
        source=replace(source,'def prior(receipt):',"PRIOR_EXPECTED_RECEIPT="+repr(receipt)+'\n\ndef prior(receipt):')
        begin=source.index('def prior(receipt):');end=source.index('def bootstrap():',begin)
        source=source[:begin]+PRIOR_SOURCE+'\n'+source[end:]
        source=replace(source,"('derive.py','test_control.py','test_initializers.py','tests-v1/result.json')",
            "('derive.py','test_derive.py','test_initializers.py','tests-v2/result.json')")
        source=replace(source,"CANDIDATE/'tests-v1/result.json'","CANDIDATE/'freeze-tests-v2/result.json'")
        source=replace(source,"CANDIDATE/'preparation-v1/result.json'","CANDIDATE/'freeze-capture-v1/result.json'")
        source=replace(source,'    # Exact actual resident linker failure is preserved; this is a new independent baseline compile.',
            '    # Exact completed and acknowledged q55 predecessor is preserved; this operation only compiles ABI5.')
    else:
        source=replace(source,'"""One bounded 40x25 complete-row 1D compile; no runtime."""',
            '"""One bounded ABI5 full-P2 source compile; no solver runtime."""')
        source=replace(source,'full_solver_fit=False,static_reserve_bytes=1024',
            'resident_static_fit_proven=True,full_solver_accepted=False,static_reserve_bytes=1024')
    compile(source,name,'exec');return source.encode()

def outputs(receipt):
    return {name:transform(name,read(BASE/name),receipt) for name in PINS}

def generate(receipt):
    # Admission precedes the first control-file write. A live/unknown/unacknowledged operation cannot pass.
    predecessor=admit_actual(receipt)
    names=(*PINS,'changes.diff','derivation.json')
    need(not any((HERE/name).exists() for name in names),'Fresh controls only, never overwrite')
    tests=json.loads(read(HERE/'tests-v2/result.json'))
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0 and tests['failure'] is None,'Bounded synthetic generator tests passed')
    generated=outputs(receipt)
    diff=''.join(''.join(difflib.unified_diff(read(BASE/name).decode().splitlines(True),raw.decode().splitlines(True),
        fromfile='standalone-compile-v2/'+name,tofile='full-P2-compile-v1/'+name)) for name,raw in generated.items()).encode()
    for name,raw in {**generated,'changes.diff':diff}.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    record=dict(status='PASS_LOCAL_FULL_P2_COMPILE_ADAPTER_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        actual_predecessor=predecessor,source_parent_sha256=PINS,outputs={n:item(v) for n,v in generated.items()},
        diff=item(diff),network_connections=0,compile_invocations=0,runtime_sessions=0,
        automatic_retry=False,requires_separate_local_preparation_and_authorized_launch=True)
    with (HERE/'derivation.json').open('x') as stream:json.dump(record,stream,indent=2)
    print(json.dumps(record,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prior-receipt',required=True)
    generate(parser.parse_args().prior_receipt)
