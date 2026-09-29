"""One ABI7 session: eight H and eight SUM calls; no numerical oracle/retry."""
import argparse,datetime,hashlib,json,re,sys,time
from pathlib import Path,PurePosixPath
import numpy as np
import contract as c
sys.dont_write_bytecode=True
SIMFAB_THREADS=5
COMPILE_STATUS='PASS_COMPILED_CHO105_PAIRED_OPERATOR'
def write_json(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
def write_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
    return c.identity(Path(path).read_bytes())
def file_id(path):
    p=Path(path);c.need(p.is_file() and not p.is_symlink(),'Regular authenticated file');h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    return dict(bytes=p.stat().st_size,sha256=h.hexdigest())
def preflight(build,candidate_path,receipt_path,receipt_sha):
    c.need(re.fullmatch('[0-9a-f]{64}',receipt_sha) is not None,'Explicit actual compile receipt')
    raw=c.read(candidate_path,512*1024);c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Frozen paired candidate')
    candidate=c.closed_json(raw)
    c.need(candidate['schema']=='cho105-paired-operator-source-v1' and candidate['params']==dict(pcols=7,prows=5)
        and candidate['geometry']==[7,5] and candidate['abi_version']==7 and candidate['entrypoints']==['start','start_sum']
        and candidate['solver_implemented'] is False,'Exact paired component ABI')
    receipt_path=Path(receipt_path);raw=c.read(receipt_path,4*1024**2);c.need(c.identity(raw)['sha256']==receipt_sha,'Actual compile receipt')
    receipt=c.closed_json(raw);c.need(type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile operation')
    c.need(receipt['files']['candidate-manifest.json']==file_id(candidate_path),'Receipt candidate join')
    c.need({k[7:]:v for k,v in receipt['files'].items() if k.startswith('source/')}==candidate['sources'],'Complete frozen source inventory')
    evidence={}
    for name in ('operation.json','memory.json','initialized-memory.json'):
        p=receipt_path.parent/name;c.need(file_id(p)==receipt['files'][name],'Compile evidence '+name);evidence[name]=c.closed_json(c.read(p,4*1024**2))
    op=evidence['operation.json'];mem=evidence['memory.json'];init=evidence['initialized-memory.json']
    c.need(op['status']==COMPILE_STATUS and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
        and op['scientific_entrypoints']==0 and op['candidate_manifest_sha256']==c.CANDIDATE_SHA,'One component compile only')
    c.need(mem['stored_compute_images']==35 and mem['max_low_memory_end']<=48128,'All 35 compute ELFs and reserve')
    c.need(init['status']=='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS' and init['compute_images']==35,'Complete CSR initializer proof')
    expected={}
    for name,value in receipt['files'].items():
        p=PurePosixPath(name);c.need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and str(p)==name,'Canonical receipt path')
        if name.startswith('build/'):expected[name[6:]]=value
    c.need(36<=len(expected)<1000,'Bounded complete build inventory');build=Path(build);c.need(build.is_dir() and not build.is_symlink(),'Build directory')
    actual={}
    for p in build.rglob('*'):
        c.need(not p.is_symlink(),'No build links')
        if p.is_file():actual[p.relative_to(build).as_posix()]=p
    c.need(set(actual)==set(expected),'Closed initial build inventory')
    for name,p in actual.items():c.need(file_id(p)==expected[name],'Compiled bytes '+name)
    meta=c.closed_json(c.read(build/'out.json',100000));c.need({k:int(v) for k,v in meta['params'].items()}==c.PARAMS,'Compiled geometry')
    return dict(candidate_manifest_sha256=c.CANDIDATE_SHA,compile_receipt_sha256=receipt_sha,exact_compiled_inventory=True,
        compiled_files=len(expected),initializer_images=35,independent_local_elf_replay_and_exact_ack_required=True,native_execution_proven=False)
def run_session(build,fixture,output,provenance,sdk_loader=None):
    c.fixture_arrays(fixture);output=Path(output);c.need(output.is_dir() and not any(output.iterdir()),'Fresh empty output')
    (output/'raw').mkdir();capture={};records=[];ops=[];events=[];runner=None;error=stop_error=None;stop_ok=False
    counts=dict(runtime_constructors_requested=0,load_calls=0,run_calls=0,h2d_calls=0,start_launch_calls=0,sum_launch_calls=0,d2h_calls=0,stop_calls=0)
    begin=time.monotonic()
    def call(name,fn,**details):
        entry=dict(operation=name,complete=False,**details);ops.append(entry);start=time.monotonic()
        def event(stage):
            e=dict(stage=stage,operation=name,key=details.get('key'),symbol=details.get('symbol'),elapsed_seconds=time.monotonic()-begin,
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Host custody only; no timing benchmark');events.append(e);print(json.dumps(e),file=sys.stderr,flush=True)
        event('begin')
        try:value=fn();entry['complete']=True;return value
        except BaseException as exc:entry['error']=repr(exc);raise
        finally:entry['host_wall_seconds']=time.monotonic()-start;event('end')
    def args(kind):return dict(streaming=False,order=MemcpyOrder.COL_MAJOR,nonblock=False,data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT)
    def read(row):
        wire=np.full(row['extent']*35,0xa5a5a5a5,dtype='u4');ok=False;counts['d2h_calls']+=1
        try:call('d2h',lambda:runner.memcpy_d2h(wire,runner.get_id(row['symbol']),0,0,7,5,row['extent'],**args(row['kind'])),**row);ok=True
        finally:
            values=c.decode(wire,row);capture[row['key']]=values;p=output/'raw'/(row['key']+'.npz');pin=write_npz(p,dict(wire_u32=wire,values=values));records.append(dict(**row,complete=ok,path='raw/'+p.name,**pin))
    def write(name,a):
        counts['h2d_calls']+=1;call('h2d',lambda:runner.memcpy_h2d(runner.get_id(name),a.ravel(order='F').copy(),0,0,7,5,a.shape[-1],**args('u4')),symbol=name,extent=a.shape[-1],kind='u4',x=0,y=0,width=7,height=5)
    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
        else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
        counts['runtime_constructors_requested']+=1;runner=call('constructor',lambda:SdkRuntime(str(build),suppress_simfab_trace=True,simfab_numthreads=SIMFAB_THREADS))
        counts['load_calls']+=1;call('load',runner.load);counts['run_calls']+=1;call('run',runner.run)
        for row in c.INITIAL:read(row)
        c.check_initial(capture,fixture)
        for i in range(8):
            write('input_bits',fixture['input_bits'][i]);write('run_config',fixture['run_config'][i]);counts['start_launch_calls']+=1
            call('launch',lambda:runner.launch('start',nonblock=False),symbol='start')
            for row in c.H_PLAN[i]:read(row)
            c.check_h(capture,fixture,i)
            write('sum_input_bits',fixture['sum_input_bits'][i]);counts['sum_launch_calls']+=1
            call('launch',lambda:runner.launch('start_sum',nonblock=False),symbol='start_sum')
            for row in c.S_PLAN[i]:read(row)
            c.check_sum(capture,fixture,i)
        for row in c.FINAL:read(row)
        c.check_capture(capture,fixture)
    except BaseException as exc:error=repr(exc)
    finally:
        if runner is not None:
            counts['stop_calls']+=1
            try:call('stop',runner.stop);stop_ok=True
            except BaseException as exc:stop_error=repr(exc)
        ident=write_npz(output/'capture.npz',capture);complete=set(capture)==set(c.SPEC) and len(records)==len(c.PLAN) and all(r['complete'] for r in records)
        result=dict(status='PASS_ABI7_COMPONENT_READBACK_ONLY' if error is None and stop_error is None and stop_ok and complete else 'FAIL_ABI7_SESSION',
            primary_error=error,stop_error=stop_error,sdk_stop_returned=stop_ok,readback_complete=complete,counters=counts,
            runtime_sessions_requested=counts['runtime_constructors_requested'],entrypoint_calls=counts['start_launch_calls']+counts['sum_launch_calls'],
            H_calls=counts['start_launch_calls'],SUM_calls=counts['sum_launch_calls'],matrix_h2d_operations=0,compiler_invocations=0,
            automatic_retry=False,cold_start=True,pilot_abi=7,capture=dict(path='capture.npz',**ident),provenance=provenance,
            planned_d2h_wire_bytes=c.D2H_WIRE_BYTES,planned_h2d_wire_bytes=c.H2D_WIRE_BYTES,simfab_numthreads=SIMFAB_THREADS,
            independent_component_audit_required=True,external_receipt_and_ack_required=True,numerical_correctness_proven=False,
            native_execution_proven=False,complete_gather_verified=False,performance_claimed=False,full_solver_qualified=False,
            total_session_host_wall_seconds=time.monotonic()-begin)
        write_json(output/'capture.json',dict(result=result,records=records,operations=ops,host_events=events,read_plan=c.PLAN,
            wire_order='SDK COL_MAJOR; reshape(height,width,extent) order F',u16_decoding='low16 of widened u32; full wire retained'))
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('build','fixture','output','candidate-manifest','compile-receipt'):p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--fixture-manifest-sha256',required=True);p.add_argument('--compile-receipt-sha256',required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL_ABI7_PREFLIGHT',runtime_sessions_requested=0,entrypoint_calls=0,compiler_invocations=0)
    try:
        proof=preflight(a.build,a.candidate_manifest,a.compile_receipt,a.compile_receipt_sha256);fixture,meta=c.load_fixture(a.fixture,a.fixture_manifest_sha256)
        proof.update(fixture_manifest_sha256=a.fixture_manifest_sha256,fixture_archive=meta['archive']);result=run_session(a.build,fixture,a.output,proof)
    except BaseException as exc:result['error']=repr(exc)
    write_json(a.output/'result.json',result);print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_ABI7_COMPONENT_READBACK_ONLY' else 2
if __name__=='__main__':raise SystemExit(main())
