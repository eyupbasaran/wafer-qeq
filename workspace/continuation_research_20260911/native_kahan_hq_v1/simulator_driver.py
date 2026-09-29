"""One SDK session, six ordered-Hq calls; no remote arithmetic oracle.

The local independent auditor authenticates and compares saved prefix/output bits.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

STATUS='PASS_NATIVE_KAHAN_HQ_PROTOCOL_SIX_CALLS'
SEQUENCE=('s','t','q','s','t','q')
HOST_POISON=np.uint32(0xa5a5a5a5)
DEVICE_POISON=np.uint32(0xdeadbeef)
SOURCE_ARRAYS_SHA='9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,
            max_local_nnz_cols=24,max_local_nnz_rows=24,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=24)
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
SPEC={'run_config':(1,'u4'),'row_input_bits':(3,'u4'),'x_tx_buf':(3,'f4'),
      'q_column_bits':(24,'u4'),'prefix_bits':(48,'u4'),'output_bits':(3,'u4'),
      'native_status':(24,'u4'),'body_status':(4,'u4'),'wrapper_status':(12,'u4'),
      'time_words':(6,'u4'),'cumulative_errors':(1,'u4'),
      'precheck_result':(3,'f4'),'ready_result':(3,'f4'),'done_result':(3,'f4'),
      'transpose_status':(12,'u4'),'transpose_init_result':(3,'f4'),
      'transpose_phase_results':(6,'f4'),'transpose_received':(4,'u4'),
      'q_ready_result':(3,'f4'),'carry_rx_bits':(49,'u4'),'return_rx_bits':(25,'u4'),
      'q_ready_time_words':(3,'u4'),'q_ready_clock_status':(1,'u4')}
POISON_FIELDS=('output_bits','prefix_bits','q_column_bits','native_status','carry_rx_bits','return_rx_bits')
BEFORE=('run_config','row_input_bits')+POISON_FIELDS

def require(ok,message):
    if not bool(ok):raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def check_params(params):
    require(type(params) is dict and set(params)==set(PARAMS),'Exact compiled parameter keys')
    for name,value in params.items():
        require(type(value) in (int,str) and str(value)==str(PARAMS[name]),'Compiled parameter '+name)

def write(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)

def stage(name,field=None):
    print(json.dumps(dict(host_stage=name,field=field,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                         scope='Host orchestration only, not device timing')),file=sys.stderr,flush=True)

def to_wire(a):
    require(a.ndim==3 and a.shape[:2]==(8,8),'Wire geometry')
    require(a.dtype in (np.dtype('u2'),np.dtype('u4'),np.dtype('f4')),'Wire type')
    if a.dtype==np.dtype('u2'):a=a.astype('u4')
    return a.ravel(order='F').copy()

def from_wire(a,extent):return a.reshape((8,8,extent),order='F').copy()

def equal(actual,expected):
    if actual.shape!=expected.shape:return False
    if expected.dtype==np.dtype('u2'):
        return actual.dtype==np.dtype('u4') and np.array_equal(actual&np.uint32(65535),expected.astype('u4'))
    return actual.dtype==expected.dtype and actual.tobytes()==expected.tobytes()

def load_fixture(root):
    root=Path(root);meta=json.loads((root/'manifest.json').read_bytes())
    require(meta['schema']=='native192-canonical-kahan-input-v1' and meta['status']=='PASS_PINNED_INPUT_REPACK','Input qualification')
    require(meta['source_pins']['arrays.npz']==meta['source_arrays_sha256']==SOURCE_ARRAYS_SHA,'Original input identity')
    require(meta['call_sequence']==list(SEQUENCE) and meta['input_labels']==['s','t','q'],'Fixed calls')
    require(meta['geometry']==dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24),'Geometry')
    require(meta['capacities']==dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24),'Capacities')
    p=root/'arrays.npz';require(sha(p)==meta['arrays_sha256'] and p.stat().st_size==meta['arrays_bytes'],'Input archive identity')
    with np.load(p,allow_pickle=False) as z:
        require(set(z.files)=={'input_'+n for n in MATRIX}|{'global_rhs_bits'},'Input-only archive closure')
        a={n:z[n].copy() for n in z.files}
    require(set(a)==set(meta['arrays'])==set(meta['included_array_names']) and len(meta['included_array_names'])==10,'Declared archive closure')
    for n,v in a.items():
        s=meta['arrays'][n];require(list(v.shape)==s['shape'] and v.dtype.str==s['dtype'] and v.nbytes==s['raw_bytes'],'Declared schema '+n)
    for n,(extent,kind) in MATRIX.items():require(a['input_'+n].shape==(8,8,extent) and a['input_'+n].dtype==np.dtype(kind),'Fixed matrix ABI '+n)
    v=a['global_rhs_bits'];require(v.shape==(192,3) and v.dtype==np.dtype('u4') and np.isfinite(v.view('f4')).all(),'Finite fixed vectors')
    return meta,a

def vector_fields(a,label):
    v=a['global_rhs_bits'][:,('s','t','q').index(label)]
    row=v.reshape(8,8,3).copy();native=row.transpose(1,0,2).copy()
    column=np.empty((8,8,24),dtype='u4')
    for x in range(8):column[:,x,:]=v[24*x:24*x+24]
    return row,native,column

def validate_epoch(raw,a,epoch,label):
    require(set(raw)==set(SPEC),'Complete observations')
    for n,(extent,kind) in SPEC.items():require(raw[n].shape==(8,8,extent) and raw[n].dtype==np.dtype(kind),'Observation ABI '+n)
    row,native,column=vector_fields(a,label)
    expected={'run_config':np.full((8,8,1),epoch,dtype='u4'),'row_input_bits':row,
              'x_tx_buf':native.view('f4'),'q_column_bits':column,'cumulative_errors':np.zeros((8,8,1),dtype='u4')}
    expected['body_status']=np.ones((8,8,4),dtype='u4')
    wrapper=np.broadcast_to(np.array([1,epoch,2,0,0,0,1,1,1,1,epoch,epoch],dtype='u4'),(8,8,12)).copy()
    wrapper[7,7,4:6]=1;expected['wrapper_status']=wrapper
    for n in ('ready_result','done_result','transpose_init_result','q_ready_result'):
        expected[n]=np.broadcast_to(np.array([64,64*epoch,0],dtype='f4'),(8,8,3))
    expected['precheck_result']=np.broadcast_to(np.array([epoch,1,0],dtype='f4'),(8,8,3))
    expected['transpose_phase_results']=np.broadcast_to(np.array([28,28,0,28,28,0],dtype='f4'),(8,8,6))
    trans=np.empty((8,8,12),dtype='u4');recv=np.full((8,8,4),DEVICE_POISON,dtype='u4');state=np.empty((8,8,24),dtype='u4')
    for y in range(8):
        for x in range(8):
            trans[y,x]=[epoch,1,1,2,int(x!=y),int(x!=y),int(x==y),int(x!=y),3,2*int(x!=y),0,1]
            if x!=y:recv[y,x]=np.concatenate((np.array([(epoch<<16)|(y+8*x)],dtype='u4'),native[y,x]))
            nz=int(a['input_local_nnz'][y,x,0])
            state[y,x]=[epoch,1,1,255,1,y,7-y,1,1,1,1,int(x>0),1,nz,int(x<7),int(x<7),3,int(x>0),1,0,int(x>0),int(x<7),8,4*nz]
    expected.update(transpose_status=trans,transpose_received=recv,native_status=state)
    for n,want in expected.items():require(equal(raw[n],want),'Protocol/input bits '+n)
    for n in ('output_bits','prefix_bits'):
        require(np.isfinite(raw[n].view('f4')).all() and not np.any(raw[n]==HOST_POISON) and not np.any(raw[n]==DEVICE_POISON),'Finite overwritten '+n)
    for y in range(8):
        require(np.all(raw['carry_rx_bits'][y,0]==DEVICE_POISON),'West boundary carry reset')
        require(np.all(raw['return_rx_bits'][y,7]==DEVICE_POISON),'East boundary return reset')
        for x in range(1,8):require(int(raw['carry_rx_bits'][y,x,0])==(epoch<<16)|(1<<12)|(y<<8)|(x-1),'East packet tag')
        for x in range(7):require(int(raw['return_rx_bits'][y,x,0])==(epoch<<16)|(2<<12)|(y<<8)|(x+1),'West packet tag')
    t=raw['time_words'];require(np.all(t<=65535) and not np.any(t[:7]) and not np.any(t[7,:7]),'Root-only timestamp lanes')
    stamp=lambda w:int(w[0])|(int(w[1])<<16)|(int(w[2])<<32)
    tq=raw['q_ready_time_words'];cs=raw['q_ready_clock_status'];wantcs=np.zeros((8,8,1),dtype='u4');wantcs[7,7,0]=1
    require(np.all(tq<=65535) and not np.any(tq[:7]) and not np.any(tq[7,:7]) and equal(cs,wantcs),'Root-only Q_READY clock')
    start,middle,end=stamp(t[7,7,:3]),stamp(tq[7,7]),stamp(t[7,7,3:]);require(0<start<middle<end<2**48,'Causal same-root clock')
    return dict(epoch=epoch,input=label,status='PASS_KAHAN_HQ_PROTOCOL_CALL',cycles=end-start,start=start,q_ready=middle,end=end,
                front_end_to_q_ready_cycles=middle-start,q_ready_release_to_done_cycles=end-middle,
                prefix_words=3072,output_words=192,products=7180,add_sub_operations=28720,
                metric='Instrumented same-root READY release to DONE gather; all resets, transpose, q gathering, ordered Kahan and return included',
                independent_prefix_and_output_audit_required=True)

def run_session(build,a,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    output=Path(output);rawroot=output/'raw';rawroot.mkdir()
    records=[];calls=[];operations=[];primary=None;runner=None;previous={}
    def save(label,values,complete):
        path=rawroot/(label+'.npz')
        with path.open('xb') as f:np.savez_compressed(f,**values)
        records.append(dict(label=label,file='raw/'+path.name,complete=complete,bytes=path.stat().st_size,sha256=sha(path),
                            arrays={n:dict(shape=list(v.shape),dtype=v.dtype.str,words=v.size) for n,v in values.items()}))
    def params(kind):return dict(streaming=False,data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
    def upload(n,v):
        require(n in MATRIX or n in BEFORE,'Scoped host upload (never native x)')
        kind=MATRIX[n][1] if n in MATRIX else SPEC[n][1]
        stage('h2d_begin',n);op=dict(operation='h2d',symbol=n,status='started');operations.append(op)
        runner.memcpy_h2d(runner.get_id(n),to_wire(v),0,0,8,8,v.shape[2],**params(kind));op['status']='completed';stage('h2d_end',n)
    def read(n):
        extent,kind=MATRIX[n] if n in MATRIX else SPEC[n]
        stage('d2h_begin',n);op=dict(operation='d2h',symbol=n,status='started');operations.append(op)
        wire=np.full(64*extent,HOST_POISON,dtype='u4')
        if kind=='f4':wire=wire.view('f4')
        try:runner.memcpy_d2h(wire,runner.get_id(n),0,0,8,8,extent,**params(kind))
        except BaseException:
            save('failed-read-'+str(len(records))+'-'+n,{n:from_wire(wire,extent)},False);raise
        op['status']='completed';stage('d2h_end',n);return from_wire(wire,extent)
    def capture(label,names):
        values={}
        try:
            for n in names:values[n]=read(n)
        except BaseException:
            save(label+'-partial',values,False);raise
        save(label,values,True);return values
    try:
        stage('constructor_begin');runner=SdkRuntime(str(build),suppress_simfab_trace=True);stage('constructor_end')
        stage('load_begin');runner.load();stage('load_end');stage('run_begin');runner.run();stage('run_end')
        for n in MATRIX:upload(n,a['input_'+n])
        initial=capture('matrix-before',MATRIX)
        for n in MATRIX:require(equal(initial[n],a['input_'+n]),'Initial matrix '+n)
        for epoch,label in enumerate(SEQUENCE,1):
            prefix=f'epoch-{epoch:02d}';row,_,_=vector_fields(a,label)
            cfg=np.full((8,8,1),epoch,dtype='u4');upload('run_config',cfg);upload('row_input_bits',row)
            for n in POISON_FIELDS:upload(n,np.full((8,8,SPEC[n][0]),HOST_POISON,dtype='u4'))
            before=capture(prefix+'-before',BEFORE)
            require(equal(before['run_config'],cfg) and equal(before['row_input_bits'],row),'Before input echoes')
            for n in POISON_FIELDS:require(np.all(before[n]==HOST_POISON),'Before host poison '+n)
            stage('entrypoint_begin','start');op=dict(operation='launch',symbol='start',epoch=epoch,status='started');operations.append(op)
            runner.launch('start',nonblock=False);op['status']='completed';stage('entrypoint_end','start')
            raw=capture(prefix,SPEC);verdict=validate_epoch(raw,a,epoch,label)
            for n in ('prefix_bits','output_bits','q_column_bits'):
                if label in previous:require(equal(raw[n],previous[label][n]),'Repeated bits '+n)
            previous[label]={n:raw[n].copy() for n in ('prefix_bits','output_bits','q_column_bits')}
            write(output/(prefix+'-validation.json'),verdict);calls.append(verdict)
        final=capture('matrix-after',MATRIX)
        for n in MATRIX:require(equal(final[n],a['input_'+n]),'Final matrix '+n)
    except BaseException as exc:primary=exc;raise
    finally:
        stop_error=None
        if runner is not None:
            try:stage('stop_begin');runner.stop();stage('stop_end')
            except BaseException as exc:stop_error=exc
        write(output/'capture.json',dict(records=records,calls=calls,operations=operations,
              error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:raise RuntimeError(f'Primary:{primary!r}; stop:{stop_error!r}')
    return dict(status=STATUS,entrypoint_calls=6,call_sequence=list(SEQUENCE),runtime_sessions=1,
                raw_record_count=len(records),observation_words=sum(s['words'] for r in records for s in r['arrays'].values()),
                calls=calls,independent_saved_audit_required=True,
                scope='Ordered canonical Kahan Hq only; not full checkpoint, solver, fullwater or hardware timing')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--name',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(exist_ok=False);result=dict(status='FAIL_NATIVE_KAHAN_HQ_PROTOCOL')
    try:
        _,a=load_fixture(args.fixture)
        check_params(json.loads((args.name/'out.json').read_bytes())['params'])
        result=run_session(args.name,a,args.output)
    except BaseException as exc:result['error']=repr(exc)
    write(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']==STATUS else 2

if __name__=='__main__':raise SystemExit(main())
