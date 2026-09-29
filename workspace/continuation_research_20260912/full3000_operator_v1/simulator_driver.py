"""Prepared four-call mixed-mode driver; not launched by compile_remote.py.

Only the input fixture is loaded. All outputs are saved for a separate local
numerical audit. A protocol pass alone is not numerical qualification.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from protocol_validation import W, H, N, MATRIX, SPEC, SEQUENCE, validate, need

INPUT_ARCHIVE_SHA='3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
HOST_POISON=np.uint32(0xa5a5a5a5)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def write(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)


def stage(name,field=None):
    print(json.dumps(dict(stage=name,field=field,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          scope='host orchestration only')),file=sys.stderr,flush=True)


def to_wire(a):
    need(a.ndim==3 and a.shape[:2]==(H,W),'Wire geometry')
    need(a.dtype in (np.dtype('u2'),np.dtype('u4'),np.dtype('f4')),'Wire dtype')
    if a.dtype==np.dtype('u2'):a=a.astype('u4')
    return a.ravel(order='F').copy()


def from_wire(a,extent):
    return a.reshape((H,W,extent),order='F').copy()


def load_fixture(root):
    m=json.loads((root/'manifest.json').read_text())
    need(m['status']=='PASS_INPUT_ONLY_COORDINATE_AND_WIRE_ROUNDTRIP','Prepared input qualification')
    need((m['n'],m['nnz'],m['width'],m['height'])==(3000,1259670,40,25),'Exact full3000 case')
    need(m['numerical_outputs_generated'] is False,'Input-only fixture')
    path=root/'arrays.npz'
    need(sha(path)==INPUT_ARCHIVE_SHA==m['array_archive']['sha256'],'Exact fixture hash')
    need(path.stat().st_size==m['array_archive']['bytes']==5405060,'Exact fixture size')
    with np.load(path,allow_pickle=False) as z:
        need(set(z.files)=={'input_'+name for name in MATRIX}|{'global_rhs_bits'},'Closed input inventory')
        arrays={name:z[name].copy() for name in z.files}
    for name,(extent,kind) in MATRIX.items():
        a=arrays['input_'+name]
        need(a.dtype==np.dtype(kind) and a.shape==(H,W,extent),'Input matrix ABI: '+name)
    need(arrays['global_rhs_bits'].shape==(N,2) and arrays['global_rhs_bits'].dtype==np.dtype('u4'),'Vector ABI')
    return arrays


def run_session(build,arrays,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    rawroot=output/'raw';rawroot.mkdir()
    runner=None;primary=None;records=[];operations=[];calls=[]

    def save(label,values,complete):
        path=rawroot/(label+'.npz')
        with path.open('xb') as f:np.savez_compressed(f,**values)
        records.append(dict(label=label,path='raw/'+path.name,complete=complete,bytes=path.stat().st_size,
                            sha256=sha(path),arrays={n:dict(shape=list(v.shape),dtype=v.dtype.str) for n,v in values.items()}))

    def params(kind):
        return dict(streaming=False,data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR,nonblock=False)

    def upload(name,values):
        need(name in MATRIX or name in ('run_config','row_input_bits','q_column_bits','output_bits','native_status'),
             'Scoped host upload')
        kind=MATRIX[name][1] if name in MATRIX else SPEC[name][1]
        stage('h2d_begin',name);op=dict(operation='h2d',symbol=name,complete=False);operations.append(op)
        runner.memcpy_h2d(runner.get_id(name),to_wire(values),0,0,W,H,values.shape[2],**params(kind))
        op['complete']=True;stage('h2d_end',name)

    def read(name):
        extent,kind=MATRIX[name] if name in MATRIX else SPEC[name]
        wire=np.full(W*H*extent,HOST_POISON,dtype='u4')
        if kind=='f4':wire=wire.view('f4')
        stage('d2h_begin',name);op=dict(operation='d2h',symbol=name,complete=False);operations.append(op)
        try:runner.memcpy_d2h(wire,runner.get_id(name),0,0,W,H,extent,**params(kind))
        except BaseException:
            save('partial-transfer-'+str(len(operations)),{name:from_wire(wire,extent)},False)
            raise
        op['complete']=True;stage('d2h_end',name)
        return from_wire(wire,extent)

    def echo_matrix(label):
        values={}
        try:
            for name,(_,kind) in MATRIX.items():
                actual=read(name);values[name]=actual;expected=arrays['input_'+name]
                if kind=='u2':
                    need(np.array_equal(actual&np.uint32(65535),expected.astype('u4')),'Matrix echo: '+name)
                else:need(actual.tobytes()==expected.tobytes(),'Matrix echo: '+name)
        except BaseException:
            save(label+'-partial',values,False);raise
        save(label,values,True)

    try:
        stage('constructor_begin');runner=SdkRuntime(str(build),suppress_simfab_trace=True);stage('constructor_end')
        stage('load_begin');runner.load();stage('load_end')
        stage('run_begin');runner.run();stage('run_end')
        for name in MATRIX:upload(name,arrays['input_'+name])
        echo_matrix('initial-matrix')
        for epoch,(mode,label) in enumerate(SEQUENCE,1):
            config=np.broadcast_to(np.array([epoch,mode],dtype='u4'),(H,W,2)).copy()
            row=arrays['global_rhs_bits'][:,('chi','probe').index(label)].reshape(H,W,3).copy()
            upload('run_config',config);upload('row_input_bits',row)
            for name in ('q_column_bits','output_bits','native_status'):
                upload(name,np.full((H,W,SPEC[name][0]),HOST_POISON,dtype='u4'))
            need(read('run_config').tobytes()==config.tobytes(),'Config echo')
            need(read('row_input_bits').tobytes()==row.tobytes(),'Row input echo')
            op=dict(operation='launch',symbol='start',epoch=epoch,mode=mode,complete=False);operations.append(op)
            stage('start_begin',epoch);runner.launch('start',nonblock=False);op['complete']=True;stage('start_end',epoch)
            snapshot={}
            try:
                for name in SPEC:snapshot[name]=read(name)
            except BaseException:
                save(f'call-{epoch}-partial',snapshot,False);raise
            save(f'call-{epoch}',snapshot,True)
            verdict=validate(snapshot,arrays['global_rhs_bits'],arrays['input_local_nnz'],epoch)
            calls.append(verdict);write(output/f'call-{epoch}-protocol.json',verdict)
        echo_matrix('final-matrix')
    except BaseException as exc:
        primary=exc;raise
    finally:
        stop_error=None
        if runner is not None:
            try:stage('stop_begin');runner.stop();stage('stop_end')
            except BaseException as exc:stop_error=repr(exc)
        write(output/'capture.json',dict(records=records,operations=operations,calls=calls,
              primary_error=repr(primary) if primary else None,stop_error=stop_error))
        if stop_error:raise RuntimeError('Runtime stop failed: '+stop_error) from primary
    return dict(status='PASS_FULL3000_MIXED_PROTOCOL_ONLY',entrypoint_calls=4,runtime_sessions=1,
                numerical_audit_required=True,full_solver_executed=False,calls=calls)


def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_BEFORE_OR_DURING_OPERATOR_SESSION')
    try:result=run_session(args.build,load_fixture(args.fixture),args.output)
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result)
    return 0 if result['status']=='PASS_FULL3000_MIXED_PROTOCOL_ONLY' else 2


if __name__=='__main__':raise SystemExit(main())
