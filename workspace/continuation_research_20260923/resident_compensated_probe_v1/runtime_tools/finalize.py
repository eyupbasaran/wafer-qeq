"""Local post-ACK custody join and conditional saved-state audit; no SDK/network."""
import json
from pathlib import Path
import sys
import numpy as np
import prepare_runtime as p

def verify_ack(ack,receipt):
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        acknowledged_operation_status=p.RUNTIME_STATUS,acknowledged_operation_returncode=0,
        acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        scientific_success_required=False)
    for name,want in expected.items():
        p.need(type(ack.get(name)) is type(want) and ack[name]==want,'Exact completed ACK '+name)

def clean_runtime(status):
    p.need(status['status']=='PASS_COMMAND' and status['known_terminated'] is True
        and type(status['returncode']) is int and status['returncode']==0,'Clean bounded runtime completion')
    for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded',
        'monitor_error','spawn_error','descendants_after_leader_exit'):
        p.need(not status[k],'No runtime custody failure '+k)
    p.need(status['termination'] is None,'No termination action for successful runtime')

def closed_output(root,spec):
    expected={'capture.npz','capture.json','result.json'}|{'raw/'+n+'.npz' for n in spec}
    actual=set()
    for path in Path(root).rglob('*'):
        p.need(not path.is_symlink(),'No output symlinks')
        if path.is_file():actual.add(path.relative_to(root).as_posix())
        else:p.need(path.is_dir(),'Only normal files/directories')
    p.need(actual==expected,'Closed terminal driver output inventory')

def not_exercised(capture):
    s=capture['pilot_status'];p.need(s.shape==(1000,24) and s.dtype==np.dtype('u4') and np.all(s==s[-1]),'Reason1 status consensus')
    expected={0:1,1:0,2:101,3:2,4:2,5:1,6:1,7:0,8:25,9:1,10:0,11:1,12:1,13:1,
        14:1,15:0,17:1,18:25,19:16,20:3,21:0,22:1,23:4}
    for i,want in expected.items():p.need(np.all(s[:,i]==want),'Reason1 terminal counter '+str(i))
    p.need(int(s[-1,16]) in (16,18),'Forced first-update checkpoint')
    words=capture['pilot_scalars'];p.need(np.all(words==words[-1]),'Reason1 scalar consensus')
    a=words[-1].copy().view('f4');p.need(np.all(np.isfinite(a)),'Finite reported reason1 scalars')
    p.need(0<=a[4]<=np.float32(5e-7) and 0<=a[7]<=np.float32(2**-24),'Reported online acceptance gate')
    return dict(status='RESTART_NOT_EXERCISED',checkpoint_reported_online_acceptance=True,
        conditional_restart_audit_invoked=False,independent_solution_acceptance_proven=False,
        explanation='The first checkpoint returned reason1. The restart/third-H path was not exercised.')

def evaluate(capture,auditor,protocol):
    reasons=sorted(map(int,np.unique(capture['pilot_status'][:,6])))
    if reasons==[1]:
        protocol.check_protocol(capture)
        return not_exercised(capture)
    p.need(reasons==[5],'Expected completed diagnostic reason5 or restart-not-exercised reason1')
    h,chi,B=auditor.load_problem();numeric=auditor.audit(capture,h,chi,B)
    p.need(numeric['status']=='PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY','Exact conditional numerical verdict')
    return dict(status='PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY',conditional_restart_audit_invoked=True,
        numerical=numeric,independent_solution_acceptance_proven=False)

def finalize():
    out=p.BASE/'final-audit-v1';p.need(not out.exists(),'Fresh local final audit; no overwrite')
    out.mkdir()
    result=dict(status='FAIL_RESIDENT_EVIDENCE_JOIN',native_execution_proven=False,
        hardware_execution=False,full_solver_qualified=False,performance_claimed=False,
        all_results_acknowledged=False,network_connections=0,new_runtime_sessions=0)
    stage='frozen_controls'
    try:
        prepared=p.read(p.OUT/'preparation.json')
        for n,pin in prepared['outputs'].items():p.need(p.identity((p.OUT/n).read_bytes())==pin,'Frozen runtime control '+n)
        for n,item in prepared['local_qualification'].items():p.need(p.identity(Path(item['path']).read_bytes())==item['identity'],'Frozen local qualification '+n)
        actual_compile=prepared['compile_receipt_sha256']
        admission=p.compile_gate().require_completed_compile(actual_compile)
        launch=p.load(p.OUT/'launch_once.py','resident_final_launch')
        launch.prior();packaged,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved'
        p.need(not any(q.is_symlink() for q in retrieved.rglob('*')),'No links in returned inventory')
        retrieval=p.read(attempt/'result.json');receipt=retrieval['receipt_sha256']
        ackmod=p.load(p.OUT/'acknowledge_once.py','resident_final_ack')
        proof=ackmod.verify_local(receipt)  # Read-only verifier; never acknowledge or connect.
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.RUNTIME_STATUS,'Complete native readback custody')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.identity(raw) for n,raw in packaged.items()}
            and intended['provenance']==provenance and intended['remote_namespace']==p.NAMESPACE,
            'Exact reviewed package and canonical compile provenance')
        frozen_returned={n:(retrieved/n).read_bytes() for n in intended['files']}
        p.need(launch.remote.validate_provenance(frozen_returned)==provenance,'Returned compile/source/input provenance')
        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt)
        clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        result.update(native_execution_proven=True,execution_environment='Cerebras SDK Fabric Simulator',
            runtime_receipt_sha256=receipt,compile_receipt_sha256=actual_compile,compile_admission=admission,
            all_results_acknowledged=True,original_packaged_files_preserved=True,final_shutdown_requested=False)
        stage='raw_wire_and_session'
        driver=p.load(p.DRIVER/'probe_driver.py','resident_final_driver',p.DRIVER_SHA)
        closed_output(retrieved/'output',driver.SPEC)
        returned_driver=p.read(retrieved/'output/result.json');launch.remote.verify_driver_result(returned_driver)
        checker=p.load(p.DRIVER/'capture_session.py','resident_final_wire')
        expected={k:returned_driver['capture'][k] for k in ('bytes','sha256')}
        custody,capture=checker.check_session(retrieved/'output',expected)
        p.write(out/'raw-session.json',custody);result['raw_session']=custody
        result['terminal_reason_values']=sorted(map(int,np.unique(capture['pilot_status'][:,6])))
        stage='conditional_numerical_audit'
        auditor=p.load(p.DRIVER/'audit.py','resident_final_numeric')
        protocol=p.load(p.DRIVER/'protocol_adapter.py','resident_final_protocol')
        verdict=evaluate(capture,auditor,protocol)
        if 'numerical' in verdict:p.write(out/'numerical.json',verdict['numerical'])
        result.update(verdict)
    except Exception as exc:
        result.update(status='FAIL_RESIDENT_NUMERICAL_OR_PROTOCOL_AUDIT' if stage=='conditional_numerical_audit' else 'FAIL_RESIDENT_EVIDENCE_JOIN',
            failure_stage=stage,error=repr(exc))
    p.write(out/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('numerical','raw_session','compile_admission')},indent=2))
    return result

if __name__=='__main__':
    result=finalize()
    raise SystemExit(0 if result['status']=='PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY' else 2)
