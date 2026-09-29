"""Local admission of recovered existing evidence; never a network operation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
import recover as r

HERE=Path(__file__).resolve().parent
RECOVERY=HERE/'recovery-v1'
ACK=HERE/'acknowledgement-v1'
RECOVER_SHA='9418a372ba6b85dc83d1cafacc727270bd5d6f5b11133fd81b454a58c615067a'
RECOVER_TEST_SHA='ab82ae82f9f33cdef4c986c1971c92e0514d2fe5ab03abc253a949fc258d2b27'
ORIGINAL_ACK_SHA='10a087cf50cf7eec1a0e69472c8570b63d62b61df93e4be964b854ee109e9f5d'
need=r.need
item=r.item
read=r.read


def load(path,name,pin):
    raw=read(path);need(item(raw)['sha256']==pin,'Pinned unchanged helper '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;exec(compile(raw,str(path),'exec'),module.__dict__);return module


def original_ack():
    return load(r.ORIGINAL/'acknowledge_once.py','unchanged_full_runtime_ack_for_recovery',ORIGINAL_ACK_SHA)


def verify_records(receipt,original_intent,original,recovery_intent,result):
    need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt),'Explicit recovered receipt SHA-256')
    need(result['status']=='PASS_RECOVERED_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt
         and result['job']==r.JOB and type(result['returncode']) is int and result['returncode']==0
         and result['ssh_known_terminated'] is True,'Successful separate recovered retrieval')
    for record in (result,recovery_intent):
        need(record['original']==original and type(record['ssh_processes_requested']) is int and record['ssh_processes_requested']==1
             and record['automatic_retry'] is False and type(record['remote_writes']) is int and record['remote_writes']==0
             and type(record['new_runtime_sessions']) is int and record['new_runtime_sessions']==0
             and record['acknowledge_guard'] is False,'Read-only recovery exact original bindings')
    need(result['original_transport_status']=='FAIL_TRANSPORT' and result['arm_shutdown'] is False
         and result['scientific_acceptance_claimed'] is False,'Original failure not relabelled')
    need(recovery_intent['action']=='read_only_existing_receipt_recovery'
         and recovery_intent['manifest']==original_intent['manifest'] and recovery_intent['command']==original_intent['command']
         and recovery_intent['publication_deadline_epoch']==original_intent['manifest']['deadline_epoch']
         and type(recovery_intent['wait_seconds']) is int and 0<=recovery_intent['wait_seconds']<=r.MAX_WAIT_SECONDS
         and recovery_intent['transfer_seconds']==r.TRANSFER_SECONDS,'Exact original intent and frozen recovery bounds')


def admit(receipt):
    need(item(read(Path(r.__file__)))['sha256']==RECOVER_SHA,'Reviewed recovery source immutable')
    original_intent,original=r.bindings()
    intent_raw=read(RECOVERY/'intent.json');result_raw=read(RECOVERY/'result.json')
    intent=json.loads(intent_raw);result=json.loads(result_raw)
    verify_records(receipt,original_intent,original,intent,result)
    need(intent['producer']==item(read(Path(r.__file__))) and intent['source_tests']==item(read(HERE/'tests-v1/result.json'))
         and intent['source_tests']['sha256']==RECOVER_TEST_SHA,'Exact reviewed recovery producer and tests')
    remote_source=read(RECOVERY/'remote-source.py')
    need(remote_source==r.source(intent['wait_seconds'],original['package_manifest'],intent['publication_deadline_epoch']).encode(),
         'Exactly reviewed read-only recovery query')
    target=RECOVERY/'retrieved'
    need(target.is_dir() and not target.is_symlink() and not any(p.is_symlink() for p in target.rglob('*')),'Closed recovery has no symlinks')
    complete=dict(job=r.JOB,returncode=result['operation_returncode'],receipt_sha256=receipt,
        guard_phase='awaiting_results',shutdown_armed=False,remote_writes=0,new_runtime_sessions=0,acknowledged=False)
    proof=r.verify_recovery(r.transport(),target,original_intent['manifest'],complete)
    for name in ('receipt_sha256','job','operation_returncode','operation','files'):
        need(proof[name]==result[name],'Recovered result exactly replays receipt '+name)
    proof['recovery_provenance']=dict(original_transport_status='FAIL_TRANSPORT',original_failure_immutable=True,
        original=original,recovered_result=item(result_raw),recovery_intent=item(intent_raw),
        recovery_query=item(remote_source),recovery_producer_sha256=RECOVER_SHA,
        recovered_receipt_sha256=receipt,recovered_directory=str(target),
        new_scientific_execution_requested_by_recovery=False)
    return proof


def verify_ack_record(ack,receipt,proof):
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=r.JOB,receipt_sha256=receipt,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        all_jobs_received=True,other_jobs_unchanged=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        scientific_success_required=False,acknowledged_operation_status=proof['operation']['status'],
        acknowledged_operation_returncode=proof['operation_returncode'],
        acknowledged_runtime_sessions=proof['operation']['runtime_sessions_requested'],
        compile_invocations=0,runtime_sessions=0,explicit_poweroff_invocations=0)
    for name,value in expected.items():
        need(type(ack.get(name)) is type(value) and ack[name]==value,'Exact recovered-receipt ACK '+name)
    need(ack['live_compiler_linker_container_simulator']==[],'No live work at acknowledgement')


def require_ack(receipt,proof):
    raw=read(ACK/'result.json');ack=json.loads(raw)
    intent_raw=read(ACK/'intent.json');intent=json.loads(intent_raw)
    need(intent['receipt_sha256']==receipt and intent['job']==r.JOB
         and intent['recovery_provenance']==proof['recovery_provenance'], 'ACK joined to exact recovered evidence')
    need(intent['command']==r.bindings()[0]['command'] and intent['ssh_processes']==1 and intent['retry'] is False,
         'One explicit recovery-aware ACK connection')
    query=original_ack().remote_query(receipt).encode()
    need(read(ACK/'remote-query.py')==query,'Unchanged original remote ACK query')
    verify_ack_record(ack,receipt,proof)
    return dict(result=item(raw),intent=item(intent_raw),query=item(query),receipt_sha256=receipt)
