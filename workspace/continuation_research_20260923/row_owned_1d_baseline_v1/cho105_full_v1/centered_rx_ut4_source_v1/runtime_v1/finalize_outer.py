"""Actual ABI8 receipt/raw-session/ACK join before native endpoint qualification."""
import json
from pathlib import Path
import prepare_outer as p
import contract as c
import finalize as local_finalizer

def verify_ack(ack,receipt):
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.RUNTIME_STATUS,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,scientific_success_required=False)
    for n,w in expected.items():p.need(type(ack.get(n)) is type(w) and ack[n]==w,'Exact runtime ACK '+n)
def clean_runtime(r):
    p.need('simulator_fatal' in r and r['simulator_fatal'] is None,'Explicit simulator fatal absent')
    p.need(r['status']=='PASS_COMMAND' and r['known_terminated'] is True and type(r['returncode']) is int and r['returncode']==0,'Completed bounded runtime')
    for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):p.need(not r[k],'No custody failure '+k)
    p.need(r['termination'] is None,'No successful-run termination')
def classify(local):
    p.need(local['status']=='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED' and local['native_execution_proven'] is False
        and local['exact_compile_and_runtime_custody_join_pending'] is True,'Complete independent local audit')
    choices={'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT':'PASS_NATIVE_CHO105_ABI8_CENTERED_RX_UT4_AUXILIARY_SOLVE',
        'FAIL_INDEPENDENT_ENDPOINT_GATES':'NATIVE_CHO105_ABI8_CENTERED_RX_UT4_ENDPOINT_NOT_ACCEPTED',
        'AUDITED_SCIENTIFIC_NONACCEPTANCE':'NATIVE_CHO105_ABI8_CENTERED_RX_UT4_SCIENTIFIC_NONACCEPTANCE',
        'AUDITED_REPORTED_ERROR_OUTCOME':'NATIVE_CHO105_ABI8_CENTERED_RX_UT4_REPORTED_ERROR'}
    verdict=local['terminal_outcome'];p.need(verdict in choices,'Known terminal outcome');accepted=verdict=='PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT'
    p.need(local['native_endpoint_candidate_pending_custody'] is accepted,'Consistent acceptance classification')
    if accepted:p.need(local['numerical']['online_and_independent_endpoint_pass'] is True and local['numerical']['endpoint']['endpoint_joint_pass'] is True,'Independent endpoint required')
    return choices[verdict],accepted
def finalize():
    out=p.HERE.parent/'native-final-audit-v1';p.need(not out.exists(),'Exclusive final audit');out.mkdir()
    result=dict(status='FAIL_CHO105_ABI8_EVIDENCE_JOIN',native_execution_proven=False,hardware_execution=False,
        full_solver_qualified=False,performance_claimed=False,all_results_acknowledged=False,progress_instrumented=False,
        timing_benchmark_qualified=False,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        network_connections=0,new_runtime_sessions=0)
    stage='frozen_controls'
    try:
        prepared=p.read(p.OUT/'preparation.json');p.need(prepared['bounds']==p.bounds(prepared['bounds']['runtime_seconds']),'Frozen finite runtime bounds')
        for n,pin in prepared['outputs'].items():p.need(p.identity((p.OUT/n).read_bytes())==pin,'Frozen operational control '+n)
        for n,v in prepared['local_qualification'].items():p.need(p.identity(Path(v['path']).read_bytes())==v['identity'],'Frozen qualification '+n)
        admission=p.compile_gate(prepared['compile_receipt_sha256'])
        launch=p.load(p.OUT/'launch_once.py','ABI8_final_custody_launch');launch.prior();packaged,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';p.need(not any(q.is_symlink() for q in retrieved.rglob('*')),'No returned links')
        retrieval=p.read(attempt/'result.json');receipt=retrieval['receipt_sha256'];p.need(retrieval['detached_launch_receipt_join_verified'] is True,'Exact detached launch/receipt join')
        ackmod=p.load(p.OUT/'acknowledge_once.py','ABI8_final_custody_ack');proof=ackmod.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.RUNTIME_STATUS,'Complete terminal readback custody')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.identity(v) for n,v in packaged.items()} and intended['provenance']==provenance
            and intended['remote_namespace']==p.NAMESPACE and intended['start_entrypoints_max']==1 and intended['H_applications_max']==825
            and intended['bounds']==prepared['bounds'],'Exact source/input/build/operation package')
        returned={n:(retrieved/n).read_bytes() for n in intended['files']};p.need(launch.remote.validate_provenance(returned)==provenance,'Returned original provenance')
        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt);clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        result.update(native_execution_proven=True,execution_environment='Cerebras SDK Fabric Simulator',runtime_receipt_sha256=receipt,
            compile_receipt_sha256=prepared['compile_receipt_sha256'],compile_admission=admission,all_results_acknowledged=True,
            original_packaged_files_preserved=True,final_shutdown_requested=False)
        stage='closed_raw_and_independent_terminal'
        r=p.read(retrieved/'output/result.json');launch.remote.verify_driver_result(r)
        fixture,meta=c.load_fixture(p.HERE/'fixture-v1',prepared['fixture_manifest_sha256'])
        dp=p.driver.preflight(p.COMPILED/'build',p.COMPILED/'candidate-manifest.json',p.COMPILED/'retrieval-manifest.json',prepared['compile_receipt_sha256'])
        dp.update(fixture_manifest_sha256=prepared['fixture_manifest_sha256'],fixture_archive=meta['archive'])
        local=local_finalizer.audit_saved_output(retrieved/'output',{k:r['capture'][k] for k in ('bytes','sha256')},fixture,dp)
        import compare_parent
        result['parent_nonclock_comparison']=compare_parent.compare(retrieved/'output',r['capture'],p.HERE)
        p.write(out/'local-terminal-audit.json',local);status,accepted=classify(local)
        result.update(status=status,full_solver_qualified=accepted,native_endpoint_accepted=accepted,local_terminal_audit=local,
            complete_runtime_matrix_persistence_verified=local['session']['complete_runtime_matrix_persistence_verified'],
            matrix_persistence_scope=local['session']['matrix_persistence_scope'],
            qualification_scope='One cold complete CHO105 frame0 centered two-RHS auxiliary/refinement solve, ABI8, strict original charge gates',
            native_center_cache_exported=False,native_centering_trajectory_replayed=False,
            reported_online_gate_independently_reproduced=False,independent_FP64_endpoint_audited=local['numerical']['endpoint_acceptance_evaluated'])
    except Exception as exc:result.update(failure_stage=stage,error=repr(exc))
    p.write(out/'result.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('local_terminal_audit','compile_admission')},indent=2));return result
if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_CHO105_ABI8_CENTERED_RX_UT4_AUXILIARY_SOLVE' else 2)
