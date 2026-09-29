"""Join complete compensated runtime custody with the unchanged numerical screen."""
import json
from pathlib import Path
import prepare_runtime as p

HERE = Path(__file__).resolve().parent
FIXTURE = p.d.OLD / 'numerics/fixture-v1'
FIXTURE_SHA = '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'


def read(path):
    return json.loads(path.read_bytes())


def main():
    out = HERE / 'final-audit-v1'
    p.d.need(not out.exists(), 'Fresh final audit; preserve all prior outcomes')
    derived = read(HERE / 'derivation.json')
    for name, pin in derived['files'].items():
        p.d.need(p.d.identity((HERE / name).read_bytes()) == pin, 'Frozen derived source: ' + name)
    prepared = read(p.OUT / 'preparation.json')
    for name, pin in prepared['outputs'].items():
        p.d.need(p.d.identity((p.OUT / name).read_bytes()) == pin, 'Frozen control: ' + name)
    for name, record in prepared['local_qualification'].items():
        p.d.need(p.d.identity(Path(record['path']).read_bytes()) == record['identity'], 'Frozen qualification: ' + name)
    retrieved = p.OUT / 'runtime-v1/retrieved'
    transport_result = read(p.OUT / 'runtime-v1/result.json')
    receipt = transport_result['receipt_sha256']
    acknowledgement = p.load(p.OUT / 'acknowledge_once.py', 'compensated_ack_local_verifier')
    proof = acknowledgement.verify_local(receipt)  # local verification only; no network
    p.d.need(proof['operation_returncode'] == 0
             and proof['operation']['status'] == 'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY', 'Native readback succeeded')
    ack = read(p.OUT / 'acknowledgement-v1/result.json')
    p.d.need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['returncode'] == 0
             and ack['ssh_known_terminated'] is True and ack['remote_completion_confirmed'] is True
             and ack['job'] == p.d.JOB and ack['receipt_sha256'] == receipt
             and ack['acknowledged_operation_returncode'] == 0
             and ack['acknowledged_operation_status'] == proof['operation']['status']
             and ack['acknowledged_runtime_sessions'] == 1 and ack['all_jobs_received'] is True
             and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
             and ack['final_deadline_uptime'] is None, 'Exact completed acknowledgement; VM left on')
    audit = p.load(HERE / 'driver/audit_capture.py', 'compensated_independent_protocol_audit')
    custody = audit.audit(retrieved, receipt, FIXTURE, FIXTURE_SHA)
    p.d.need(custody['native_execution_proven'] is True and custody['protocol_replayed'] is True,
             'Raw native protocol independently replayed')
    numerics = p.load(HERE / 'numerics/screen_numerics.py', 'compensated_independent_numerics')
    numerical = numerics.audit_output(FIXTURE, FIXTURE_SHA, retrieved / 'output/outputs.npz',
        custody['output_npz_sha256'], retrieved / 'output/execution-manifest.json')
    p.d.need(len(numerical['cases']) == 1 and numerical['cases'][0]['checkpoint_update'] == 55, 'Fixed q55 only')
    accepted = numerical['all_cases_pass_screen'] is True
    result = dict(status='PASS_MATCHED_ORDINARY_Q55_SCREEN_ONLY' if accepted else 'COMPLETE_MATCHED_ORDINARY_Q55_NOT_ACCEPTED',
        runtime_receipt_sha256=receipt, compile_receipt_sha256=derived['compile_receipt_sha256'],
        native_protocol_custody_proven=True, all_results_acknowledged=True, numerical_screen_accepted=accepted,
        checkpoint_update=55, geometry=[40,25], metrics=numerical['cases'][0], thresholds=numerical['thresholds'],
        full_solver_qualified=False, new_device_solution_generated=False, actual_device_online_acceptance_proven=False,
        performance_claimed=False, general_spmv_correctness_qualified=False, native_sessions=1, ordinary_calls=1,
        compiler_calls=0, automatic_retry=False, final_shutdown_requested=False,
        scope='One matched ordinary native Hq on saved CPU q55; host residual proxy excludes device projection/norm arithmetic.')
    out.mkdir(exist_ok=False)
    for name, value in [('custody.json', custody), ('numerical.json', numerical), ('result.json', result)]:
        with (out / name).open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
