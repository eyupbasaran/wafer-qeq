"""New independent 1D compile adapter after the acknowledged resident link failure."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'compile_control_v1'
ELF=BASE/'elf_initializers.py'
PINS={'control.py':'ee75d4a5c2c9336f90115c1c11e7a50fd7e3b3ccddb896990bc12a81273f0ca6',
      'remote.py':'dd56ad8abef5fe02dab2cd05d830050c4c51361a64c2dca90f34a7d5d99062ed',
      'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
      'test_initializers.py':'b7a8134746f58b8285e04cdd87716e73ce2a4572ad9afb5f82590d84ff73677b'}
RECEIPT='d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a'


def need(ok,label):
    if not ok:raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,'Unique adapter anchor '+a[:80]);return s.replace(a,b,1)


PRIOR='''
def prior(receipt):
    need(receipt=='d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a',
         'Explicit exact actual acknowledged resident compile failure receipt required')
    for name,pin in {'control.py':'268e0e61fcaf693817233cec2784da8b5ce922fade219c0c15b7a8c08a3f106c',
                     'remote.py':'97a0087657ce3e4f1da74fb23423a5bfd29cad3a22180837fc330361142ebe60'}.items():
        need(t.sha(t.regular_bytes(PRIOR/name))==pin,'Pinned resident compile verifier '+name)
    paths={'result':PRIOR/'attempt-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'attempt-v1/intent.json','receipt':PRIOR/'attempt-v1/retrieved/retrieval-manifest.json'}
    raw={n:t.regular_bytes(p) for n,p in paths.items()};records={n:json.loads(v) for n,v in raw.items()}
    result,ack,intent,record=(records[n] for n in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and type(result['operation_returncode']) is int
         and result['operation_returncode']==2 and result['receipt_sha256']==receipt
         and result['returncode']==0 and result['ssh_known_terminated'] is True,'Actual completed compile retrieval')
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and type(ack['returncode']) is int and ack['returncode']==0 and ack['ssh_known_terminated'] is True
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None
         and ack['live_compiler_linker_container_simulator']==[],'Exact successful ACK; no live compiler; shutdown disabled')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE,'Exact preserved compile receipt/namespace')
    previous=load(PRIOR/'control.py','csr_actual_predecessor_compile_control')
    proof=previous.t.verify_return(PRIOR/'attempt-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation']
    need(proof['receipt_sha256']==receipt and op['status']=='FAIL_COMPILE'
         and type(op['compile_invocations']) is int and op['compile_invocations']==1
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==0
         and op['automatic_retry'] is False and op['cleanup'] is False,'Actual compiler failure, no runtime or retry')
    log=json.loads(t.regular_bytes(PRIOR/'attempt-v1/retrieved/logs/compile.status.json'))
    need(log['known_terminated'] is True and log['status']=='FAIL_COMMAND' and type(log['returncode']) is int
         and log['returncode']==1 and log['termination'] is None
         and not any(log[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded',
             'monitor_error','spawn_error','descendants_after_leader_exit')),'Recorded normal compiler exit1; no timeout or unresolved group')
    need(ack['acknowledged_operation_status']=='FAIL_COMPILE' and ack['acknowledged_operation_returncode']==2
         and type(ack['acknowledged_runtime_sessions']) is int and ack['acknowledged_runtime_sessions']==0,
         'Exact acknowledged compiler failure')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status='FAIL_COMPILE',
                operation_returncode=2,compile_invocations=1,runtime_sessions_requested=0,
                files={n:t.item(v) for n,v in raw.items()})
'''


def derive(name,raw):
    need(sha(raw)==PINS[name],'Pinned preserved v1 draft '+name)
    s=raw.decode()
    if name in ('control.py','remote.py'):
        s=s.replace('row-owned1d-spmv-compile-v1','row-owned1d-spmv-compile-v2')
        s=s.replace('qeq-row-owned1d-spmv-20260923-compile-v1','qeq-row-owned1d-spmv-20260923-compile-v2')
    if name=='control.py':
        s=once(s,"PRIOR=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/runtime_control_v1'",
            "PRIOR=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/compile_control_v1'")
        s=s.replace('qeq-resident-compensated-probe-runtime-v1-20260923','qeq-resident-compensated-probe-compile-v1-20260923')
        s=s.replace('/home/ubuntu/qeq-resident-compensated-probe-20260923-runtime-v1','/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1')
        a=s.index('def prior(');b=s.index('def bootstrap(',a);s=s[:a]+PRIOR.strip()+'\n\n'+s[b:]
        s=once(s,'    # A preserved, terminated and acknowledged predecessor failure is valid; no scientific PASS is assumed.',
            '    # Exact actual resident linker failure is preserved; this is a new independent baseline compile.')
    compile(s,name,'exec');return s.encode()


def main():
    original={n:(BASE/n).read_bytes() for n in PINS};outputs={n:derive(n,v) for n,v in original.items()}
    need(not any((HERE/n).exists() for n in (*outputs,'changes.diff','derivation.json')),'Exclusive v2 adapter outputs')
    diff=''.join(''.join(difflib.unified_diff(original[n].decode().splitlines(True),outputs[n].decode().splitlines(True),
        fromfile='preserved-v1/'+n,tofile='actual-compile-predecessor-v2/'+n)) for n in PINS).encode()
    for n,v in {**outputs,'changes.diff':diff}.items():
        with (HERE/n).open('xb') as f:f.write(v)
    record=dict(status='PASS_LOCAL_ROW_OWNED1D_COMPILE_V2_ADAPTER_ONLY',parent_sha256=PINS,
        actual_predecessor_receipt_sha256=RECEIPT,network_connections=0,compile_invocations=0,runtime_invocations=0,
        unchanged_source_candidate=True,outputs={n:dict(bytes=len(v),sha256=sha(v)) for n,v in outputs.items()},diff_sha256=sha(diff))
    with (HERE/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
