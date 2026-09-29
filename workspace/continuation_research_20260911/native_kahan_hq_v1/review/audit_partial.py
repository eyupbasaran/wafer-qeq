"""Diagnostic audit of a fixed timeout capture; never promotes the operation.

Uses only a pinned independent saved-state checker. No H replay or SDK calls.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import time
import numpy as np

HERE=Path(__file__).resolve().parent
HELPER_SHA='d51c9ee99eb94ca5fbd2575b8fa77649a93bb2f06da043f81911832a900afb7b'
DRIVER_SHA='9a7324cebc98c8f10d0cc63c342ce7df176448856fc941bd44ca202d83af0203'
LABELS=['matrix-before','epoch-01-before','epoch-01','epoch-02-before','epoch-02','epoch-03-before','epoch-03','epoch-04-before']

def need(ok,message):
    if not bool(ok):raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def helper():
    p=HERE/'audit_saved.py';need(sha(p)==HELPER_SHA,'Unchanged pinned full audit')
    spec=importlib.util.spec_from_file_location('pinned_kahan_saved_audit',p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def authenticate(root,manifest_sha,names):
    p=root/'retrieval_manifest.json';need(sha(p)==manifest_sha,'Root-bound retrieval manifest')
    manifest=json.loads(p.read_bytes());verified={}
    for name in names:
        rel=PurePosixPath(name)
        need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name,'Safe selected relative path')
        need(name in manifest,'Selected evidence present in manifest '+name)
        path=root
        for part in rel.parts:
            path=path/part;need(not path.is_symlink(),'No link in selected evidence path')
        record=manifest[name]
        need(path.is_file() and path.stat().st_size==record['bytes'] and path.stat().st_size<2**24,'Bounded selected file '+name)
        need(sha(path)==record['sha256'],'Manifest hash before parse '+name)
        verified[name]=record
    return verified

def check_raw(h,raw,a,states):
    need(set(raw)==set(LABELS),'Exact partial raw closure')
    h.schema(raw['matrix-before'],h.MATRIX)
    for n,(_,kind) in h.MATRIX.items():
        v=raw['matrix-before'][n]
        if kind=='u2':v=(v&np.uint32(65535)).astype('u2')
        h.exact(v,a['input_'+n],'Initial matrix echo '+n)
    calls=[]
    for epoch,label in enumerate(('s','t','q','s'),1):
        before=raw[f'epoch-{epoch:02d}-before'];h.schema(before,{n:h.OBS[n] for n in h.BEFORE})
        h.exact(before['run_config'],np.full((8,8,1),epoch,dtype='u4'),'Before epoch')
        expected=a['global_rhs_bits'][:,('s','t','q').index(label)].reshape(8,8,3)
        h.exact(before['row_input_bits'],expected,'Before row input')
        for name in h.BEFORE[2:]:need(np.all(before[name]==h.HOST),'Before host poison '+name)
        if epoch<=3:calls.append(h.check_epoch(raw[f'epoch-{epoch:02d}'],a,states,epoch,label))
    words=sum(v.size for record in raw.values() for v in record.values())
    need(words==124096,'Fixed available raw staging words')
    return dict(calls=calls,available_raw_records=8,available_raw_staging_words=words,
        completed_call_diagnostics=3,complete_prefix_words=9216,complete_output_words=576,
        complete_packet_payload_words=12096,before_input_poison_checks=4,initial_matrix_echo=True)

def audit(root,fixture,manifest_sha):
    root=Path(root);fixture=Path(fixture)
    runtime_files={'runtime-output/raw/'+label+'.npz' for label in LABELS}
    runtime_files|={f'runtime-output/epoch-{e:02d}-validation.json' for e in range(1,4)}
    names=sorted(runtime_files|{'operation.json','logs/runtime.status.json','logs/compile.status.json',
        'bootstrap-runner-status.json','trace-state.json','logs/runtime.stderr','simulator_driver.py',
        'host/evidence-v1/manifest.json','host/evidence-v1/arrays.npz'})
    verified=authenticate(root,manifest_sha,names)
    # No selected evidence is parsed until every selected file has been hashed.
    need(sha(root/'simulator_driver.py')==DRIVER_SHA,'Captured frozen driver')
    h=helper();a,states=h.inputs(fixture)
    need(sha(root/'host/evidence-v1/manifest.json')==h.FIXTURE_SHA and sha(root/'host/evidence-v1/arrays.npz')==h.ARRAYS_SHA,'Captured exact input-only fixture')
    actual=set()
    for p in (root/'runtime-output').rglob('*'):
        need(not p.is_symlink(),'No runtime capture links')
        if p.is_file():actual.add(p.relative_to(root).as_posix())
    need(actual==runtime_files,'Only prescribed partial capture; no inferred completion')
    operation=json.loads((root/'operation.json').read_bytes())
    run=json.loads((root/'logs/runtime.status.json').read_bytes())
    compile_record=json.loads((root/'logs/compile.status.json').read_bytes())
    outer=json.loads((root/'bootstrap-runner-status.json').read_bytes())
    trace=json.loads((root/'trace-state.json').read_bytes())
    need(operation['status']=='FAIL_RUNTIME' and operation['compile_invocations']==1 and operation['runtime_sessions_requested']==1 and operation['retry'] is False,'Preserved failed one-operation disposition')
    need(run['timeout'] is True and run['returncode']==-9 and run['known_terminated'] is True,'Recorded timeout and termination')
    need(run['monitor_error'] is None and run['spawn_error'] is None and run['termination']['errors']==[] and run['termination']['known_terminated'] is True,'Recorded watchdog disposition')
    need(compile_record['status']=='PASS_COMMAND' and compile_record['returncode']==0 and not compile_record['timeout'],'Completed compile')
    need(outer['returncode']==2 and not outer['outer_timeout'] and outer['known_terminated'] and outer['errors']==[],'Outer failed-operation return')
    need(trace=={'files':[],'total_bytes':0},'Recorded no trace files')
    raw={label:h.npz(root/'runtime-output/raw'/(label+'.npz')) for label in LABELS}
    report=check_raw(h,raw,a,states)
    for call in report['calls']:
        saved=json.loads((root/f"runtime-output/epoch-{call['epoch']:02d}-validation.json").read_bytes())
        for n in ('epoch','input','start','q_ready','end','cycles','front_end_to_q_ready_cycles','q_ready_release_to_done_cycles'):
            need(saved[n]==call[n],'Completed host summary '+n)
    stages=[]
    for line in (root/'logs/runtime.stderr').read_text(encoding='utf8').splitlines():
        if line.startswith('{'):
            value=json.loads(line)
            if 'host_stage' in value:stages.append(value)
    need(stages and stages[-1]['host_stage']=='d2h_begin' and stages[-1]['field']=='run_config','Last recorded blocking stage')
    need(sum(s['host_stage']=='entrypoint_begin' for s in stages)==4 and sum(s['host_stage']=='entrypoint_end' for s in stages)==4,'Four host launch receipts, not four device completions')
    need(not any(s['host_stage'].startswith('stop_') for s in stages),'No SDK stop receipt claimed')
    report.update(status='PASS_DIAGNOSTIC_PARTIAL_SAVED_AGREEMENT',operation_status='FAIL_RUNTIME',
        full_six_call_qualification=False,performance_acceptance=False,duplicate_input_repeat_verified=False,
        final_matrix_echo_available=False,SDK_stop_confirmed=False,capture_json_available=False,
        runtime_result_json_available=False,epoch4_device_completion_known=False,
        recorded_runtime_timeout=True,recorded_runtime_returncode=-9,recorded_owned_process_termination=True,
        recorded_runtime_wall_seconds=run['wall_seconds'],recorded_compile_wall_seconds=compile_record['wall_seconds'],
        last_host_stage=stages[-1],host_launch_receipts=4,new_H_products=0,new_solver_or_reference_runs=0,
        verified_selected_files=verified,retrieval_manifest_sha256=manifest_sha,
        pins=dict(full_auditor=HELPER_SHA,driver=DRIVER_SHA,expected_states=h.STATES_SHA,
                  expected_qualification=h.QUALIFICATION_SHA,fixture=h.FIXTURE_SHA,arrays=h.ARRAYS_SHA),
        scope='Three complete unique-input call records agree diagnostically; overall timeout failure preserved. No completed six-call/repeat/closing matrix/SDK-stop/performance qualification, and no deadlock cause inferred.')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence-root',type=Path,required=True)
    p.add_argument('--fixture-root',type=Path,required=True);p.add_argument('--retrieval-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(exist_ok=False)
    start=time.perf_counter();result=dict(status='FAIL_DIAGNOSTIC_PARTIAL_AUDIT',operation_status='FAIL_RUNTIME',full_six_call_qualification=False)
    try:result=audit(args.evidence_root,args.fixture_root,args.retrieval_sha256)
    except BaseException as exc:result['error']=repr(exc)
    result.update(auditor_sha256=sha(Path(__file__)),wall_seconds=time.perf_counter()-start,process_cpu_seconds=time.process_time())
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['status']=='PASS_DIAGNOSTIC_PARTIAL_SAVED_AGREEMENT' else 2)
