"""One q55, epoch1/mode0, accuracy-only 1D session; no matrix H2D or retry."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import time
import numpy as np
import contract as c

PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310)
SIMFAB_THREADS=5

def write_json(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)

def write_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
    return c.identity(Path(path).read_bytes())

def file_id(path):
    path=Path(path);c.need(path.is_file() and not path.is_symlink(),'Regular authenticated file')
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''):h.update(block)
    return dict(bytes=path.stat().st_size,sha256=h.hexdigest())

def preflight(build,candidate_path,receipt_path,receipt_sha):
    c.need(re.fullmatch('[0-9a-f]{64}',receipt_sha) is not None,'Explicit actual compile receipt hash')
    raw=c.read(candidate_path,512*1024);c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Frozen source candidate')
    candidate=c.closed_json(raw)
    c.need(candidate['schema']=='row-owned1d-vector-fill-profile-operator-source-v1' and candidate['parameters']==PARAMS,'Complete-row source ABI')
    c.need(candidate['ordinary_mode']==0 and candidate['epoch']==1 and candidate['external_starts_max']==1,'One ordinary call')
    receipt_path=Path(receipt_path);raw=c.read(receipt_path,4*1024**2)
    c.need(c.identity(raw)['sha256']==receipt_sha,'Actual successful compile receipt binding')
    receipt=c.closed_json(raw)
    c.need(type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile operation receipt')
    c.need(receipt['files']['candidate-manifest.json']==file_id(candidate_path),'Receipt authenticates candidate')
    c.need({k[7:]:v for k,v in receipt['files'].items() if k.startswith('source/')}==candidate['sources'],'All source hashes match candidate')
    records={}
    for name in ('operation.json','memory.json','initialized-memory.json'):
        p=receipt_path.parent/name;c.need(file_id(p)==receipt['files'][name],'Compile evidence '+name)
        records[name]=c.closed_json(c.read(p,4*1024**2))
    op=records['operation.json'];mem=records['memory.json'];init=records['initialized-memory.json']
    c.need(op['status']=='PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR' and op['compile_invocations']==1
           and op['runtime_sessions_requested']==0 and op['scientific_entrypoints']==0
           and op['candidate_manifest_sha256']==c.CANDIDATE_SHA,'Compile-only qualification')
    c.need(mem['stored_compute_images']==1000 and mem['max_low_memory_end']<=48128,'All ELF images and static reserve')
    c.need(init['status']=='PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS' and init['compute_images']==1000,'All initialized CSR words')
    expected={}
    for n,v in receipt['files'].items():
        p=PurePosixPath(n)
        c.need(not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n and str(p)==n,'Canonical receipt path')
        if n.startswith('build/'):expected[n[6:]]=v
    c.need(1001<=len(expected)<5000,'Bounded full build inventory')
    build=Path(build);c.need(build.is_dir() and not build.is_symlink(),'Build directory')
    actual={}
    for p in build.rglob('*'):
        c.need(not p.is_symlink(),'No build links')
        if p.is_file():actual[p.relative_to(build).as_posix()]=p
    c.need(set(actual)==set(expected),'Closed initial compiled inventory')
    for n,p in actual.items():c.need(file_id(p)==expected[n],'Compiled bytes '+n)
    meta=c.closed_json(c.read(build/'out.json',100000))
    c.need({k:int(v) for k,v in meta['params'].items()}==PARAMS,'Compiled geometry')
    return dict(candidate_manifest_sha256=c.CANDIDATE_SHA,compile_receipt_sha256=receipt_sha,
        exact_compiled_inventory=True,compiled_files=len(expected),initializer_images=1000,
        independent_local_elf_replay_and_exact_ack_required=True,native_execution_proven=False)

def run_session(build,q,prefix,output,provenance,sdk_loader=None):
    c.need(q.shape==(25,40,3) and q.dtype==np.dtype('u4'),'Exact q55 input shape')
    c.need(c.identity(q.tobytes())['sha256']==c.Q55_SHA,'Exact frozen q55 input words')
    c.regular(q);output=Path(output)
    c.need(output.is_dir() and not any(output.iterdir()),'Fresh empty output directory')
    (output/'raw').mkdir()
    capture={};records=[];ops=[];events=[];runner=None;error=stop_error=None;stop_ok=False
    counts=dict(runtime_constructors_requested=0,load_calls=0,run_calls=0,h2d_calls=0,start_launch_calls=0,d2h_calls=0,stop_calls=0)
    begin=time.monotonic()
    config=np.zeros((25,40,2),dtype='u4');config[:,:,0]=1
    uploads=dict(input_bits=q,run_config=config,output_bits=np.full((25,40,3),c.POISON,dtype='u4'))

    def call(name,fn,**details):
        row=dict(operation=name,complete=False,**details);ops.append(row);t=time.monotonic()
        def event(stage):
            e=dict(stage=stage,operation=name,key=details.get('key'),symbol=details.get('symbol'),
                elapsed_seconds=time.monotonic()-begin,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                scope='host orchestration diagnostic, not device performance')
            events.append(e);print(json.dumps(e),file=sys.stderr,flush=True)
        event('begin')
        try:value=fn();row['complete']=True;return value
        except BaseException as exc:row['error']=repr(exc);raise
        finally:row['host_wall_seconds']=time.monotonic()-t;event('end')

    def args(kind):return dict(streaming=False,order=MemcpyOrder.COL_MAJOR,nonblock=False,
        data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT)

    def read(row):
        wire=np.full(row['width']*row['height']*row['extent'],0xa5a5a5a5,dtype='u4');ok=False
        counts['d2h_calls']+=1
        try:
            call('d2h',lambda:runner.memcpy_d2h(wire,runner.get_id(row['symbol']),row['x'],row['y'],
                 row['width'],row['height'],row['extent'],**args(row['kind'])),**row)
            ok=True
        finally:
            values=c.decode(wire,row);capture[row['key']]=values
            path=output/'raw'/(row['key']+'.npz');pin=write_npz(path,dict(wire_u32=wire,values=values))
            records.append(dict(**row,complete=ok,path='raw/'+path.name,**pin))

    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
        else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
        counts['runtime_constructors_requested']+=1
        runner=call('constructor',lambda:SdkRuntime(str(build),suppress_simfab_trace=True,simfab_numthreads=SIMFAB_THREADS))
        counts['load_calls']+=1;call('load',runner.load)
        counts['run_calls']+=1;call('run',runner.run)
        for row in c.PLAN[:4]:read(row)
        c.need(np.all(capture['initial_status']==0),'Cold-zero status before uploads')
        for n in c.PREFIX:c.need(np.array_equal(capture['initial_'+n],prefix[n]),'Initial CSR prefix '+n)
        for n,a in uploads.items():
            counts['h2d_calls']+=1
            call('h2d',lambda n=n,a=a:runner.memcpy_h2d(runner.get_id(n),a.ravel(order='F').copy(),0,0,40,25,a.shape[2],**args('u4')),
                 symbol=n,extent=a.shape[2],kind='u4',x=0,y=0,width=40,height=25)
        for row in c.PLAN[4:7]:read(row)
        for n,a in uploads.items():c.need(np.array_equal(capture['prepared_'+n],a),'Exact prepared '+n)
        counts['start_launch_calls']+=1;call('launch',lambda:runner.launch('start',nonblock=False),symbol='start')
        for row in c.PLAN[7:]:read(row)
    except BaseException as exc:error=repr(exc)
    finally:
        if runner is not None:
            counts['stop_calls']+=1
            try:call('stop',runner.stop);stop_ok=True
            except BaseException as exc:stop_error=repr(exc)
        ident=write_npz(output/'capture.npz',capture)
        complete=(set(capture)==set(c.SPEC) and len(records)==19 and all(r['complete'] for r in records))
        result=dict(status='PASS_NAIVE_HP_PROFILE_READBACK_ONLY' if error is None and stop_error is None and stop_ok and complete else 'FAIL_1D_SESSION',
            primary_error=error,stop_error=stop_error,sdk_stop_returned=stop_ok,readback_complete=complete,
            counters=counts,runtime_sessions_requested=counts['runtime_constructors_requested'],entrypoint_calls=counts['start_launch_calls'],
            matrix_h2d_operations=0,compiler_invocations=0,automatic_retry=False,checkpoint_update=55,
            q_input_bits_sha256=c.Q55_SHA,capture=dict(path='capture.npz',**ident),provenance=provenance,
            planned_d2h_wire_bytes=640000,planned_h2d_wire_bytes=32000,
            gather_replica_reads=0,omitted_optional_replica_reads=8,
            complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
            independent_protocol_and_numerical_audit_required=True,external_receipt_and_ack_required=True,
            numerical_correctness_proven=False,performance_claimed=False,full_solver_qualified=False,
            total_session_host_wall_seconds=time.monotonic()-begin,simfab_numthreads=SIMFAB_THREADS)
        write_json(output/'capture.json',dict(result=result,records=records,operations=ops,host_events=events,
            read_plan=c.PLAN,gather_samples=[list(v) for v in c.SAMPLES],
            wire_order='SDK COL_MAJOR; reshape(height,width,extent) order F',
            u16_decoding='low16 of widened u32; full wire retained',
            timing_scope='root before READY broadcast to before DONE broadcast, including gather/row dots/finite-vector checks'))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('build','input','prefixes','output','candidate-manifest','compile-receipt'):p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--prefix-sha256',required=True);p.add_argument('--compile-receipt-sha256',required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL_1D_PREFLIGHT',runtime_sessions_requested=0,entrypoint_calls=0,compiler_invocations=0)
    try:
        proof=preflight(a.build,a.candidate_manifest,a.compile_receipt,a.compile_receipt_sha256)
        q=c.load_q(a.input);prefix=c.load_prefixes(a.prefixes,a.prefix_sha256)
        proof.update(input_archive=c.Q_ARCHIVE_ID,prefix_archive_sha256=a.prefix_sha256)
        result=run_session(a.build,q,prefix,a.output,proof)
    except BaseException as exc:result['error']=repr(exc)
    write_json(a.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_NAIVE_HP_PROFILE_READBACK_ONLY' else 2

if __name__=='__main__':raise SystemExit(main())
