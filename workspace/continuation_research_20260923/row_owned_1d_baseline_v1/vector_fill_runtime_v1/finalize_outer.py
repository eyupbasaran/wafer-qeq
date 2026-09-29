"""Deferred receipt/ACK/raw/product/profile audit; never starts native work."""
import json
from pathlib import Path
import numpy as np
import prepare_outer as p
import contract as c
import check_session
import audit
import timestamps

def verify_ack(a,receipt):
    want=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=p.JOB,receipt_sha256=receipt,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        acknowledged_operation_status=p.STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,
        all_jobs_received=True,exact_received_transition_only=True,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,final_deadline_uptime=None,scientific_success_required=False)
    for n,v in want.items():p.need(type(a.get(n)) is type(v) and a[n]==v,'Exact profiling ACK '+n)
    p.need(a['live_compiler_linker_container_simulator']==[],'No unresolved compute')

def clean_runtime(r):
    p.need(r['status']=='PASS_COMMAND' and r['known_terminated'] is True and type(r['returncode']) is int and r['returncode']==0,'Successful bounded runtime custody')
    for n in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        p.need(not r[n],'No runtime custody failure '+n)
    p.need(r['termination'] is None,'No forced termination on successful readback')

def classify(numeric):
    equal=numeric['all_3000_words_bitwise_equal']
    p.need(type(equal) is bool and type(numeric['numerical_screen_pass']) is bool,'Explicit arithmetic and accuracy decisions')
    return 'PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC' if equal else 'FAIL_NATIVE_VECTOR_FILL_ARITHMETIC_EQUIVALENCE'

def finalize():
    out=p.BASE/'vector-fill-profile-final-audit-v1';p.need(not out.exists(),'Fresh independent profile audit');out.mkdir()
    result=dict(status='FAIL_VECTOR_FILL_PROFILE_EVIDENCE_JOIN',native_execution_proven=False,
        hardware_execution=False,performance_claimed=False,accepted_solver_endpoint=False,
        complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        optional_gather_replica_reads=0,omitted_optional_replica_reads=8,all_results_acknowledged=False,
        observed_first_native_Hp_replayed=False,instrumentation_overhead_measured=False,
        compiler_invocations=0,new_runtime_sessions=0,network_connections=0,
        whole_operation_decision_threshold=.20,matched_performance_comparison_completed=False)
    stage='custody'
    try:
        prepared=p.read(p.OUT/'preparation.json');p.need(prepared['bounds']==p.BOUNDS,'Fixed40-minute SDK cap')
        for n,w in prepared['outputs'].items():p.need(p.item((p.OUT/n).read_bytes())==w,'Frozen operational control '+n)
        for n,v in prepared['local_qualification'].items():p.need(p.item(Path(v['path']).read_bytes())==v['identity'],'Frozen source qualification '+n)
        admission=p.compile_gate(prepared['compile_receipt_sha256'])
        launch=p.load(p.OUT/'launch_once.py','profile_final_launch');launch.prior();files,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';delivered=p.read(attempt/'result.json');receipt=delivered['receipt_sha256']
        p.need(delivered['status']=='PASS_COMPLETE_RETRIEVAL' and delivered['detached_launch_receipt_join_verified'] is True,'Closed detached runtime retrieval')
        ackmod=p.load(p.OUT/'acknowledge_once.py','profile_final_ack');proof=ackmod.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.STATUS,'Successful bounded one-H readback operation')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.item(raw) for n,raw in files.items()} and intended['provenance']==provenance
            and intended['remote_namespace']==p.NAMESPACE and intended['bounds']==p.BOUNDS
            and intended['start_entrypoints_max']==intended['H_applications_max']==1,'Exact one-H diagnostic intent')
        returned={n:(retrieved/n).read_bytes() for n in intended['files']}
        p.need(launch.remote.validate_provenance(returned)==provenance,'Complete returned build/input/helper identity')
        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt)
        clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        result.update(native_execution_proven=True,execution_environment='Cerebras SDK Fabric Simulator',
            runtime_receipt_sha256=receipt,compile_receipt_sha256=prepared['compile_receipt_sha256'],
            compile_admission=admission,all_results_acknowledged=True)
        stage='raw_protocol'
        r=p.read(retrieved/'output/result.json');launch.remote.verify_driver_result(r)
        q=c.load_q(p.FIXTURE/'native-inputs.npz');prefix=c.load_prefixes(p.PREFIX_BASE/'matrix-prefixes.npz',p.PREFIX_SHA)
        session,capture=check_session.check_session(retrieved/'output',{k:r['capture'][k] for k in ('bytes','sha256')},q,prefix)
        p.need(r['provenance']['candidate_manifest_sha256']==p.CANDIDATE_SHA
            and r['provenance']['compile_receipt_sha256']==prepared['compile_receipt_sha256'],'Inner source/compile join')
        p.write(out/'raw-session.json',session)
        stage='independent_arithmetic_and_local_clocks'
        numeric=audit.audit_profile_product(capture['final_output_bits'],capture['final_input_bits'],p.FIXTURE)
        local=timestamps.intervals(capture['final_profile_words'])
        with (out/'local-clock-durations.npz').open('xb') as f:
            np.savez_compressed(f,local_durations=local.pop('local_durations'),local_total=local.pop('local_total'))
        local['archive']=p.item((out/'local-clock-durations.npz').read_bytes())
        p.write(out/'arithmetic.json',numeric);p.write(out/'profile.json',local)
        result.update(status=classify(numeric),arithmetic=numeric,profile=local,raw_session=session,
            timing_interpretable=numeric['all_3000_words_bitwise_equal'],
            numerical_screen_pass=numeric['numerical_screen_pass'],source_used_word_check='all3000 output words versus forward-naive oracle')
        for n,v in prepared['local_qualification'].items():p.need(p.item(Path(v['path']).read_bytes())==v['identity'],'Preserved qualification after audit '+n)
    except Exception as exc:result.update(status='FAIL_VECTOR_FILL_PROFILE_EVIDENCE_JOIN',failure_stage=stage,error=repr(exc))
    p.write(out/'result.json',result);print(json.dumps(result,indent=2));return result

if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC' else 2)
