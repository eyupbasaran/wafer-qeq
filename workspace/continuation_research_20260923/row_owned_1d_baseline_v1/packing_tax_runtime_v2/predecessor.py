"""Exact failed-but-resolved v1 custody; never numerical qualification."""
import hashlib,importlib.util,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
OLD=BASE/'packing_tax_runtime_control_v1'
RECEIPT='0efc1774e06da43a2d2b020107159475510ae72fd75b36000b63bc76817c3370'
JOB='qeq-packing-tax1pe-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v1'
PINS={
 'acknowledge_once.py':'aedc16cc821d1b3bc759078cb87cdd03e3d5c72b8251289a4ac3c4f1493d393b',
 'acknowledgement-v1/result.json':'8f472917b6157da2c55953325683c01ecdd1bbb4a26ccf821017511795deacb7',
 'runtime-v1/result.json':'e53b2501ee69b60e7d6cc83cd694fc3f30adebf50d7ca7fabb60b5cbe80f42b1',
 'runtime-v1/retrieved/retrieval-manifest.json':RECEIPT,
 'runtime-v1/retrieved/operation.json':'eb52193096b46850f58c5b10846d48e24227d028d9bf9c77c20300f271c3c246',
 'runtime-v1/retrieved/logs/runtime.status.json':'ff90d651ee75a70f9eeb33083762f9bc0c38a27cf2b1995356dbe652a8d7bb85'}
def need(v,label):
    if not v:raise ValueError(label)
def check(proof,ack,status):
    need(proof['operation_returncode']==2 and proof['operation']['status']=='FAIL_RUNTIME','Preserve timed-out operation failure')
    op=proof['operation'];need(op['compile_invocations']==0 and op['runtime_sessions_requested']==1,'Exactly one old SDK process')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=JOB,receipt_sha256=RECEIPT,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,other_jobs_unchanged=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,acknowledged_operation_status='FAIL_RUNTIME',acknowledged_operation_returncode=2,
        acknowledged_runtime_sessions=1,scientific_success_required=False)
    for k,v in expected.items():need(type(ack.get(k)) is type(v) and ack[k]==v,'Exact old ACK '+k)
    need(ack['live_compiler_linker_container_simulator']==[],'No unresolved old compute')
    need(status['status']=='FAIL_COMMAND' and status['known_terminated'] is True and status['returncode']==-9
        and status['timeout'] is True,'Exact known-terminated timeout')
    need(status['termination']['known_terminated'] is True and status['termination']['signals']==[15,9]
        and status['termination']['errors']==[],'Old bounded TERM/KILL closure')
    for k in ('trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        need(not status[k],'Unexpected old custody failure '+k)
    return dict(job=JOB,namespace=NAMESPACE,receipt_sha256=RECEIPT)
def verify():
    for name,sha in PINS.items():need(hashlib.sha256((OLD/name).read_bytes()).hexdigest()==sha,'Pinned v1 '+name)
    spec=importlib.util.spec_from_file_location('packing_closed_timeout_ACK',OLD/'acknowledge_once.py')
    ackmod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ackmod;spec.loader.exec_module(ackmod)
    # Read-only: full closed inventory/custody replay; never acknowledge() here.
    proof=ackmod.verify_local(RECEIPT)
    ack=json.loads((OLD/'acknowledgement-v1/result.json').read_bytes())
    status=json.loads((OLD/'runtime-v1/retrieved/logs/runtime.status.json').read_bytes())
    return check(proof,ack,status)
