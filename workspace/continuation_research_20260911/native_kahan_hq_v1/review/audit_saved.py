"""Independent saved-evidence checker. No H products or producer validation calls.

Expected arithmetic comes only from the separately pinned, independently
qualified canonical-prefix archive. Parent authenticates remote packaging,
retrieval, process status/termination and ELF inventory separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
import zipfile
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
WORKSPACE=HERE.parents[2]
ORIGINAL=WORKSPACE/'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
EXPECTED=WORKSPACE/'continuation_research_20260911/native_checkpoint_v1/host/evidence-v1'
FIXTURE_SHA='986a11f4943a023ad6eab6951b898bf2689b62d4e3cb5eac0d2024b4fe352ae4'
ARRAYS_SHA='437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff'
ORIGINAL_SHA='9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'
ORIGINAL_MANIFEST_SHA='09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47'
STATES_SHA='7ab4716292a1edba7a75e3102d2418669eb0b9435a0b91aae2f5eafad063df00'
QUALIFICATION_SHA='f4325724e9425bda3104c72fdfba1f28aa82d72ee826a7aa94f5e3aa62f1668a'
SEQUENCE=('s','t','q','s','t','q')
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
OBS={'run_config':(1,'u4'),'row_input_bits':(3,'u4'),'x_tx_buf':(3,'f4'),
     'q_column_bits':(24,'u4'),'prefix_bits':(48,'u4'),'output_bits':(3,'u4'),
     'native_status':(24,'u4'),'body_status':(4,'u4'),'wrapper_status':(12,'u4'),
     'time_words':(6,'u4'),'cumulative_errors':(1,'u4'),
     'precheck_result':(3,'f4'),'ready_result':(3,'f4'),'done_result':(3,'f4'),
     'transpose_status':(12,'u4'),'transpose_init_result':(3,'f4'),
     'transpose_phase_results':(6,'f4'),'transpose_received':(4,'u4'),
     'q_ready_result':(3,'f4'),'carry_rx_bits':(49,'u4'),'return_rx_bits':(25,'u4'),
     'q_ready_time_words':(3,'u4'),'q_ready_clock_status':(1,'u4')}
BEFORE=('run_config','row_input_bits','output_bits','prefix_bits','q_column_bits','native_status','carry_rx_bits','return_rx_bits')
DEAD=np.uint32(0xdeadbeef);HOST=np.uint32(0xa5a5a5a5)

def need(ok,message):
    if not bool(ok):raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def npz(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<2**22,'Bounded regular archive')
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        need(len(names)==len(set(names)),'No duplicate NPZ members')
        need(sum(i.file_size for i in infos)<2**24 and len(infos)<=30,'Bounded expanded archive')
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}

def exact(a,b,message):
    need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),message)

def schema(raw,spec):
    need(set(raw)==set(spec),'Exact raw key set')
    for n,(extent,kind) in spec.items():
        need(raw[n].shape==(8,8,extent) and raw[n].dtype==np.dtype('u4' if kind=='u2' else kind),'Raw shape/type '+n)

def inputs(fixture):
    need(sha(fixture/'manifest.json')==FIXTURE_SHA and sha(fixture/'arrays.npz')==ARRAYS_SHA,'Pinned derivative')
    need(sha(ORIGINAL/'manifest.json')==ORIGINAL_MANIFEST_SHA and sha(ORIGINAL/'arrays.npz')==ORIGINAL_SHA,'Pinned original input')
    meta=json.loads((fixture/'manifest.json').read_bytes());a=npz(fixture/'arrays.npz');original=npz(ORIGINAL/'arrays.npz')
    names={'input_'+n for n in MATRIX}|{'global_rhs_bits'}
    need(set(a)==set(meta['arrays'])==set(meta['included_array_names'])==names and len(meta['included_array_names'])==10,'Input-only fixture closure')
    need(meta['source_arrays_sha256']==ORIGINAL_SHA and meta['source_pins']=={'manifest.json':ORIGINAL_MANIFEST_SHA,'arrays.npz':ORIGINAL_SHA},'Provenance')
    need(meta['call_sequence']==list(SEQUENCE) and not meta['expected_arithmetic_arrays_packaged'],'Fixed input-only experiment')
    for n,v in a.items():
        exact(v,original[n],'Original bytes '+n)
        s=meta['arrays'][n];need(s==dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes),'Fixture schema '+n)
    for n,(extent,kind) in MATRIX.items():need(a['input_'+n].shape==(8,8,extent) and a['input_'+n].dtype==np.dtype(kind),'Matrix fixed schema')
    need(a['global_rhs_bits'].shape==(192,3) and a['global_rhs_bits'].dtype==np.dtype('u4'),'Vector schema')
    need(sha(EXPECTED/'states.npz')==STATES_SHA and sha(EXPECTED/'result.json')==QUALIFICATION_SHA,'Pinned independent prefix evidence')
    qualified=json.loads((EXPECTED/'result.json').read_bytes());states=npz(EXPECTED/'states.npz')
    need(qualified['status']=='PASS_HOST_CANONICAL_KAHAN_CARRY' and qualified['states_sha256']==STATES_SHA,'Qualified states')
    need(qualified['source_pins']==meta['source_pins'] and qualified['verified_prefix_words']==9216 and qualified['verified_output_words']==576,'Qualification scope')
    need(set(states)=={f'{c}_{k}_bits' for c in ('s','t','q') for k in ('prefix','output')},'State archive closure')
    for c in ('s','t','q'):
        p,o=states[c+'_prefix_bits'],states[c+'_output_bits']
        need(p.shape==(8,8,24,2) and p.dtype==np.dtype('u4') and o.shape==(192,) and o.dtype==np.dtype('u4'),'State schema')
        exact(p[:,7,:,0].ravel(),o,'Final prefix/output relation')
    return a,states

def check_epoch(raw,a,states,epoch,label):
    schema(raw,OBS);v=a['global_rhs_bits'][:,('s','t','q').index(label)]
    prefix=states[label+'_prefix_bits'];answer=states[label+'_output_bits']
    # Prefix is row-interleaved; the east message is field-major. Never reshape
    # one as the other without this explicit mapping.
    exact(raw['prefix_bits'],prefix.reshape(8,8,48),'All canonical prefix words')
    exact(raw['output_bits'],answer.reshape(8,8,3),'All canonical output words')
    for y in range(8):
        for x in range(8):
            words=lambda vals,kind='u4':np.asarray(vals,dtype=kind)
            exact(raw['run_config'][y,x],words([epoch]),'Epoch')
            exact(raw['row_input_bits'][y,x],v[24*y+3*x:24*y+3*x+3],'Row ownership/input custody')
            native=v[24*x+3*y:24*x+3*y+3]
            exact(raw['x_tx_buf'][y,x].view('u4'),native,'Device-only native input transpose')
            exact(raw['q_column_bits'][y,x],v[24*x:24*x+24],'Complete column q gather')
            root=int(x==7 and y==7)
            exact(raw['wrapper_status'][y,x],words([1,epoch,2,0,root,root,1,1,1,1,epoch,epoch]),'Wrapper reset/clock/status')
            exact(raw['body_status'][y,x],words([1,1,1,1]),'Exactly one body')
            exact(raw['cumulative_errors'][y,x],words([0]),'No cumulative error')
            nz=int(a['input_local_nnz'][y,x,0]);left=int(x!=0);right=int(x!=7)
            exact(raw['native_status'][y,x],words([epoch,1,1,255,1,y,7-y,1,1,1,1,left,1,nz,right,right,3,left,1,0,left,right,8,4*nz]),'All native physical/arithmetic counters')
            remote=int(x!=y)
            exact(raw['transpose_status'][y,x],words([epoch,1,1,2,remote,remote,1-remote,remote,3,2*remote,0,1]),'Transpose counters')
            trans=np.full(4,DEAD,dtype='u4')
            if remote:trans[0]=(epoch<<16)|(8*x+y);trans[1:]=native
            exact(raw['transpose_received'][y,x],trans,'Transpose packet bits/poison')
            carry=np.full(49,DEAD,dtype='u4')
            if left:
                carry[0]=(epoch<<16)|(1<<12)|(y<<8)|(x-1)
                carry[1:25]=prefix[y,x-1,:,0];carry[25:]=prefix[y,x-1,:,1]
            exact(raw['carry_rx_bits'][y,x],carry,'Complete east incoming state/tag/poison')
            ret=np.full(25,DEAD,dtype='u4')
            if right:ret[0]=(epoch<<16)|(2<<12)|(y<<8)|(x+1);ret[1:]=prefix[y,7,:,0]
            exact(raw['return_rx_bits'][y,x],ret,'Complete west return/tag/poison')
            for n in ('ready_result','done_result','transpose_init_result','q_ready_result'):
                exact(raw[n][y,x],words([64,64*epoch,0],'f4'),'Collective '+n)
            exact(raw['precheck_result'][y,x],words([epoch,1,0],'f4'),'PRECHECK')
            exact(raw['transpose_phase_results'][y,x],words([28,28,0,28,28,0],'f4'),'Two transpose phases')
            exact(raw['q_ready_clock_status'][y,x],words([root]),'Split clock count')
            for name in ('time_words','q_ready_time_words'):
                need(np.all(raw[name][y,x]<=65535),'Timestamp word width')
                if not root:need(not np.any(raw[name][y,x]),'No cross-PE timestamp')
    stamp=lambda w:int(w[0])+(int(w[1])<<16)+(int(w[2])<<32)
    t0=stamp(raw['time_words'][7,7,:3]);tq=stamp(raw['q_ready_time_words'][7,7]);t1=stamp(raw['time_words'][7,7,3:])
    need(0<t0<tq<t1<2**48,'Ordered same-root endpoints')
    return dict(epoch=epoch,input=label,prefix_words=3072,output_words=192,packet_payload_words=4032,
                start=t0,q_ready=tq,end=t1,cycles=t1-t0,
                front_end_to_q_ready_cycles=tq-t0,q_ready_release_to_done_cycles=t1-tq)

def check_capture(root,a,states):
    root=Path(root);capture=json.loads((root/'capture.json').read_bytes());result=json.loads((root/'result.json').read_bytes())
    need(capture['error'] is None and capture['stop_error'] is None,'Complete clean SDK capture')
    need(result['status']=='PASS_NATIVE_KAHAN_HQ_PROTOCOL_SIX_CALLS' and result['entrypoint_calls']==6 and result['runtime_sessions']==1 and result['call_sequence']==list(SEQUENCE),'One session/fixed call result')
    labels=['matrix-before']+[s for e in range(1,7) for s in (f'epoch-{e:02d}-before',f'epoch-{e:02d}')]+['matrix-after']
    need([r['label'] for r in capture['records']]==labels,'Exact ordered fourteen records')
    files={'capture.json','result.json'}|{f'epoch-{e:02d}-validation.json' for e in range(1,7)}|{'raw/'+n+'.npz' for n in labels}
    found=set()
    for p in root.rglob('*'):
        need(not p.is_symlink(),'No symbolic link in raw capture')
        if p.is_file():found.add(p.relative_to(root).as_posix())
    need(found==files,'Complete runtime output closure; partial/extra evidence is not success')
    raw_by_label={};wordcount=0
    for rec in capture['records']:
        need(rec['complete'] is True and rec['file']=='raw/'+rec['label']+'.npz','Capture record/path')
        p=root/rec['file'];need(p.stat().st_size==rec['bytes'] and sha(p)==rec['sha256'],'Raw archive identity')
        raw=npz(p);raw_by_label[rec['label']]=raw
        spec=MATRIX if rec['label'].startswith('matrix-') else {n:OBS[n] for n in BEFORE} if rec['label'].endswith('-before') else OBS
        schema(raw,spec)
        need(set(rec['arrays'])==set(raw),'Declared capture arrays')
        for n,v in raw.items():
            need(rec['arrays'][n]==dict(shape=list(v.shape),dtype=v.dtype.str,words=v.size),'Captured array metadata')
            wordcount+=v.size
    for label in ('matrix-before','matrix-after'):
        for n,(_,kind) in MATRIX.items():
            raw=raw_by_label[label][n];wanted=a['input_'+n]
            if kind=='u2':exact((raw&np.uint32(65535)).astype('u2'),wanted,'Native16 matrix echo '+n)
            else:exact(raw,wanted,'FP32 matrix echo '+n)
    expected_ops=[dict(operation='h2d',symbol=n,status='completed') for n in MATRIX]
    expected_ops += [dict(operation='d2h',symbol=n,status='completed') for n in MATRIX]
    verdicts=[];previous={}
    for epoch,label in enumerate(SEQUENCE,1):
        prefix=f'epoch-{epoch:02d}';before=raw_by_label[prefix+'-before']
        exact(before['run_config'],np.full((8,8,1),epoch,dtype='u4'),'Before epoch')
        exact(before['row_input_bits'],a['global_rhs_bits'][:,('s','t','q').index(label)].reshape(8,8,3),'Before input')
        for n in BEFORE[2:]:need(np.all(before[n]==HOST),'Before host poison '+n)
        for operation,names in [('h2d',BEFORE),('d2h',BEFORE)]:
            expected_ops += [dict(operation=operation,symbol=n,status='completed') for n in names]
        expected_ops.append(dict(operation='launch',symbol='start',epoch=epoch,status='completed'))
        expected_ops += [dict(operation='d2h',symbol=n,status='completed') for n in OBS]
        raw=raw_by_label[prefix];verdict=check_epoch(raw,a,states,epoch,label);verdicts.append(verdict)
        if label in previous:
            for n in ('prefix_bits','output_bits','q_column_bits'):exact(raw[n],previous[label][n],'Repeated arithmetic/input bits')
        previous[label]=raw
        local=json.loads((root/(prefix+'-validation.json')).read_bytes())
        for k in ('epoch','input','start','q_ready','end','cycles','front_end_to_q_ready_cycles','q_ready_release_to_done_cycles'):
            need(local[k]==verdict[k],'Host summary '+k)
        need(capture['calls'][epoch-1]==local and result['calls'][epoch-1]==local,'All call summaries preserved')
    expected_ops += [dict(operation='d2h',symbol=n,status='completed') for n in MATRIX]
    need(capture['operations']==expected_ops,'Exact SDK operation order and completion; no host native-x upload')
    need(len(capture['calls'])==len(result['calls'])==6,'Exactly six completed calls')
    need(wordcount==225536 and result['observation_words']==wordcount and result['raw_record_count']==14,'Complete observation count')
    need(len(expected_ops)==267,'Fixed operation count')
    return dict(status='PASS_INDEPENDENT_SAVED_NATIVE_KAHAN_HQ',calls=verdicts,raw_records=14,
                observation_words=wordcount,SDK_operations=267,prefix_words=18432,output_words=1152,
                packet_payload_words=24192,new_H_applications=0,new_reference_runs=0,
                scope='Exact fixed-input canonical prefixes/outputs and raw protocol; root-clock stage windows, not isolated arithmetic/communication costs; no full checkpoint or solver claim',
                infrastructure_boundary='Parent separately authenticates package/retrieval/process termination, trace state and all ELF images')

def audit(evidence,fixture,driver_sha256):
    need(sha(BASE/'simulator_driver.py')==driver_sha256,'Root-bound final driver source')
    a,states=inputs(Path(fixture));result=check_capture(Path(evidence)/'runtime-output',a,states)
    result['pins']=dict(fixture=FIXTURE_SHA,arrays=ARRAYS_SHA,original_arrays=ORIGINAL_SHA,
        expected_states=STATES_SHA,expected_qualification=QUALIFICATION_SHA,driver=driver_sha256,auditor=sha(Path(__file__)))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence-root',type=Path,required=True)
    p.add_argument('--fixture-root',type=Path,required=True);p.add_argument('--driver-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(exist_ok=False)
    start=time.perf_counter();result={'status':'FAIL_INDEPENDENT_SAVED_AUDIT'}
    try:result=audit(args.evidence_root,args.fixture_root,args.driver_sha256)
    except BaseException as exc:result['error']=repr(exc)
    result.update(wall_seconds=time.perf_counter()-start,process_cpu_seconds=time.process_time())
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['status'].startswith('PASS_') else 2)
