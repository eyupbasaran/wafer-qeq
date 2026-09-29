"""Compare compact development turnaround with the same-thread full capture.

Fully reverify both returned inventories. Full reference must pass all original
math/timing checks. Compact acceptance only means exact retained-state agreement.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    out=HERE/'comparison-compact1-v1';out.mkdir(exist_ok=False)
    result=dict(status='FAIL_COMPACT_COMPARISON',device_speedup_claim=False,full_solver_qualified=False,
        compact_full_capture_qualified=False)
    try:
        full=load(HERE/'compare_full.py','compact_full_reference')
        reference,build,input_entry,arrays=full.verify(HERE/'runtime_t1_v1/runtime-v1',1)
        root=HERE/'runtime_compact_t1_v1/runtime-v1'
        retrieval=json.loads((root/'result.json').read_text())
        intent=json.loads((root/'intent.json').read_text())
        launch=load(root.parent/'launch_once.py','compact_transport_verify')
        need(retrieval['status']=='PASS_COMPLETE_RETRIEVAL','Complete compact retrieval')
        complete=dict(job=retrieval['job'],returncode=retrieval['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
        proof=launch.verify_return(root/'retrieved',intent['manifest'],complete)
        need(proof['receipt_sha256']==retrieval['receipt_sha256'] and proof['operation_returncode']==0,'Exact compact receipt')
        need(proof['operation']['status']=='PASS_COMPACT_RUNTIME_READBACK_ONLY'
             and proof['operation']['full_capture_qualification_possible'] is False,'Explicit reduced scope')
        r=root/'retrieved';manifest=json.loads((r/'package-manifest.json').read_text())
        need({k:v for k,v in manifest['files'].items() if k.startswith('build/')}==build,'Identical compiled build')
        need(manifest['files']['input/arrays.npz']==input_entry,'Identical input')
        driver=json.loads((r/'output/result.json').read_text());launch.remote.verify_driver_result(driver)
        stats=json.loads((r/'sim_stats.json').read_text());cfg=json.loads((r/'simconfig.json').read_text())
        need(stats['threads']==1 and cfg['threading']['numThreads']==1 and cfg['trace']==[] and cfg['debug']==[],'Same 1-thread no-trace configuration')
        status=json.loads((r/'logs/runtime.status.json').read_text())
        need(status['known_terminated'] and status['returncode']==0 and not status['timeout'],'Normal compact completion')
        audit=load(HERE/'compact_audit.py','compact_retained_state_audit')
        raw=(r/'output/capture.npz').read_bytes();compact=audit.decode(raw)
        meta=json.loads((r/'output/capture.json').read_text())
        need(len(meta['records'])==6 and {v['symbol'] for v in meta['records']}==set(audit.SPEC),'Six complete distinct readback records')
        for record in meta['records']:
            key=record['symbol'];n,e,kind=audit.SPEC[key]
            need(record['complete'] is True,'Completed compact transfer')
            region=dict(x=49,y=29,width=1,height=1) if n==1 else dict(x=0,y=0,width=50,height=30)
            need(record['region']==region,'Exact captured region')
            with np.load(r/'output'/record['path'],allow_pickle=False) as z:
                values=z['values'];wire=z['wire_u32']
                need(wire.shape==(n*e,) and wire.dtype==np.dtype('u4'),'Widened raw wire shape/type')
                decoded=wire.reshape((region['height'],region['width'],e),order='F')
                decoded=(decoded&np.uint32(65535)).astype('u2') if kind=='u2' else decoded
                need(np.array_equal(decoded.reshape((n,e)),compact[key]) and np.array_equal(values,compact[key]),'Raw wire and saved compact values agree')
        checked=audit.compare(compact,arrays)
        original=json.loads((HERE/'comparison-t1-v1/result.json').read_text())['baseline']
        runtime=status['wall_seconds']
        result.update(status='PASS_COMPACT_DEVELOPMENT_SPEED_COMPARISON',
            compact_receipt_sha256=proof['receipt_sha256'],compact_capture_sha256=hashlib.sha256(raw).hexdigest(),
            reference_receipt_sha256=reference['receipt_sha256'],local_custody_reverified=True,
            identical_compiled_build=True,identical_input=True,threads=1,
            baseline5_full_runtime_seconds=original['runtime_command_wall_seconds'],
            threads1_full_runtime_seconds=reference['runtime_command_wall_seconds'],
            threads1_compact_runtime_seconds=runtime,compact_transport_seconds=retrieval['wall_seconds'],
            same_thread_readback_speedup=reference['runtime_command_wall_seconds']/runtime,
            combined_host_speedup=original['runtime_command_wall_seconds']/runtime,
            retained_state_audit=checked,simulator_total_cycles=stats['cycle_count'],
            repetitions_per_setting=1,statistical_significance_claim=False,
            scope='Reduced-readback development throughput; full numerical qualification remains separate')
    except BaseException as exc:result['error']=repr(exc)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_COMPACT_DEVELOPMENT_SPEED_COMPARISON' else 2

if __name__=='__main__':raise SystemExit(main())
