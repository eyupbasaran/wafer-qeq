"""Local audit-schema v2: exact ten-file package plus final driver pin.

Preserves audit_actual.py and actual-audit-v1 unchanged; no remote action.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import traceback
import numpy as np
from audit_fixture import verify, EXTENTS, equal, sha, read, HERE
from independent_model import need

REMOTE='/home/ubuntu/qeq-device-row-tree-20260910-v1'
PE_SHA='79189bdfdae8c55f243f345661e8ff068523c1d0a9890f84629b04e402764eaa'
LAYOUT_SHA='6790e34bf7de68f667c6262512ee5cf65c374b30162afd7a45f56a5bb9d106ec'
MODEL_SHA='ed34db01dddbfacd34cc45d71a8b61d0c5c0aef97f998cbfc400552eac59d0df'


def imported(path,pin,name):
    need(sha(path)==pin,'qualified helper '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def helpers():
    root=HERE.parent/'water_spmv_v1/review'
    common=imported(root/'audit_actual.py','fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37','row_tree_custody_helper')
    elf=imported(root/'audit_recovered_compile.py','a2fe05d841cf996d18b7f004d30f6948ba90a972df446e07f892fa55f9f0128b','row_tree_elf_helper')
    return common,elf


def protocol():
    ops=[];records=[]
    def h(name,purpose):ops.append(dict(operation='h2d',symbol=name,purpose=purpose,status='completed'))
    def d(label,name,extent):
        ops.append(dict(operation='d2h',symbol=name,label=label,status='completed'));records.append((label,name,extent))
    for k in ('coefficient_bits','q_bits'):h(k,'static_input')
    for k in ('coefficient_bits','q_bits'):d('initial-'+k,k,512)
    for e in (1,2):
        prefix=f'epoch-{e}';h('row_config','epoch_input')
        for k in EXTENTS:h(k,'output_poison')
        for k,n in [('coefficient_bits',512),('q_bits',512),('row_config',4)]:d(prefix+'-'+k+'-before',k,n)
        ops.append(dict(operation='launch',symbol='fmain',epoch=e,status='completed'))
        for k,n in EXTENTS.items():d(prefix+'-'+k,k,n)
        for k,n in [('coefficient_bits',512),('q_bits',512),('row_config',4)]:d(prefix+'-'+k+'-after',k,n)
    for k in ('coefficient_bits','q_bits'):d('final-'+k,k,512)
    return ops,records


def captured(output,expect):
    cap=read(output/'capture.json');result=read(output/'result.json');ops,records=protocol()
    need(cap['error'] is None and cap['stop_error'] is None,'complete clean runtime')
    need(cap['operations']==ops and len(ops)==38,'exact two-call operation sequence')
    need(len(cap['records'])==len(records)==24,'complete24 records')
    raw={};words=0;closure={'capture.json','result.json'}
    for receipt,(label,symbol,extent) in zip(cap['records'],records):
        need(receipt['label']==label and receipt['symbol']==symbol and receipt['complete'] is True,'raw identity/order')
        name='raw/'+label+'.npz';need(receipt['file']==name,'relative raw name');path=output/name;closure.add(name)
        need(sha(path)==receipt['sha256'] and path.stat().st_size==receipt['bytes'],'raw custody')
        with np.load(path,allow_pickle=False) as z:
            need(z.files==[symbol],'raw one-symbol key');a=z[symbol].copy()
        need(a.dtype==np.uint32 and a.shape==(2,2,extent),'raw32 grid ABI')
        need(receipt['shape']==list(a.shape) and receipt['dtype']==a.dtype.str,'record ABI')
        if symbol in expect['inputs']:target=expect['inputs'][symbol]
        else:
            epoch=int(label.split('-')[1])
            if symbol=='row_config':target=expect['configs'][epoch]
            elif symbol=='status':target=expect['statuses'][epoch]
            else:target=expect['outputs'][symbol]
        equal(a,target,'actual '+label);raw[label]=a;words+=a.size
    need(words==41120,'raw input/output word coverage')
    epoch_receipts=[]
    for e in (1,2):
        name=f'epoch-{e}-validation.json';closure.add(name)
        expected=dict(status='PASS_DEVICE_ROW_TREE_EPOCH',epoch=e,owners=4,checked_output_words=8240,active_and_padding_bits_checked=True)
        need(read(output/name)==expected,'per-epoch exact receipt');epoch_receipts.append(expected)
    need(cap['epochs']==epoch_receipts==result['epochs'],'epoch receipt closure')
    need(result['status']=='PASS_DEVICE_ROW_TREE_TWO_EPOCHS','runtime status')
    for k,v in dict(entrypoint_calls=2,owners=4,output_words=16480,raw_record_count=24,raw_words=41120,operation_count=38).items():need(result[k]==v,'runtime count '+k)
    need({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==closure,'runtime exact output closure')
    repeats={k:int(np.count_nonzero(raw['epoch-1-'+k]!=raw['epoch-2-'+k])) for k in ('products','tree_nodes','prefix')}
    need(not any(repeats.values()),'exact epoch arithmetic repeat')
    return dict(raw_records=24,raw_words=41120,arithmetic_and_status_words=16480,operations=38,entrypoint_calls=2,
                repeat_arithmetic_bit_differences=repeats)


def stage_check(path):
    expected=[(k,None) for k in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
    for op in protocol()[0]:
        prefix='entrypoint' if op['operation']=='launch' else op['operation'];field=op.get('label',op['symbol'])
        expected.extend([(prefix+'_begin',field),(prefix+'_end',field)])
    expected.extend([('stop_begin',None),('stop_end',None)])
    found=[]
    for line in path.read_text().splitlines():
        try:item=json.loads(line)
        except json.JSONDecodeError:continue
        if isinstance(item,dict) and 'host_stage' in item:
            need(item['scope']=='Orchestration marker only','host-stage scope');found.append((item['host_stage'],item['field']))
    need(found==expected and len(found)==84,'84 exact host-stage receipts');return len(found)


def memory_audit(evidence,common,elf):
    m=read(evidence/'memory.json');need(m['status']=='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO','memory status')
    need(m['expected_params']==read(evidence/'build/out.json')['params']==dict(width='2',height='2'),'compiled fixed2x2')
    images=[elf.elf_record(p,p.relative_to(evidence).as_posix(),common) for p in sorted((evidence/'build').rglob('*.elf'))]
    lookup={x['file'][6:]:x for x in images};declared={x['file'] for x in m['images']}
    need(len(declared)==len(m['images'])==m['stored_all_images'],'pre-runtime stored count')
    for item in m['images']:
        actual=lookup[item['file']]
        need(item['sha256']==actual['sha256'] and item['low_memory_end']==actual['low_memory_end'],'independent ELF identity/end')
        need([{k:s[k] for k in ('name','address','bytes')} for s in item['allocated_low_sections']]==actual['sections'],'all allocated low sections')
    generated=set(lookup)-declared
    need(generated<={'generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf'},'known runtime-generated images only')
    compute=[x for x in images if x['category']=='compute'];need(len(compute)==m['stored_compute_images']>0,'compute stored-image count')
    return dict(images=images,pre_runtime_stored_images=len(declared),generated_images=sorted(generated),
        compute_static_end_min=min(x['low_memory_end'] for x in compute),compute_static_end_max=max(x['low_memory_end'] for x in compute),
        caveat='Static allocated sections, not measured stack or native coallocation')



def check_package_contract(files,manifest_sha):
    names={'PLAN.md','device/SOURCE_REVIEW.md','model.py','simulator_driver.py','remote_runner.py','elf_gate.py','device/layout_halo.csl','device/pe_row_tree.csl','fixture.json','arrays.npz'}
    need(set(files)==names,'ten-member exact source/fixture/metadata package')
    pins={'device/pe_row_tree.csl':PE_SHA,'device/layout_halo.csl':LAYOUT_SHA,'model.py':MODEL_SHA,'fixture.json':manifest_sha,
          'PLAN.md':'2bbc4920d3962e6a2a0cf2ab367935025f91cbc430f679620c28791285d5dc65',
          'device/SOURCE_REVIEW.md':'9c08a520142a77f571a2d2551f54c60c0e8eb29a2bd6e787fdf41a8f9953ea09',
          'simulator_driver.py':'63f31bb6d050aa6cb1c1db13ccfebf59efd628b879381e6a14c48f70b4c98b5c'}
    for name,pin in pins.items():need(files[name]['sha256']==pin,'reviewed source '+name)


def audit(args):
    common,elf=helpers();evidence=HERE/'device-evidence-v1'
    package=dict(bytes=args.package_bytes,sha256=args.package_sha256)
    need(common.identity(HERE/'package-v1/package.tar.gz')==package,'parent-frozen package')
    need(sha(HERE/'launch_tiny.py')==args.launcher_sha256,'frozen launcher')
    pm=read(HERE/'package-v1/manifest.json');files=pm['files'];need(pm==read(evidence/'package_manifest.json'),'package metadata')
    check_package_contract(files,args.manifest_sha256)
    common.verify_archive(HERE/'package-v1/package.tar.gz',files,{'package_manifest.json':common.identity(evidence/'package_manifest.json')})
    for name,identity in files.items():need(common.identity(common.local_path(evidence,name))==identity,'packaged file '+name)
    retrieval=read(evidence/'retrieval_manifest.json')
    for name,identity in retrieval.items():need(common.identity(common.local_path(evidence,name))==identity,'retrieved '+name)
    need({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}==set(retrieval)|{'retrieval_manifest.json'},'retrieved exact closure')
    common.verify_archive(HERE/'launch-v1/returned.tar.gz',retrieval,{'retrieval_manifest.json':common.identity(evidence/'retrieval_manifest.json')})
    returned,omitted=common.verify_preserved_inventory(read(evidence/'preserved_inventory.json'),retrieval)
    intent=read(HERE/'launch-v1/intent.json');launch=read(HERE/'launch-v1/status.json')
    need(intent['package_identity']==package and intent['retry'] is False and intent['command'].count('ssh')==1 and 'ConnectionAttempts=1' in intent['command'],'one-connection intent')
    need(launch['returncode']==0 and launch['timeout'] is False,'complete transport')
    operation=read(evidence/'operation.json');bootstrap=read(evidence/'bootstrap-runner-status.json')
    result=dict(status='PASS_INDEPENDENT_FAILED_ROW_TREE_CUSTODY',package=package,retrieved_files=len(retrieval),
        bounded_returned_bytes=returned,omitted_metadata_only=omitted,operation=operation,bootstrap=bootstrap,numerical_pass=False)
    if operation['status']!='PASS_DEVICE_ROW_TREE_TWO_EPOCHS':
        result['runtime_files']=sorted(n for n in retrieval if n.startswith('runtime-output/'))
        result['scope']='Adverse operation custody only; incomplete outputs do not establish arithmetic success.';return result
    need(operation==dict(status='PASS_DEVICE_ROW_TREE_TWO_EPOCHS',compile_invocations=1,runtime_sessions_requested=1),'one build/session')
    need(bootstrap==dict(outer_timeout=False,forced_kill=False,returncode=0),'clean outer guard')
    processes={label:read(evidence/f'logs/{label}.status.json') for label in ('compile','runtime')}
    compiler=[common.SDK+'/cs_python','-B',common.FRONTEND,'--arch=wse3','./layout_halo.csl','--params=width:2,height:2','--fabric-dims=9,4','--fabric-offsets=4,1','-o',REMOTE+'/build','--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0']
    runtime=[common.SDK+'/cs_python','-B',REMOTE+'/simulator_driver.py','--build',REMOTE+'/build','--fixture',REMOTE+'/fixture.json','--arrays',REMOTE+'/arrays.npz','--output',REMOTE+'/runtime-output']
    need(processes['compile']['args']==compiler and processes['runtime']['args']==runtime,'exact bounded argv')
    for r in processes.values():
        need(r['returncode']==0 and not any(r[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','owned_descendants_after_exit')),'clean process')
        need(all(r[k] is None for k in ('monitor_error','termination_error','trace_inventory_error')),'process guard status')
    trace=read(evidence/'trace-state.json');need(trace['files']==[] and trace['total_bytes']==0,'no simulator trace streams')
    resource=read(evidence/'resource-preflight.json');need(resource['memory_bytes']['MemAvailable']>=2*1024**3 and resource['disk_free_bytes']>=1024**3,'resource headroom')
    fixture,expected=verify(evidence/'fixture.json',args.manifest_sha256)
    result.update(status='PASS_INDEPENDENT_DEVICE_ROW_TREE_ACTUAL',numerical_pass=True,fixture=fixture,
        capture=captured(evidence/'runtime-output',expected),host_stages=stage_check(evidence/'logs/runtime.stderr'),
        memory=memory_audit(evidence,common,elf),trace_state=trace,processes=processes,
        scope='Four fixed complete rows, two reset epochs; no native2D/fullHq/global stopping/solver/performance claim')
    return result


def main():
    begin=time.perf_counter();p=argparse.ArgumentParser();p.add_argument('--capture-complete',action='store_true',required=True)
    p.add_argument('--package-bytes',type=int,required=True)
    for name in ('package','launcher','manifest'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    try:result=audit(args)
    except BaseException as exc:result=dict(status='FAIL_INDEPENDENT_ROW_TREE_ACTUAL_AUDIT',error=repr(exc),traceback=traceback.format_exc())
    result.update(auditor_sha256=sha(__file__),whole_process_cpu_seconds=time.process_time(),wall_seconds=time.perf_counter()-begin)
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k not in ('memory','fixture')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
