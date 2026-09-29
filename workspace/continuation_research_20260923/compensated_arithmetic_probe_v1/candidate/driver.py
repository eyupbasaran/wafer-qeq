"""One SDK session, two fixed 1-PE scalar calls; arithmetic audit stays local."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
import numpy as np

C,L=8,32
POISON=np.uint32(0x7fc0c0de)
HOST_POISON=np.uint32(0xa5a5a5a5)
SHAPES={'input_a_bits':(C,L),'input_b_bits':(C,L),'input_lengths':(C,),
        'trace_bits':(C,L,7),'final_bits':(C,6),'status':(8,)}
INPUTS=('input_a_bits','input_b_bits','input_lengths')
OUTPUTS=('trace_bits','final_bits','status')
STATUS='PASS_TWO_CALL_SCALAR_PROBE_PROTOCOL_ONLY'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path,limit=1024*1024):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular file')
    return path.read_bytes()


def write(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def save_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
    return identity(read(path))


def stage(name,epoch=None,field=None):
    print(json.dumps(dict(host_stage=name,epoch=epoch,field=field)),file=sys.stderr,flush=True)


def same(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()


def validate_inputs(arrays):
    need(set(arrays)==set(INPUTS),'Closed input-only inventory')
    for name in INPUTS:need(arrays[name].shape==SHAPES[name] and arrays[name].dtype==np.dtype('<u4'),'Exact input ABI '+name)
    need(np.all(arrays['input_lengths']<=L),'At most32 terms per case')
    for c,length in enumerate(arrays['input_lengths']):
        for name in ('input_a_bits','input_b_bits'):
            live=arrays[name][c,:int(length)];mag=live&np.uint32(0x7fffffff)
            need(np.all((mag==0)|((mag>=np.uint32(0x00800000))&(mag<np.uint32(0x7f800000)))),'Finite normal/zero input')
            need(np.all(arrays[name][c,int(length):]==0),'Positive-zero input padding')


def load_fixture(folder,expected_sha):
    folder=Path(folder);raw=read(folder/'native-manifest.json')
    need(identity(raw)['sha256']==expected_sha,'Frozen input manifest')
    meta=json.loads(raw)
    need(meta['schema']=='qeq-compensated-arithmetic-input-v1' and meta['status']=='PASS_FROZEN_INPUTS_ONLY','Frozen input contract')
    need((meta['cases'],meta['capacity'],meta['repetitions'],meta['padding_sentinel'])==(C,L,2,int(POISON)),
         'Fixed geometry, calls and padding')
    need(meta['expected_outputs_in_archive'] is False and meta['native_execution'] is False,'Input-only host fixture')
    archive=read(folder/'native-inputs.npz')
    need(meta['input_archive']==dict(path='native-inputs.npz',**identity(archive)),'Pinned input archive')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        need(len(z.namelist())==3 and set(z.namelist())=={x+'.npy' for x in INPUTS}
             and sum(i.file_size for i in z.infolist())<65536,'Closed bounded archive')
    with np.load(io.BytesIO(archive),allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    validate_inputs(arrays)
    need(meta['completed_terms']==int(arrays['input_lengths'].sum()),'Frozen term count')
    return meta,arrays


def check_params(build):
    params=json.loads(read(Path(build)/'out.json'))['params']
    need(set(params)=={'ncases','maxterms'} and str(params['ncases'])=='8' and str(params['maxterms'])=='32',
         'Exact compiled parameters')


def validate_call(raw,inputs,epoch):
    need(set(raw)==set(SHAPES),'Complete readback')
    for name,shape in SHAPES.items():need(raw[name].shape==shape and raw[name].dtype==np.dtype('<u4'),'Readback ABI '+name)
    for name in INPUTS:need(same(raw[name],inputs[name]),'Unmodified input echo '+name)
    expected=np.array([epoch,C,int(inputs['input_lengths'].sum()),0,C*L*7,C*6,1,0],dtype='<u4')
    need(same(raw['status'],expected),'Exactly-once call and full reset counters')
    for c,length in enumerate(inputs['input_lengths']):
        live=raw['trace_bits'][c,:int(length)]
        need(np.all(raw['trace_bits'][c,int(length):]==POISON),'Reset trace padding')
        need(np.all(live[:,6]<=1),'Valid Neumaier branch')
        need(np.isfinite(live[:,:6].copy().view('f4')).all(),'Finite arithmetic trace words')
    need(np.isfinite(raw['final_bits'].view('f4')).all(),'Finite final arithmetic words')
    return dict(epoch=epoch,status='PASS_CALL_PROTOCOL_ONLY',terms=int(expected[2]),independent_exact_bit_audit_required=True)


def run_session(build,inputs,output,sdk_loader=None):
    validate_inputs(inputs);output=Path(output)
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    runner=None;observations=[];records=[];operations=[];primary=None;stop_error=None
    params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)

    def capture(label,epoch):
        values={}
        try:
            for name,shape in SHAPES.items():
                wire=np.full(int(np.prod(shape)),HOST_POISON,dtype='<u4')
                stage('d2h_begin',epoch,name)
                runner.memcpy_d2h(wire,runner.get_id(name),0,0,1,1,len(wire),**params)
                operations.append(dict(operation='d2h',epoch=epoch,field=name,words=len(wire)))
                values[name]=wire.reshape(shape).copy();stage('d2h_end',epoch,name)
        except BaseException:
            pin=save_npz(output/(label+'-partial.npz'),values)
            records.append(dict(file=label+'-partial.npz',complete=False,**pin));raise
        pin=save_npz(output/(label+'.npz'),values)
        records.append(dict(file=label+'.npz',complete=True,**pin))
        return values

    try:
        stage('constructor');runner=SdkRuntime(str(build),suppress_simfab_trace=True)
        stage('load');runner.load();stage('run');runner.run()
        for epoch in (1,2):
            for name in SHAPES:
                value=inputs[name] if name in INPUTS else np.full(SHAPES[name],HOST_POISON,dtype='<u4')
                wire=value.reshape(-1).copy();stage('h2d_begin',epoch,name)
                runner.memcpy_h2d(runner.get_id(name),wire,0,0,1,1,len(wire),**params)
                operations.append(dict(operation='h2d',epoch=epoch,field=name,words=len(wire)))
            before=capture('call-'+str(epoch)+'-before',epoch)
            for name in INPUTS:need(same(before[name],inputs[name]),'Prelaunch exact input '+name)
            for name in OUTPUTS:need(np.all(before[name]==HOST_POISON),'Prelaunch output poison '+name)
            stage('launch_begin',epoch);operations.append(dict(operation='launch_started',epoch=epoch))
            runner.launch('start',nonblock=False)
            operations.append(dict(operation='launch_completed',epoch=epoch));stage('launch_end',epoch)
            raw=capture('call-'+str(epoch)+'-after',epoch)
            validate_call(raw,inputs,epoch)
            if observations:
                for name in ('trace_bits','final_bits'):need(same(raw[name],observations[0][name]),'Repeated input exact output '+name)
            observations.append(raw)
    except BaseException as exc:primary=exc;raise
    finally:
        if runner is not None:
            try:stage('stop');runner.stop()
            except BaseException as exc:stop_error=exc
        write(output/'session.json',dict(records=records,operations=operations,error=repr(primary) if primary else None,
            stop_error=repr(stop_error) if stop_error else None,completed_calls=len(observations)))
        if stop_error is not None:raise RuntimeError('SDK stop failed: '+repr(stop_error))
    capture_pin=save_npz(output/'capture.npz',{name:np.stack([r[name] for r in observations]) for name in SHAPES})
    return dict(status=STATUS,protocol_pass=True,runtime_sessions=1,entrypoint_calls=2,
        identical_input_repeated=True,trace_reset_verified=True,capture=capture_pin,
        numerical_accuracy_proven=False,native_custody_proven=False,independent_exact_bit_audit_required=True,
        native_spmv_calls=0,full_solver_qualified=False,performance_claimed=False)


def main():
    parser=argparse.ArgumentParser()
    for name in ('build','fixture','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--fixture-sha',required=True);args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_SCALAR_PROBE_PROTOCOL',protocol_pass=False)
    try:
        meta,inputs=load_fixture(args.fixture,args.fixture_sha);check_params(args.build)
        write(args.output/'execution-intent.json',dict(fixture_manifest_sha256=args.fixture_sha,
            input_archive=meta['input_archive'],driver=identity(read(Path(__file__))),runtime_sessions=1,planned_calls=2))
        result=run_session(args.build,inputs,args.output)
        result.update(fixture_manifest_sha256=args.fixture_sha,driver=identity(read(Path(__file__))))
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']==STATUS else 2


if __name__=='__main__':raise SystemExit(main())
