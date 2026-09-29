"""Exactly three halo entries in one SDK session; no output oracle or automatic retry."""
import argparse,datetime,json,re,sys,time
from pathlib import Path,PurePosixPath
import numpy as np
import contract as c
import compile_admission as admission
SIMFAB_THREADS=5
def write_json(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def write_npz(p,a):
    with Path(p).open('xb') as f:np.savez_compressed(f,**a)
    return c.identity(Path(p).read_bytes())
def fid(p):return c.identity(c.read(p,32*1024**2))
def preflight(build,candidate_path,receipt_path,receipt_sha,ack_path,ack_sha):
    c.need(all(re.fullmatch('[0-9a-f]{64}',v) is not None for v in (receipt_sha,ack_sha)),'Explicit actual compile and ACK hashes')
    raw=c.read(candidate_path);c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Exact candidate manifest');cm=c.closed_json(raw)
    c.need(cm['sources']['kernel.csl']['sha256']==c.KERNEL_SHA and cm['parameters']==dict(pcols=4,prows=3)
        and cm['sequence']==[dict(epoch=e,rhs=r) for e,r in c.SEQUENCE] and len(cm['sources'])==16,'Exact transport geometry/source sequence')
    rp=Path(receipt_path);raw=c.read(rp);c.need(c.identity(raw)['sha256']==receipt_sha,'Actual compiled receipt');receipt=c.closed_json(raw)
    init,correction=admission.verify(rp.parent,build,receipt_sha,ack_sha)
    c.need(receipt['files']['candidate-manifest.json']==fid(candidate_path),'Receipt source manifest join')
    c.need({n[7:]:p for n,p in receipt['files'].items() if n.startswith('source/')}==cm['sources'],'Complete source inventory')
    evidence={}
    for n in ('operation.json','memory.json'):
        c.need(fid(rp.parent/n)==receipt['files'][n],'Authenticated compile evidence '+n);evidence[n]=c.closed_json(c.read(rp.parent/n))
    op=evidence['operation.json'];mem=evidence['memory.json']
    c.need(op['status']=='FAIL_INITIALIZERS' and op['candidate_manifest_sha256']==c.CANDIDATE_SHA and op['compile_invocations']==1
        and op['runtime_sessions_requested']==0 and op['scientific_entrypoints']==0,'One actual compile, no invented runtime proof')
    c.need(1<=mem['stored_compute_images']<=12 and mem['max_low_memory_end']<=48128,'Every-image 1024-byte reserve')
    c.need(init['status']=='PASS_ALL12_COMPILED_HALO_METADATA_INITIALIZERS' and init['compute_images']==12
        and init['initialized_objects_checked']==72 and init['initialized_bytes_checked']==624,'All owner metadata initializer proof')
    raw=c.read(ack_path);c.need(c.identity(raw)['sha256']==ack_sha,'Pinned actual compile ACK');ack=c.closed_json(raw)
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=c.COMPILE_JOB,receipt_sha256=receipt_sha,
        acknowledged_operation_status='FAIL_INITIALIZERS',acknowledged_operation_returncode=2,acknowledged_runtime_sessions=0,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():c.need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact compile ACK '+n)
    want={}
    for n,pin in receipt['files'].items():
        path=PurePosixPath(n);c.need(not path.is_absolute() and '..' not in path.parts and '\\' not in n and ':' not in n and str(path)==n,'Canonical receipt path')
        if n.startswith('build/'):want[n[6:]]=pin
    build=Path(build);c.need(build.is_dir() and not build.is_symlink() and 13<=len(want)<128,'Bounded actual build')
    actual={}
    for p in build.rglob('*'):
        c.need(not p.is_symlink(),'No build links')
        if p.is_file():actual[p.relative_to(build).as_posix()]=fid(p)
    c.need(actual==want,'Closed complete compiled inventory')
    c.need({k:int(v) for k,v in c.closed_json(c.read(build/'out.json'))['params'].items()}==dict(pcols=4,prows=3),'Actual compiled parameters')
    return dict(candidate_manifest_sha256=c.CANDIDATE_SHA,compile_receipt_sha256=receipt_sha,compile_ack_sha256=ack_sha,
        compile_job=c.COMPILE_JOB,compile_namespace=c.COMPILE_NAMESPACE,exact_compiled_inventory=True,initializer_objects=72,
        compile_ACK_verified=True,independent_outer_ELF_replay_required=True,initializer_correction=correction,native_execution_proven=False)
def run_session(build,inputs,output,provenance,sdk_loader=None):
    c.input_arrays(inputs);output=Path(output);c.need(output.is_dir() and not any(output.iterdir()),'Fresh empty output');(output/'raw').mkdir()
    capture={};records=[];ops=[];events=[];runner=None;error=stop_error=None;stop_ok=False;begin=time.monotonic()
    counts=dict(runtime_constructors_requested=0,load_calls=0,run_calls=0,h2d_calls=0,start_launch_calls=0,d2h_calls=0,stop_calls=0)
    def call(name,fn,**details):
        entry=dict(operation=name,complete=False,**details);ops.append(entry);start=time.monotonic()
        def event(stage):
            e=dict(stage=stage,operation=name,key=details.get('key'),symbol=details.get('symbol'),elapsed_seconds=time.monotonic()-begin,
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Host custody only; no timing benchmark');events.append(e);print(json.dumps(e),file=sys.stderr,flush=True)
        event('begin')
        try:v=fn();entry['complete']=True;return v
        except BaseException as exc:entry['error']=repr(exc);raise
        finally:entry['host_wall_seconds']=time.monotonic()-start;event('end')
    def args(kind):return dict(streaming=False,order=Order.COL_MAJOR,nonblock=False,data_type=Type.MEMCPY_16BIT if kind=='u2' else Type.MEMCPY_32BIT)
    def read(row):
        wire=np.full(12*row['extent'],0xa5a5a5a5,dtype='u4');ok=False;counts['d2h_calls']+=1
        try:call('d2h',lambda:runner.memcpy_d2h(wire,runner.get_id(row['symbol']),0,0,4,3,row['extent'],**args(row['kind'])),**row);ok=True
        finally:
            values=c.decode(wire,row);capture[row['key']]=values;p=output/'raw'/(row['key']+'.npz');pin=write_npz(p,dict(wire_u32=wire,values=values))
            records.append(dict(**row,complete=ok,path='raw/'+p.name,**pin))
    def write(name,a):
        counts['h2d_calls']+=1;call('h2d',lambda:runner.memcpy_h2d(runner.get_id(name),a.ravel(order='F').copy(),0,0,4,3,a.shape[-1],**args('u4')),
            symbol=name,extent=a.shape[-1],kind='u4',x=0,y=0,width=4,height=3)
    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType as Type,MemcpyOrder as Order
        else:SdkRuntime,Type,Order=sdk_loader()
        counts['runtime_constructors_requested']+=1;runner=call('constructor',lambda:SdkRuntime(str(build),suppress_simfab_trace=True,simfab_numthreads=SIMFAB_THREADS))
        counts['load_calls']+=1;call('load',runner.load);counts['run_calls']+=1;call('run',runner.run)
        for r in c.INITIAL:read(r)
        c.check_metadata(capture,inputs,'initial_')
        for i,(epoch,rhs) in enumerate(c.SEQUENCE):
            write('input_bits',inputs['input_bits'][i]);write('run_config',inputs['run_config'][i])
            for r in c.ECHO[i]:read(r)
            c.check_echo(capture,inputs,i)
            counts['start_launch_calls']+=1;call('launch',lambda:runner.launch('start',nonblock=False),symbol='start')
            for r in c.CALLS[i]:read(r)
            c.check_terminal(capture,inputs,i)
        for r in c.FINAL:read(r)
        c.check_metadata(capture,inputs,'final_')
    except BaseException as exc:error=repr(exc)
    finally:
        if runner is not None:
            counts['stop_calls']+=1
            try:call('stop',runner.stop);stop_ok=True
            except BaseException as exc:stop_error=repr(exc)
        pin=write_npz(output/'capture.npz',capture);complete=set(capture)==set(c.SPEC) and len(records)==72 and all(r['complete'] is True for r in records)
        result=dict(status='PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY' if error is None and stop_error is None and stop_ok and complete else 'FAIL_SMALL_HALO_SESSION',
            primary_error=error,stop_error=stop_error,sdk_stop_returned=stop_ok,readback_complete=complete,counters=counts,
            runtime_sessions_requested=counts['runtime_constructors_requested'],entrypoint_calls=counts['start_launch_calls'],compiler_invocations=0,
            matrix_h2d_operations=0,expected_output_h2d_operations=0,automatic_retry=False,sequence=[dict(epoch=e,rhs=r) for e,r in c.SEQUENCE],
            capture=dict(path='capture.npz',**pin),provenance=provenance,simfab_numthreads=SIMFAB_THREADS,
            planned_d2h_wire_bytes=c.D2H_WIRE_BYTES,planned_h2d_wire_bytes=c.H2D_WIRE_BYTES,
            external_receipt_and_ack_required=True,independent_word_audit_required=True,native_execution_proven=False,
            transport_qualified=False,solver_qualified=False,performance_claimed=False,total_session_host_wall_seconds=time.monotonic()-begin)
        write_json(output/'capture.json',dict(result=result,records=records,operations=ops,host_events=events,read_plan=c.PLAN,
            wire_order='SDK COL_MAJOR; reshape(height,width,extent) order F',u16_decoding='Low16 normalized, complete u32 wire retained; upper16 not device metadata'))
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('build','inputs','output','candidate-manifest','compile-receipt','compile-ack'):p.add_argument('--'+n,type=Path,required=True)
    for n in ('inputs-manifest-sha256','compile-receipt-sha256','compile-ack-sha256'):p.add_argument('--'+n,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL_SMALL_HALO_PREFLIGHT',runtime_sessions_requested=0,entrypoint_calls=0,compiler_invocations=0)
    try:
        proof=preflight(a.build,a.candidate_manifest,a.compile_receipt,a.compile_receipt_sha256,a.compile_ack,a.compile_ack_sha256)
        inputs,m=c.load_inputs(a.inputs,a.inputs_manifest_sha256);proof.update(inputs_manifest_sha256=a.inputs_manifest_sha256,inputs_archive=m['archive'])
        result=run_session(a.build,inputs,a.output,proof)
    except BaseException as exc:result.update(status='FAIL_SMALL_HALO_PREFLIGHT',error=repr(exc))
    write_json(a.output/'result.json',result);print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY' else 2
if __name__=='__main__':raise SystemExit(main())
