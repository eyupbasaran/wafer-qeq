"""Offline actual SDK-derived baseline audit, with no SDK/runtime imports.

Run only after completed local retrieval. Reuses authenticated, independently
audited native inputs and exact numerators; never rebuilds source references.
"""
from pathlib import Path
from fractions import Fraction
import argparse
import hashlib
import importlib.util
import json
import re
import struct
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
MANIFEST_SHA='4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7'
BUNDLE_SHA='165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
AUDIT_SHA='2fc8b4a9f3acf3879aa85d1e0849b9cb078bf80c0e7f6f7af7d47dd3e09e0dca'
COMMON_SHA='fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37'
PINNED={'fixture.json':MANIFEST_SHA,'arrays.npz':BUNDLE_SHA,
        'simulator_driver.py':'ab201795b9ed5c28b49f41a6152a7cd560a5e812aea9efcad874fa3ffee12900',
        'remote_runner.py':'433c3adf638b2c68df271c51c50ce577c08aa96e444ab75ae3753ce56f0b9d80',
        'elf_gate.py':'6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833'}
MATRIX={'mat_vals_buf':(2213,'f4'),'mat_rows_buf':(2213,'u2'),
        'mat_col_loc_buf':(75,'u2'),'mat_col_len_buf':(75,'u2'),
        'mat_col_idx_buf':(75,'u2'),'y_rows_init_buf':(120,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=2213,
            max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=120)
SEQUENCE=('s','t','s','t');GAMMA=Fraction(117,16777099)
REMOTE='/home/ubuntu/qeq-sdk-native-water-20260910-v1'
SDK='/home/ubuntu/software/cerebras/sdk/cs_sdk'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'


def require(ok,message):
    if not ok:raise ValueError(message)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(4*1024*1024),b''):h.update(data)
    return h.hexdigest()


def common_helpers():
    path=ROOT.parent/'water_spmv_v1/review/audit_actual.py'
    require(sha(path)==COMMON_SHA,'Preserved custody-helper digest')
    spec=importlib.util.spec_from_file_location('native_custody_helpers',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def exact(n,e):
    return Fraction(int(n)<<int(e)) if e>=0 else Fraction(int(n),1<<(-int(e)))


def check_numerical(actual,arrays,rhs):
    require(actual.dtype==np.dtype('f4') and actual.shape==(25,40,3),'Output dtype/shape')
    words=actual.view(np.uint32).ravel(order='C')
    failures=[];max_error=Fraction(0);max_ratio=Fraction(0)
    for row,w in enumerate(words):
        w=int(w);field=(w>>23)&255;mantissa=w&0x7fffff
        require(field!=255 and (field!=0 or mantissa==0),'Nonfinite/subnormal captured output')
        if field:mantissa|=1<<23
        if w>>31:mantissa=-mantissa
        value=exact(mantissa,-149 if field==0 else field-150)
        grid=int(arrays['product_grid_exponents'][row,rhs])
        target=exact(int(arrays['exact_sum_numerators'][row,rhs]),grid)
        scale=exact(int(arrays['abs_sum_numerators'][row,rhs]),grid)
        require(scale>=0 and grid>=-126,'Authenticated oracle domain')
        error=abs(value-target);bound=GAMMA*scale
        if error>bound:failures.append(row)
        max_error=max(max_error,error)
        if bound:max_ratio=max(max_ratio,error/bound)
    require(not failures,'Exact native numerical bound failed:'+str(failures[:12]))
    return dict(scalars=3000,violations=0,max_absolute_error=float(max_error),
                max_error_over_bound=float(max_ratio),acceptance='Exact integer-dyadic gamma117 comparison')


def expected_protocol():
    operations=[];records=[]
    def upload(name):operations.append(dict(operation='h2d',symbol=name,status='completed'))
    def download(label,name,kind,extent):
        operations.append(dict(operation='d2h',symbol=name,label=label,status='completed'))
        records.append((label,name,kind,extent))
    def launch(name):operations.append(dict(operation='launch',symbol=name,status='completed'))
    for name in MATRIX:upload(name)
    for name,(extent,kind) in MATRIX.items():download('initial-'+name,name,kind,extent)
    upload('y_local_buf');download('initial-y','y_local_buf','f4',3);launch('f_enable_tsc')
    for index,label in enumerate(SEQUENCE):
        prefix=f'call-{index:02d}-{label}';upload('x_tx_buf')
        download(prefix+'-x-before','x_tx_buf','f4',3);launch('f_spmv')
        download(prefix+'-y','y_local_buf','f4',3)
        download(prefix+'-x-after','x_tx_buf','f4',3)
    for name,(extent,kind) in MATRIX.items():download('final-'+name,name,kind,extent)
    return operations,records


def check_capture(output,arrays,helper):
    capture=helper.small_json(output/'capture.json')
    operations,expected=expected_protocol()
    require(len(operations)==50 and len(expected)==31,'Independent protocol inventory')
    require(capture['error'] is None and capture['stop_error'] is None,'Partial/failed SDK capture')
    require(capture['operations']==operations and len(capture['records'])==31,'Actual operation order/count')
    require(len(capture['calls'])==4,'Missing scalar-call records')
    raw={};upper=[]
    for item,(label,name,kind,extent) in zip(capture['records'],expected):
        require(item['label']==label and item['symbol']==name and item['complete'] is True
                and item['file']=='raw/'+label+'.npz','Raw record identity/completeness')
        path=helper.local_path(output,item['file'])
        require(helper.identity(path)==dict(bytes=item['bytes'],sha256=item['sha256']),'Raw record custody')
        with np.load(path,allow_pickle=False) as z:
            require(z.files==[name],'Raw symbol set');a=z[name].copy()
        dtype=np.dtype('u4' if kind=='u2' else 'f4')
        require(a.shape==(25,40,extent) and a.dtype==dtype and item['dtype']==a.dtype.str
                and item['shape']==list(a.shape),'Raw array dtype/shape')
        raw[label]=a
        target=None
        if name in MATRIX:target=arrays['input_'+name]
        elif label=='initial-y':target=np.full((25,40,3),-12345.25,dtype=np.float32)
        elif name=='x_tx_buf':target=arrays['input_x_'+label.split('-')[2]]
        if target is not None:
            if kind=='u2':
                require(np.array_equal(a&0xffff,target.astype(np.uint32)),'Native16 echo mismatch:'+label)
                upper.append(dict(label=label,nonzero_upper16=int(np.count_nonzero(a>>16))))
            else:require(np.array_equal(a.view(np.uint32),target.view(np.uint32)),'FP32 echo mismatch:'+label)
    expected_paths={item['file'] for item in capture['records']}
    require({p.relative_to(output).as_posix() for p in (output/'raw').rglob('*') if p.is_file()}==expected_paths,
            'Unlisted/missing partial/raw files')
    numerical=[]
    for index,label in enumerate(SEQUENCE):
        prefix=f'call-{index:02d}-{label}';rhs=0 if label=='s' else 1
        report=check_numerical(raw[prefix+'-y'],arrays,rhs)
        report.update(index=index,label=label);numerical.append(report)
        verdict=helper.small_json(output/(prefix+'-validation.json'))
        require(verdict==capture['calls'][index] and verdict['accepted'] is True
                and verdict['scalars']==3000 and verdict['failed_rows']==[]
                and verdict['index']==index and verdict['label']==label
                and verdict['raw_label']==prefix+'-y','Driver verdict/capture mismatch')
        require(verdict['max_absolute_error']==report['max_absolute_error']
                and verdict['max_error_over_bound']==report['max_error_over_bound'],'Driver numerical summary mismatch')
    repeat={label:int(np.count_nonzero(raw[f'call-{a:02d}-{label}-y'].view(np.uint32)
                                    !=raw[f'call-{b:02d}-{label}-y'].view(np.uint32)))
            for label,a,b in (('s',0,2),('t',1,3))}
    return dict(raw_records=31,operations=50,scalar_calls=4,output_scalars=12000,
                numerical=numerical,repeat_bit_differences=repeat,
                repeat_note='Repeat bit equality is diagnostic; every call independently passes its exact bound.',
                native16_echo_upper_bits=upper),capture


def check_stages(path,helper):
    ops,_=expected_protocol()
    expected=[(n,None) for n in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
    for item in ops:
        name=item['operation'];field=item.get('label',item['symbol'])
        prefix='entrypoint' if name=='launch' else name
        expected.extend([(prefix+'_begin',field),(prefix+'_end',field)])
    expected.extend([('stop_begin',None),('stop_end',None)])
    found=[]
    with path.open(encoding='utf8') as f:
        for line in f:
            require(len(line)<1024*1024,'Unexpected long runtime log line')
            try:record=json.loads(line)
            except json.JSONDecodeError:continue
            if isinstance(record,dict) and 'host_stage' in record:
                require(record['scope']=='orchestration progress only','Stage scope')
                found.append((record['host_stage'],record.get('field')))
    require(found==expected and len(found)==108,'Host-stage receipt order/count')
    return len(found)


def independent_elf(path,name,is_compute):
    require(path.stat().st_size<4*1024*1024,'Unexpected large stored ELF')
    data=path.read_bytes();require(len(data)>=64 and data[:6]==b'\x7fELF\x02\x01','ELF format')
    phoff,shoff=struct.unpack_from('<QQ',data,32)
    eh,phsize,phcount,shsize,shcount,names=struct.unpack_from('<HHHHHH',data,52)
    require(eh==64 and phsize==56 and phcount>0 and phoff+phsize*phcount<=len(data),'Program table bounds')
    require(shsize==64 and 0<names<shcount and shoff+shsize*shcount<=len(data),'Section table bounds')
    rows=[struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*64) for i in range(shcount)]
    st=rows[names];require(st[4]+st[5]<=len(data),'String table bounds');strings=data[st[4]:st[4]+st[5]]
    low=[];high=[]
    for row in rows:
        ni,kind,flags,addr,at,size=row[:6]
        require(ni<len(strings) and b'\0' in strings[ni:],'Section name bounds')
        section=strings[ni:].split(b'\0',1)[0].decode()
        if kind!=8:require(at+size<=len(data),'Section file bounds')
        if flags&2 and size:
            item=dict(name=section,address=addr,bytes=size,type=kind)
            if addr<49152:require(addr+size<=49152,'Static section exceeds48KiB');low.append(item)
            else:high.append(item)
    require(low and (not is_compute or any(x['name']=='.text' for x in low)),'Missing allocated compute sections')
    ordered=sorted(low,key=lambda x:x['address'])
    for a,b in zip(ordered,ordered[1:]):require(a['address']+a['bytes']<=b['address'],'Section overlap')
    groups={}
    for i in range(phcount):
        kind,flags,at,vaddr,paddr,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',data,phoff+56*i)
        require(at+filesz<=len(data),'Program file bounds')
        if kind==1:
            require(filesz<=memsz,'Load size')
            if vaddr<49152:require(vaddr+memsz<=49152,'Load segment exceeds48KiB')
            groups.setdefault(paddr,[]).append((flags,at,vaddr,filesz,memsz,align))
    require(groups,'No stored load segments');templates=list(groups.values())
    return dict(file=name,sha256=sha(path),bytes=len(data),allocated_low_sections=low,excluded_high_sections=high,
                low_memory_end=max(x['address']+x['bytes'] for x in low),program_header_count=phcount,
                distinct_load_destination_tokens=len(groups),destination_tokens=[hex(x) for x in sorted(groups)],
                load_segments_per_token=[len(groups[x]) for x in sorted(groups)],
                identical_load_templates_per_token=all(x==templates[0] for x in templates))


def audit(evidence,expected_package_sha):
    helper=common_helpers()
    require(re.fullmatch('[0-9a-f]{64}',expected_package_sha) is not None,'Reviewed package SHA required')
    package=ROOT/'package-v1/package.tar.gz';package_id=helper.small_json(ROOT/'package-v1/identity.json')
    require(package_id['sha256']==expected_package_sha and helper.identity(package)==package_id,'Package pin')
    pm=helper.small_json(ROOT/'package-v1/manifest.json');files=pm['files']
    require(helper.small_json(evidence/'package_manifest.json')==pm,'Package manifest custody')
    helper.verify_archive(package,files,{'package_manifest.json':helper.identity(evidence/'package_manifest.json')})
    for name,item in files.items():
        require(helper.identity(helper.local_path(evidence,name))==helper.file_entry(item),'Packaged file changed:'+name)
    for name,pin in PINNED.items():require(files[name]['sha256']==pin,'Reviewed source pin:'+name)
    fixture=helper.small_json(evidence/'fixture.json')
    for name,record in fixture['source_files'].items():
        require(files['source/'+name]['sha256']==record['candidate_sha256'],'Selected derivative source:'+name)
    retrieved=helper.small_json(evidence/'retrieval_manifest.json')
    for name,item in retrieved.items():
        require(helper.identity(helper.local_path(evidence,name))==helper.file_entry(item),'Retrieved file changed:'+name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
            ==set(retrieved)|{'retrieval_manifest.json'},'Local retrieval completeness')
    helper.verify_archive(ROOT/'launch-v1/returned.tar.gz',retrieved,
                          {'retrieval_manifest.json':helper.identity(evidence/'retrieval_manifest.json')})
    inventory=helper.small_json(evidence/'preserved_inventory.json')
    returned_bytes,excluded=helper.verify_preserved_inventory(inventory,retrieved)
    require(not any('simfab_traces' in helper.relative_name(n).parts for n in inventory['files']),
            'Preserved trace stream exists')
    prior=helper.small_json(HERE/'bundle-audit-v1/result.json')
    require(prior['status']=='PASS_INDEPENDENT_NATIVE_BUNDLE' and prior['manifest_sha256']==MANIFEST_SHA
            and prior['bundle_sha256']==BUNDLE_SHA and prior['source_sha256']==SOURCE_SHA
            and sha(HERE/'audit_native_bundle.py')==prior['audit_script_sha256']==AUDIT_SHA,
            'Independent native reference audit custody')
    with np.load(evidence/'arrays.npz',allow_pickle=False) as z:arrays={n:z[n].copy() for n in z.files}
    capture_result,capture=check_capture(evidence/'runtime-output',arrays,helper)
    stages=check_stages(evidence/'logs/runtime.stderr',helper)
    result=helper.small_json(evidence/'runtime-output/result.json')
    require(result['status']=='PASS_NATIVE_SDK_WATER_S_T_S_T' and result['scalar_calls']==4
            and result['output_scalars']==12000 and result['raw_record_count']==31
            and result['calls']==capture['calls'],'Runtime result')
    operation=helper.small_json(evidence/'operation.json')
    require(operation==dict(status='PASS_NATIVE_SDK_WATER_S_T_S_T',compile_invocations=1,runtime_sessions_requested=1),
            'Single operation outcome')
    compile_args=[SDK+'/cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
                  '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),
                  '--fabric-dims=47,27','--fabric-offsets=4,1','-o',REMOTE+'/build','--memcpy','--channels','1',
                  '--width-west-buf=0','--width-east-buf=0']
    runtime_args=[SDK+'/cs_python','-B',REMOTE+'/simulator_driver.py','--build',REMOTE+'/build',
                  '--fixture',REMOTE+'/fixture.json','--arrays',REMOTE+'/arrays.npz','--output',REMOTE+'/runtime-output']
    for label,argv in (('compile',compile_args),('runtime',runtime_args)):
        process=helper.small_json(evidence/f'logs/{label}.status.json')
        require(process['args']==argv and process['returncode']==0 and process['timeout'] is False
                and process['trace_limit_exceeded'] is False,'Process outcome/args:'+label)
        for key in ('monitor_error','termination_error','trace_inventory_error'):
            require(process[key] is None,'Process monitor error:'+label)
    require(helper.small_json(ROOT/'launch-v1/status.json')['returncode']==0,'Transport outcome')
    trace=helper.small_json(evidence/'trace-state.json')
    require(trace['files']==[] and trace['total_bytes']==0,'Trace suppression')
    resource=helper.small_json(evidence/'resource-preflight.json')
    require(resource['minimum_available_memory_bytes']==2*1024**3 and resource['minimum_disk_free_bytes']==1024**3
            and resource['memory_bytes']['MemAvailable']>=2*1024**3 and resource['disk_free_bytes']>=1024**3,
            'Launch resource preflight')
    params=helper.small_json(evidence/'build/out.json')['params']
    require({k:str(v) for k,v in params.items()}=={k:str(v) for k,v in PARAMS.items()},'Complete build parameter echo')
    memory=helper.small_json(evidence/'memory.json')
    require(memory['status']=='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO'
            and memory['expected_params']=={k:str(v) for k,v in PARAMS.items()},'Stored-image memory gate')
    elf_paths=sorted((evidence/'build').rglob('*.elf'))
    require(len(elf_paths)==memory['stored_all_images'] and elf_paths,'All stored image inventory')
    names={p.relative_to(evidence/'build').as_posix() for p in elf_paths}
    require(names=={x['file'] for x in memory['images']} and len(names)==len(memory['images']),'Missing/duplicate stored ELF')
    records={r['file']:r for r in memory['images']};ends=[];compute=0
    for p in elf_paths:
        name=p.relative_to(evidence/'build').as_posix();is_compute=p.parent==evidence/'build/bin'
        actual=independent_elf(p,name,is_compute)
        require(actual==records[name],'Independent ELF parse mismatch:'+name)
        compute+=is_compute;ends.append(actual['low_memory_end'])
    require(compute==memory['stored_compute_images'] and compute>0 and max(ends)==memory['max_low_memory_end']
            and min(ends)==memory['min_low_memory_end'] and memory['sram_limit_bytes']==49152,'Memory summary')
    require(memory['placement_observations']['authoritative_paddr_coordinate_encoding_verified'] is False,
            'Unsupported authoritative placement claim')
    return dict(status='PASS_INDEPENDENT_ACTUAL_NATIVE_BASELINE',package_sha256=expected_package_sha,
                manifest_sha256=MANIFEST_SHA,bundle_sha256=BUNDLE_SHA,package_source_files=len(files),
                retrieved_files_verified=len(retrieved),retrieved_bytes=sum(x['bytes'] for x in retrieved.values()),
                bounded_returned_bytes_before_inventory=returned_bytes,excluded_remote_files=excluded,
                inventory_caveat='Excluded hashes are remote-reported; tmp is outside inventory. No local verification of excluded bytes.',
                capture=capture_result,host_stage_receipts=stages,trace_state=trace,resource_preflight=resource,
                stored_elf_images=len(ends),stored_compute_images=compute,min_static_end=min(ends),max_static_end=max(ends),
                actual_output_positions_checked=12000,independent_source_rows=3000,
                limitations=['Stored-image static limits do not certify dynamic stack or routing/liveness.',
                             'PE-coordinate interpretation of ELF p_paddr remains inferred; no image-count-as-PE-count claim.',
                             'All3000 native outputs are checked on every call, separately from image placement observations.',
                             'SDK-derived native-input correctness only; no timing, redistribution, full solve, stock-equivalence or chemistry-generalization claim.'],
                shared_custody_helper_sha256=COMMON_SHA,driver_numerical_called=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,default=ROOT/'device-evidence-v1')
    p.add_argument('--expected-package-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    require((args.evidence/'retrieval_manifest.json').is_file(),'Actual native evidence unavailable')
    require(args.output.resolve().is_relative_to(HERE.resolve()),'Review output namespace')
    args.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_INDEPENDENT_ACTUAL_NATIVE_BASELINE',scope='Offline read-only actual evidence audit; no SDK/SSH.')
    try:result.update(audit(args.evidence,args.expected_package_sha))
    except Exception as exc:result['error']=repr(exc)
    result['review_script_sha256']=sha(Path(__file__))
    with (args.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
