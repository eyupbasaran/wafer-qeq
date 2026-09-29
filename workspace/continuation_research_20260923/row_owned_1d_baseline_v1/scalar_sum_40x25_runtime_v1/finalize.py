"""Independent saved-wire, source-order and custody audit; never invokes the SDK."""
import json
from pathlib import Path
import numpy as np
import prepare as p

def archive(path):
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

def audit_saved(output,provenance):
    output=Path(output);c,driver=p.host()
    result=p.read(output/'result.json');session=p.read(output/'session.json')
    p.need(result==session['result'],'Same saved driver result')
    for n,w in p.driver_contract().items():p.need(type(result.get(n)) is type(w) and result[n]==w,'Raw driver contract '+n)
    p.need(result['counters']==p.COUNTERS and result['primary_error'] is None and result['stop_error'] is None,'One clean SDK session')
    p.need(result['provenance']==provenance and result['input_bits_sha256']==p.item(c.fixture().tobytes())['sha256'],'Actual input/build binding')
    p.need(result['capture']==dict(path='capture.npz',**p.item((output/'capture.npz').read_bytes())),'Exact combined capture')
    arrays=archive(output/'capture.npz')
    expected=[('initial_status','status',16,False,False),('initial_input','input_bits',3,False,False),
        ('prepared_input','input_bits',3,False,False)]
    expected += [(n,n,e,False,False) for n,e in c.FULL.items()]
    expected += [(n,n,72,True,True) for n in c.TIMES]
    p.need(set(arrays)=={v[0] for v in expected} and len(session['records'])==13,'Closed13readback capture')
    reads=[r for r in session['operations'] if r['operation']=='d2h']
    p.need(len(reads)==13,'Thirteen explicit read operations')
    for (key,symbol,extent,root,u16),record,op in zip(expected,session['records'],reads):
        path='raw/'+key+'.npz';raw=(output/path).read_bytes()
        p.need(record==dict(key=key,path=path,complete=True,**p.item(raw)),'Exact ordered complete raw capture '+key)
        x,y,w,h=(39,24,1,1) if root else (0,0,40,25)
        for n,value in dict(key=key,symbol=symbol,x=x,y=y,width=w,height=h,extent=extent,complete=True).items():p.need(type(op.get(n)) is type(value) and op[n]==value,'Exact transfer '+key+' '+n)
        saved=archive(output/path);p.need(set(saved)=={'wire_u32','values'},'Closed wire archive '+key)
        wire=saved['wire_u32'];p.need(wire.dtype==np.dtype('u4') and wire.shape==(w*h*extent,),'Wire ABI '+key)
        decoded=(wire&np.uint32(65535)).astype('u2') if u16 else wire.copy()
        decoded=decoded.reshape((h,w,extent),order='F')
        if root:decoded=decoded.reshape(extent)
        p.need(saved['values'].dtype==arrays[key].dtype==decoded.dtype
            and np.array_equal(saved['values'],decoded) and np.array_equal(arrays[key],decoded),'Wire/decoded/capture exact aliases '+key)
    sequence=['constructor','load','run','d2h','d2h','h2d','d2h','launch']+['d2h']*10+['stop']
    p.need([r['operation'] for r in session['operations']]==sequence and all(r['complete'] is True and 'error' not in r for r in session['operations']),'One fixed call sequence/no retry')
    for op in session['operations']:
        p.need(type(op['host_wall_seconds']) in (int,float) and np.isfinite(op['host_wall_seconds']) and op['host_wall_seconds']>=0,'Recorded bounded host duration')
    upload=session['operations'][5]
    p.need(all(upload[n]==v for n,v in dict(symbol='input_bits',width=40,height=25,extent=3).items()),'Sole input upload; no matrix')
    p.need(session['operations'][7]['symbol']=='start','One start entrypoint')
    p.need(not np.any(arrays['initial_status']) and not np.any(arrays['initial_input']) and np.array_equal(arrays['prepared_input'],c.fixture()),'Cold state and exact input readback')
    need_files={'capture.npz','result.json','session.json'}|{r['path'] for r in session['records']}
    p.need(not any(v.is_symlink() for v in output.rglob('*')) and {v.relative_to(output).as_posix() for v in output.rglob('*') if v.is_file()}==need_files,'Closed saved output inventory')
    numeric=c.check({n:arrays[n] for n in (*c.FULL,*c.TIMES)},c.oracle(p.CANDIDATE/'native_reduce_model.py'))
    return dict(status='PASS_SAVED_SUM_WIRE_AND_SOURCE_ORDER_ONLY',arrays=numeric,
        capture=p.item((output/'capture.npz').read_bytes()),session=p.item((output/'session.json').read_bytes()),
        native_execution_proven=False,external_custody_required=True,QEq_speedup_claimed=False)

def clean_runtime(s):
    p.need(s['status']=='PASS_COMMAND' and s['known_terminated'] is True and type(s['returncode']) is int and s['returncode']==0 and s['termination'] is None,'Clean successful runtime')
    for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):p.need(not s[k],'No runtime custody error '+k)

def finalize():
    target=p.BASE/'scalar-sum40x25-final-audit-v1';p.need(not target.exists(),'Fresh final audit');target.mkdir()
    result=dict(status='FAIL_SCALAR_SUM_EVIDENCE_JOIN',native_execution_proven=False,hardware_execution=False,
        QEq_speedup_claimed=False,statistical_uncertainty_estimated=False,all_results_acknowledged=False)
    try:
        prepared=p.read(p.OUT/'preparation.json');p.need(prepared['bounds']==p.BOUNDS,'Fixed1800s runtime')
        for n,w in prepared['outputs'].items():p.need(p.item((p.OUT/n).read_bytes())==w,'Frozen runtime control '+n)
        for n,row in prepared['local_qualification'].items():p.need(p.item(Path(row['path']).read_bytes())==row['identity'],'Frozen qualification '+n)
        admission=p.compile_gate(prepared['compile_receipt_sha256'])
        launch=p.load(p.OUT/'launch_once.py','scalar_final_launcher');launch.prior();files,provenance=launch.payload()
        attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved';delivered=p.read(attempt/'result.json');receipt=delivered['receipt_sha256']
        p.need(delivered['status']=='PASS_COMPLETE_RETRIEVAL' and delivered['detached_launch_receipt_join_verified'] is True,'Complete detached receipt custody')
        ack_module=p.load(p.OUT/'acknowledge_once.py','scalar_final_ack');proof=ack_module.verify_local(receipt)
        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.STATUS,'Successful scalar readback operation')
        intended=p.read(attempt/'intent.json')['manifest']
        p.need(intended['files']=={n:p.item(raw) for n,raw in files.items()} and intended['provenance']==provenance
            and intended['remote_namespace']==p.NAMESPACE and intended['bounds']==p.BOUNDS
            and intended['start_entrypoints_max']==1 and intended['H_applications_max']==0
            and intended['body_collectives']==12 and intended['total_collectives']==37,'Exact scalar runtime intent')
        returned={n:(retrieved/n).read_bytes() for n in intended['files']}
        p.need(launch.remote.validate_provenance(returned)==provenance,'Returned build/source/fixture proof')
        ack=p.read(p.OUT/'acknowledgement-v1/result.json')
        expect=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,
            returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.STATUS,
            acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
            exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
            final_deadline_uptime=None,scientific_success_required=False)
        for n,w in expect.items():p.need(type(ack.get(n)) is type(w) and ack[n]==w,'Exact runtime ACK '+n)
        p.need(ack['live_compiler_linker_container_simulator']==[],'No unresolved compute')
        clean_runtime(p.read(retrieved/'logs/runtime.status.json'))
        c,d=p.host();driver_proof=d.preflight(p.COMPILED/'build',p.COMPILED/'candidate-manifest.json',p.CANDIDATE_SHA,p.COMPILED/'retrieval-manifest.json',prepared['compile_receipt_sha256'])
        local=audit_saved(retrieved/'output',driver_proof)
        result.update(status='PASS_NATIVE_SCALAR_SUM_MICROBENCHMARK',native_execution_proven=True,
            runtime_receipt_sha256=receipt,compile_receipt_sha256=prepared['compile_receipt_sha256'],compile_admission=admission,
            all_results_acknowledged=True,local=local,body_timer_scope='Root pre-call to root local callback; not an all-PE completion barrier',
            complete_solver_latency_measured=False,wrapper_subtraction_performed=False)
    except Exception as exc:result['error']=repr(exc)
    p.write(target/'result.json',result);print(json.dumps(result,indent=2));return result

if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_SCALAR_SUM_MICROBENCHMARK' else 2)
