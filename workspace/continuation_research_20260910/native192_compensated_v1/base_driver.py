"""Canonical row-owned native SpMV timing, including device input transpose.

Exact old native matrix/vector fixture and dyadic acceptance are preserved.
Six fixed wrapper-only/s/t/s/t/wrapper-only epochs use one root-clock interval.
"""
import argparse
import datetime
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

MANIFEST_SHA='e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
WIDTH,HEIGHT,N=8,8,192
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
ECHO_ORDER=('local_nnz','local_nnz_cols','local_nnz_rows','mat_vals_buf','mat_rows_buf',
            'mat_col_loc_buf','mat_col_len_buf','mat_col_idx_buf','y_rows_init_buf')
SEQUENCE=('s','t','s','t')
EPOCH_SEQUENCE=((1,0,'s'),(2,1,'s'),(3,1,'t'),(4,1,'s'),(5,1,'t'),(6,0,'s'))
TIMING_SPEC={'y_local_buf':(3,'f4'),'wrapper_status':(12,'u4'),'time_words':(6,'u4'),
             'cumulative_errors':(1,'u4'),'body_status':(4,'u4'),
             'precheck_result':(3,'f4'),'ready_result':(3,'f4'),'done_result':(3,'f4'),
             'x_tx_buf':(3,'f4'),'transpose_status':(12,'u4'),
             'transpose_init_result':(3,'f4'),'transpose_phase_results':(6,'f4'),
             'transpose_received':(4,'u4')}
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,
            max_local_nnz_cols=24,max_local_nnz_rows=24,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=24)
GAMMA=Fraction(34,16777182)
TRANSPOSE_STATUS_FIELDS=('epoch','mode','init_calls','completed_phases','sends','receives',
                        'diagonal_copies','tag_checks','committed_values','callback_count','local_errors','native_start_permission')
TRANSPOSE_POISON=np.uint32(0xdeadbeef)
NATIVE_POISON=np.float32(-12345.25)

def require(ok,message):
    if not bool(ok):raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def write_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)

def stage(name,field=None):
    print(json.dumps(dict(host_stage=name,field=field,
                         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                         scope='orchestration progress only')),file=sys.stderr,flush=True)

def contract(meta,arrays):
    require(meta['status']=='PASS_OFFLINE_NATIVE_INPUT_QUALIFICATION','Unqualified offline fixture')
    require(meta['geometry']==dict(nrows=N,ncols=N,width=WIDTH,height=HEIGHT,
                                 local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24),'Geometry')
    require(meta['capacities']==dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24),'Capacities')
    require(meta['source_matrix_sha256']==SOURCE_SHA and meta['source_nnz']==7180,'Source matrix')
    require(meta['source_selected_rows']==list(range(192)),'Principal slice')
    require(meta['proposed_runtime_sequence']==list(SEQUENCE),'Call sequence')
    nc=meta['numerical_contract']
    require((nc['depth'],nc['gamma_numerator'],nc['gamma_denominator'])==(34,34,16777182),'Numerical depth')
    for name,(extent,kind) in MATRIX.items():
        a=arrays['input_'+name]
        require(a.shape==(HEIGHT,WIDTH,extent) and a.dtype==np.dtype(kind),'Matrix ABI:'+name)
    for label in ('s','t'):
        a=arrays['input_x_'+label]
        require(a.shape==(HEIGHT,WIDTH,3) and a.dtype==np.dtype('f4') and np.isfinite(a).all(),'Input vector:'+label)
    require(arrays['global_rhs_bits'].shape==(N,2) and arrays['global_rhs_bits'].dtype==np.dtype('u4'),'Global RHS')
    expected_x=np.empty((HEIGHT,WIDTH,3),dtype=np.int32)
    expected_y=np.empty_like(expected_x)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            for lane in range(3):
                expected_x[y,x,lane]=24*x+3*y+lane
                expected_y[y,x,lane]=24*y+3*x+lane
    for name,expected in [('native_x_global_ids',expected_x),('native_y_global_ids',expected_y)]:
        require(arrays[name].dtype==np.dtype('i4') and np.array_equal(arrays[name],expected),'Native owner map:'+name)
    for rhs,label in enumerate(('s','t')):
        require(np.array_equal(arrays['input_x_'+label].view(np.uint32),arrays['global_rhs_bits'][expected_x,rhs]),'Native vector bits:'+label)
    for name in ('reference64','bound64','scale64','reference_rounding64'):
        a=arrays[name]
        require(a.shape==(N,2) and a.dtype==np.dtype('f8') and np.isfinite(a).all(),'Reference schema:'+name)
        if name!='reference64':require((a>=0).all(),'Negative reference scale:'+name)
    for name in ('exact_sum_numerators','abs_sum_numerators'):
        a=arrays[name]
        require(a.shape==(N,2) and a.dtype.kind=='U','Exact integer schema:'+name)
    grids=arrays['product_grid_exponents']
    require(grids.shape==(N,2) and grids.dtype==np.dtype('i4') and (grids>=-126).all(),'Product grid')
    return True

def load_fixture(path,array_path):
    require(sha(path)==MANIFEST_SHA,'Frozen manifest digest')
    meta=json.loads(Path(path).read_text(encoding='utf-8'))
    require(Path(array_path).stat().st_size==meta['arrays_bytes'] and sha(array_path)==meta['arrays_sha256'],'Bundle identity')
    with np.load(array_path,allow_pickle=False) as z:
        require(set(z.files)==set(meta['arrays']),'Bundle keys')
        arrays={name:z[name].copy() for name in z.files}
    for name,a in arrays.items():
        spec=meta['arrays'][name]
        require(list(a.shape)==spec['shape'] and a.dtype.str==spec['dtype'] and a.nbytes==spec['raw_bytes'],'Array schema:'+name)
    contract(meta,arrays)
    return meta,arrays

def to_wire(a,full_u32=False):
    a=np.asarray(a)
    require(a.ndim==3 and a.shape[:2]==(HEIGHT,WIDTH),'Wire source dimensions')
    if a.dtype==np.dtype('u2'):a=a.astype(np.uint32)
    require(a.dtype in (np.dtype('u4'),np.dtype('f4')),'Wire dtype')
    if a.dtype==np.dtype('u4') and not full_u32:require(not np.any(a&np.uint32(0xffff0000)),'Nonzero upper16 upload bits')
    return a.ravel(order='F').copy()

def from_wire(wire,extent):
    return np.asarray(wire).reshape((HEIGHT,WIDTH,extent),order='F').copy()

def echo_matches(actual,expected):
    require(actual.shape==expected.shape,'Echo shape')
    if expected.dtype==np.dtype('u2'):
        require(actual.dtype==np.dtype('u4'),'Native16 echo staging dtype')
        return bool(np.array_equal(actual&np.uint32(0xffff),expected.astype(np.uint32)))
    if expected.dtype==np.dtype('u4'):
        require(actual.dtype==np.dtype('u4'),'Exact32 echo staging dtype')
        return bool(np.array_equal(actual,expected))
    require(actual.dtype==expected.dtype==np.dtype('f4'),'Native32 echo dtype')
    return bool(np.array_equal(actual.view(np.uint32),expected.view(np.uint32)))

def row_input_bits(arrays,label):
    require(label in ('s','t'),'Fixed RHS label')
    ids=arrays['native_y_global_ids'];rhs=0 if label=='s' else 1
    values=arrays['global_rhs_bits'][ids,rhs].copy()
    require(values.shape==(8,8,3) and values.dtype==np.dtype('u4'),'Row-owned bit field')
    require(np.isfinite(values.view('f4')).all(),'Finite row-owned input')
    # Prove source(x,y) -> destination(y,x) against the authenticated native map.
    require(np.array_equal(values.transpose(1,0,2),arrays['input_x_'+label].view('u4')),'Row-to-native exact transpose')
    return values

def dyadic(n,e):
    n,e=int(n),int(e)
    return Fraction(n<<e) if e>=0 else Fraction(n,1<<(-e))

def numerical(actual,arrays,label):
    require(label in ('s','t') and actual.shape==(HEIGHT,WIDTH,3) and actual.dtype==np.dtype('f4'),'Native output ABI')
    require(np.isfinite(actual).all(),'Nonfinite native output')
    words=actual.view(np.uint32)
    require(not np.any(((words&0x7f800000)==0)&((words&0x7fffff)!=0)),'Subnormal output contradicts common-grid contract')
    rhs=0 if label=='s' else 1
    values=actual.ravel(order='C') # g=24*y+3*x+lane
    failures=[];max_error=0.0;max_ratio=0.0
    for row in range(N):
        exponent=int(arrays['product_grid_exponents'][row,rhs])
        target=dyadic(int(arrays['exact_sum_numerators'][row,rhs]),exponent)
        scale=dyadic(int(arrays['abs_sum_numerators'][row,rhs]),exponent)
        require(scale>=0,'Negative absolute product sum')
        error=abs(Fraction.from_float(float(values[row]))-target)
        bound=GAMMA*scale
        if error>bound:failures.append(row)
        max_error=max(max_error,float(error))
        if bound:max_ratio=max(max_ratio,float(error/bound))
    return dict(accepted=not failures,label=label,scalars=N,failed_rows=failures,
                max_absolute_error=max_error,max_error_over_bound=max_ratio,
                rule='Exact dyadic error <= 34/16777182 times exact absolute product sum')

def timestamp(words):
    require(words.shape==(3,) and words.dtype==np.dtype('u4') and np.all(words<=65535),'Timestamp words')
    return int(words[0]) | int(words[1])<<16 | int(words[2])<<32

def validate_epoch(raw,arrays,epoch,mode,label):
    require(set(raw)==set(TIMING_SPEC),'Complete timing readback inventory')
    expected={}
    root=np.zeros((8,8),dtype=np.uint32);root[7,7]=1
    status=np.zeros((8,8,12),dtype=np.uint32)
    status[:,:,0]=1;status[:,:,1]=epoch;status[:,:,2]=2
    status[:,:,4]=root;status[:,:,5]=root
    status[:,:,6:9]=1;status[:,:,9]=mode;status[:,:,10]=epoch;status[:,:,11]=epoch
    expected['wrapper_status']=status
    expected['body_status']=np.broadcast_to(np.array([1,mode,mode,mode],dtype='u4'),(8,8,4)).copy()
    expected['cumulative_errors']=np.zeros((8,8,1),dtype='u4')
    for name,values in [('precheck_result',[epoch,mode,0]),('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:
        expected[name]=np.broadcast_to(np.array(values,dtype='f4'),(8,8,3)).copy()
    if mode==0:expected['y_local_buf']=np.full((8,8,3),NATIVE_POISON,dtype='f4')
    expected['x_tx_buf']=arrays['input_x_'+label] if mode else np.full((8,8,3),NATIVE_POISON,dtype='f4')
    expected['transpose_init_result']=np.broadcast_to(np.array([64,64*epoch,0],dtype='f4'),(8,8,3)).copy()
    phase=np.array([28,28,0,28,28,0] if mode else [0]*6,dtype='f4')
    expected['transpose_phase_results']=np.broadcast_to(phase,(8,8,6)).copy()
    trans=np.zeros((8,8,12),dtype='u4');received=np.full((8,8,4),TRANSPOSE_POISON,dtype='u4')
    for y in range(8):
        for x in range(8):
            if mode==0:trans[y,x]=[epoch,0,1,0,0,0,0,0,0,0,0,0]
            elif x==y:trans[y,x]=[epoch,1,1,2,0,0,1,0,3,0,0,1]
            else:
                trans[y,x]=[epoch,1,1,2,1,1,0,1,3,2,0,1]
                received[y,x,0]=(epoch<<16)|(y+8*x)
                received[y,x,1:]=arrays['input_x_'+label][y,x].view('u4')
    expected['transpose_status']=trans;expected['transpose_received']=received
    for name,(extent,kind) in TIMING_SPEC.items():
        value=raw[name];require(value.shape==(8,8,extent) and value.dtype==np.dtype(kind),'Timing readback ABI:'+name)
        if name in expected:
            require(np.array_equal(value.view('u4'),expected[name].view('u4')),'Wrapper state/bit check:'+name)
    numerical_result=numerical(raw['y_local_buf'],arrays,label) if mode else None
    if mode:require(numerical_result['accepted'],'Native timed numerical bound')
    t=raw['time_words'];require(not np.any(t[:7]) and not np.any(t[7,:7]),'Nonroot timestamp must be zero')
    start,end=timestamp(t[7,7,:3]),timestamp(t[7,7,3:])
    require(0<start<end<2**48,'Positive same-root-clock interval without wrap')
    return dict(epoch=epoch,mode=mode,input=label,status='PASS_NATIVE_ROWOWNED_TIMING_EPOCH',
                numerical=numerical_result,reference_pe=dict(x=7,y=7),start=start,end=end,cycles=end-start,
                metric='Simulator reference-PE release-to-completion-gather cycles',
                input_ownership='Canonical row-owned host input; device transpose to native column-owned input included',
                output_ownership='Canonical row-owned output',
                transpose=dict(remote_messages=56*mode,remote_scalar_values=168*mode,application_words=224*mode,
                               library_header_words=56*mode,diagonal_triplet_copies=8*mode,phase_collectives=2*mode,
                               init_collectives=1,status_fields=list(TRANSPOSE_STATUS_FIELDS)),
                scope='Includes READY release, outer preparation, MP initialization/INIT, two transpose phases/collectives, collective hook overhead, native initialization/transport/arithmetic/row-scratch and DONE gather; excludes READY gather, final acknowledgment and host movement. Mode0 includes MP initialization/INIT only and is row-interface wrapper-only. No subtractive isolated-transpose, pure-kernel or solver-speedup claim.')

def run_session(build,meta,arrays,output,sdk_loader=None):
    contract(meta,arrays)
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    raw_root=output/'raw';raw_root.mkdir();records=[];calls=[];events=[];primary=None;previous_outputs={}
    stage('constructor_begin')
    runner=SdkRuntime(str(build),suppress_simfab_trace=True)
    def save(label,name,a,complete=True):
        path=raw_root/(label+'.npz')
        with path.open('xb') as f:np.savez_compressed(f,**{name:a})
        records.append(dict(label=label,file='raw/'+path.name,symbol=name,complete=complete,
                            bytes=path.stat().st_size,sha256=sha(path),shape=list(a.shape),dtype=a.dtype.str))
    def parameters(kind):
        return dict(streaming=False,data_type=MemcpyDataType.MEMCPY_16BIT if kind=='u2' else MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR,nonblock=False)
    def upload(name,a,kind):
        require(name in MATRIX or name in ('y_local_buf','run_config','row_input_bits'),'Approved host upload symbol')
        require((name in ('run_config','row_input_bits'))==(kind=='u4'),'Full32 fields are explicitly scoped')
        stage('h2d_begin',name);events.append(dict(operation='h2d',symbol=name,status='started'))
        runner.memcpy_h2d(runner.get_id(name),to_wire(a,full_u32=name in ('run_config','row_input_bits')),0,0,WIDTH,HEIGHT,a.shape[2],**parameters(kind))
        events[-1]['status']='completed';stage('h2d_end',name)
    def download(label,name,extent,kind):
        stage('d2h_begin',label);events.append(dict(operation='d2h',symbol=name,label=label,status='started'))
        wire=np.full(WIDTH*HEIGHT*extent,0xffffffff,dtype=np.uint32)
        if kind=='f4':wire=wire.view(np.float32)
        try:runner.memcpy_d2h(wire,runner.get_id(name),0,0,WIDTH,HEIGHT,extent,**parameters(kind))
        except BaseException:
            save(label+'-partial',name,from_wire(wire,extent),False)
            raise
        actual=from_wire(wire,extent);save(label,name,actual)
        events[-1]['status']='completed';stage('d2h_end',label)
        return actual
    def launch(name):
        require(name=='start','Unapproved entrypoint')
        stage('entrypoint_begin',name);events.append(dict(operation='launch',symbol=name,status='started'))
        runner.launch(name,nonblock=False)
        events[-1]['status']='completed';stage('entrypoint_end',name)
    try:
        stage('constructor_end')
        stage('load_begin');runner.load();stage('load_end')
        stage('run_begin');runner.run();stage('run_end')
        for name,(_,kind) in MATRIX.items():upload(name,arrays['input_'+name],kind)
        for name in ECHO_ORDER:
            extent,kind=MATRIX[name]
            require(echo_matches(download('initial-'+name,name,extent,kind),arrays['input_'+name]),'Initial matrix echo:'+name)
        sentinel=np.full((HEIGHT,WIDTH,3),-12345.25,dtype=np.float32)
        upload('y_local_buf',sentinel,'f4')
        require(echo_matches(download('initial-y','y_local_buf',3,'f4'),sentinel),'Initial output sentinel echo')
        for epoch,mode,label in EPOCH_SEQUENCE:
            rowbits=row_input_bits(arrays,label);prefix=f'epoch-{epoch:02d}'
            config=np.broadcast_to(np.array([epoch,mode],dtype='u4'),(8,8,2)).copy()
            upload('run_config',config,'u4')
            upload('row_input_bits',rowbits,'u4')
            require(np.array_equal(download(prefix+'-run-config-before','run_config',2,'u4'),config),'Config echo before:'+prefix)
            require(echo_matches(download(prefix+'-row-input-before','row_input_bits',3,'u4'),rowbits),'Row input echo before:'+prefix)
            launch('start')
            raw={name:download(prefix+'-'+name,name,extent,kind) for name,(extent,kind) in TIMING_SPEC.items()}
            verdict=validate_epoch(raw,arrays,epoch,mode,label)
            if mode:
                bits=raw['y_local_buf'].view('u4')
                if label in previous_outputs:require(np.array_equal(bits,previous_outputs[label]),'Repeated RHS output bit consistency:'+label)
                else:previous_outputs[label]=bits.copy()
            write_json(output/(prefix+'-validation.json'),verdict);calls.append(verdict)
            require(echo_matches(download(prefix+'-row-input-after','row_input_bits',3,'u4'),rowbits),'Row input changed:'+prefix)
            require(np.array_equal(download(prefix+'-run-config-after','run_config',2,'u4'),config),'Config echo after:'+prefix)
        for name,(extent,kind) in MATRIX.items():
            require(echo_matches(download('final-'+name,name,extent,kind),arrays['input_'+name]),'Final matrix echo:'+name)
    except BaseException as exc:primary=exc;raise
    finally:
        stop_error=None
        try:stage('stop_begin');runner.stop();stage('stop_end')
        except BaseException as exc:stop_error=exc
        write_json(output/'capture.json',dict(records=records,calls=calls,operations=events,
                   error=repr(primary) if primary else None,stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            if primary is not None:raise RuntimeError(f'Session error:{primary!r}; stop error:{stop_error!r}') from primary
            raise stop_error
    return dict(status='PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS',epochs=calls,raw_record_count=len(records),
                entrypoint_calls=6,scalar_calls=4,output_scalars=768,source_variant='SDK-derived qualified row-scratch port with paid row-input transpose and common wrapper',
                scope='Exact principal192 row-owned interface intervals including device input redistribution; no fullwater, complete solver, physical hardware or novelty claim')

def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--fixture',type=Path,required=True);p.add_argument('--arrays',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    result=dict(status='FAIL_NATIVE_ROWOWNED_TIMING')
    try:
        require(args.build.is_dir(),'Missing compiled tree')
        meta,arrays=load_fixture(args.fixture,args.arrays)
        params=json.loads((args.build/'out.json').read_text())['params']
        require(params=={k:str(v) for k,v in PARAMS.items()},'Exact compiled parameters')
        result=run_session(args.build,meta,arrays,args.output)
    except BaseException as exc:result['error']=repr(exc)
    write_json(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS' else 2

if __name__=='__main__':raise SystemExit(main())
