"""One native192 session; matched ordinary/Neumaier modes, ten fixed calls.

Host exact-product errors are descriptive. Arithmetic qualification additionally
requires the independent saved stage replay; no inherited gamma34 acceptance.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
BASE_SHA='5bea3c5262504c5461d9a081cb3e0fc30b5e3e6262300b85ca40270ea34de921'
assert hashlib.sha256((HERE/'base_driver.py').read_bytes()).hexdigest()==BASE_SHA
import base_driver as base

require=base.require
sha=base.sha
write_json=base.write_json
stage=base.stage
MATRIX=base.MATRIX
PARAMS=base.PARAMS
POISON=np.uint32(0xdeadbeef)
LABELS=('s','t','q')
SEQUENCE=((1,0,0,'s'),(2,1,0,'s'),(3,1,1,'s'),(4,1,0,'t'),
          (5,1,1,'t'),(6,1,0,'q'),(7,1,1,'q'),(8,1,0,'q'),
          (9,1,1,'q'),(10,0,0,'s'))
OBS={'arithmetic_status':(12,'u4'),'directional_history':(120,'u4'),
     'owner_arrivals':(48,'u4'),'owner_final_state':(6,'u4')}
SPEC=dict(base.TIMING_SPEC,**OBS)

def load_fixture(manifest_path,arrays_path,digest):
    require(sha(manifest_path)==digest,'Frozen new fixture manifest')
    meta=json.loads(Path(manifest_path).read_text())
    require(sha(arrays_path)==meta['arrays_sha256'] and
            Path(arrays_path).stat().st_size==meta['arrays_bytes'],'Fixture archive identity')
    with np.load(arrays_path,allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
    require(set(a)==set(meta['arrays']),'Exact fixture keys')
    for name,v in a.items():
        spec=meta['arrays'][name]
        require(list(v.shape)==spec['shape'] and v.dtype.str==spec['dtype'] and
                v.nbytes==spec['raw_bytes'],'Fixture schema '+name)
    require(meta['source_nnz']==7180 and meta['source_matrix_sha256']==base.SOURCE_SHA,'Preserved matrix')
    for name,(extent,kind) in MATRIX.items():
        require(a['input_'+name].shape==(8,8,extent) and a['input_'+name].dtype==np.dtype(kind),'Matrix ABI '+name)
    require(a['global_rhs_bits'].shape==(192,3) and a['global_rhs_bits'].dtype==np.dtype('u4'),'Three frozen inputs')
    for label in LABELS:
        require(a['input_x_'+label].shape==(8,8,3) and a['input_x_'+label].dtype==np.dtype('f4'),'Native input ABI')
        row=row_input(a,label)
        require(np.array_equal(row.transpose(1,0,2),a['input_x_'+label].view('u4')),'Exact row-owned transpose '+label)
    for name in ('exact_sum_numerators','abs_sum_numerators','product_grid_exponents'):
        require(a[name].shape==(192,3),'Exact reference ABI '+name)
    require(np.all(a['product_grid_exponents']>=-126),'No subnormal product common grid')
    return meta,a

def row_input(a,label):
    require(label in LABELS,'Frozen input label')
    ids=a['native_y_global_ids']
    require(ids.shape==(8,8,3) and ids.dtype==np.dtype('i4'),'Row owner map')
    require(np.array_equal(ids.ravel(),np.arange(192)),'Canonical row owners')
    bits=a['global_rhs_bits'][ids,LABELS.index(label)].copy()
    require(np.isfinite(bits.view('f4')).all(),'Finite input bits')
    return bits

def accuracy(raw,a,label):
    require(raw.shape==(8,8,3) and raw.dtype==np.dtype('f4') and np.isfinite(raw).all(),'Finite output ABI')
    values=raw.ravel();j=LABELS.index(label);errors=[];scales=[]
    for r in range(192):
        exp=int(a['product_grid_exponents'][r,j])
        target=base.dyadic(int(a['exact_sum_numerators'][r,j]),exp)
        scale=base.dyadic(int(a['abs_sum_numerators'][r,j]),exp)
        errors.append(abs(Fraction.from_float(float(values[r]))-target));scales.append(scale)
    return dict(max_absolute_error=max(map(float,errors)),
        max_error_over_abs_product_sum=max(float(e/s) if s else 0. for e,s in zip(errors,scales)),
        nonzero_errors=sum(bool(e) for e in errors),scalars=192,
        rule='Descriptive exact dyadic Hx error; no gamma34 or QEq acceptance claimed')

def validate_epoch(raw,a,epoch,work,arithmetic,label):
    require(set(raw)==set(SPEC),'Full observation inventory')
    root=np.zeros((8,8),dtype='u4');root[7,7]=1
    s=np.zeros((8,8,12),dtype='u4');s[:,:,0]=1;s[:,:,1]=epoch;s[:,:,2]=2
    s[:,:,4]=root;s[:,:,5]=root;s[:,:,6:9]=1;s[:,:,9]=work;s[:,:,10:12]=epoch
    expected={'wrapper_status':s,'cumulative_errors':np.zeros((8,8,1),dtype='u4'),
        'body_status':np.broadcast_to(np.array([1,work,work,work],dtype='u4'),(8,8,4)).copy()}
    for name,value in [('precheck_result',[epoch,work+2*arithmetic,0]),
                       ('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0]),
                       ('transpose_init_result',[64,64*epoch,0])]:
        expected[name]=np.broadcast_to(np.array(value,dtype='f4'),(8,8,3)).copy()
    expected['x_tx_buf']=a['input_x_'+label] if work else np.full((8,8,3),base.NATIVE_POISON,dtype='f4')
    expected['transpose_phase_results']=np.broadcast_to(np.array([28,28,0,28,28,0] if work else [0]*6,dtype='f4'),(8,8,6)).copy()
    trans=np.zeros((8,8,12),dtype='u4');received=np.full((8,8,4),POISON,dtype='u4')
    for y in range(8):
        for x in range(8):
            if not work:trans[y,x]=[epoch,0,1,0,0,0,0,0,0,0,0,0]
            elif x==y:trans[y,x]=[epoch,1,1,2,0,0,1,0,3,0,0,1]
            else:
                trans[y,x]=[epoch,1,1,2,1,1,0,1,3,2,0,1]
                received[y,x,0]=(epoch<<16)|(y+8*x)
                received[y,x,1:]=a['input_x_'+label][y,x].view('u4')
    expected['transpose_status']=trans;expected['transpose_received']=received
    if not work:
        expected['y_local_buf']=np.full((8,8,3),base.NATIVE_POISON,dtype='f4')
        for name,(extent,_) in OBS.items():expected[name]=np.full((8,8,extent),POISON,dtype='u4')
        expected['arithmetic_status']=np.zeros((8,8,12),dtype='u4');expected['arithmetic_status'][:,:,1]=1
    for name,(extent,kind) in SPEC.items():
        v=raw[name];require(v.shape==(8,8,extent) and v.dtype==np.dtype(kind),'Readback ABI '+name)
        if name in expected:require(np.array_equal(v.view('u4'),expected[name].view('u4')),'State/echo '+name)
    if work:
        z=raw['arithmetic_status']
        for field,val in [(0,arithmetic),(1,1),(2,1),(7,1),(9,0),(10,1),(11,0)]:
            require(np.all(z[:,:,field]==val),'Arithmetic status '+str(field))
        require(np.array_equal(z[:,:,3]+z[:,:,4],a['input_local_nnz'][:,:,0]),'All products executed')
        require(np.array_equal(z[:,:,5],a['input_local_nnz_rows'][:,:,0]),'Every local row merged')
        require(np.all(z[:,:,6]<=24) and np.all((z[:,:,8]==1)|(z[:,:,8]==2)),'Owner log bound and direction')
    t=raw['time_words'];require(not np.any(t[:7]) and not np.any(t[7,:7]),'Root-only clocks')
    start,end=base.timestamp(t[7,7,:3]),base.timestamp(t[7,7,3:])
    require(0<start<end<2**48,'Causal same-root interval')
    return dict(epoch=epoch,work=work,arithmetic=arithmetic,input=label,
        status='PASS_NATIVE_COMPENSATED_PROTOCOL_EPOCH',cycles=end-start,start=start,end=end,
        accuracy=accuracy(raw['y_local_buf'],a,label) if work else None,
        independent_stage_replay_required=True,
        metric='Instrumented simulator root READY release to DONE gather; includes transpose and observations')

def run_session(build,a,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    rawroot=output/'raw';rawroot.mkdir();records=[];calls=[];events=[];previous={};primary=None
    runner=SdkRuntime(str(build),suppress_simfab_trace=True)
    def save(label,name,v,complete=True):
        p=rawroot/(label+'.npz')
        with p.open('xb') as f:np.savez_compressed(f,**{name:v})
        records.append(dict(label=label,file='raw/'+p.name,symbol=name,complete=complete,
            bytes=p.stat().st_size,sha256=sha(p),shape=list(v.shape),dtype=v.dtype.str))
    def params(kind):return dict(streaming=False,data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT,
            order=MemcpyOrder.COL_MAJOR,nonblock=False)
    def upload(name,v,kind):
        require(name in MATRIX or name in ('y_local_buf','run_config','row_input_bits'),'Scoped upload')
        require((name in ('run_config','row_input_bits'))==(kind=='u4'),'Exact32 upload scope')
        stage('h2d_begin',name);events.append(dict(operation='h2d',symbol=name,status='started'))
        runner.memcpy_h2d(runner.get_id(name),base.to_wire(v,full_u32=kind=='u4'),0,0,8,8,v.shape[2],**params(kind))
        events[-1]['status']='completed';stage('h2d_end',name)
    def download(label,name,extent,kind):
        stage('d2h_begin',label);events.append(dict(operation='d2h',symbol=name,label=label,status='started'))
        wire=np.full(64*extent,0xffffffff,dtype='u4')
        if kind=='f4':wire=wire.view('f4')
        try:runner.memcpy_d2h(wire,runner.get_id(name),0,0,8,8,extent,**params(kind))
        except BaseException:
            save(label+'-partial',name,base.from_wire(wire,extent),False);raise
        v=base.from_wire(wire,extent);save(label,name,v)
        events[-1]['status']='completed';stage('d2h_end',label);return v
    try:
        stage('load_begin');runner.load();stage('load_end')
        stage('run_begin');runner.run();stage('run_end')
        for name,(_,kind) in MATRIX.items():upload(name,a['input_'+name],kind)
        for name in base.ECHO_ORDER:
            extent,kind=MATRIX[name]
            require(base.echo_matches(download('initial-'+name,name,extent,kind),a['input_'+name]),'Initial matrix echo '+name)
        sentinel=np.full((8,8,3),base.NATIVE_POISON,dtype='f4');upload('y_local_buf',sentinel,'f4')
        require(base.echo_matches(download('initial-y','y_local_buf',3,'f4'),sentinel),'Initial sentinel')
        for epoch,work,arithmetic,label in SEQUENCE:
            prefix=f'epoch-{epoch:02d}';bits=row_input(a,label)
            cfg=np.broadcast_to(np.array([epoch,work,arithmetic],dtype='u4'),(8,8,3)).copy()
            upload('run_config',cfg,'u4');upload('row_input_bits',bits,'u4')
            require(base.echo_matches(download(prefix+'-config-before','run_config',3,'u4'),cfg),'Config before')
            require(base.echo_matches(download(prefix+'-input-before','row_input_bits',3,'u4'),bits),'Input before')
            stage('entrypoint_begin','start');events.append(dict(operation='launch',symbol='start',status='started'))
            runner.launch('start',nonblock=False);events[-1]['status']='completed';stage('entrypoint_end','start')
            raw={name:download(prefix+'-'+name,name,extent,kind) for name,(extent,kind) in SPEC.items()}
            verdict=validate_epoch(raw,a,epoch,work,arithmetic,label)
            if work:
                key=(label,arithmetic);current=raw['y_local_buf'].view('u4')
                if key in previous:require(np.array_equal(current,previous[key]),'Repeated output bits')
                else:previous[key]=current.copy()
            write_json(output/(prefix+'-validation.json'),verdict);calls.append(verdict)
            require(base.echo_matches(download(prefix+'-input-after','row_input_bits',3,'u4'),bits),'Input unchanged')
            require(base.echo_matches(download(prefix+'-config-after','run_config',3,'u4'),cfg),'Config unchanged')
        for name,(extent,kind) in MATRIX.items():
            require(base.echo_matches(download('final-'+name,name,extent,kind),a['input_'+name]),'Final matrix echo '+name)
    except BaseException as exc:primary=exc;raise
    finally:
        stop_error=None
        try:stage('stop_begin');runner.stop();stage('stop_end')
        except BaseException as exc:stop_error=exc
        write_json(output/'capture.json',dict(records=records,calls=calls,operations=events,
            error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:raise RuntimeError(f'Primary:{primary!r}; stop:{stop_error!r}')
    return dict(status='PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS',epochs=calls,
        raw_record_count=len(records),entrypoint_calls=10,scalar_calls=8,output_scalars=1536,
        independent_stage_replay_required=True,no_solver_quality_or_speedup_claim=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--fixture',type=Path,required=True);p.add_argument('--arrays',type=Path,required=True)
    p.add_argument('--fixture-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir();result={'status':'FAIL_NATIVE_COMPENSATED_PROTOCOL'}
    try:
        _,a=load_fixture(args.fixture,args.arrays,args.fixture_sha256)
        params=json.loads((args.build/'out.json').read_text())['params']
        require(params=={k:str(v) for k,v in PARAMS.items()},'Compiled parameter echo')
        result=run_session(args.build,a,args.output)
    except BaseException as exc:result['error']=repr(exc)
    write_json(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS' else 2

if __name__=='__main__':raise SystemExit(main())
