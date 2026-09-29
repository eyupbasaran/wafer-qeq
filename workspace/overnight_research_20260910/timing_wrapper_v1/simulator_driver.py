"""Three repeated tiny timing-wrapper calls; no compiler or hardware endpoint."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

EPOCHS = ((1, 0), (2, 16), (3, 0))
OUTPUTS = {'status':(12,'u4'),'time_words':(6,'u4'),'ready_result':(3,'f4'),
           'done_result':(3,'f4'),'work_output':(1,'f4'),'cumulative_errors':(1,'u4')}


def require(ok, label):
    if not bool(ok):raise ValueError(label)


def stage(label, epoch=None, symbol=None):
    print(json.dumps(dict(stage=label,epoch=epoch,symbol=symbol,
          utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          scope='Host orchestration marker, not a device timing boundary.')),file=sys.stderr,flush=True)


def write(path, data):
    with Path(path).open('x') as f:json.dump(data,f,indent=2,allow_nan=False)


def inputs(width, height, epoch, steps):
    require(2 <= width <= 8 and 2 <= height <= 8, 'Geometry')
    require((epoch,steps) in EPOCHS, 'Declared epoch')
    config=np.empty((height,width,2),dtype=np.uint32)
    config[...,0]=epoch;config[...,1]=steps
    ranks=np.arange(width*height,dtype=np.float32).reshape(height,width)
    work=(np.float32(4*epoch)+ranks/np.float32(16)).reshape(height,width,1)
    return config,work


def decode_timestamp(words):
    require(len(words)==3 and all(0 <= int(v) <= 65535 for v in words),'Timestamp 16-bit words')
    return int(words[0]) | (int(words[1])<<16) | (int(words[2])<<32)


def validate_build_params(config, width, height):
    require(isinstance(config,dict) and set(config)=={'width','height'},'Exact compiled parameter keys')
    require(all(type(v) is str for v in config.values()),'SDK compiled parameters must be strings')
    require(config==dict(width=str(width),height=str(height)),'Canonical compiled geometry values')


def validate(raw, width, height, epoch, steps):
    require(set(raw)==set(OUTPUTS),'Complete raw symbol inventory')
    for name,(extent,kind) in OUTPUTS.items():
        require(raw[name].shape==(height,width,extent) and raw[name].dtype==np.dtype(kind),'Raw ABI:'+name)
    expected=np.zeros((height,width,12),dtype=np.uint32)
    expected[...,0]=1;expected[...,1]=epoch;expected[...,2]=2
    expected[height-1,width-1,4:6]=1
    expected[...,6:9]=1;expected[...,9]=steps
    expected[...,10]=epoch;expected[...,11]=epoch
    require(np.array_equal(raw['status'],expected),'Per-epoch state/callback/hook/completion counters')
    require(not np.any(raw['cumulative_errors']),'Persistent errors or idle ghost callback')
    c=np.zeros((height,width,3),dtype=np.float32)
    c[...,0]=width*height;c[...,1]=epoch*width*height
    for name in ('ready_result','done_result'):
        require(np.array_equal(raw[name].view(np.uint32),c.view(np.uint32)),name+' all-PE contribution check')
    _,work=inputs(width,height,epoch,steps)
    expected_work=(work+np.float32(steps)).astype(np.float32)
    require(np.array_equal(raw['work_output'].view(np.uint32),expected_work.view(np.uint32)),'Observable bounded body')
    words=raw['time_words']
    require(not np.any(words[:height-1,:,:]) and not np.any(words[height-1,:width-1,:]),'Nonroot timestamps')
    t0=decode_timestamp(words[height-1,width-1,:3]);t1=decode_timestamp(words[height-1,width-1,3:])
    require(0 < t0 < t1 < 2**48,'Same-clock positive interval without wrap')
    return dict(epoch=epoch,add_steps=steps,status='PASS_TIMING_WRAPPER_EPOCH',
                reference_pe=dict(x=width-1,y=height-1),start=t0,end=t1,cycles=t1-t0,
                metric='Simulator reference-PE release-to-completion-gather cycles',
                exclusions='Ready gather, final acknowledgment broadcast and host transfers are outside the interval.',
                claims='Tiny wrapper qualification only; no SpMV latency, clock synchronization, physical hardware or speedup claim.')


def run_session(build, output, width=2, height=2, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    runner=SdkRuntime(str(build),suppress_simfab_trace=True)
    records=[];verdicts=[];primary=None
    params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,
                order=MemcpyOrder.COL_MAJOR,nonblock=False)
    try:
        stage('load');runner.load();stage('run');runner.run()
        for epoch,steps in EPOCHS:
            config,work=inputs(width,height,epoch,steps)
            for name,array in (('run_config',config),('work_input',work)):
                stage('h2d',epoch,name)
                runner.memcpy_h2d(runner.get_id(name),array.ravel(order='F').copy(),
                                  0,0,width,height,array.shape[2],**params)
            stage('launch',epoch,'start');runner.launch('start',nonblock=False)
            raw={}
            for name,(extent,kind) in OUTPUTS.items():
                stage('d2h_begin',epoch,name)
                wire=np.full(width*height*extent,0xa5a5a5a5,dtype=np.uint32)
                if kind=='f4':wire=wire.view(np.float32)
                try:
                    runner.memcpy_d2h(wire,runner.get_id(name),0,0,width,height,extent,**params)
                except BaseException as exc:
                    partial=wire.reshape((height,width,extent),order='F').copy()
                    path=output/f'epoch-{epoch:02d}-{name}-incomplete.npz'
                    with path.open('xb') as f:np.savez_compressed(f,**{name:partial})
                    records.append(dict(epoch=epoch,symbol=name,file=path.name,complete=False,error=repr(exc),
                                        bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                    raise
                actual=wire.reshape((height,width,extent),order='F').copy()
                raw[name]=actual
                path=output/f'epoch-{epoch:02d}-{name}.npz'
                with path.open('xb') as f:np.savez_compressed(f,**{name:actual})
                records.append(dict(epoch=epoch,symbol=name,file=path.name,complete=True,
                                    bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                stage('d2h_end',epoch,name)
            verdict=validate(raw,width,height,epoch,steps)
            write(output/f'epoch-{epoch:02d}-validation.json',verdict)
            verdicts.append(verdict)
    except BaseException as exc:
        primary=exc;raise
    finally:
        stop_error=None
        try:stage('stop');runner.stop()
        except BaseException as exc:stop_error=exc
        write(output/'capture.json',dict(records=records,completed_epochs=verdicts,
              error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            if primary is not None:raise RuntimeError(f'{primary!r}; stop error {stop_error!r}') from primary
            raise stop_error
    return dict(status='PASS_TINY_TIMING_WRAPPER_THREE_EPOCHS',runtime_sessions=1,entrypoint_calls=3,
                width=width,height=height,epochs=verdicts,
                limitation='No full native/custom numerical kernel is imported; resource-composition qualification remains.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--width',type=int,default=2)
    p.add_argument('--height',type=int,default=2);args=p.parse_args();args.output.mkdir()
    result=dict(status='FAIL_TIMING_WRAPPER')
    try:
        config=json.loads((args.build/'out.json').read_text())['params']
        validate_build_params(config,args.width,args.height)
        inputs(args.width,args.height,1,0)
        result=run_session(args.build,args.output,args.width,args.height)
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_TINY_TIMING_WRAPPER_THREE_EPOCHS' else 2


if __name__=='__main__':raise SystemExit(main())
