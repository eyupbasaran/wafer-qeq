"""Verify custody, unchanged numerical gates, and simulator host-time comparison.

Host elapsed-time improvements are development throughput, not WSE speedup.
One baseline and one candidate are not a repeated statistical benchmark.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'clock_fix_v1/runtime_launch_v1/runtime-v1'
AUDIT=HERE.parent/'clock_fix_v1/pilot_audit.py'
AUDIT_SHA='0dc3cb0ab059f77c126fb51f042ca13a59f84529eff7151130d95cb987abfca1'

def need(ok,message):
    if not ok:raise ValueError(message)

def load(path,name):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(attempt,expected_threads):
    t=load(HERE.parents[1]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py','speed_custody')
    need(sha(Path(t.__file__))=='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335','Pinned custody verifier')
    result=json.loads((attempt/'result.json').read_text())
    intent=json.loads((attempt/'intent.json').read_text())
    need(result['status']=='PASS_COMPLETE_RETRIEVAL','Complete transport')
    complete=dict(job=result['job'],returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=t.verify_return(attempt/'retrieved',intent['manifest'],result['job'],complete)
    need(proof['receipt_sha256']==result['receipt_sha256'] and proof['operation_returncode']==0,'Exact successful receipt')
    op=proof['operation']
    need(op['status']=='PASS_RUNTIME_TERMINAL_READBACK_ONLY' and op['compile_invocations']==0
         and op['runtime_sessions_requested']==1 and op['start_entrypoints_observed']==1,'One complete runtime; no compiler')
    root=attempt/'retrieved'
    status=json.loads((root/'logs/runtime.status.json').read_text())
    need(status['returncode']==0 and status['known_terminated'] and not status['timeout'],'Runtime exited normally')
    driver=json.loads((root/'output/result.json').read_text())
    need(driver['status']=='PASS_TERMINAL_READBACK_ONLY' and driver['readback_complete'] and driver['sdk_stop_returned'],'Full driver readback')
    need(driver['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
        start_launch_calls=1,d2h_calls=7,stop_calls=1),'Unchanged session and readback count')
    stats=json.loads((root/'sim_stats.json').read_text())
    config=json.loads((root/'simconfig.json').read_text())
    need(stats['threads']==expected_threads and config['threading']['numThreads']==expected_threads,'Actual simulator threads')
    need(config['trace']==[] and config['debug']==[],'No debug/trace speed difference')
    manifest=json.loads((root/'package-manifest.json').read_text())
    build={k:v for k,v in manifest['files'].items() if k.startswith('build/')}
    capture=root/'output/capture.npz'
    need(sha(AUDIT)==AUDIT_SHA,'Unchanged clock-fixed full numerical auditor')
    adapter=load(AUDIT,'unchanged_clock_audit');old,run,_=adapter.configured()
    audit=run(capture,sha(capture),proof['receipt_sha256'],AUDIT.parent/'candidate-full-v1/source',adapter.KERNEL_SHA)
    need(audit['status']==old.PASS,'Full unchanged numerical and timing gates')
    with np.load(capture,allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    return dict(receipt_sha256=proof['receipt_sha256'],capture_sha256=sha(capture),
        local_custody_reverified=True,full_numerical_status=audit['status'],
        runtime_command_wall_seconds=status['wall_seconds'],simulator_wall_seconds=stats['sim_time'],
        full_transport_wall_seconds=result['wall_seconds'],threads=stats['threads'],
        simulator_total_cycles=stats['cycle_count'],root_instrumented_cycles=audit['protocol_timing']['timing']['total_cycles'],
        audit=audit),build,manifest['files']['input/arrays.npz'],arrays

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',choices=['runtime_t2_v1','runtime_t1_v1'],required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(a.output.resolve().parent==HERE and not a.output.exists(),'Fresh owned comparison output')
    a.output.mkdir()
    result=dict(status='FAIL_LOCAL_SIMULATOR_COMPARISON',device_speedup_claim=False,full_solver_qualified=False)
    try:
        baseline,bb,bi,bc=verify(BASE,5)
        candidate,cb,ci,cc=verify(HERE/a.variant/'runtime-v1',{'runtime_t2_v1':2,'runtime_t1_v1':1}[a.variant])
        need(bb==cb and bi==ci,'Exact same compiled build and input')
        numeric={k:bool(np.array_equal(bc[k],cc[k])) for k in ('pilot_input_bits','pilot_status','pilot_vectors','pilot_sums','pilot_scalars')}
        for label,record in [('baseline',baseline),('candidate',candidate)]:
            with (a.output/(label+'-full-audit.json')).open('x') as f:json.dump(record.pop('audit'),f,indent=2)
        ratio=baseline['runtime_command_wall_seconds']/candidate['runtime_command_wall_seconds']
        result.update(status='PASS_SINGLE_RUN_SIMULATOR_COMPARISON',baseline=baseline,candidate=candidate,
            identical_compiled_build=True,identical_input=True,identical_readback_scope=True,
            captured_arrays_bitwise_equal=numeric,runtime_host_speedup=ratio,
            runtime_host_time_reduction_fraction=1-1/ratio,
            simulator_speedup=baseline['simulator_wall_seconds']/candidate['simulator_wall_seconds'],
            repetitions_per_setting=1,statistical_significance_claim=False,
            scope='Host simulator turnaround only; both full pilot audits passed; no WSE/device performance claim')
    except BaseException as exc:result['error']=repr(exc)
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_SINGLE_RUN_SIMULATOR_COMPARISON' else 2

if __name__=='__main__':raise SystemExit(main())
