"""Close acknowledged q55 native custody and the prospective numerical screen."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CONTROL = HERE/'runtime_control_v1'
FIXTURE_SHA = '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'
PINS = {
    'driver/audit_capture.py': 'aee09a62eba475301257120f2c78c188d0aaabe76ef1ccfb613fd53c838a4b76',
    'numerics/screen_numerics.py': '6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6',
    'numerics/PROSPECTIVE_GATES.md': 'a454c788f36f69af0d2d54faec87d9da6b5bdcb0072a4acbeee4a3370a790355',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 2*1024*1024, 'Bounded JSON input')
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'Duplicate JSON key')
            result[key]=value
        return result
    return json.loads(path.read_bytes(),object_pairs_hook=pairs)


def sha(path):
    need(path.is_file() and not path.is_symlink(), 'Regular audit source/evidence')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    spec.loader.exec_module(value)
    return value


def write(path,value):
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False)


def verify_acknowledgement(ack, receipt, operation):
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['returncode']==0
         and ack['remote_completion_confirmed'] is True and ack['ssh_known_terminated'] is True,
         'Completed receipt acknowledgement')
    need(ack['receipt_sha256']==receipt and ack['job']=='qeq-parallel-checkpoint55-runtime-v1-20260923'
         and ack['acknowledged_operation_returncode']==0
         and ack['acknowledged_operation_status']==operation['status']
         and ack['acknowledged_runtime_sessions']==1, 'Exact successful operation acknowledgement')
    need(ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,
         'Guard delivery complete; VM kept on')


def finalize():
    out=HERE/'final-audit-v1'
    need(not out.exists(),'No repeated or overwritten final audit')
    for name,pin in PINS.items():
        need(sha(HERE/name)==pin,'Frozen audit/gate: '+name)
    preparation=read_json(CONTROL/'preparation.json')
    for name,identity in preparation['outputs'].items():
        path=CONTROL/name
        need(path.stat().st_size==identity['bytes'] and sha(path)==identity['sha256'],'Frozen control: '+name)
    for name,record in preparation['local_qualification'].items():
        path=Path(record['path']);identity=record['identity']
        need(path.stat().st_size==identity['bytes'] and sha(path)==identity['sha256'],'Prospective qualification: '+name)
    tests=read_json(HERE/'driver/audit-tests-v1/result.json')
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0,
         'Local capture replay tests completed')
    retrieval=read_json(CONTROL/'runtime-v1/result.json')
    receipt=retrieval['receipt_sha256']
    acknowledgement=module(CONTROL/'acknowledge_once.py','screen_final_ack_verifier')
    # This is its local-only verifier; no acknowledgement or network call here.
    proof=acknowledgement.verify_local(receipt)
    need(proof['operation_returncode']==0 and proof['operation']['status']=='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY',
         'Successful native readback required before numerical interpretation')
    ack=read_json(CONTROL/'acknowledgement-v1/result.json')
    verify_acknowledgement(ack,receipt,proof['operation'])
    root=CONTROL/'runtime-v1/retrieved'
    custody_module=module(HERE/'driver/audit_capture.py','screen_independent_capture_audit')
    custody=custody_module.audit(root,receipt,HERE/'numerics/fixture-v1',FIXTURE_SHA)
    need(custody['status']=='PASS_NATIVE_Q55_PROTOCOL_CUSTODY_ONLY'
         and custody['native_execution_proven'] is True,'Independent raw protocol and custody replay')
    numerics=module(HERE/'numerics/screen_numerics.py','screen_independent_numerics')
    numerical=numerics.audit_output(HERE/'numerics/fixture-v1',FIXTURE_SHA,root/'output/outputs.npz',
        custody['output_npz_sha256'],root/'output/execution-manifest.json')
    need(len(numerical['cases'])==1 and numerical['cases'][0]['checkpoint_update']==55,'Exact audited case')
    accepted=numerical['all_cases_pass_screen'] is True
    result=dict(status='PASS_Q55_PARALLEL_PRODUCT_SCREEN_ONLY' if accepted else 'COMPLETE_Q55_SCREEN_NOT_ACCEPTED',
        runtime_receipt_sha256=receipt,all_results_acknowledged=True,native_protocol_custody_proven=True,
        numerical_screen_accepted=accepted,checkpoint_update=55,geometry=[40,25],
        metrics=numerical['cases'][0],thresholds=numerical['thresholds'],
        full_solver_qualified=False,new_device_solution_generated=False,
        actual_device_online_acceptance_proven=False,current_50x30_qualified=False,
        general_spmv_correctness_qualified=False,performance_claimed=False,
        native_sessions=1,ordinary_calls=1,compiler_calls=0,automatic_retry=False,
        final_shutdown_requested=False,audit_source_pins=PINS,
        scope='One native Hq product on preserved CPU q55. Independent endpoint metrics describe that input; host-FP64 proxy omits native residual/projection/reduction rounding.')
    out.mkdir(exist_ok=False)
    write(out/'custody.json',custody)
    write(out/'numerical.json',numerical)
    write(out/'result.json',result)
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(finalize())
