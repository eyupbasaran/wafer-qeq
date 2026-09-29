"""Join exact runtime custody+ACK with complete local packing words/clocks only."""
import json
from pathlib import Path
import prepare as p

def clean_runtime(value):
    p.need(value['status']=='PASS_COMMAND' and value['known_terminated'] is True and type(value['returncode']) is int
        and value['returncode']==0 and value['termination'] is None,'Clean successful SDK custody')
    for name in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        p.need(not value[name],'No SDK custody error '+name)

def raw_audit(output):
    p.host();p.pin(p.AUDITOR,p.AUDITOR_SHA)
    auditor=p.load(p.AUDITOR,'packing_final_raw_audit')
    raw=(Path(output)/'result.json').read_bytes()
    return auditor.audit(output,p.FIXTURE,p.item(raw)['sha256'])

def final_join():
    prepared=p.read(p.OUT/'preparation.json');p.need(prepared['bounds']==p.BOUNDS,'Fixed1800-second SDK operation')
    for name,value in prepared['outputs'].items():p.need(p.item((p.OUT/name).read_bytes())==value,'Frozen runtime source '+name)
    for name,row in prepared['local_qualification'].items():p.need(p.item(Path(row['path']).read_bytes())==row['identity'],'Frozen qualification '+name)
    admission=p.compile_gate(prepared['compile_receipt_sha256'])
    launch=p.load(p.OUT/'launch_once.py','packing_final_launcher');launch.prior();files,provenance=launch.payload()
    attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';delivered=p.read(attempt/'result.json');receipt=delivered['receipt_sha256']
    p.need(delivered['status']=='PASS_COMPLETE_RETRIEVAL' and delivered['detached_launch_receipt_join_verified'] is True,'Closed detached runtime evidence')
    ack_module=p.load(p.OUT/'acknowledge_once.py','packing_final_ack');proof=ack_module.verify_local(receipt)
    p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.STATUS,'Successful packing readback operation')
    intended=p.read(attempt/'intent.json')['manifest']
    p.need(intended['files']=={n:p.item(v) for n,v in files.items()} and intended['provenance']==provenance
        and intended['remote_namespace']==p.NAMESPACE and intended['bounds']==p.BOUNDS and intended['params']==p.PARAMS
        and intended['compile_invocations']==0 and intended['runtime_sessions']==1
        and intended['start_entrypoints_max']==350 and intended['H_applications_max']==0 and intended['cases']==14,'Exact one-session packing envelope')
    returned={n:(retrieved/n).read_bytes() for n in intended['files']}
    p.need(launch.remote.validate_provenance(returned)==provenance,'Returned unchanged compiler/build/driver/inputs')
    ack=p.read(p.OUT/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.STATUS,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,scientific_success_required=False)
    for name,value in expected.items():p.need(type(ack.get(name)) is type(value) and ack[name]==value,'Exact runtime ACK '+name)
    p.need(ack['live_compiler_linker_container_simulator']==[],'All prior compute closed')
    clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
    local=raw_audit(retrieved/'output')
    p.need(local['status']=='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS' and local['complete_case_denominator']==14
        and local['entries_audited']==350 and local['scientific_products']==0,'All fixed raw words/clock segments audited')
    return dict(status='PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL',native_execution_proven=True,hardware_execution=False,
        runtime_receipt_sha256=receipt,compile_receipt_sha256=prepared['compile_receipt_sha256'],compile_admission=admission,
        all_results_acknowledged=True,local=local,NoC_measured=False,whole_halo_speedup=False,
        formal_integrated_lower_bound=False,production_memory_fit=False,solver_qualified=False,
        scientific_products=0,statistical_uncertainty_estimated=False,comparison_thresholds_changed=False)

def finalize():
    target=p.BASE/'packing-tax-final-audit-v2';p.need(not target.exists(),'Exclusive new final audit');target.mkdir()
    try:result=final_join()
    except Exception as exc:result=dict(status='FAIL_PACKING_CUSTODY_OR_RAW_AUDIT',error=repr(exc),native_execution_proven=False,
        NoC_measured=False,whole_halo_speedup=False,solver_qualified=False,scientific_products=0)
    p.write(target/'result.json',result);print(json.dumps(result,indent=2));return result

if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL' else 2)
