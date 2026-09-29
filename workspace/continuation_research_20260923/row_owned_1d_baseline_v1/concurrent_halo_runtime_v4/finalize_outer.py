"""Final saved-only custody, raw wire and local oracle join; no native operation."""
import json
from pathlib import Path
import prepare_outer as p
import contract as c
import check_session
def audit_saved(output,provenance,inputs):
    output=Path(output);result=p.read(output/'result.json');capture=p.read(output/'capture.json')
    p.need(result==capture['result'],'Output result equals captured result')
    for n,v in p.driver_contract().items():p.need(type(result.get(n)) is type(v) and result[n]==v,'Successful fixed driver outcome '+n)
    expected={'capture.npz','capture.json','result.json'}|{'raw/'+r['key']+'.npz' for r in c.PLAN}
    p.need(not any(x.is_symlink() for x in output.rglob('*')) and {x.relative_to(output).as_posix() for x in output.rglob('*') if x.is_file()}==expected,'Closed all72-read evidence inventory')
    return check_session.check(output,inputs,provenance)
def clean_runtime(s):
    p.need(s['status']=='PASS_COMMAND' and s['known_terminated'] is True and type(s['returncode']) is int and s['returncode']==0 and s['termination'] is None,'Clean bounded SDK termination')
    for n in ('simulator_fatal','timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):p.need(not s[n],'No runtime custody error '+n)
def finalize():
    out=p.HERE/'native-final-audit-v1';p.need(not out.exists(),'Fresh final audit');out.mkdir()
    answer=dict(status='FAIL_SMALL_HALO_EVIDENCE_JOIN',native_execution_proven=False,hardware_execution=False,
        transport_qualified=False,solver_qualified=False,performance_claimed=False,all_results_acknowledged=False)
    try:
        prep=p.read(p.OUT/'preparation.json');p.need(prep['bounds']==p.BOUNDS,'Exact600-second bounded session')
        for n,w in prep['outputs'].items():p.need(p.item((p.OUT/n).read_bytes())==w,'Frozen controller '+n)
        for n,row in prep['local_qualification'].items():p.need(p.item(Path(row['path']).read_bytes())==row['identity'],'Frozen qualification '+n)
        admission=p.compile_gate(prep['compile_receipt_sha256'])
        launcher=p.load(p.OUT/'launch_once.py','halo_final_launcher');launcher.prior();files,provenance=launcher.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';delivered=p.read(attempt/'result.json');receipt=delivered['receipt_sha256']
        p.need(delivered['status']=='PASS_COMPLETE_RETRIEVAL' and delivered['detached_launch_receipt_join_verified'] is True,'Complete detached publication join')
        ackmodule=p.load(p.OUT/'acknowledge_once.py','halo_final_ack');proof=ackmodule.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.STATUS,'Successful transport readback operation')
        intent=p.read(attempt/'intent.json')['manifest']
        p.need(intent['files']=={n:p.item(v) for n,v in files.items()} and intent['provenance']==provenance and intent['remote_namespace']==p.NAMESPACE
            and intent['bounds']==p.BOUNDS and intent['start_entrypoints_max']==intent['transport_entries']==3 and intent['H_applications_max']==0
            and intent['guard_collectives']==9,'Exact three-entry runtime intent')
        returned={n:(retrieved/n).read_bytes() for n in intent['files']};p.need(launcher.remote.validate_provenance(returned)==provenance,'Returned input/build identity')
        ack=p.read(p.OUT/'acknowledgement-v1/result.json')
        expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,returncode=0,ssh_known_terminated=True,
            remote_completion_confirmed=True,acknowledged_operation_status=p.STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,
            all_jobs_received=True,exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
            scientific_success_required=False,live_compiler_linker_container_simulator=[])
        for n,v in expected.items():p.need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact runtime ACK '+n)
        clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        inputs_sha=provenance['inputs_manifest_sha256'];inputs,_=c.load_inputs(p.INPUTS,inputs_sha);driver_proof=p.driver_proof(inputs_sha)
        host_proof=launcher.remote.host_preflight(retrieved,returned)
        p.need(p.read(retrieved/'preruntime-admission.json')==host_proof,'Stdlib host ELF/input identity proof; array semantics and full driver proof are in cs_python')
        local=audit_saved(retrieved/'output',driver_proof,inputs)
        answer.update(status='PASS_NATIVE_SMALL_HALO_THREE_ENTRY_TRANSPORT',native_execution_proven=True,transport_qualified=True,
            runtime_receipt_sha256=receipt,compile_admission=admission,all_results_acknowledged=True,local_word_session_audit=local,
            host_preflight=host_proof,full_driver_preflight_verified_from_output=True,
            sequence=[dict(epoch=e,rhs=r) for e,r in c.SEQUENCE],all72_readbacks_verified=True,initial_final_metadata_verified=True,
            source_geometry=[4,3,36],large_mapping_execution_qualified=False,previous_failed_operations_preserved=True,successful_corrected_compile_required=True)
    except BaseException as exc:answer['error']=repr(exc)
    p.write(out/'result.json',answer);print(json.dumps(answer,indent=2));return answer
if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_SMALL_HALO_THREE_ENTRY_TRANSPORT' else 2)
