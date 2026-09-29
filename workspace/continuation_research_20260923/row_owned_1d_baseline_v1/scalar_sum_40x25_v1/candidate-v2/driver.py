"""One SDK session for twelve resident SUM calls. Compilation/custody are external."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import time
import numpy as np
import contract as c

COMPILE_STATUS='PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK'


def write_json(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)


def write_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
    return c.identity(Path(path).read_bytes())


def identity(path):
    p=Path(path);c.need(p.is_file() and not p.is_symlink(),'Regular file')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''):h.update(block)
    return dict(bytes=p.stat().st_size,sha256=h.hexdigest())


def preflight(build,candidate,candidate_sha,receipt,receipt_sha):
    c.need(all(re.fullmatch('[0-9a-f]{64}',v) for v in (candidate_sha,receipt_sha)),'Explicit actual identities')
    candidate=Path(candidate);receipt=Path(receipt)
    c.need(identity(candidate)['sha256']==candidate_sha and identity(receipt)['sha256']==receipt_sha,'Candidate and actual receipt pins')
    m=json.loads(candidate.read_text());r=json.loads(receipt.read_text())
    c.need(m['schema']=='scalar-sum-40x25-source-v1' and m['parameters']==dict(pcols=40,prows=25),'Fixed microbenchmark geometry')
    c.need(r['returncode']==0 and type(r['returncode']) is int,'Successful compile receipt')
    c.need(r['files']['candidate-manifest.json']==identity(candidate),'Candidate custody')
    c.need({n[7:]:v for n,v in r['files'].items() if n.startswith('source/')}==m['sources'],'Exact source inventory')
    records={}
    for name in ('operation.json','memory.json'):
        p=receipt.parent/name;c.need(identity(p)==r['files'][name],'Compile record '+name);records[name]=json.loads(p.read_text())
    op,mem=records['operation.json'],records['memory.json']
    c.need(op['status']==COMPILE_STATUS and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
        and op['candidate_manifest_sha256']==candidate_sha,'One successful compiler, no previous runtime')
    c.need(1<=mem['stored_compute_images']<=1000 and mem['max_low_memory_end']<=48128,'Every stored ELF memory/reserve; logical PE coverage remains runtime-only')
    expected={}
    for name,pin in r['files'].items():
        path=PurePosixPath(name);c.need(str(path)==name and not path.is_absolute() and '..' not in path.parts and ':' not in name and '\\' not in name,'Canonical receipt paths')
        if name.startswith('build/'):expected[name[6:]]=pin
    build=Path(build);c.need(build.is_dir() and not build.is_symlink() and 2<=len(expected)<5000,'Bounded1000PE build')
    paths=list(build.rglob('*'));c.need(not any(p.is_symlink() for p in paths),'No linked build files')
    actual={p.relative_to(build).as_posix():identity(p) for p in paths if p.is_file()}
    c.need(actual==expected,'Closed exact compiled build inventory')
    c.need({k:int(v) for k,v in json.loads((build/'out.json').read_text())['params'].items()}==m['parameters'],'Actual compiled parameters')
    return dict(candidate_manifest_sha256=candidate_sha,compile_receipt_sha256=receipt_sha,
                external_compile_ACK_and_runtime_custody_required=True,native_execution_proven=False)


def run_session(build,output,provenance,sdk_loader=None):
    output=Path(output);c.need(output.is_dir() and not any(output.iterdir()),'Fresh output directory')
    (output/'raw').mkdir();arrays={};operations=[];records=[];runner=None;error=stop_error=None;stopped=False
    counts=dict(constructors=0,loads=0,runs=0,h2d=0,starts=0,d2h=0,stops=0)

    def call(name,fn,**kwargs):
        row=dict(operation=name,complete=False,**kwargs);operations.append(row);started=time.monotonic()
        print(json.dumps(dict(stage='begin',**row)),flush=True)
        try:result=fn();row['complete']=True;return result
        except BaseException as exc:row['error']=repr(exc);raise
        finally:row['host_wall_seconds']=time.monotonic()-started;print(json.dumps(dict(stage='end',**row)),flush=True)

    def read(key,symbol,extent,root=False,u16=False):
        x,y,w,h=(39,24,1,1) if root else (0,0,40,25)
        wire=np.full(w*h*extent,0xa5a5a5a5,dtype='u4');counts['d2h']+=1;complete=False
        try:
            call('d2h',lambda:runner.memcpy_d2h(wire,runner.get_id(symbol),x,y,w,h,extent,
                streaming=False,order=Order.COL_MAJOR,nonblock=False,
                data_type=Type.MEMCPY_16BIT if u16 else Type.MEMCPY_32BIT),key=key,symbol=symbol,x=x,y=y,width=w,height=h,extent=extent)
            complete=True
        finally:
            values=(wire&np.uint32(65535)).astype('u2') if u16 else wire.copy()
            values=values.reshape((h,w,extent),order='F')
            if root:values=values.reshape(extent)
            arrays[key]=values
            pin=write_npz(output/'raw'/(key+'.npz'),dict(wire_u32=wire,values=values))
            records.append(dict(key=key,path='raw/'+key+'.npz',complete=complete,**pin))

    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType as Type, MemcpyOrder as Order
        else:SdkRuntime,Type,Order=sdk_loader()
        counts['constructors']+=1;runner=call('constructor',lambda:SdkRuntime(str(build),suppress_simfab_trace=True,simfab_numthreads=5))
        counts['loads']+=1;call('load',runner.load);counts['runs']+=1;call('run',runner.run)
        read('initial_status','status',16);read('initial_input','input_bits',3)
        c.need(not np.any(arrays['initial_status']) and not np.any(arrays['initial_input']),'Cold zero status/input')
        inputs=c.fixture();counts['h2d']+=1
        call('h2d',lambda:runner.memcpy_h2d(runner.get_id('input_bits'),inputs.ravel(order='F').copy(),0,0,40,25,3,
            streaming=False,order=Order.COL_MAJOR,nonblock=False,data_type=Type.MEMCPY_32BIT),symbol='input_bits',width=40,height=25,extent=3)
        read('prepared_input','input_bits',3);c.need(np.array_equal(arrays['prepared_input'],inputs),'Prepared input echo')
        counts['starts']+=1;call('launch',lambda:runner.launch('start',nonblock=False),symbol='start')
        for name,extent in c.FULL.items():read(name,name,extent)
        for name in c.TIMES:read(name,name,72,root=True,u16=True)
    except BaseException as exc:error=repr(exc)
    finally:
        if runner is not None:
            counts['stops']+=1
            try:call('stop',runner.stop);stopped=True
            except BaseException as exc:stop_error=repr(exc)
        capture=write_npz(output/'capture.npz',arrays)
        expected=dict(constructors=1,loads=1,runs=1,h2d=1,starts=1,d2h=13,stops=1)
        passed=error is None and stop_error is None and stopped and counts==expected and all(r['complete'] for r in records)
        result=dict(status='PASS_SUM_SESSION_READBACK_ONLY' if passed else 'FAIL_SUM_SESSION',
            counters=counts,primary_error=error,stop_error=stop_error,sdk_stop_returned=stopped,
            matrix_uploads=0,automatic_retry=False,runtime_sessions_requested=counts['constructors'],
            compiler_invocations=0,entrypoint_calls=counts['starts'],capture=dict(path='capture.npz',**capture),
            provenance=provenance,input_bits_sha256=c.identity(c.fixture().tobytes())['sha256'],
            independent_array_audit_required=True,external_receipt_and_ACK_required=True,native_execution_proven=False,
            numerical_correctness_proven=False,QEq_speedup_claimed=False)
        write_json(output/'session.json',dict(result=result,operations=operations,records=records))
    return result


def main():
    p=argparse.ArgumentParser()
    for name in ('build','output','candidate','compile-receipt'):p.add_argument('--'+name,required=True,type=Path)
    for name in ('candidate-sha256','compile-receipt-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL_SUM_PREFLIGHT',runtime_sessions_requested=0)
    try:
        proof=preflight(a.build,a.candidate,a.candidate_sha256,a.compile_receipt,a.compile_receipt_sha256)
        result=run_session(a.build,a.output,proof)
    except BaseException as exc:result['error']=repr(exc)
    write_json(a.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_SUM_SESSION_READBACK_ONLY' else 2


if __name__=='__main__':raise SystemExit(main())
