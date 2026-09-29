"""Compare two completed, accepted same-q55 runs; no SDK, science or performance target."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
BASELINE_AUDIT_SHA='07a5cd11e01a008799199dc5d9c3298887279b0d66a6c50ebda06a3f03857092'
BASELINE_RECEIPT='e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc'
OUTPUT_SHA='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'
TIMING_SCOPE='before READY broadcast to before DONE broadcast; includes gather/row dots/finite-vector validation'
ARM={
    'baseline':dict(final='final-audit-v1',control='runtime_control_v1',
        accepted='PASS_NATIVE_ROW_OWNED_Q55_SCREEN',operation='PASS_ROW_OWNED1D_READBACK_ONLY',
        job='qeq-row-owned1d-checkpoint55-runtime-v1-20260923',
        driver_sha='d1fbc377cfc76ea8b28223ce2b6be5ccc51eb3cfdf4fa21fdb2f28d0fc39987f'),
    'exact_gather':dict(final='exact-gather-final-audit-v1',control='exact_gather_runtime_control_v1',
        accepted='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN',operation='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY',
        job='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923',
        driver_sha='baaa24cfd2fc44e2ead34d9a0edf6f122ac100ddf36e1f22c0a8742eaed041be')}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def bounded(path,limit=4*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular file '+str(path))
    return path.read_bytes()


def decoded(raw):
    def pairs(items):
        result={}
        for k,v in items:need(k not in result,'Duplicate JSON key');result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda value:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def sha(value):need(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None,'Explicit SHA-256')


def exact_fields(value,wanted,label):
    for k,w in wanted.items():need(type(value.get(k)) is type(w) and value[k]==w,label+' '+k)


def finite(value,label):
    need(type(value) in (int,float) and math.isfinite(value) and value>=0,label);return float(value)


def helpers():
    def load(name,file,pin):
        path=BASE/'runtime_tools'/file;raw=bounded(path)
        need(identity(raw)['sha256']==pin,'Pinned unchanged raw-session helper '+file)
        spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
        sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m
    prior=sys.modules.get('contract')
    try:
        c=load('contract','contract.py','a9f42ba9be5c2a15dbcbe5b68f87253a5b91476adad355443c1d9010935fdcf4')
        checker=load('comparison_raw_checker','check_session.py','29ccc500046ee7c4c4b1667013f54adacffca7d1a32b99300dcf8ebd73e7d83e')
    finally:
        if prior is None:sys.modules.pop('contract',None)
        else:sys.modules['contract']=prior
    return c,checker


def memory_summary(memory):
    exact_fields(memory,dict(status='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO',stored_compute_images=1000,sram_limit_bytes=49152),'Stored memory proof')
    rows=memory['images'];need(len(rows)==memory['stored_all_images'],'Memory image count')
    names=[r['file'] for r in rows];need(len(names)==len(set(names)),'Unique stored memory images')
    compute=[r for r in rows if PurePosixPath(r['file']).parent.as_posix()=='bin']
    need(len(compute)==1000,'Exactly 1000 compute images')
    ends=[r['low_memory_end'] for r in rows]
    need(all(type(v) is int and 0<v<=48128 for v in ends),'Preserved 1KiB static reserve')
    need(max(ends)==memory['max_low_memory_end'] and min(ends)==memory['min_low_memory_end'],'Memory extrema consistency')
    cends=[r['low_memory_end'] for r in compute];other=[r['low_memory_end'] for r in rows if r not in compute]
    return dict(compute_images=1000,all_images=len(rows),compute_min_bytes=min(cends),compute_max_bytes=max(cends),
        all_images_max_bytes=max(ends),noncompute_max_bytes=max(other) if other else None,
        worst_compute_headroom_to_48KiB=49152-max(cends),worst_compute_headroom_after_1KiB_reserve=48128-max(cends),
        scope='Stored low-SRAM section end; runtime stack/materialization/placement are separate')


def host_intervals(meta):
    ops=meta['operations'];events=meta['host_events'];result=meta['result']
    expected=['constructor','load','run']+['d2h']*4+['h2d']*3+['d2h']*3+['launch']+['d2h']*19+['stop']
    need([r['operation'] for r in ops]==expected and len(events)==2*len(ops),'Exact timed one-H sequence')
    times=[];elapsed=[];event_spans=[]
    for j,op in enumerate(ops):
        need(op['complete'] is True and 'error' not in op,'Completed SDK operation')
        times.append(finite(op['host_wall_seconds'],'Finite nonnegative SDK duration'))
        pair=events[2*j:2*j+2]
        for e,stage in zip(pair,('begin','end')):
            exact_fields(e,dict(stage=stage,operation=op['operation'],key=op.get('key'),symbol=op.get('symbol'),
                scope='host orchestration diagnostic, not device performance'),'Complete host event pair')
            elapsed.append(finite(e['elapsed_seconds'],'Finite host event time'))
        event_spans.append(elapsed[-1]-elapsed[-2])
    need(all(a<=b for a,b in zip(elapsed,elapsed[1:])),'Monotone host event ledger')
    session=finite(result['total_session_host_wall_seconds'],'Finite whole driver session duration')
    need(session>=elapsed[-1] and session>=math.fsum(times),'Whole session includes recorded events/calls')
    launch=expected.index('launch');first=launch+1
    need(ops[first]['key']=='final_input_bits','Same first post-launch D2H boundary')
    later=[j for j in range(first+1,len(ops)) if ops[j]['operation']=='d2h']
    replicas=[j for j in later if ops[j]['key'].startswith('final_global_q_')]
    need(len(later)==18 and len(replicas)==8,'Same later readback envelope')
    return dict(launch_call_seconds=times[launch],
        first_postlaunch_d2h_queued_work_wait_plus_transfer_seconds=times[first],
        launch_begin_to_first_postlaunch_d2h_end_event_seconds=elapsed[2*first+1]-elapsed[2*launch],
        later_d2h_seconds=math.fsum(times[j] for j in later),
        eight_replica_d2h_seconds=math.fsum(times[j] for j in replicas),
        later_nonreplica_d2h_seconds=math.fsum(times[j] for j in later if j not in replicas),
        prelaunch_sdk_call_seconds=math.fsum(times[:launch]),stop_call_seconds=times[-1],
        all_sdk_call_seconds=math.fsum(times),whole_driver_session_seconds=session,
        outside_timed_sdk_calls_seconds=session-math.fsum(times),
        operation_event_duration_difference_range_seconds=[min(event_spans[j]-times[j] for j in range(len(ops))),max(event_spans[j]-times[j] for j in range(len(ops)))],
        pure_compute_time_measured=False,
        first_read_scope='May include queued H execution, protocol waiting and input-vector transfer; these components are not separated.',
        launch_scope='Host dispatch duration; a quick return does not imply quick kernel completion.')


def admit_final(value,arm):
    exact_fields(value,dict(status=ARM[arm]['accepted'],native_execution_proven=True,hardware_execution=False,
        full_solver_qualified=False,all_results_acknowledged=True,original_packaged_files_preserved=True,
        complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        execution_environment='Cerebras SDK Fabric Simulator',final_shutdown_requested=False),'Accepted final audit')
    sha(value['runtime_receipt_sha256']);sha(value['compile_receipt_sha256'])
    if arm=='baseline':need(value['runtime_receipt_sha256']==BASELINE_RECEIPT,'Exact baseline native receipt')
    n=value['numerical']
    exact_fields(n,dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED',all_cases_pass_screen=True,
        output_bits_sha256=OUTPUT_SHA,numerical_thresholds_changed=False,checkpoint_update=55,
        actual_device_online_acceptance_proven=False),'Unchanged accepted numerical screen')
    need(len(n['cases'])==1 and n['cases'][0]['endpoint_joint_pass'] is True,'Single q55 endpoint passed')
    if arm=='exact_gather':
        exact_fields(value['bitwise'],dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL',
            all_3000_output_words_bitwise_equal=True,output_words=3000,expected_output_bits_sha256=OUTPUT_SHA,
            observed_output_bits_sha256=OUTPUT_SHA,baseline_runtime_receipt_sha256=BASELINE_RECEIPT,
            criterion_frozen_before_exact_gather_native_run=True),'Prospective full-output bitwise gate')


def admit_transfer(value,receipt,job):
    # This retained launcher result has no ssh_known_terminated field. The
    # exact later ACK below supplies that explicit termination proof.
    exact_fields(value,dict(status='PASS_COMPLETE_RETRIEVAL',automatic_retry=False,returncode=0,
        receipt_sha256=receipt,job=job,operation_returncode=0),'Complete retrieval')


def load_arm(arm,final_sha,c,checker):
    cfg=ARM[arm];final_path=BASE/cfg['final']/'result.json';raw=bounded(final_path)
    sha(final_sha);need(identity(raw)['sha256']==final_sha,'Explicit accepted final-audit identity')
    final=decoded(raw);admit_final(final,arm)
    control=BASE/cfg['control'];retrieved=control/'runtime-v1/retrieved'
    rr=bounded(retrieved/'retrieval-manifest.json');need(identity(rr)['sha256']==final['runtime_receipt_sha256'],'Exact runtime receipt')
    receipt=decoded(rr);exact_fields(receipt,dict(job=cfg['job'],returncode=0),'Completed runtime receipt')
    records=receipt['files'];source_ids={}
    def record(name,limit=4*1024**2):
        raw=bounded(retrieved/name,limit);need(identity(raw)==records[name],'Receipt-bound '+name);source_ids[name]=identity(raw);return raw
    transfer=decoded(bounded(control/'runtime-v1/result.json'))
    admit_transfer(transfer,final['runtime_receipt_sha256'],cfg['job'])
    ack=decoded(bounded(control/'acknowledgement-v1/result.json'))
    exact_fields(ack,dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',retry=False,returncode=0,
        ssh_known_terminated=True,job=cfg['job'],receipt_sha256=final['runtime_receipt_sha256'],
        remote_completion_confirmed=True,acknowledged_operation_status=cfg['operation'],acknowledged_operation_returncode=0,
        acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        scientific_success_required=False,live_compiler_linker_container_simulator=[]),'Exact runtime ACK')
    op=decoded(record('operation.json'))
    exact_fields(op,dict(status=cfg['operation'],compile_invocations=0,runtime_sessions_requested=1,
        start_entrypoints_max=1,H_applications_max=1,checkpoint_update=55,automatic_retry=False,cleanup=False,
        full_solver_executed=False,known_terminated=True,runtime_returncode=0,geometry=[40,25]),'Matched one-H operation')
    need(identity(record('simulator_driver.py'))['sha256']==cfg['driver_sha'],'Reviewed fixed driver; same session schedule')
    compile_receipt=record('provenance/compile-receipt.json')
    need(identity(compile_receipt)['sha256']==final['compile_receipt_sha256'],'Actual compile binding')
    compile_records=decoded(compile_receipt)['files'];memory_raw=record('provenance/memory.json')
    need(identity(memory_raw)==compile_records['memory.json'],'Memory is actual receipt-bound pre-runtime record')
    r=decoded(record('output/result.json'));meta=decoded(record('output/capture.json'))
    for path in (retrieved/'output').rglob('*'):
        need(not path.is_symlink(),'No raw output symlinks')
        if path.is_file():record(path.relative_to(retrieved).as_posix())
    q=c.load_q(BASE.parent/'parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz')
    prefix=c.load_prefixes(BASE/'runtime_tools/fixture-v1/matrix-prefixes.npz','4e15f3c4fb23a16799ed37b740aaf94943a51773231217935340cf48e6d11a2e')
    proof,capture=checker.check_session(retrieved/'output',{k:r['capture'][k] for k in ('bytes','sha256')},q,prefix)
    need(proof==final['raw_session'] and proof['timing_scope']==TIMING_SCOPE,'Same audited root interval and raw protocol')
    need(identity(capture['final_output_bits'].reshape(3000).tobytes())['sha256']==OUTPUT_SHA,'All 3000 observed output words independently hashed')
    runtime=decoded(record('logs/runtime.status.json'))
    exact_fields(runtime,dict(status='PASS_COMMAND',returncode=0,known_terminated=True,timeout=False,
        trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,termination=None,spawn_error=None,descendants_after_leader_exit=[]),'Clean runtime scope')
    times=host_intervals(meta);times['bounded_runtime_process_wall_seconds']=finite(runtime['wall_seconds'],'Runtime process wall')
    times['complete_transport_operation_wall_seconds']=finite(transfer['wall_seconds'],'Transport operation wall')
    return dict(final_audit_sha256=final_sha,runtime_receipt_sha256=final['runtime_receipt_sha256'],
        compile_receipt_sha256=final['compile_receipt_sha256'],root_interval_cycles=proof['root_interval_cycles'],
        numerical=final['numerical'],host_seconds=times,memory=memory_summary(decoded(memory_raw)),
        source_identities=source_ids,samples=proof['gather_replica_samples'],simfab_numthreads=r['simfab_numthreads'])


def summarize(baseline,exact):
    need(baseline['numerical']==exact['numerical'],'Same q55, all output words, numerical helper, thresholds and endpoints')
    need(baseline['samples']==exact['samples'] and baseline['simfab_numthreads']==exact['simfab_numthreads']==5,'Same sampled gather and simulator-thread envelope')
    a=baseline['root_interval_cycles'];b=exact['root_interval_cycles']
    need(type(a) is int and type(b) is int and a>0 and b>0,'Positive root intervals')
    return dict(status='PASS_MATCHED_SINGLE_RUN_SIMULATOR_COMPARISON',baseline=baseline,exact_gather=exact,
        root_interval=dict(scope=TIMING_SCOPE,baseline_cycles=a,exact_gather_cycles=b,
            exact_minus_baseline_cycles=b-a,exact_over_baseline=b/a,baseline_over_exact=a/b,
            reduction_percent=100*(a-b)/a),
        all3000_output_words_bitwise_equal=True,performance_threshold_defined=False,
        hardware_performance_proven=False,full_solver_speedup_proven=False,complete_gather_verified=False,
        complete_runtime_matrix_persistence_verified=False,new_scientific_runs=0,network_connections=0,
        caveats=['One accepted run per arm on one frame/checkpoint; no variability or confidence interval measured.',
            'SDK Fabric Simulator cycle interval includes READY broadcast, zero fill, gather, row arithmetic and local validation; it is not pure SpMV arithmetic.',
            'Host dispatch, queued-work/first-D2H wait, later readback and transport wall time are different measurements; no pure-compute wall time is isolated.',
            'Eight gather replicas were read, not all 1000; matrix-prefix echoes do not prove complete runtime matrix persistence.',
            'Stored compute and I/O memory extrema are separated; static headroom is not dynamic-stack or runtime-placement proof.',
            'A single-H improvement does not establish native full-solver convergence or end-to-end speedup.'])


def compare(exact_final_sha):
    sha(exact_final_sha)
    need((BASE/ARM['exact_gather']['final']/'result.json').is_file(),'Exact-gather final audit must already exist')
    c,checker=helpers()
    return summarize(load_arm('baseline',BASELINE_AUDIT_SHA,c,checker),load_arm('exact_gather',exact_final_sha,c,checker))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exact-final-audit-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
    need(out.parent==HERE and not out.exists(),'Fresh comparison result under this directory only')
    result=compare(a.exact_final_audit_sha256)
    result['comparison_source']=identity(bounded(Path(__file__)))
    with out.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],root_interval=result['root_interval']),indent=2))
