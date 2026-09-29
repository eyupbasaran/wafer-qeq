"""Independent actual row-owned native timing audit. Read-only; no SDK or driver execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT.parent/'sdk_principal192_rowscratch_v1'
REMOTE='/home/ubuntu/qeq-native192-rowowned-timing-20260910-v1'
PACKAGE={'bytes':126622,'sha256':'f62a53391d4c540c811d54df3e4f660298c588c3434e5f2f42c124081dec7e79'}
PINS={'fixture.json':'e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1',
      'arrays.npz':'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093',
      'simulator_driver.py':'5bea3c5262504c5461d9a081cb3e0fc30b5e3e6262300b85ca40270ea34de921',
      'remote_runner.py':'e58e912cca68190c9eb624d1eeea43f1486ab133fd865282c922d5c6374fbab1',
      'elf_gate.py':'6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833'}
LAUNCHER_SHA='1f744a4534fc9d4d327aa9e2c193ebeef93ded7723be18194c2b40c7dc97a273'
SOURCE_RECEIPT_SHA='76eca5198af9b7a73885a60ef2caeb8590991ac26874a8b53f91be2a1c47ab3f'
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,max_local_nnz_cols=24,
            max_local_nnz_rows=24,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24)
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
ECHO_ORDER=('local_nnz','local_nnz_cols','local_nnz_rows','mat_vals_buf','mat_rows_buf',
            'mat_col_loc_buf','mat_col_len_buf','mat_col_idx_buf','y_rows_init_buf')
FIELDS={'y_local_buf':(3,'f4'),'wrapper_status':(12,'u4'),'time_words':(6,'u4'),
        'cumulative_errors':(1,'u4'),'body_status':(4,'u4'),
        'precheck_result':(3,'f4'),'ready_result':(3,'f4'),'done_result':(3,'f4'),
        'x_tx_buf':(3,'f4'),'transpose_status':(12,'u4'),'transpose_init_result':(3,'f4'),
        'transpose_phase_results':(6,'f4'),'transpose_received':(4,'u4')}
EPOCHS=((1,0,'s'),(2,1,'s'),(3,1,'t'),(4,1,'s'),(5,1,'t'),(6,0,'s'))


def require(ok,message):
    if not ok:raise ValueError(message)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def load_module(path,pin,name):
    require(sha(path)==pin,'Authenticated helper '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m


def helpers():
    old=load_module(OLD/'review/audit_actual.py',
        'f9ca2bc2123a3896275a1201efde54c3ad6dc5fe961af958a40018053febe6df','qualified_native_oracle')
    common,elf=old.helpers()
    return common,elf,old


def protocol():
    ops=[];records=[]
    def upload(name):ops.append(dict(operation='h2d',symbol=name,status='completed'))
    def launch():ops.append(dict(operation='launch',symbol='start',status='completed'))
    def download(label,name,kind,extent):
        ops.append(dict(operation='d2h',symbol=name,label=label,status='completed'))
        records.append((label,name,kind,extent))
    for name in MATRIX:upload(name)
    for name in ECHO_ORDER:
        extent,kind=MATRIX[name];download('initial-'+name,name,kind,extent)
    upload('y_local_buf');download('initial-y','y_local_buf','f4',3)
    for epoch,mode,label in EPOCHS:
        prefix=f'epoch-{epoch:02d}'
        upload('run_config');upload('row_input_bits')
        download(prefix+'-run-config-before','run_config','u4',2)
        download(prefix+'-row-input-before','row_input_bits','u4',3);launch()
        for name,(extent,kind) in FIELDS.items():download(prefix+'-'+name,name,kind,extent)
        download(prefix+'-row-input-after','row_input_bits','u4',3)
        download(prefix+'-run-config-after','run_config','u4',2)
    for name,(extent,kind) in MATRIX.items():download('final-'+name,name,kind,extent)
    return ops,records


def decode(words):
    require(words.shape==(3,) and words.dtype==np.dtype('u4') and all(int(w)<=65535 for w in words),'Timestamp ABI')
    return sum(int(word)<<(16*index) for index,word in enumerate(words))


def row_owned(arrays,label):
    require(label in ('s','t'),'Fixed input label')
    result=np.empty((8,8,3),dtype='u4')
    rhs=int(label=='t')
    for y in range(8):
        for x in range(8):
            for lane in range(3):
                result[y,x,lane]=arrays['global_rhs_bits'][24*y+3*x+lane,rhs]
    require(np.isfinite(result.view('f4')).all(),'Finite row input')
    require(np.array_equal(result.transpose(1,0,2),arrays['input_x_'+label].view('u4')),'Independent transpose map')
    return result


def check_epoch(raw,arrays,epoch,mode,label,oracle):
    require(set(raw)==set(FIELDS),'Exact epoch raw fields')
    for name,(extent,kind) in FIELDS.items():
        require(raw[name].shape==(8,8,extent) and raw[name].dtype==np.dtype(kind),'Epoch ABI '+name)
    for y in range(8):
        for x in range(8):
            is_root=int((x,y)==(7,7))
            expected={'wrapper_status':np.array([1,epoch,2,0,is_root,is_root,1,1,1,mode,epoch,epoch],dtype='u4'),
                      'body_status':np.array([1,mode,mode,mode],dtype='u4'),
                      'cumulative_errors':np.array([0],dtype='u4'),
                      'precheck_result':np.array([epoch,mode,0],dtype='f4'),
                      'ready_result':np.array([64,64*epoch,0],dtype='f4'),
                      'done_result':np.array([64,64*epoch,0],dtype='f4')}
            diagonal=int(x==y)
            expected['transpose_status']=np.array(
                [epoch,mode,1,2*mode,(1-diagonal)*mode,(1-diagonal)*mode,
                 diagonal*mode,(1-diagonal)*mode,3*mode,2*(1-diagonal)*mode,0,mode],dtype='u4')
            expected['transpose_init_result']=np.array([64,64*epoch,0],dtype='f4')
            expected['transpose_phase_results']=np.array([28,28,0,28,28,0] if mode else [0]*6,dtype='f4')
            expected['transpose_received']=np.full(4,0xdeadbeef,dtype='u4')
            expected['x_tx_buf']=np.full(3,-12345.25,dtype='f4')
            if mode:
                # Source PE(y,x), canonical global rows24*x+3*y+lane.
                words=np.array([arrays['global_rhs_bits'][24*x+3*y+lane,int(label=='t')]
                                for lane in range(3)],dtype='u4')
                expected['x_tx_buf']=words.view('f4')
                if not diagonal:
                    expected['transpose_received'][0]=(epoch<<16)|(y+8*x)
                    expected['transpose_received'][1:]=words
            for name,target in expected.items():
                require(np.array_equal(raw[name][y,x].view('u4'),target.view('u4')),'Exact wrapper field '+name)
            if not is_root:require(not np.any(raw['time_words'][y,x]),'Nonroot timestamp')
    t=raw['time_words'][7,7];start,end=decode(t[:3]),decode(t[3:])
    require(0<start<end<2**48,'Positive same-root interval without wrap')
    numeric=None
    if mode:numeric=oracle.numerical(raw['y_local_buf'],arrays,int(label=='t'))
    else:
        poison=np.full((8,8,3),-12345.25,dtype='f4')
        require(np.array_equal(raw['y_local_buf'].view('u4'),poison.view('u4')),'Wrapper-only sentinel')
    return dict(epoch=epoch,mode=mode,input=label,start=start,end=end,cycles=end-start,numerical=numeric)


def old_outputs(common,oracle,arrays):
    report_path=OLD/'review/actual-evidence-v1/result.json'
    require(sha(report_path)=='16c772628cea73e59f41c24f077672698c3b9358ac3a273837dfc45f2c1d3691','Qualified actual report pin')
    prior=common.small_json(report_path)
    require(prior['status']=='PASS_INDEPENDENT_NATIVE192_ROWSCRATCH_ACTUAL' and prior['numerical_pass'] is True,'Prior actual gate')
    evidence=OLD/'device-evidence-v1'
    require(sha(evidence/'retrieval_manifest.json')=='8d7874868298dcf5252f6537daf7010834dc8357c966825405726a48dae09dac','Prior retrieval pin')
    ret=common.small_json(evidence/'retrieval_manifest.json');result={}
    for index,label in enumerate(('s','t','s','t')):
        name=f'runtime-output/raw/call-{index:02d}-{label}-y.npz'
        path=common.local_path(evidence,name)
        require(common.identity(path)==ret[name],'Prior output identity')
        with np.load(path,allow_pickle=False) as z:
            require(z.files==['y_local_buf'],'Prior output symbol');a=z['y_local_buf'].copy()
        oracle.numerical(a,arrays,int(label=='t'))
        result[index+2]=a
    return result


def check_capture(output,arrays,common,oracle,prior_outputs):
    capture=common.small_json(output/'capture.json');ops,expected=protocol()
    require(capture['error'] is None and capture['stop_error'] is None,'No partial/failed session')
    require(capture['operations']==ops and len(ops)==149,'Exact149 SDK operation receipts')
    require(len(capture['records'])==len(expected)==121 and len(capture['calls'])==6,'Exact121 raw records/six epochs')
    raw={};words=0;names={'capture.json','result.json'};upper=[]
    for item,(label,name,kind,extent) in zip(capture['records'],expected):
        file='raw/'+label+'.npz';names.add(file)
        require(item['label']==label and item['symbol']==name and item['file']==file and item['complete'] is True,'Complete ordered raw identity')
        path=common.local_path(output,file)
        require(common.identity(path)=={k:item[k] for k in ('bytes','sha256')},'Raw file identity')
        with np.load(path,allow_pickle=False) as z:
            require(z.files==[name],'Single returned symbol');a=z[name].copy()
        require(a.shape==(8,8,extent) and a.dtype==np.dtype('u4' if kind=='u2' else kind),'Raw ABI '+label)
        require(item['shape']==list(a.shape) and item['dtype']==a.dtype.str,'Raw schema receipt')
        target=None
        if name in MATRIX:target=arrays['input_'+name]
        elif label=='initial-y':target=np.full((8,8,3),-12345.25,dtype='f4')
        elif name in ('row_input_bits','run_config'):
            epoch=int(label.split('-')[1]);_,mode,vector=EPOCHS[epoch-1]
            target=row_owned(arrays,vector) if name=='row_input_bits' else np.broadcast_to(np.array([epoch,mode],dtype='u4'),(8,8,2))
        if target is not None:
            if kind=='u2':
                require(np.array_equal(a&65535,target.astype('u4')),'Native16 echo '+label)
                upper.append({'label':label,'nonzero_upper16':int(np.count_nonzero(a>>16))})
            else:require(np.array_equal(a.view('u4'),target.view('u4')),'32-bit echo '+label)
        raw[label]=a;words+=a.size
    require(words==92096,'Exact92096 staging words')
    epochs=[];output_differences=[]
    for epoch,mode,label in EPOCHS:
        prefix=f'epoch-{epoch:02d}'
        values={name:raw[prefix+'-'+name] for name in FIELDS}
        independent=check_epoch(values,arrays,epoch,mode,label,oracle)
        filename=prefix+'-validation.json';names.add(filename)
        saved=common.small_json(output/filename)
        require(saved==capture['calls'][epoch-1],'Same capture/per-epoch receipt')
        require(saved['status']=='PASS_NATIVE_ROWOWNED_TIMING_EPOCH' and saved['reference_pe']=={'x':7,'y':7},'Epoch PASS/root receipt')
        for key in ('epoch','mode','input','start','end','cycles'):require(saved[key]==independent[key],'Independent timing/epoch '+key)
        if mode:
            require(saved['numerical']['accepted'] is True and saved['numerical']['failed_rows']==[] and saved['numerical']['label']==label,'Saved numerical acceptance')
            for key,value in independent['numerical'].items():require(saved['numerical'][key]==value,'Independent numerical summary '+key)
            difference=int(np.count_nonzero(values['y_local_buf'].view('u4')!=prior_outputs[epoch].view('u4')))
            output_differences.append({'epoch':epoch,'label':label,'changed_words_vs_uninstrumented_rowscratch':difference})
        else:require(saved['numerical'] is None,'No numerical claim for wrapper-only')
        require(saved['metric']=='Simulator reference-PE release-to-completion-gather cycles','Timing metric')
        require(saved['input_ownership']=='Canonical row-owned host input; device transpose to native column-owned input included','Paid row-owned interface')
        require(saved['output_ownership']=='Canonical row-owned output','Canonical output interface')
        require(saved['transpose']==dict(remote_messages=56*mode,remote_scalar_values=168*mode,
            application_words=224*mode,library_header_words=56*mode,diagonal_triplet_copies=8*mode,
            phase_collectives=2*mode,init_collectives=1,
            status_fields=['epoch','mode','init_calls','completed_phases','sends','receives','diagonal_copies',
                           'tag_checks','committed_values','callback_count','local_errors','native_start_permission']),
            'Exact transpose scope/counter definitions')
        epochs.append(independent)
    require({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==names,'Exact runtime output closure')
    result=common.small_json(output/'result.json')
    require(result['status']=='PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS' and result['epochs']==capture['calls'],'Result/capture closure')
    for key,value in {'raw_record_count':121,'entrypoint_calls':6,'scalar_calls':4,'output_scalars':768}.items():require(result[key]==value,'Runtime count '+key)
    repeats={label:int(np.count_nonzero(raw[f'epoch-{a:02d}-y_local_buf'].view('u4')!=raw[f'epoch-{b:02d}-y_local_buf'].view('u4'))) for label,a,b in [('s',2,4),('t',3,5)]}
    require(not any(repeats.values()),'Exact repeated s/t numerical bits')
    return dict(raw_records=121,raw_words=words,operations=149,epochs=epochs,
                repeat_output_bit_differences=repeats,qualified_rowscratch_output_comparison=output_differences,
                native16_upper_staging=upper,output_scalars=768)


def stages(path):
    expected=[(name,None) for name in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
    ops,_=protocol()
    for item in ops:
        prefix='entrypoint' if item['operation']=='launch' else item['operation']
        field=item.get('label',item['symbol']);expected.extend([(prefix+'_begin',field),(prefix+'_end',field)])
    expected.extend([('stop_begin',None),('stop_end',None)])
    found=[]
    for line in path.read_text().splitlines():
        try:item=json.loads(line)
        except json.JSONDecodeError:continue
        if isinstance(item,dict) and 'host_stage' in item:
            require(item['scope']=='orchestration progress only','Host-only stage scope')
            found.append((item['host_stage'],item.get('field')))
    require(found==expected and len(found)==306,'Exact306 host-stage receipts')
    return len(found)


def memory_audit(evidence,common,elf):
    if not (evidence/'memory.json').exists():return None
    memory=common.small_json(evidence/'memory.json')
    require(memory['status']=='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO','Recorded static gate')
    require(memory['expected_params']==common.small_json(evidence/'build/out.json')['params']=={k:str(v) for k,v in PARAMS.items()},'Exact parameter echo')
    images=[elf.elf_record(p,p.relative_to(evidence).as_posix(),common) for p in sorted((evidence/'build').rglob('*.elf'))]
    lookup={x['file'][6:]:x for x in images};declared={x['file'] for x in memory['images']}
    require(len(declared)==len(memory['images'])==memory['stored_all_images'],'Stored-image count')
    for item in memory['images']:
        actual=lookup[item['file']]
        require(item['sha256']==actual['sha256'] and item['low_memory_end']==actual['low_memory_end'],'Independent ELF bounds')
        require([{k:s[k] for k in ('name','address','bytes')} for s in item['allocated_low_sections']]==actual['sections'],'Independent ELF sections')
    generated=set(lookup)-declared
    require(generated<={'generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf'},'Only known generated images')
    compute=[x for x in images if x['category']=='compute']
    require(len(compute)==memory['stored_compute_images']>0,'Stored compute images')
    return dict(images=images,pre_runtime_images=len(declared),runtime_generated_images=sorted(generated),
                compute_static_end_min=min(x['low_memory_end'] for x in compute),
                compute_static_end_max=max(x['low_memory_end'] for x in compute),
                note='Stored image count is not PE count; section bounds do not measure stack or physical runtime.')


def audit(evidence):
    common,elf,oracle=helpers()
    require(common.identity(ROOT/'package-v1/package.tar.gz')==PACKAGE,'Prospective frozen package pin')
    require(sha(ROOT/'launch_tiny.py')==LAUNCHER_SHA,'Frozen launcher')
    manifest=common.small_json(ROOT/'package-v1/manifest.json');files=manifest['files']
    require(len(files)==18 and manifest==common.small_json(evidence/'package_manifest.json'),'18 packaged files/manifest')
    common.verify_archive(ROOT/'package-v1/package.tar.gz',files,{'package_manifest.json':common.identity(evidence/'package_manifest.json')})
    for name,identity in files.items():require(common.identity(common.local_path(evidence,name))==identity,'Packaged source '+name)
    for name,pin in PINS.items():require(files[name]['sha256']==pin,'Reviewed pin '+name)
    source_path=ROOT/'review/source-gate-v3/result.json'
    require(sha(source_path)==SOURCE_RECEIPT_SHA,'Reviewed source closure receipt')
    source=common.small_json(source_path)
    require(source['status']=='PASS' and len(source['source_inventory'])==13,'Reviewed13-source gate')
    for entry in source['source_inventory']:
        require(files['source/'+entry['path']]=={k:entry[k] for k in ('bytes','sha256')},'Exact reviewed source closure')
    prior_path=ROOT.parent/'sdk_principal192_v1/review/bundle-audit-v1/result.json'
    require(sha(prior_path)=='c59873b11aa699bab450d4eb50a1bb8b31281674e0d9d69f97e6066aca44f7f8','Prior independent source-reference qualification')
    prior=common.small_json(prior_path)
    require(prior['status']=='PASS_INDEPENDENT_NATIVE192_BUNDLE' and prior['manifest_sha256']==PINS['fixture.json'] and prior['arrays_sha256']==PINS['arrays.npz'],'Exact reference provenance')
    require(prior['matrix_coordinates_checked']==7180 and prior['exact_references']==384 and prior['conservative_rounding_depth']==34,'Reference qualification scope')
    retrieval=common.small_json(evidence/'retrieval_manifest.json')
    for name,identity in retrieval.items():require(common.identity(common.local_path(evidence,name))==identity,'Retrieved hash '+name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}==set(retrieval)|{'retrieval_manifest.json'},'Complete retrieved closure')
    common.verify_archive(ROOT/'launch-v1/returned.tar.gz',retrieval,{'retrieval_manifest.json':common.identity(evidence/'retrieval_manifest.json')})
    returned,omitted=common.verify_preserved_inventory(common.small_json(evidence/'preserved_inventory.json'),retrieval)
    launch=common.small_json(ROOT/'launch-v1/status.json')
    require(launch['returncode']==0 and launch['timeout'] is False,'Completed retrieval')
    intent=common.small_json(ROOT/'launch-v1/intent.json')
    require(intent['package_identity']==PACKAGE and intent['retry'] is False and intent['command'].count('ssh')==1 and 'ConnectionAttempts=1' in intent['command'],'One-transport intent')
    operation=common.small_json(evidence/'operation.json')
    processes={label:common.small_json(evidence/f'logs/{label}.status.json') for label in ('compile','runtime') if (evidence/f'logs/{label}.status.json').exists()}
    bootstrap=common.small_json(evidence/'bootstrap-runner-status.json')
    memory=memory_audit(evidence,common,elf)
    result=dict(status='PASS_INDEPENDENT_FAILED_NATIVE_ROWOWNED_TIMING_CUSTODY',package=PACKAGE,
                retrieved_files=len(retrieval),bounded_returned_bytes=returned,omitted_metadata_only=omitted,
                operation=operation,processes=processes,bootstrap=bootstrap,memory=memory,
                numerical_pass=False,timing_pass=False,driver_validator_called=False)
    if operation['status']!='PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS':
        result['runtime_files']=sorted(n for n in retrieval if n.startswith('runtime-output/'))
        result['scope']='Failed-operation custody only; partial outputs are not a completed timing/numerical result.'
        return result
    require(operation=={'status':'PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS','compile_invocations':1,'runtime_sessions_requested':1},'One build/session')
    require(bootstrap=={'outer_timeout':False,'forced_kill':False,'returncode':0},'Clean outer runner')
    compile_args=[common.SDK+'/cs_python','-B',common.FRONTEND,'--arch=wse3','./layout.csl',
        '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=15,10','--fabric-offsets=4,1','-o',REMOTE+'/build','--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0']
    require(processes['compile']['args']==compile_args,'Exact compiler argv')
    require(processes['runtime']['args']==[common.SDK+'/cs_python','-B',REMOTE+'/simulator_driver.py','--build',REMOTE+'/build','--fixture',REMOTE+'/fixture.json','--arrays',REMOTE+'/arrays.npz','--output',REMOTE+'/runtime-output'],'Exact runtime argv')
    for item in processes.values():
        require(item['returncode']==0 and not any(item[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','owned_descendants_after_exit')),'Clean process outcome')
        require(all(item[k] is None for k in ('monitor_error','termination_error','trace_inventory_error')),'No monitoring/cleanup failure')
    trace=common.small_json(evidence/'trace-state.json')
    require(trace['files']==[] and trace['total_bytes']==0 and memory is not None,'Trace/static gates')
    resource=common.small_json(evidence/'resource-preflight.json')
    require(resource['memory_bytes']['MemAvailable']>=2*1024**3 and resource['disk_free_bytes']>=1024**3,'Launch headroom receipt')
    with np.load(evidence/'arrays.npz',allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    for label in ('s','t'):row_owned(arrays,label)
    previous=old_outputs(common,oracle,arrays)
    capture=check_capture(evidence/'runtime-output',arrays,common,oracle,previous)
    result.update(status='PASS_INDEPENDENT_NATIVE192_ROWOWNED_TIMING_ACTUAL',numerical_pass=True,timing_pass=True,
        capture=capture,host_stage_records=stages(evidence/'logs/runtime.stderr'),trace_state=trace,
        caveats=['Reference PE clock intervals; no cross-PE clock-offset assumption.',
                 'Canonical row-owned interface includes168 values/RHS device redistribution, MP init, INIT and two phase collectives.',
                 'Wrapper-only includes outer reset and MP INIT; no isolated transpose cost by subtracting separately compiled controls.',
                 'Four exact bounded numerical products on one192-row principal slice, not fullwater or PCG.',
                 'Differences against prior/repeated outputs are reported; every output independently meets its fixed bound.',
                 'Static allocated sections are not measured stack or hardware performance.',
                 'This fixed scalar SpMV interface does not establish complete-solver speedup, stock equivalence, physical hardware or novelty.'])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture-complete',required=True,action='store_true');p.parse_args()
    evidence=ROOT/'device-evidence-v1'
    require((evidence/'retrieval_manifest.json').exists(),'Parent-confirmed completed retrieval required')
    out=HERE/'evidence';out.mkdir()
    result={'status':'FAIL_INDEPENDENT_NATIVE192_ROWOWNED_TIMING_AUDIT'}
    try:result.update(audit(evidence))
    except Exception as exc:result['error']=repr(exc)
    result['audit_source_sha256']=sha(__file__)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='memory'},indent=2))
    return 0 if result['status'].startswith('PASS') else 2


if __name__=='__main__':raise SystemExit(main())


