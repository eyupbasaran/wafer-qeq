"""One 2PE framing control. Bitwise observations only; no timing claim."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

LENGTHS=(11,12,9,7)
OFFSETS=(0,3,1,2)
OUTPUTS={'status':8,'header_history':4,'rows_history':96,
         'value_history':96,'transition_history':64,'scratch_history':96}

def require(condition,label):
    if not bool(condition):raise ValueError(label)

def write(path,value):
    with Path(path).open('x') as handle:json.dump(value,handle,indent=2,allow_nan=False)

def stage(label,symbol=None):
    print(json.dumps(dict(stage=label,symbol=symbol,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        scope='Host custody; no device timing interpretation')),file=sys.stderr,flush=True)

def config(mode):
    require(type(mode) is int and mode in (0,1),'Declared mode')
    value=np.zeros((1,2,2),dtype=np.uint32)
    value[...,0]=1;value[...,1]=mode
    return value

def expected(mode):
    config(mode)
    raw={name:np.zeros((1,2,n),dtype=np.uint32) for name,n in OUTPUTS.items()}
    raw['scratch_history'].fill(0xdeadbeef)
    for role in (0,1):
        raw['status'][0,role]=[1,1,mode,role,4,16,0,0]
        raw['header_history'][0,role]=LENGTHS
        for coach,(length,offset) in enumerate(zip(LENGTHS,OFFSETS)):
            base=24*coach
            for index in range(24):
                position=index if role else offset+index
                raw['rows_history'][0,role,base+index]=(23-position) if role or index<length else 65535
                raw['value_history'][0,role,base+index]=(0x3f800000+((coach+1)<<12)+position) if role or index<length else 0xdeadbeef
                if role:
                    raw['scratch_history'][0,role,base+index]=23-(offset+index) if index<length else 65535
            buffer=(1^(coach&1)) if role else coach&1
            for step in range(4):
                header=length if role or step else 65535
                raw['transition_history'][0,role,16*coach+4*step:16*coach+4*step+4]=[step,buffer,header,offset if role else 0]
    return raw

def validate(raw,mode):
    want=expected(mode)
    require(set(raw)==set(want),'Complete output inventory')
    differences=[]
    for name,reference in want.items():
        array=raw[name]
        require(array.dtype==np.dtype('uint32') and array.shape==reference.shape,'ABI '+name)
        bad=np.argwhere(array!=reference)
        if len(bad):
            examples=[dict(index=[int(i) for i in at],actual=int(array[tuple(at)]),expected=int(reference[tuple(at)])) for at in bad[:8]]
            differences.append(dict(symbol=name,mismatch_count=int(len(bad)),examples=examples))
    return dict(status='FAIL_FRAMING_CONTENT' if differences else 'PASS_FRAMING_REPLAY',
        mode=mode,epoch=1,differences=differences,checked_output_words=728,
        limits='Two-PE row-offset intervention only. Both modes prepare identical scratch; source transition offsets describe the original semantic subrange. Passing does not qualify full native SpMV or identify alignment/compiler cause.')

def run_session(build,output,mode,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    runner=SdkRuntime(str(build),suppress_simfab_trace=True)
    params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,
                order=MemcpyOrder.COL_MAJOR,nonblock=False)
    records=[];primary=None;verdict=None
    def read(symbol,n,label):
        stage('d2h_begin',label)
        wire=np.full(2*n,0xa5a5a5a5,dtype=np.uint32)
        complete=False;error=None
        try:
            runner.memcpy_d2h(wire,runner.get_id(symbol),0,0,2,1,n,**params)
            complete=True
        except BaseException as exc:error=repr(exc);raise
        finally:
            actual=wire.reshape((1,2,n),order='F').copy()
            path=output/(label+('.npz' if complete else '-incomplete.npz'))
            with path.open('xb') as handle:np.savez_compressed(handle,**{symbol:actual})
            record=dict(symbol=symbol,label=label,file=path.name,complete=complete,error=error,
                bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            records.append(record);write(output/f'receipt-{len(records):02d}.json',record)
        stage('d2h_end',label)
        return actual
    try:
        stage('load');runner.load();stage('run');runner.run()
        cfg=config(mode)
        stage('h2d','run_config')
        runner.memcpy_h2d(runner.get_id('run_config'),cfg.ravel(order='F').copy(),0,0,2,1,2,**params)
        stage('launch','prepare');runner.launch('prepare',nonblock=False)
        require(np.array_equal(read('run_config',2,'prepared-config'),cfg),'Prepared config echo')
        stage('launch','start');runner.launch('start',nonblock=False)
        raw={name:read(name,n,'completed-'+name) for name,n in OUTPUTS.items()}
        require(np.array_equal(read('run_config',2,'completed-config'),cfg),'Final config unchanged')
        verdict=validate(raw,mode)
        write(output/'content-validation.json',verdict)
    except BaseException as exc:primary=exc;raise
    finally:
        stop_error=None
        try:stage('stop');runner.stop()
        except BaseException as exc:stop_error=exc
        write(output/'capture.json',dict(mode=mode,records=records,verdict=verdict,
            error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            if primary is not None:raise RuntimeError(f'{primary!r}; stop error {stop_error!r}') from primary
            raise stop_error
    return dict(verdict,runtime_sessions=1,entrypoint_calls=2,raw_words=736)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mode',type=int,required=True,choices=(0,1))
    args=parser.parse_args();args.output.mkdir()
    result=dict(status='FAIL_FRAMING_REPLAY',mode=args.mode)
    try:
        params=json.loads((args.build/'out.json').read_text())['params']
        require(params==dict(width='2',height='1'),'Exact compiled geometry')
        result=run_session(args.build,args.output,args.mode)
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_FRAMING_REPLAY' else 2

if __name__=='__main__':raise SystemExit(main())
