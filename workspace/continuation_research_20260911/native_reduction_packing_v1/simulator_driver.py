"""One trace-suppressed session for ten prospectively fixed reduction epochs."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

POISON=np.uint32(0xdeadbeef)
HOST_POISON=np.uint32(0xa5a5a5a5)
STATUS='PASS_NATIVE_REDUCTION_PACKING_PROTOCOL_TEN_EPOCHS'
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,
            max_local_nnz_cols=24,max_local_nnz_rows=24,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=24)
SEQUENCE=[(0,'checkpoint_like'),(1,'checkpoint_like'),(2,'checkpoint_like'),
          (1,'association_probe'),(2,'association_probe'),(1,'zero'),(2,'zero'),
          (1,'checkpoint_like'),(2,'checkpoint_like'),(0,'checkpoint_like')]
SPEC={name:(extent,'u4') for name,extent in dict(run_config=2,input_bits=3,output_bits=3,
    input_echo_bits=3,lane_status=12,body_status=8,wrapper_status=12,time_words=6,cumulative_errors=1).items()}
SPEC.update({name:(3,'f4') for name in ('precheck_result','ready_result','done_result')})
SPEC.update({name:(extent,'u4') for name,extent in dict(arithmetic_status=12,
    directional_history=120,owner_arrivals=48,owner_final_state=6).items()})

def require(value,message):
    if not bool(value): raise ValueError(message)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write(path,value):
    with Path(path).open('x',encoding='utf8') as f: json.dump(value,f,indent=2,allow_nan=False)

def stage(name):
    print(json.dumps(dict(host_stage=name,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())),file=sys.stderr,flush=True)

def to_wire(a):
    require(a.shape[:2]==(8,8) and a.ndim==3 and a.dtype in (np.dtype('u4'),np.dtype('f4')),'Wire ABI')
    return a.ravel(order='F').copy()

def from_wire(a,extent):
    return a.reshape((8,8,extent),order='F').copy()

def load_fixture(fixture,arrays,pin):
    require(sha(fixture)==pin,'Frozen fixture manifest')
    meta=json.loads(Path(fixture).read_bytes())
    require(meta['status']=='PASS_OFFLINE_REDUCTION_FIXTURE' and meta['primitive_only'] is True,'Primitive fixture')
    require(Path(arrays).stat().st_size==meta['arrays_bytes'] and sha(arrays)==meta['arrays_sha256'],'Frozen array archive')
    require(meta['call_sequence']==[dict(epoch=i+1,mode=m,case=c) for i,(m,c) in enumerate(SEQUENCE)],'Exact prospective sequence')
    with np.load(arrays,allow_pickle=False) as z: a={name:z[name].copy() for name in z.files}
    require(set(a)==set(meta['arrays']),'Array key set')
    for name,v in a.items():
        spec=meta['arrays'][name]
        require(list(v.shape)==spec['shape'] and v.dtype.str==spec['dtype'] and v.nbytes==spec['raw_bytes'],'Array schema '+name)
    for case in ('checkpoint_like','association_probe','zero'):
        require(a['input_'+case].shape==(8,8,3) and a['input_'+case].dtype==np.dtype('u4'),'Input ABI')
        require(a['expected_'+case].shape==(3,) and a['expected_'+case].dtype==np.dtype('u4'),'Expected ABI')
        require(np.isfinite(a['input_'+case].view('f4')).all(),'Finite input')
    return meta,a

def validate_epoch(raw,inputs,expected,epoch,mode):
    require(set(raw)==set(SPEC),'Complete observation set')
    for name,(extent,kind) in SPEC.items():
        require(raw[name].shape==(8,8,extent) and raw[name].dtype==np.dtype(kind),'Readback ABI '+name)
    require(np.array_equal(raw['input_bits'],inputs) and np.array_equal(raw['input_echo_bits'],inputs),'Preserved inputs/echo')
    config=np.broadcast_to(np.array([epoch,mode],dtype='u4'),(8,8,2))
    require(np.array_equal(raw['run_config'],config),'Config unchanged')
    answer=expected if mode else np.full(3,POISON,dtype='u4')
    require(np.array_equal(raw['output_bits'],np.broadcast_to(answer,(8,8,3))),'Per-PE output or poison')
    calls=3 if mode==1 else 1 if mode==2 else 0
    body=np.array([1,mode,calls,calls,3*int(mode!=0),1,0,1],dtype='u4')
    require(np.array_equal(raw['body_status'],np.broadcast_to(body,(8,8,8))),'Body count/reset/completion')
    lane=np.array([[epoch,mode,int(mode!=0),int(v)] for v in answer],dtype='u4').ravel()
    require(np.array_equal(raw['lane_status'],np.broadcast_to(lane,(8,8,12))),'Lane completions')
    wrapper=np.broadcast_to(np.array([1,epoch,2,0,0,0,1,1,1,mode,epoch,epoch],dtype='u4'),(8,8,12)).copy()
    wrapper[7,7,4:6]=1
    require(np.array_equal(raw['wrapper_status'],wrapper),'Wrapper state')
    require(not np.any(raw['cumulative_errors']),'No sticky errors')
    arithmetic=np.zeros((8,8,12),dtype='u4');arithmetic[:,:,1]=1
    require(np.array_equal(raw['arithmetic_status'],arithmetic),'Native arithmetic remains reset')
    for name in ('directional_history','owner_arrivals','owner_final_state'):
        require(np.all(raw[name]==POISON),'Native SpMV observations remain poisoned '+name)
    for name,terms in [('precheck_result',[epoch,mode,0]),('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:
        want=np.broadcast_to(np.array(terms,dtype='f4'),(8,8,3))
        require(np.array_equal(raw[name].view('u4'),want.view('u4')),'Receipt '+name)
    t=raw['time_words']; require(np.all(t<=65535) and not np.any(t[:7]) and not np.any(t[7,:7]),'Root-only 16-bit timestamp words')
    def stamp(words): return int(words[0]) | (int(words[1])<<16) | (int(words[2])<<32)
    start,end=stamp(t[7,7,:3]),stamp(t[7,7,3:])
    require(0<start<end<2**48,'Causal root interval')
    return dict(epoch=epoch,mode=mode,status='PASS_REDUCTION_PROTOCOL_EPOCH',cycles=end-start,
                start=start,end=end,source_SUM_calls=calls,output_bits=answer.tolist(),
                metric='Instrumented same-root READY release to DONE gather; wrapper not subtracted')

def run_session(build,a,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else: SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    output=Path(output); rawroot=output/'raw';rawroot.mkdir()
    records=[];epochs=[];operations=[];previous={};primary=None;runner=None
    def params():
        return dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
    def upload(name,value):
        require(name in ('run_config','input_bits','output_bits'),'Scoped host upload')
        operation=dict(operation='h2d',symbol=name,status='started');operations.append(operation)
        runner.memcpy_h2d(runner.get_id(name),to_wire(value),0,0,8,8,value.shape[2],**params())
        operation['status']='completed'
    def save(label,values,complete):
        p=rawroot/(label+'.npz')
        with p.open('xb') as f: np.savez_compressed(f,**values)
        records.append(dict(label=label,file='raw/'+p.name,complete=complete,bytes=p.stat().st_size,sha256=sha(p)))
    def read(name):
        extent,kind=SPEC[name]
        operation=dict(operation='d2h',symbol=name,status='started');operations.append(operation)
        wire=np.full(64*extent,POISON,dtype='u4')
        if kind=='f4': wire=wire.view('f4')
        try: runner.memcpy_d2h(wire,runner.get_id(name),0,0,8,8,extent,**params())
        except BaseException:
            save('partial-'+str(len(records))+'-'+name,{name:from_wire(wire,extent)},False)
            raise
        operation['status']='completed'
        return from_wire(wire,extent)
    try:
        stage('constructor');runner=SdkRuntime(str(build),suppress_simfab_trace=True)
        stage('load');runner.load();stage('run');runner.run()
        for epoch,(mode,case) in enumerate(SEQUENCE,1):
            label=f'epoch-{epoch:02d}';stage(label)
            inputs=a['input_'+case];cfg=np.broadcast_to(np.array([epoch,mode],dtype='u4'),(8,8,2)).copy()
            upload('run_config',cfg);upload('input_bits',inputs);upload('output_bits',np.full((8,8,3),HOST_POISON,dtype='u4'))
            before={name:read(name) for name in ('run_config','input_bits','output_bits')}
            save(label+'-before',before,True)
            require(np.array_equal(before['run_config'],cfg) and np.array_equal(before['input_bits'],inputs),'Prelaunch echoes')
            require(np.all(before['output_bits']==HOST_POISON),'Prelaunch output poison')
            operation=dict(operation='launch',symbol='start',epoch=epoch,status='started');operations.append(operation)
            runner.launch('start',nonblock=False);operation['status']='completed'
            raw={}
            try:
                for name in SPEC: raw[name]=read(name)
            except BaseException:
                save(label+'-partial-completed-fields',raw,False);raise
            save(label,raw,True)
            verdict=validate_epoch(raw,inputs,a['expected_'+case],epoch,mode);verdict['case']=case
            if mode:
                if case in previous: require(np.array_equal(raw['output_bits'],previous[case]),'Scalar/packed/repeated output identity')
                previous[case]=raw['output_bits'].copy()
            write(output/(label+'-validation.json'),verdict);epochs.append(verdict)
    except BaseException as exc:
        primary=exc;raise
    finally:
        stop_error=None
        if runner is not None:
            try: stage('stop');runner.stop()
            except BaseException as exc: stop_error=exc
        write(output/'capture.json',dict(records=records,epochs=epochs,operations=operations,
              error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None: raise RuntimeError(f'Primary:{primary!r}; stop:{stop_error!r}')
    return dict(status=STATUS,entrypoint_calls=10,scalar_mode_calls=4,packed_mode_calls=4,
        wrapper_mode_calls=2,output_scalars=1536,epochs=epochs,independent_saved_replay_required=True,
        scope='Reduction primitive only; no complete checkpoint, SpMV, solver, fullwater or hardware timing claim')

def main():
    parser=argparse.ArgumentParser()
    for name in ('build','fixture','arrays','output'): parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--fixture-sha256',required=True);args=parser.parse_args();args.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_NATIVE_REDUCTION_PACKING_PROTOCOL')
    try:
        _,a=load_fixture(args.fixture,args.arrays,args.fixture_sha256)
        require(json.loads((args.build/'out.json').read_bytes())['params']=={k:str(v) for k,v in PARAMS.items()},'Exact compiled params')
        result=run_session(args.build,a,args.output)
    except BaseException as exc: result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']==STATUS else 2

if __name__=='__main__': raise SystemExit(main())
