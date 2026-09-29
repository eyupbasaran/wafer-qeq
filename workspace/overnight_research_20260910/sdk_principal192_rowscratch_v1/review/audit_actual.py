"""Read-only native192 rowscratch evidence audit; no driver/SDK/solver calls."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
REMOTE='/home/ubuntu/qeq-sdk-principal192-rowscratch-20260910-v1'
PACKAGE={'bytes':110300,'sha256':'b3e64888cd0fb0d9cdc1e37a833dfd37d87eb6d362ec9b6ddf4324370df8c4f3'}
PINS={'fixture.json':'e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1',
      'arrays.npz':'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093',
      'simulator_driver.py':'26e02b7bd0a3d658ba2a073f11eb805e8be3a0262828285b1a065980e75693cb',
      'remote_runner.py':'bdf5f92ef97a4c6e189aaf41b96f4f81de2a2581df562d3e86d699fb7f2d3ee5',
      'elf_gate.py':'6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833'}
PE='benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl'
PE_SHA='c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3'
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
ECHO_ORDER=['local_nnz','local_nnz_cols','local_nnz_rows','mat_vals_buf','mat_rows_buf',
            'mat_col_loc_buf','mat_col_len_buf','mat_col_idx_buf','y_rows_init_buf']
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,max_local_nnz_cols=24,
            max_local_nnz_rows=24,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24)
SEQUENCE=('s','t','s','t')
GAMMA=Fraction(34,16777182)

def require(ok,message):
    if not ok:raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def load(path,pin,name):
    require(sha(path)==pin,'Authenticated helper '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def helpers():
    common=load(ROOT.parent/'water_spmv_v1/review/audit_actual.py',
                'fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37','native192_custody')
    elf=load(ROOT.parent/'water_spmv_v1/review/audit_recovered_compile.py',
             'a2fe05d841cf996d18b7f004d30f6948ba90a972df446e07f892fa55f9f0128b','native192_elf')
    return common,elf

def dyadic(n,e):
    n,e=int(n),int(e)
    return Fraction(n<<e) if e>=0 else Fraction(n,1<<-e)

def numerical(actual,arrays,rhs):
    require(rhs in (0,1) and actual.shape==(8,8,3) and actual.dtype==np.dtype('f4'),'Numerical ABI')
    maximum=Fraction(0);ratio=Fraction(0)
    for row,word in enumerate(actual.view('u4').ravel()):
        word=int(word);exponent=(word>>23)&255;mantissa=word&0x7fffff
        require(exponent!=255 and (exponent!=0 or mantissa==0),'Nonfinite/subnormal output')
        if exponent:mantissa|=1<<23
        if word>>31:mantissa=-mantissa
        value=dyadic(mantissa,-149 if exponent==0 else exponent-150)
        grid=int(arrays['product_grid_exponents'][row,rhs])
        target=dyadic(arrays['exact_sum_numerators'][row,rhs],grid)
        scale=dyadic(arrays['abs_sum_numerators'][row,rhs],grid)
        require(grid>=-126 and scale>=0,'Authenticated normal-grid domain')
        error=abs(value-target);bound=GAMMA*scale
        require(error<=bound,'Exact gamma34 bound row '+str(row))
        maximum=max(maximum,error)
        if bound:ratio=max(ratio,error/bound)
    return dict(scalars=192,max_absolute_error=float(maximum),max_error_over_bound=float(ratio))

def protocol():
    ops=[];records=[]
    def upload(name):ops.append(dict(operation='h2d',symbol=name,status='completed'))
    def launch(name):ops.append(dict(operation='launch',symbol=name,status='completed'))
    def download(label,name,kind,extent):
        ops.append(dict(operation='d2h',symbol=name,label=label,status='completed'))
        records.append((label,name,kind,extent))
    for name in MATRIX:upload(name)
    for name in ECHO_ORDER:
        extent,kind=MATRIX[name];download('initial-'+name,name,kind,extent)
    upload('y_local_buf');download('initial-y','y_local_buf','f4',3);launch('f_enable_tsc')
    for index,label in enumerate(SEQUENCE):
        prefix=f'call-{index:02d}-{label}'
        upload('x_tx_buf');download(prefix+'-x-before','x_tx_buf','f4',3);launch('f_spmv')
        download(prefix+'-y','y_local_buf','f4',3);download(prefix+'-x-after','x_tx_buf','f4',3)
    for name,(extent,kind) in MATRIX.items():download('final-'+name,name,kind,extent)
    return ops,records

def check_capture(output,arrays,common):
    capture=common.small_json(output/'capture.json');ops,expected=protocol()
    require(capture['error'] is None and capture['stop_error'] is None,'Failed or partial capture')
    require(capture['operations']==ops and len(ops)==50,'Exact operation order')
    require(len(capture['records'])==len(expected)==31 and len(capture['calls'])==4,'Full call/raw inventory')
    raw={};upper=[];words=0;names={'capture.json','result.json'}
    for item,(label,name,kind,extent) in zip(capture['records'],expected):
        file='raw/'+label+'.npz';names.add(file)
        require(item['label']==label and item['symbol']==name and item['file']==file and item['complete'] is True,'Complete ordered raw identity')
        path=common.local_path(output,file)
        require(common.identity(path)=={k:item[k] for k in ('bytes','sha256')},'Raw identity')
        with np.load(path,allow_pickle=False) as z:
            require(z.files==[name],'Single raw symbol');a=z[name].copy()
        require(a.shape==(8,8,extent) and a.dtype==np.dtype('u4' if kind=='u2' else 'f4'),'Raw ABI')
        require(item['shape']==list(a.shape) and item['dtype']==a.dtype.str,'Raw ABI receipt')
        target=arrays['input_'+name] if name in MATRIX else np.full((8,8,3),-12345.25,dtype='f4') if label=='initial-y' else arrays['input_x_'+label.split('-')[2]] if name=='x_tx_buf' else None
        if target is not None:
            if kind=='u2':
                require(np.array_equal(a&65535,target.astype('u4')),'Native16 echo '+label)
                upper.append(dict(label=label,nonzero_upper16=int(np.count_nonzero(a>>16))))
            else:require(np.array_equal(a.view('u4'),target.view('u4')),'FP32 echo '+label)
        raw[label]=a;words+=a.size
    calls=[]
    for index,label in enumerate(SEQUENCE):
        prefix=f'call-{index:02d}-{label}';report=numerical(raw[prefix+'-y'],arrays,int(label=='t'))
        name=prefix+'-validation.json';names.add(name);saved=common.small_json(output/name)
        require(saved==capture['calls'][index] and saved['accepted'] is True and saved['failed_rows']==[], 'Call receipt')
        require(saved['index']==index and saved['label']==label and saved['raw_label']==prefix+'-y','Call identity')
        require(all(saved[k]==v for k,v in report.items()),'Exact independent numerical summary')
        calls.append(dict(index=index,label=label,**report))
    require({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==names,'Exact runtime output inventory')
    result=common.small_json(output/'result.json')
    require(result['status']=='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T' and result['scalar_calls']==4 and result['output_scalars']==768 and result['raw_record_count']==31 and result['calls']==capture['calls'],'Runtime result')
    repeats={label:int(np.count_nonzero(raw[f'call-{a:02d}-{label}-y'].view('u4')!=raw[f'call-{b:02d}-{label}-y'].view('u4'))) for label,a,b in (('s',0,2),('t',1,3))}
    return dict(raw_records=31,raw_words=words,operations=50,scalar_calls=4,output_scalars=768,
                numerical=calls,repeat_bit_differences=repeats,native16_nonzero_upper_staging=upper)

def stages(path):
    expected=[(n,None) for n in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
    ops,_=protocol()
    for item in ops:
        prefix='entrypoint' if item['operation']=='launch' else item['operation'];field=item.get('label',item['symbol'])
        expected.extend([(prefix+'_begin',field),(prefix+'_end',field)])
    expected.extend([('stop_begin',None),('stop_end',None)])
    found=[]
    for line in path.read_text().splitlines():
        try:item=json.loads(line)
        except json.JSONDecodeError:continue
        if isinstance(item,dict) and 'host_stage' in item:
            require(item['scope']=='orchestration progress only','Host-only marker scope')
            found.append((item['host_stage'],item.get('field')))
    require(found==expected and len(found)==108,'Exact host-stage receipts')
    return len(found)

def audit(evidence):
    common,elf=helpers()
    require(common.identity(ROOT/'package-v1/package.tar.gz')==PACKAGE,'Frozen package')
    require(sha(ROOT/'launch_tiny.py')=='b12456db6865e53a75c7a80baf13eabc877dda9787c0c2a502ff2de9c8986108','Frozen launcher')
    pm=common.small_json(ROOT/'package-v1/manifest.json');files=pm['files']
    require(len(files)==16 and pm==common.small_json(evidence/'package_manifest.json'),'Returned package manifest')
    common.verify_archive(ROOT/'package-v1/package.tar.gz',files,{'package_manifest.json':common.identity(evidence/'package_manifest.json')})
    for name,identity in files.items():require(common.identity(common.local_path(evidence,name))==identity,'Packaged bytes '+name)
    for name,pin in PINS.items():require(files[name]['sha256']==pin,'Reviewed source pin '+name)
    oldpath=ROOT.parent/'sdk_principal192_v1/review/bundle-audit-v1/result.json'
    require(sha(oldpath)=='c59873b11aa699bab450d4eb50a1bb8b31281674e0d9d69f97e6066aca44f7f8','Prior independent matrix/reference audit')
    prior=common.small_json(oldpath)
    require(prior['status']=='PASS_INDEPENDENT_NATIVE192_BUNDLE' and prior['manifest_sha256']==PINS['fixture.json'] and prior['arrays_sha256']==PINS['arrays.npz'],'Frozen source-reference custody')
    require(prior['matrix_coordinates_checked']==7180 and prior['exact_references']==384 and prior['conservative_rounding_depth']==34,'Independent matrix/reference scope')
    for name,pin in prior['source_files'].items():
        name=name.replace('\\','/')
        require(files['source/'+name]['sha256']==(PE_SHA if name==PE else pin),'Only declared rowscratch source intervention')
    retrieval=common.small_json(evidence/'retrieval_manifest.json')
    for name,identity in retrieval.items():require(common.identity(common.local_path(evidence,name))==identity,'Retrieved identity '+name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}==set(retrieval)|{'retrieval_manifest.json'},'Exact retrieved inventory')
    common.verify_archive(ROOT/'launch-v1/returned.tar.gz',retrieval,{'retrieval_manifest.json':common.identity(evidence/'retrieval_manifest.json')})
    returned,omitted=common.verify_preserved_inventory(common.small_json(evidence/'preserved_inventory.json'),retrieval)
    launch=common.small_json(ROOT/'launch-v1/status.json')
    require(launch['returncode']==0 and launch['timeout'] is False,'Successful completed retrieval')
    operation=common.small_json(evidence/'operation.json')
    processes={label:common.small_json(evidence/f'logs/{label}.status.json') for label in ('compile','runtime') if (evidence/f'logs/{label}.status.json').exists()}
    report=dict(status='PASS_INDEPENDENT_FAILED_OPERATION_CUSTODY',operation=operation,processes=processes,
                package=PACKAGE,retrieved_files=len(retrieval),bounded_returned_bytes=returned,omitted_metadata_only=omitted,
                numerical_pass=False,driver_validator_called=False)
    images=[]
    if (evidence/'memory.json').exists():
        memory=common.small_json(evidence/'memory.json')
        require(memory['status']=='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO','Stored ELF gate')
        require(memory['expected_params']==common.small_json(evidence/'build/out.json')['params']=={k:str(v) for k,v in PARAMS.items()},'Exact compiled parameters')
        images=[elf.elf_record(p,p.relative_to(evidence).as_posix(),common) for p in sorted((evidence/'build').rglob('*.elf'))]
        lookup={x['file'][6:]:x for x in images};declared={x['file'] for x in memory['images']}
        require(len(declared)==len(memory['images'])==memory['stored_all_images'],'Static report inventory')
        for item in memory['images']:
            actual=lookup[item['file']]
            require(item['sha256']==actual['sha256'] and item['low_memory_end']==actual['low_memory_end'],'Independent ELF identity/end')
            require([{k:s[k] for k in ('name','address','bytes')} for s in item['allocated_low_sections']]==actual['sections'],'Independent allocated sections')
        generated=set(lookup)-declared
        require(generated<= {'generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf'},'Only known runtime-generated images')
        require(sum(x['category']=='compute' for x in images)==memory['stored_compute_images']>0,'Compute image accounting')
        report.update(images=images,pre_runtime_images=len(declared),runtime_generated_images=sorted(generated),
                      compute_static_end_max=max(x['low_memory_end'] for x in images if x['category']=='compute'))
    if (evidence/'trace-state.json').exists():
        trace=common.small_json(evidence/'trace-state.json');report['trace_state']=trace
    if operation['status']!='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T':
        report['runtime_files']=sorted(n for n in retrieval if n.startswith('runtime-output/'))
        report['scope']='Failed operation custody/static evidence only; no numerical or completion assertion.'
        return report
    require(operation==dict(status='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T',compile_invocations=1,runtime_sessions_requested=1),'Single successful session')
    argv=[common.SDK+'/cs_python','-B',common.FRONTEND,'--arch=wse3','./layout.csl',
          '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=15,10','--fabric-offsets=4,1','-o',REMOTE+'/build','--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0']
    require(processes['compile']['args']==argv,'Exact compiler invocation')
    require(processes['runtime']['args']==[common.SDK+'/cs_python','-B',REMOTE+'/simulator_driver.py','--build',REMOTE+'/build','--fixture',REMOTE+'/fixture.json','--arrays',REMOTE+'/arrays.npz','--output',REMOTE+'/runtime-output'],'Exact runtime invocation')
    for item in processes.values():
        require(item['returncode']==0 and not any(item[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded')),'Clean subprocess outcome')
        require(all(item[k] is None for k in ('monitor_error','termination_error','trace_inventory_error')),'No monitoring/termination error')
    require(images and report['trace_state']['files']==[] and report['trace_state']['total_bytes']==0,'Static and trace gates')
    resource=common.small_json(evidence/'resource-preflight.json')
    require(resource['minimum_available_memory_bytes']==2*1024**3 and resource['minimum_disk_free_bytes']==1024**3 and resource['memory_bytes']['MemAvailable']>=2*1024**3 and resource['disk_free_bytes']>=1024**3,'Launch headroom')
    with np.load(evidence/'arrays.npz',allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    checked=check_capture(evidence/'runtime-output',arrays,common)
    report.update(status='PASS_INDEPENDENT_NATIVE192_ROWSCRATCH_ACTUAL',numerical_pass=True,capture=checked,
                  host_stage_records=stages(evidence/'logs/runtime.stderr'),resource_preflight=resource,
                  caveats=['Repeat bit equality is reported, not required beyond the fixed exact bound.',
                           'Stored program image count is not PE count;64PE output coverage is independently checked.',
                           'Static images do not certify stack, physical alignment or complete-solver fit.',
                           'One192-row matrix slice, not an independent192-atom physical workload.',
                           'SDK-derived adapted baseline; no timing, redistribution, full solve, stock-equivalence or generality claim.',
                           'Excluded evidence hashes are remote metadata only; tmp lies outside preserved inventory.'])
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--capture-complete',action='store_true',required=True)
    args=parser.parse_args();evidence=ROOT/'device-evidence-v1'
    require((evidence/'retrieval_manifest.json').exists(),'Parent-confirmed complete capture required')
    out=HERE/'actual-evidence-v1';out.mkdir(exist_ok=False)
    report={'status':'FAIL_INDEPENDENT_NATIVE192_ROWSCRATCH_AUDIT'}
    try:report.update(audit(evidence))
    except Exception as exc:report['error']=repr(exc)
    report['audit_source_sha256']=sha(Path(__file__))
    with (out/'result.json').open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in report.items() if k not in ('images',)},indent=2))
    return 0 if report['status'].startswith('PASS') else 2

if __name__=='__main__':raise SystemExit(main())
