"""Thin prospective exact-gather compile adapter; generation requires actual prior custody."""
import argparse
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
PRIOR=HERE.parent/'full_compile_v2'
CANDIDATE=HERE.parent/'exact_gather_operator_v1'
CANDIDATE_SHA='efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
PARENT_CANDIDATE_SHA='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
PRIOR_JOB='qeq-row-owned1d-full-p2-compile-v2-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v2'
JOB='qeq-row-owned1d-exact-gather-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1'
PINS={'control.py':'52c821a603c291596c605d37581a746e26872c606ec22f9a428becf9217bcbe4',
    'remote.py':'47fafcbc2587f881284f6f60cbf91982a594331d56f1caa7d13017429dd37d10',
    'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
    'test_initializers.py':'b7a8134746f58b8285e04cdd87716e73ce2a4572ad9afb5f82590d84ff73677b'}
PRIOR_PINS={'control.py':'f7da983e47a361c504816df5a8f6fe5e81c0234eb9e5e5e33c86d3db1fadac00',
    'remote.py':'ab096c86516bf133557611ed510728e717bb7474f4e4058663e4214660d1e0f7'}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved input '+str(path));return path.read_bytes()

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def once(text,old,new):
    need(text.count(old)==1,'Unique adapter anchor '+old[:80]);return text.replace(old,new,1)

PRIOR_FUNCTION='''def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64 and receipt==EXPECTED_PRIOR_RECEIPT,
         'Explicit exact actual preceding full-compile receipt required')
    for name,pin in PRIOR_PINS.items():
        need(t.sha(t.regular_bytes(PRIOR/name))==pin,'Pinned full-compile custody verifier '+name)
    paths={'result':PRIOR/'attempt-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'attempt-v1/intent.json','receipt':PRIOR/'attempt-v1/retrieved/retrieval-manifest.json'}
    raw={n:t.regular_bytes(p) for n,p in paths.items()};records={n:json.loads(v) for n,v in raw.items()}
    result,ack,intent,record=(records[n] for n in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and type(result['operation_returncode']) is int
         and result['operation_returncode'] in (0,2) and result['receipt_sha256']==receipt
         and type(result['returncode']) is int and result['returncode']==0
         and result['ssh_known_terminated'] is True,'Actual complete preceding compile retrieval')
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and type(ack['returncode']) is int and ack['returncode']==0 and ack['ssh_known_terminated'] is True
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None
         and ack['live_compiler_linker_container_simulator']==[],'Exact ACK; no live work; shutdown cancelled')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE,'Preserved exact receipt and namespace')
    previous=load(PRIOR/'control.py','exact_gather_actual_predecessor')
    proof=previous.t.verify_return(PRIOR/'attempt-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation']
    need(proof['receipt_sha256']==receipt and proof['operation_returncode']==result['operation_returncode']
         and type(op['compile_invocations']) is int and op['compile_invocations'] in (0,1)
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==0
         and op['automatic_retry'] is False and op['cleanup'] is False,'Resolved compile-only predecessor')
    need(ack['acknowledged_operation_status']==op['status']
         and type(ack['acknowledged_operation_returncode']) is int
         and ack['acknowledged_operation_returncode']==proof['operation_returncode']
         and type(ack['acknowledged_runtime_sessions']) is int and ack['acknowledged_runtime_sessions']==0,
         'Exact acknowledged preceding outcome; failure is preserved')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status=op['status'],
        operation_returncode=proof['operation_returncode'],compile_invocations=op['compile_invocations'],runtime_sessions_requested=0,
        files={n:t.item(v) for n,v in raw.items()})
'''

SOURCE_EXTENSION='''    need(candidate['source_parent_manifest_sha256']=='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
         and candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003,
         'Exact standalone parent and one transport-kernel change')
    need(set(candidate['source_parent_sources'])==set(candidate['sources'])
         and all(candidate['sources'][n]==candidate['source_parent_sources'][n] for n in candidate['sources'] if n!='kernel.csl'),
         'Layout, collective sources and all 1000 matrix modules unchanged')
    for name in ('full_solver_qualified','full_solver_implemented','sdk_resource_reservations_qualified',
                 'compiled_transport_qualified','complete_replica_native_proof'):
        need(candidate[name] is False,'Source-only exact-gather scope '+name)
'''

def transform(name,raw,receipt):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt),'Explicit receipt syntax')
    need(item(raw)['sha256']==PINS[name],'Exact standalone compile parent '+name)
    if name not in ('control.py','remote.py'):return raw
    text=raw.decode()
    text=text.replace('row-owned1d-spmv-compile-v2','row-owned1d-exact-gather-compile-v1')
    text=text.replace('/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2',NAMESPACE)
    text=text.replace(PARENT_CANDIDATE_SHA,CANDIDATE_SHA)
    text=text.replace('row-owned1d-replicated-vector-source-v1','row-owned1d-exact-gather-operator-source-v1')
    text=text.replace('PASS_COMPILED_ROW_OWNED1D_OPERATOR','PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR')
    # Keep scientific parent identity in the added source extension, not the new candidate SHA.
    position=text.index('def verify_sources_contract(')
    body_end=text.index('\ndef ',position+1)
    text=text[:body_end]+SOURCE_EXTENSION+'\n'+text[body_end:]
    if name=='control.py':
        text=once(text,"PRIOR=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/compile_control_v1'",
            "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/full_compile_v2'")
        text=once(text,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/source_tools'",
            "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_operator_v1'")
        text=text.replace('qeq-resident-compensated-probe-compile-v1-20260923',PRIOR_JOB)
        text=text.replace('/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1',PRIOR_NAMESPACE)
        a=text.index('def prior(');b=text.index('def bootstrap(',a)
        text=text[:a]+'EXPECTED_PRIOR_RECEIPT='+repr(receipt)+'\nPRIOR_PINS='+repr(PRIOR_PINS)+'\n\n'+PRIOR_FUNCTION+'\n'+text[b:]
        text=once(text,"'candidate-source-tests':CANDIDATE/'tests-v1/result.json'",
            "'candidate-source-tests':CANDIDATE/'tests-v2/result.json'")
        text=text.replace("'tests-v1/result.json'","'tests-v4/result.json'")
        text=once(text,'    # Exact actual resident linker failure is preserved; this is a new independent baseline compile.',
            '    # Complete acknowledged preceding full-compile outcome is preserved, including a failure.')
    compile(text,name,'exec');return text.encode()

def outputs(receipt):return {n:transform(n,read(BASE/n),receipt) for n in PINS}

def admit_actual(receipt):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt),'Explicit actual receipt required')
    for name,pin in PRIOR_PINS.items():need(item(read(PRIOR/name))['sha256']==pin,'Pinned preceding control '+name)
    previous=load(PRIOR/'control.py','exact_gather_preceding_control_for_admission')
    scope=dict(need=need,t=previous.t,json=json,PRIOR=PRIOR,PRIOR_PINS=PRIOR_PINS,PRIOR_JOB=PRIOR_JOB,
        PRIOR_NAMESPACE=PRIOR_NAMESPACE,EXPECTED_PRIOR_RECEIPT=receipt,load=load)
    exec(compile(PRIOR_FUNCTION,'prospective-admission','exec'),scope);return scope['prior'](receipt)

def generate(receipt):
    predecessor=admit_actual(receipt)
    need(not any((HERE/n).exists() for n in (*PINS,'changes.diff','derivation.json','preparation.json','attempt-v1')),
        'Exclusive controls; no existing preparation or attempt')
    test=json.loads(read(HERE/'tests-v4/result.json'))
    need(type(test['returncode']) is int and test['returncode']==0 and test['known_terminated'] is True
        and test['passed'] is True and test['failure'] is None,'Passed bounded local control tests')
    raw=read(CANDIDATE/'candidate-v1/manifest.json');need(item(raw)['sha256']==CANDIDATE_SHA,'Exact frozen source candidate')
    generated=outputs(receipt)
    diff=''.join(''.join(difflib.unified_diff(read(BASE/n).decode().splitlines(True),v.decode().splitlines(True),
        fromfile='standalone-SUM-compile/'+n,tofile='exact-gather-compile/'+n)) for n,v in generated.items()).encode()
    for n,v in {**generated,'changes.diff':diff}.items():
        with (HERE/n).open('xb') as f:f.write(v)
    result=dict(status='PASS_LOCAL_EXACT_GATHER_COMPILE_DERIVATION_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=predecessor,parent_sources=PINS,generator=item(read(Path(__file__))),
        tests=item(read(HERE/'tests-v4/result.json')),outputs={n:item(v) for n,v in generated.items()},diff=item(diff),
        job=JOB,namespace=NAMESPACE,network_connections=0,compile_invocations=0,runtime_sessions=0,prepared=False,launched=False)
    with (HERE/'derivation.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
