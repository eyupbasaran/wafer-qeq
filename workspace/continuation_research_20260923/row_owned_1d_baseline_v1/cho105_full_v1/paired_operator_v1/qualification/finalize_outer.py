"""Exact compile/runtime/ACK joins, then independent paired-component audit."""
import argparse,json
from pathlib import Path
import prepare_outer as p
import contract as c
import check_session
import audit
def verify_ack(ack,receipt):
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.RUNTIME_STATUS,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,scientific_success_required=False)
    for n,w in expected.items():p.need(type(ack.get(n)) is type(w) and ack[n]==w,'Exact component ACK '+n)
    p.need(ack['live_compiler_linker_container_simulator']==[],'No acknowledged live work')
def clean_runtime(r):
    p.need(r['status']=='PASS_COMMAND' and r['known_terminated'] is True and type(r['returncode']) is int and r['returncode']==0,'Successful bounded runtime')
    for n in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        p.need(not r[n],'No runtime custody failure '+n)
    p.need(r['termination'] is None,'No hidden termination')
def local_audit(output,fixture,expected_provenance):
    result=p.read(Path(output)/'result.json');p.need(result['provenance']==expected_provenance,'Exact candidate/compile/fixture provenance')
    cap,raw=check_session.check(output,fixture);numeric=audit.audit(cap,fixture)
    return dict(status='PASS_LOCAL_COMPONENT_RAW_AND_ARITHMETIC',raw=raw,arithmetic=numeric,
        native_execution_proven=False,receipt_and_ACK_join_required=True)
def finalize(output):
    output=Path(output);p.need(not output.exists(),'Fresh additive component audit');output.mkdir()
    result=dict(status='FAIL_PAIRED_COMPONENT_EVIDENCE_JOIN',native_execution_proven=False,hardware_execution=False,
        performance_claimed=False,timing_benchmark_qualified=False,full_solver_qualified=False,all_results_acknowledged=False,
        network_connections=0,new_runtime_sessions=0,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False)
    stage='frozen_controls'
    try:
        prepared=p.read(p.OUT/'preparation.json');p.need(prepared['bounds']==p.bounds(),'Exact component watchdogs')
        for n,pin in prepared['outputs'].items():p.need(p.identity((p.OUT/n).read_bytes())==pin,'Frozen runtime source '+n)
        for n,v in prepared['local_qualification'].items():p.need(p.identity(Path(v['path']).read_bytes())==v['identity'],'Frozen local qualification '+n)
        admission=p.compile_gate(prepared['compile_receipt_sha256'])
        launch=p.load(p.OUT/'launch_once.py','paired_final_launch');launch.prior();packaged,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';p.need(not any(q.is_symlink() for q in retrieved.rglob('*')),'No returned links')
        retrieval=p.read(attempt/'result.json');receipt=retrieval['receipt_sha256']
        p.need(retrieval['status']=='PASS_COMPLETE_RETRIEVAL' and retrieval['detached_launch_receipt_join_verified'] is True,'Complete joined retrieval')
        ackmod=p.load(p.OUT/'acknowledge_once.py','paired_final_ack');proof=ackmod.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.RUNTIME_STATUS,'Complete component-readback operation')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.identity(raw) for n,raw in packaged.items()} and intended['provenance']==provenance
            and intended['remote_namespace']==p.NAMESPACE and intended['start_entrypoints_max']==16 and intended['H_applications_max']==8
            and intended['bounds']==prepared['bounds'],'Canonical component package and fixed sequence bounds')
        returned={n:(retrieved/n).read_bytes() for n in intended['files']}
        p.need(launch.remote.validate_provenance(returned)==provenance,'Returned source/input/build provenance')
        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt);clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        result.update(native_execution_proven=True,execution_environment='Cerebras SDK Fabric Simulator',runtime_receipt_sha256=receipt,
            compile_receipt_sha256=prepared['compile_receipt_sha256'],compile_admission=admission,all_results_acknowledged=True,
            original_packaged_files_preserved=True,final_shutdown_requested=False)
        stage='raw_wire_and_component_arithmetic'
        r=p.read(retrieved/'output/result.json');launch.remote.verify_driver_result(r)
        fixture,meta=c.load_fixture(p.HERE/'fixture-v1',prepared['fixture_manifest_sha256'])
        expected=p.driver.preflight(p.COMPILED/'build',p.COMPILED/'candidate-manifest.json',p.COMPILED/'retrieval-manifest.json',prepared['compile_receipt_sha256'])
        expected.update(fixture_manifest_sha256=prepared['fixture_manifest_sha256'],fixture_archive=meta['archive'])
        local=local_audit(retrieved/'output',fixture,expected);p.write(output/'local-component-audit.json',local)
        result.update(status='PASS_NATIVE_CHO105_PAIRED_COMPONENT',component_qualified=True,local_component_audit=local,
            complete_gather_verified=True,complete_runtime_matrix_persistence_verified=True,
            qualification_scope='One fixed session: eight prescribed H/mask cases and eight guarded SUMs, all 35 PEs; no auxiliary solver or timing qualification')
    except Exception as exc:result.update(failure_stage=stage,error=repr(exc))
    p.write(output/'result.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('compile_admission','local_component_audit')},indent=2));return result
def exit_code(result):return 0 if result['status']=='PASS_NATIVE_CHO105_PAIRED_COMPONENT' else 2
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);args=a.parse_args();raise SystemExit(exit_code(finalize(args.output)))
