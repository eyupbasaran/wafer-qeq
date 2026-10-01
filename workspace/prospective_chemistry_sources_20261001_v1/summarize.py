"""Reconcile all prescribed source cases, references, custody and bounded captures."""
import json,hashlib
from pathlib import Path
from control import frozen,adapter,verify_local
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    prep=frozen();c=adapter();rows=[]
    for record in prep['cases']:
        case=record['case'];run=HERE/'runs-v1'/case
        m=json.loads((run/'manifest.json').read_bytes());t=json.loads((run/'launch-v1/result.json').read_bytes())
        receipt,op=verify_local(run,m,t['receipt_sha256'],c)
        ack=json.loads((run/'acknowledgement-v1/result.json').read_bytes())
        assert ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED' and ack['receipt_sha256']==t['receipt_sha256']
        assert op['status']=='PASS_SOURCE_BYTE_REGRESSION_ONLY' and op['source_calls_requested']==3 and len(op['runs'])==3
        assert all(r['known_terminated'] and r['returncode']==0 and not r['failure'] and r['wall_seconds']<180 for r in op['runs'])
        capture=json.loads((HERE/f'validation-capture-{case}-v1/result.json').read_bytes());assert capture['passed'] and capture['known_terminated']
        path=HERE/'validation-v1'/case/'RESULT.json';v=json.loads(path.read_bytes());assert v['status']=='PASS_SOURCE_TRAJECTORY_AND_SEPARATE_H32_REFERENCE'
        assert len(v['frames'])==16 and [r['step'] for r in v['frames']]==list(range(16))
        for frame in v['frames']:
            assert sha(path.parent/'inputs'/f"frame-{frame['step']:04d}.npz")==frame['input_sha256']
        metrics=v['original_validator_metrics']['aggregate'];assert metrics['spd_frames_validated']==16
        rows.append(dict(case=case,n=record['n'],element_counts=record['element_counts'],frames=16,
            source_child_wall_seconds=[r['wall_seconds'] for r in op['runs']],remote_operation_wall_seconds=op['wall_seconds'],
            minimum_eigenvalue=metrics['minimum_eigenvalue_estimate'],maximum_KKT_error=metrics['max_kkt_stationarity_error'],
            maximum_source_direct_charge_error=max(f['source_direct_charge_error'] for f in v['frames']),
            maximum_H32_source_charge_difference=max(f['represented_H32_vs_source_max_charge_difference'] for f in v['frames']),
            minimum_cholesky_pivot=metrics['minimum_cholesky_pivot'],maximum_predictor_error=max(metrics['max_native_s_predictor_abs_error'],metrics['max_native_t_predictor_abs_error']),
            complete_retrieval=True,receipt_acknowledged=True,receipt_sha256=t['receipt_sha256'],
            validation_result_sha256=sha(path),validation_wall_seconds=capture['wall_seconds']))
    result=dict(status='PASS_ALL_THREE_PRESCRIBED_SOURCES',cases=rows,total_source_runs=9,total_unique_frames=48,
        repeated_raw_exports=96,total_reference_frames=48,discarded_cases=[],candidate_runs=0,native_runtime_sessions=0,
        preparation_sha256=sha(HERE/'PREPARATION.json'),qualification_sha256=sha(HERE/'QUALIFICATION.json'),
        claim='New numerical source cohorts qualified; no performance or physical chemistry validation claim')
    with (HERE/'SUMMARY.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
