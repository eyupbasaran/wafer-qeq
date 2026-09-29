"""Read-only admission of the exact future matched-ordinary compile and ACK."""
import hashlib
import json
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'matched_ordinary_compile_v1'
ROOT=BASE/'attempt-v1/retrieved'
CANDIDATE_SHA='14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b'
JOB='qeq-matched-ordinary-spmv-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-matched-ordinary-spmv-20260923-compile-v1'
STATUS='PASS_COMPILED_MATCHED_ORDINARY_OPERATOR'
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular evidence file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def validate(expected,receipt,operation,status,memory,initialized,package,candidate,result,ack):
    need(re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit actual compile receipt SHA')
    need(receipt['job']==JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Exact successful compile job')
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==expected and result['operation_returncode']==0,'Complete successful compile retrieval')
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==expected and ack['job']==JOB
         and ack['returncode']==0 and ack['ssh_known_terminated'] is True and ack['remote_completion_confirmed'] is True
         and ack['acknowledged_operation_status']==STATUS and ack['acknowledged_operation_returncode']==0
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,'Exact compile ACK, VM remains on')
    need(operation['status']==STATUS and type(operation['compile_invocations']) is int and operation['compile_invocations']==1
         and type(operation['runtime_sessions_requested']) is int and operation['runtime_sessions_requested']==0
         and operation['candidate_manifest_sha256']==CANDIDATE_SHA and operation['stored_compute_images']==1000,'Matched ordinary compile scope/source')
    need(status['status']=='PASS_COMMAND' and status['known_terminated'] is True and type(status['returncode']) is int and status['returncode']==0
         and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))
         and status['termination'] is None,'Clean bounded compiler custody')
    need(memory['stored_compute_images']==1000 and memory['max_low_memory_end']==operation['static_memory_end']<=48128,'All1000 images and1024-byte reserve')
    need(initialized['status']=='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS' and initialized['compute_images']==1000
         and initialized['logical_elements_checked']==3108000 and initialized['matrix_bytes_checked']==8976000,'Every original matrix initializer word')
    need(package['remote_namespace']==NAMESPACE and package['candidate_manifest_sha256']==CANDIDATE_SHA,'Exact compile namespace/source package')
    need({n[7:]:p for n,p in receipt['files'].items() if n.startswith('source/')}==candidate['sources'] and len(candidate['sources'])==1009,'Receipt-bound complete candidate source inventory')
    return dict(status='PASS_EXACT_MATCHED_COMPILE_AND_ACK',receipt_sha256=expected,candidate_manifest_sha256=CANDIDATE_SHA,
        stored_compute_images=1000,static_memory_end=memory['max_low_memory_end'],network_connections=0)
def require_completed_compile(expected):
    need(re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit actual compile receipt SHA')
    need(identity(ROOT/'retrieval-manifest.json')['sha256']==expected,'Actual retrieved receipt matches explicit SHA')
    receipt=read(ROOT/'retrieval-manifest.json')
    names=['operation.json','logs/compile.status.json','memory.json','initialized-memory.json','package-manifest.json','candidate-manifest.json']
    for name in names:need(identity(ROOT/name)==receipt['files'][name],'Receipt-bound compile evidence '+name)
    need(identity(ROOT/'candidate-manifest.json')['sha256']==CANDIDATE_SHA,'Exact reviewed matched candidate')
    return validate(expected,receipt,*(read(ROOT/n) for n in names),read(BASE/'attempt-v1/result.json'),read(BASE/'acknowledgement-v1/result.json'))
