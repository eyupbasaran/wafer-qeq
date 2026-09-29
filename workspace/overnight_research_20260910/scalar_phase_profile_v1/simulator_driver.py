"""Six scalar custom epochs with resident timing and complete correctness checks.

No compiler or hardware endpoint. Inputs and immutable matrix/schedule fields
are echoed outside timing; each epoch retains every validation/timestamp word.
"""
import argparse,datetime,hashlib,json,sys,platform
from importlib import metadata as import_metadata
from pathlib import Path
from fractions import Fraction
import numpy as np

MANIFEST_SHA='70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8'
ARRAYS_SHA='7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418'
SEQUENCE=((1,0,'s'),(2,1,'s'),(3,1,'t'),(4,1,'s'),(5,1,'t'),(6,0,'s'))
PARAMS=dict(width=8,height=8,K_MAX=180,H_MAX=102,
            SEND_GROUP_MAX=40,SEND_ENTRY_MAX=75,RECV_GROUP_MAX=40)
PROFILE_SPEC={'root_phase_time_words':(45,'u4'),'arithmetic_time_words':(12,'u4'),
              'profile_status':(3,'u4')}
CONTROL_CYCLES=(7621,164859,161770,161770,161770,7621)
CONTROL_PACKAGE='d82cb85a89680bba51d44dc53e97b84bc7ad19ab28fa874f23feabe5b1e32b0b'

def require(ok,msg):
    if not bool(ok):raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,data):
    with Path(p).open('x') as f:json.dump(data,f,indent=2,allow_nan=False)
def stage(label,field=None):
    print(json.dumps(dict(host_stage=label,field=field,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          scope='Host orchestration marker only')),file=sys.stderr,flush=True)
def bits_equal(a,b):
    return a.shape==b.shape and a.dtype==b.dtype and np.array_equal(a.view('u4'),b.view('u4'))
def dyadic(n,e):return Fraction(int(n)<<int(e)) if e>=0 else Fraction(int(n),1<<-int(e))

def load_fixture(manifest,path):
    require(sha(manifest)==MANIFEST_SHA,'Frozen manifest')
    meta=json.loads(Path(manifest).read_bytes())
    require(meta['status']=='PASS_OFFLINE_SCALAR_FIXTURE','Fixture status')
    require(meta['arrays_sha256']==ARRAYS_SHA and sha(path)==ARRAYS_SHA and Path(path).stat().st_size==meta['arrays_bytes'],'Frozen arrays')
    require(meta['geometry']==dict(width=8,height=8,rows=192,rows_per_pe=3,phases=12),'Geometry')
    require(meta['sequence']==[dict(epoch=e,mode=m,input=l) for e,m,l in SEQUENCE],'Fixed sequence')
    with np.load(path,allow_pickle=False) as z:
        require(set(z.files)==set(meta['arrays']),'Array inventory')
        a={k:z[k].copy() for k in z.files}
    for k,v in a.items():
        s=meta['arrays'][k]
        require(list(v.shape)==s['shape'] and v.dtype.str==s['dtype'] and v.nbytes==s['raw_bytes'],'Array ABI:'+k)
    for k,n in meta['h2d_extents'].items():
        if k in ('run_config','owned_bits'):continue
        require(a['input_'+k].shape==(8,8,n) and a['input_'+k].dtype==np.dtype('u4'),'H2D ABI:'+k)
    return meta,a

def numerical(values,a,label):
    require(values.shape==(8,8,3) and values.dtype==np.dtype('f4'),'Numerical ABI')
    require(np.isfinite(values).all(),'Nonfinite arithmetic')
    words=values.view('u4')
    require(not np.any(((words&0x7f800000)==0)&((words&0x7fffff)!=0)),'Subnormal output outside contract')
    rhs=0 if label=='s' else 1;failed=[];max_ratio=0.;max_error=0.
    for row,value in enumerate(values.ravel()):
        e=int(a['product_grid_exponents'][row,rhs])
        exact=dyadic(int(a['exact_sum_numerators'][row,rhs]),e)
        scale=dyadic(int(a['abs_sum_numerators'][row,rhs]),e)
        k=int(a['gamma_depth'][row]);bound=Fraction(k,2**24-k)*scale
        error=abs(Fraction(float(value))-exact)
        if error>bound:failed.append(row)
        max_error=max(max_error,float(error))
        if bound:max_ratio=max(max_ratio,float(error/bound))
    require(not failed,'Exact dyadic numerical bound failed:'+str(failed))
    return dict(scalars=192,max_absolute_error=max_error,max_error_over_bound=max_ratio,
                bound='gamma_max(34,2*row_nnz+1) times exact absolute product sum')

def timestamp(words):
    require(words.shape==(3,) and words.dtype==np.dtype('u4') and np.all(words<=65535),'Timestamp words')
    return int(words[0]) | int(words[1])<<16 | int(words[2])<<32

def validate(raw,meta,a,epoch,mode,label):
    require(set(raw)==set(meta['d2h_spec']),'Complete raw inventory')
    pre=f'epoch_{epoch:02d}_'
    for k,(n,dtype) in meta['d2h_spec'].items():
        require(raw[k].shape==(8,8,n) and raw[k].dtype==np.dtype(dtype),'Readback ABI:'+k)
        if k=='time_words' or (k=='kernel_output' and mode):continue
        require(bits_equal(raw[k],a[pre+k]),'State/bit check:'+k)
    numerical_result=numerical(raw['kernel_output'],a,label) if mode else None
    t=raw['time_words'];require(not np.any(t[:7]) and not np.any(t[7,:7]),'Nonroot timestamps')
    t0,t1=timestamp(t[7,7,:3]),timestamp(t[7,7,3:])
    require(0<t0<t1<2**48,'Positive same-clock interval, no wrap')
    reference=a[pre+'kernel_output']
    return dict(epoch=epoch,mode=mode,input=label,status='PASS_SCALAR_CUSTOM_EPOCH',
        numerical=numerical_result,split_reference_bit_differences=int(np.count_nonzero(raw['kernel_output'].view('u4')!=reference.view('u4'))),
        reference_pe=dict(x=7,y=7),start=t0,end=t1,cycles=t1-t0,
        metric='Simulator reference-PE release-to-completion-gather cycles',
        scope='Includes release, per-call reset, all-PE initialization barrier, scalar kernel/protocol when mode1, completion gather; excludes precheck/ready gather, final acknowledgment and host transfers. No-op is reset plus initialization barrier, not subtractable exact overhead.')

def validate_profile(raw,profile,epoch,mode,verdict):
    require(set(profile)==set(PROFILE_SPEC),'Complete profile inventory')
    for key,(n,dtype) in PROFILE_SPEC.items():
        require(profile[key].shape==(8,8,n) and profile[key].dtype==np.dtype(dtype),'Profile ABI:'+key)
    status=np.zeros((8,8,3),dtype='u4')
    status[7,7,0]=0x7fff if mode else 0x4003
    status[...,1]=15 if mode else 0
    require(bits_equal(profile['profile_status'],status),'Profile event masks/errors')
    phase=profile['root_phase_time_words']
    require(not np.any(phase[:7]) and not np.any(phase[7,:7]),'Nonroot phase words')
    active=list(range(15)) if mode else [0,1,14]
    values={index:timestamp(phase[7,7,3*index:3*index+3]) for index in active}
    for index in set(range(15))-set(active):require(not np.any(phase[7,7,3*index:3*index+3]),'Inactive phase words')
    require(all(0<values[left]<values[right]<2**48 for left,right in zip(active,active[1:])),'Phase clock ordering')
    require(values[0]==timestamp(raw['time_words'][7,7,:3]) and values[14]==timestamp(raw['time_words'][7,7,3:]),'Phase endpoints equal wrapper endpoints')
    windows=[dict(begin_index=left,end_index=right,cycles=values[right]-values[left]) for left,right in zip(active,active[1:])]
    require(sum(item['cycles'] for item in windows)==verdict['cycles'],'Phase windows telescope')
    arithmetic=profile['arithmetic_time_words'];per_pe=[]
    if not mode:require(not np.any(arithmetic),'Reset-only arithmetic residue')
    else:
        for y in range(8):
            for x in range(8):
                endpoints=[timestamp(arithmetic[y,x,3*i:3*i+3]) for i in range(4)]
                require(0<endpoints[0]<endpoints[1]<endpoints[2]<endpoints[3]<2**48,'Local arithmetic clock ordering')
                if (x,y)==(7,7):
                    require(values[1]<endpoints[0]<endpoints[1]<values[2],'Root local arithmetic source-order window')
                    require(values[12]<endpoints[2]<endpoints[3]<values[13],'Root remote arithmetic source-order window')
                per_pe.append(dict(x=x,y=y,local_cycles=endpoints[1]-endpoints[0],remote_cycles=endpoints[3]-endpoints[2]))
    summaries={}
    for field in ('local_cycles','remote_cycles'):
        if per_pe:
            values_here=[item[field] for item in per_pe]
            summaries[field]=dict(minimum=min(values_here),median=float(np.median(values_here)),maximum=max(values_here))
    control=CONTROL_CYCLES[epoch-1]
    return dict(status='PASS_PHASE_PROFILE',root_endpoints=values,root_windows=windows,
        arithmetic_per_pe=per_pe,arithmetic_summary=summaries,control_cycles=control,
        instrumented_cycles=verdict['cycles'],difference_cycles=verdict['cycles']-control,
        relative_difference=(verdict['cycles']-control)/control,control_package_sha256=CONTROL_PACKAGE,
        interpretation='Adjacent root windows partition only the instrumented total. Local duration distributions are separate observations; do not subtract maxima or reset-only time to infer pure communication or arithmetic critical-path percentages.')

def run_session(build,meta,a,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    records=[];ops=[];epochs=[];primary=None;(output/'raw').mkdir()
    stage('constructor_begin');runner=SdkRuntime(str(build),suppress_simfab_trace=True);stage('constructor_end')
    kwargs=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
    def save(label,k,v,complete=True):
        path=output/'raw'/(label+'.npz')
        with path.open('xb') as f:np.savez_compressed(f,**{k:v})
        records.append(dict(label=label,symbol=k,file='raw/'+path.name,complete=complete,
                            bytes=path.stat().st_size,sha256=sha(path),shape=list(v.shape),dtype=v.dtype.str))
    def upload(k,v):
        require(v.ndim==3 and v.shape[:2]==(8,8) and v.dtype==np.dtype('u4'),'Upload ABI')
        stage('h2d_begin',k);ops.append(dict(operation='h2d',symbol=k,status='started'))
        runner.memcpy_h2d(runner.get_id(k),v.ravel(order='F').copy(),0,0,8,8,v.shape[2],**kwargs)
        ops[-1]['status']='completed';stage('h2d_end',k)
    def download(label,k,n,dtype):
        stage('d2h_begin',label);ops.append(dict(operation='d2h',symbol=k,label=label,status='started'))
        wire=np.full(64*n,0xa5a5a5a5,dtype='u4')
        if dtype=='f4':wire=wire.view('f4')
        try:runner.memcpy_d2h(wire,runner.get_id(k),0,0,8,8,n,**kwargs)
        except BaseException:
            save(label+'-partial',k,wire.reshape(8,8,n,order='F').copy(),False);raise
        v=wire.reshape(8,8,n,order='F').copy();save(label,k,v)
        ops[-1]['status']='completed';stage('d2h_end',label);return v
    static={k:n for k,n in meta['h2d_extents'].items() if k not in ('run_config','owned_bits')}
    try:
        stage('load_begin');runner.load();stage('load_end');stage('run_begin');runner.run();stage('run_end')
        for k in static:upload(k,a['input_'+k])
        for k,n in static.items():require(bits_equal(download('initial-'+k,k,n,'u4'),a['input_'+k]),'Initial echo:'+k)
        for epoch,mode,label in SEQUENCE:
            pre=f'epoch-{epoch:02d}';dynamic={'owned_bits':a['input_owned_'+label],'run_config':a[f'epoch_{epoch:02d}_run_config']}
            for k,v in dynamic.items():upload(k,v)
            for k,v in dynamic.items():require(bits_equal(download(pre+'-'+k+'-before',k,v.shape[2],'u4'),v),'Precall input:'+k)
            stage('entrypoint_begin','start');ops.append(dict(operation='launch',symbol='start',epoch=epoch,status='started'))
            runner.launch('start',nonblock=False);ops[-1]['status']='completed';stage('entrypoint_end','start')
            raw={k:download(pre+'-'+k,k,n,dtype) for k,(n,dtype) in meta['d2h_spec'].items()}
            profile={k:download(pre+'-'+k,k,n,dtype) for k,(n,dtype) in PROFILE_SPEC.items()}
            verdict=validate(raw,meta,a,epoch,mode,label)
            require(verdict['split_reference_bit_differences']==0,'Instrumented output differs from preserved bit-identical control')
            verdict['profile']=validate_profile(raw,profile,epoch,mode,verdict)
            write(output/(pre+'-validation.json'),verdict);epochs.append(verdict)
            for k,v in dynamic.items():require(bits_equal(download(pre+'-'+k+'-after',k,v.shape[2],'u4'),v),'Postcall input:'+k)
        for k,n in static.items():require(bits_equal(download('final-'+k,k,n,'u4'),a['input_'+k]),'Final echo:'+k)
    except BaseException as exc:primary=exc;raise
    finally:
        stop_error=None
        try:stage('stop_begin');runner.stop();stage('stop_end')
        except BaseException as exc:stop_error=exc
        write(output/'capture.json',dict(records=records,operations=ops,epochs=epochs,
              error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            if primary is not None:raise RuntimeError(f'{primary!r}; stop error {stop_error!r}') from primary
            raise stop_error
    return dict(status='PASS_SCALAR_PHASE_PROFILE_SIX_EPOCHS',entrypoint_calls=6,numerical_calls=4,output_scalars=768,
                raw_record_count=len(records),epochs=epochs,scope='One exact192-row slice; no SDK speedup, complete solver, fullwater or physical-device claim')

def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--arrays',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    result=dict(status='FAIL_SCALAR_CUSTOM_TIMING')
    try:
        versions={}
        for name in ('numpy','scipy','typing_extensions'):
            try:versions[name]=import_metadata.version(name)
            except import_metadata.PackageNotFoundError:versions[name]=None
        write(args.output/'runtime-environment.json',dict(python=sys.version,python_version_info=list(sys.version_info[:3]),
              machine=platform.machine(),libc=list(platform.libc_ver()),packages=versions))
        meta,a=load_fixture(args.fixture,args.arrays)
        params=json.loads((args.build/'out.json').read_text())['params']
        require(params=={k:str(v) for k,v in PARAMS.items()},'Exact compiled parameters')
        result=run_session(args.build,meta,a,args.output)
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_SCALAR_PHASE_PROFILE_SIX_EPOCHS' else 2

if __name__=='__main__':raise SystemExit(main())
