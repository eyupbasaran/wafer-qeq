"""Read-only completed receipt/ACK join and independent saved q55 output audit."""
from pathlib import Path
import json
import prepare_runtime as p
import contract as c
import check_session
import audit
EXPECTED_OUTPUT_SHA='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'

def verify_ack(ack,receipt):
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        acknowledged_operation_status=p.RUNTIME_STATUS,acknowledged_operation_returncode=0,
        acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        scientific_success_required=False)
    for n,w in expected.items():p.need(type(ack.get(n)) is type(w) and ack[n]==w,'Exact runtime ACK '+n)

def clean_runtime(r):
    p.need(r['status']=='PASS_COMMAND' and r['known_terminated'] is True and type(r['returncode']) is int and r['returncode']==0,'Successful bounded runtime')
    for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        p.need(not r[k],'No custody failure '+k)
    p.need(r['termination'] is None,'No successful-run termination action')

def bitwise_gate(output_bits):
    words=audit.bits(output_bits,'Exact-gather output',output=True)
    actual=audit.digest(words.tobytes())
    return dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL' if actual==EXPECTED_OUTPUT_SHA else 'FAIL_ALL3000_OUTPUT_WORDS_DIFFER',
        all_3000_output_words_bitwise_equal=actual==EXPECTED_OUTPUT_SHA,output_words=3000,
        expected_output_bits_sha256=EXPECTED_OUTPUT_SHA,observed_output_bits_sha256=actual,
        baseline_runtime_receipt_sha256='e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc',
        criterion_frozen_before_exact_gather_native_run=True)


def classify(numeric,bitwise):
    p.need(numeric['status']=='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED'
        and type(numeric['all_cases_pass_screen']) is bool,'Explicit completed numerical screen result')
    equal=bitwise['all_3000_output_words_bitwise_equal']
    p.need(type(equal) is bool and bitwise['expected_output_bits_sha256']==EXPECTED_OUTPUT_SHA
        and bitwise['output_words']==3000,'Prospective all-word equivalence gate')
    if not equal:return 'NATIVE_EXACT_GATHER_Q55_OUTPUT_BITS_DIFFER'
    return 'PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN' if numeric['all_cases_pass_screen'] else 'NATIVE_EXACT_GATHER_Q55_NUMERICALLY_NOT_ACCEPTED'


def finalize():
    out=p.BASE/'exact-gather-final-audit-v1';p.need(not out.exists(),'Fresh additive final audit');out.mkdir()
    result=dict(status='FAIL_ROW_OWNED_EVIDENCE_JOIN',native_execution_proven=False,hardware_execution=False,
        full_solver_qualified=False,performance_claimed=False,all_results_acknowledged=False,
        complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        network_connections=0,new_runtime_sessions=0)
    stage='frozen_controls'
    try:
        prepared=p.read(p.OUT/'preparation.json')
        for n,pin in prepared['outputs'].items():p.need(p.identity((p.OUT/n).read_bytes())==pin,'Frozen runtime control '+n)
        for n,v in prepared['local_qualification'].items():p.need(p.identity(Path(v['path']).read_bytes())==v['identity'],'Frozen qualification '+n)
        admission=p.compile_gate().require_completed_compile(prepared['compile_receipt_sha256'])
        launch=p.load(p.OUT/'launch_once.py','row_owned_final_launch');launch.prior();packaged,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved'
        p.need(not any(q.is_symlink() for q in retrieved.rglob('*')),'No returned symlinks')
        retrieval=p.read(attempt/'result.json');receipt=retrieval['receipt_sha256']
        ackmod=p.load(p.OUT/'acknowledge_once.py','row_owned_final_ack');proof=ackmod.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.RUNTIME_STATUS,'Complete runtime readback custody')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.identity(raw) for n,raw in packaged.items()}
            and intended['provenance']==provenance and intended['remote_namespace']==p.NAMESPACE,'Canonical package/provenance')
        returned={n:(retrieved/n).read_bytes() for n in intended['files']}
        p.need(launch.remote.validate_provenance(returned)==provenance,'Returned original source/input/build provenance')
        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt)
        clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        result.update(native_execution_proven=True,execution_environment='Cerebras SDK Fabric Simulator',
            runtime_receipt_sha256=receipt,compile_receipt_sha256=prepared['compile_receipt_sha256'],
            compile_admission=admission,all_results_acknowledged=True,original_packaged_files_preserved=True,
            final_shutdown_requested=False)
        stage='raw_wire_and_protocol'
        r=p.read(retrieved/'output/result.json');launch.remote.verify_driver_result(r)
        q=c.load_q(p.FIXTURE/'native-inputs.npz');prefix=c.load_prefixes(p.PREFIX_BASE/'matrix-prefixes.npz',p.PREFIX_SHA)
        session,capture=check_session.check_session(retrieved/'output',{k:r['capture'][k] for k in ('bytes','sha256')},q,prefix)
        p.write(out/'raw-session.json',session);result['raw_session']=session
        stage='independent_numerical_audit'
        numeric=audit.audit_output(capture['final_output_bits'],capture['final_input_bits'],p.FIXTURE)
        bitwise=bitwise_gate(capture['final_output_bits'])
        p.write(out/'numerical.json',numeric);p.write(out/'bitwise.json',bitwise)
        result.update(status=classify(numeric,bitwise),numerical=numeric,bitwise=bitwise)
    except Exception as exc:result.update(failure_stage=stage,error=repr(exc))
    p.write(out/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('numerical','raw_session','compile_admission')},indent=2))
    return result

if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN' else 2)
