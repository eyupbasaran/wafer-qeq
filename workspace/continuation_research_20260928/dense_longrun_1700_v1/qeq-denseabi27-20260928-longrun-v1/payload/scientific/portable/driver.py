"""ABI27: one cold resident solver entry; full terminal readback, no numerical acceptance claim."""
import argparse
import datetime
import json
from pathlib import Path
import time
import numpy as np
import contract as c

def save_json(path,value):
    with Path(path).open('x',encoding='utf8') as out:json.dump(value,out,indent=2,allow_nan=False)
def save_npz(path,values):
    with Path(path).open('xb') as out:np.savez_compressed(out,**values)
    return c.identity(c.read(path))
def preflight(build,admission_path,admission_sha,arm):
    raw=c.read(admission_path); c.need(c.identity(raw)['sha256']==admission_sha,'Exact fresh resident compile admission')
    a=c.closed_json(raw)
    c.need(a['schema']=='geometric-resident-qeq-compile-admission-v1' and a['arm']==arm and a['ABI']==27,'Resident ABI27 arm')
    expected={'dense':'885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609',
              'sparse':'eae2b7a279c0698e5d88925ed92d10dc9161d87adc5095809e406d8cf1555d9e'}
    c.need(a['source_manifest_sha256']==expected[arm] and a['arithmetic_policy']=='all-neumaier','Exact resident source/arithmetic')
    c.need(a['fixture_manifest_sha256']==c.FIXTURE_SHA and a['initializer_archive_sha256']==c.INITIALIZER_SHA
        and a['cold_input_sha256']==c.INPUT_SHA,'Original matrix and cold chi/B provenance')
    c.need(a['stored_compute_images']==1000 and a['max_low_memory_end']<=48128 and
        a['max_low_load_end']<=48128 and a['all_initializers_verified'] is True,'Complete-grid linked fit and initializers')
    c.need(a['compile_ack_verified'] is True and a['compile_receipt_sha256'] and a['compile_ack_sha256'],'Actual compile custody')
    build=Path(build); c.need(build.is_dir() and not build.is_symlink(),'Compiled tree')
    actual={}
    for path in build.rglob('*'):
        c.need(not path.is_symlink(),'No compiled links')
        if path.is_file():actual[path.relative_to(build).as_posix()]=c.identity(c.read(path))
    c.need(actual==a['build_inventory'] and 1001<=len(actual)<=1200,'Closed actual compiled tree')
    return a
def run_session(build,inputs,init,output,arm,provenance,sdk_loader=None):
    output=Path(output);c.need(output.is_dir() and not any(output.iterdir()),'Fresh empty capture');(output/'raw').mkdir()
    capture={};records=[];ops=[];events=[];runner=None;error=stop_error=None;stop_ok=False;start=time.monotonic()
    counts=dict(constructors=0,loads=0,runs=0,h2d=0,launches=0,d2h=0,stops=0)
    rows=c.plan(arm);static=c.static_arrays(init,arm)
    def call(name,fn,**detail):
        record=dict(operation=name,complete=False,**detail);ops.append(record)
        def event(stage):
            v=dict(stage=stage,operation=name,key=detail.get('key'),symbol=detail.get('symbol'),
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),host_elapsed_seconds=time.monotonic()-start)
            events.append(v);print(json.dumps(v),flush=True)
        event('begin');t=time.monotonic()
        try:value=fn();record['complete']=True;return value
        except BaseException as exc:record['error']=repr(exc);raise
        finally:record['host_seconds']=time.monotonic()-t;event('end')
    def args(kind):return dict(streaming=False,order=Order.COL_MAJOR,nonblock=False,
        data_type=Type.MEMCPY_16BIT if kind=='u2' else Type.MEMCPY_32BIT)
    def read(row):
        wire=np.full(c.OWNERS*row['extent'],0xa5a5a5a5,dtype='<u4');complete=False;counts['d2h']+=1
        try:
            call('d2h',lambda:runner.memcpy_d2h(wire,runner.get_id(row['symbol']),0,0,c.W,c.H,row['extent'],**args(row['kind'])),**row)
            complete=True
        finally:
            values=c.decode(wire,row);capture[row['key']]=values
            path=output/'raw'/(row['key']+'.npz');pin=save_npz(path,dict(wire_u32=wire,values=values))
            records.append(dict(**row,path='raw/'+path.name,complete=complete,**pin))
    def read_stage(stage):
        for row in rows:
            if row['key'].startswith(stage+'_'):read(row)
    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType as Type,MemcpyOrder as Order
        else:SdkRuntime,Type,Order=sdk_loader()
        counts['constructors']+=1;runner=call('constructor',lambda:SdkRuntime(str(build),suppress_simfab_trace=True,simfab_numthreads=5))
        counts['loads']+=1;call('load',runner.load);counts['runs']+=1;call('run',runner.run)
        read_stage('initial');c.check_static(capture,static,'initial')
        c.need(np.all(capture['initial_status']==0) and np.all(capture['initial_lifecycle']==0) and np.all(capture['initial_pilot_status']==0),'Cold session')
        for name in ('pilot_input_bits',):
            a=inputs[name];counts['h2d']+=1
            call('h2d',lambda:runner.memcpy_h2d(runner.get_id(name),a.ravel(order='F').copy(),0,0,c.W,c.H,a.shape[-1],**args('u4')),symbol=name,extent=a.shape[-1])
        read_stage('prepared')
        for name in ('pilot_input_bits',):c.need(np.array_equal(capture['prepared_'+name],inputs[name]),'Prepared input '+name)
        counts['launches']+=1;call('launch',lambda:runner.launch('start',nonblock=False),symbol='start')
        read_stage('final');c.check_capture(capture,inputs,init,arm)
    except BaseException as exc:error=repr(exc)
    finally:
        if runner is not None:
            counts['stops']+=1
            try:call('stop',runner.stop);stop_ok=True
            except BaseException as exc:stop_error=repr(exc)
        pin=save_npz(output/'capture.npz',capture)
        complete=len(records)==len(rows) and all(r['complete'] for r in records)
        result=dict(status='PASS_RESIDENT_READBACK_ABI27_ONLY' if error is None and stop_error is None and stop_ok and complete else 'FAIL_RESIDENT_SESSION_ABI27',
            arm=arm,error=error,stop_error=stop_error,sdk_stop_returned=stop_ok,readback_complete=complete,counters=counts,
            input_h2d_only=True,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,automatic_retry=False,
            capture=dict(path='capture.npz',**pin),provenance=provenance,host_seconds=time.monotonic()-start,
            external_native_custody_required=True,independent_terminal_numerical_clock_audit_required=True,
            native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,H_applications_cap=400,
            readback_protocol='abi27_fixed_static_prefixes_full_dynamic',
            full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
            unread_static_tail_bytes_observed=False)
        save_json(output/'capture.json',dict(result=result,records=records,operations=ops,events=events,read_plan=rows,
            wire_order='COL_MAJOR; reshape(height,width,extent) order F; preserve full raw u32 wire for u16 reads'))
    return result
def main():
    p=argparse.ArgumentParser()
    for name in ('build','fixture','output','admission'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--admission-sha256',required=True);p.add_argument('--arm',choices=('dense','sparse'),required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL_RESIDENT_PREFLIGHT_ABI27',runtime_sessions_requested=0)
    try:
        proof=preflight(a.build,a.admission,a.admission_sha256,a.arm)
        inputs,init,_=c.load_inputs(a.fixture)
        result=run_session(a.build,inputs,init,a.output,a.arm,proof)
    except BaseException as exc:result['error']=repr(exc)
    save_json(a.output/'result.json',result);print(json.dumps(result));return 0 if result['status']=='PASS_RESIDENT_READBACK_ABI27_ONLY' else 2
if __name__=='__main__':raise SystemExit(main())
