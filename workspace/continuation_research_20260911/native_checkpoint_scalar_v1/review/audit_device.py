"""Independent saved native scalar-tail bits and protocol audit, no SDK import.

All numeric fields are compared before deciding arithmetic qualification. Every
field mismatch count and its first bit discrepancy is retained. No tolerance,
reciprocal replacement or sqrt accommodation is available. Package/retrieval,
compiler, termination and ELF infrastructure qualification is a separate gate.
"""
import os
for _key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_key]='1'
import time
START=time.perf_counter()
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys
import traceback
import numpy as np
import replay_checkpoint as exact

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
HELPER=HERE/'audit_host.py'
HELPER_SHA='0313efb36293b5fd4ec6efafa84c410251f331b8dadcbed0236578f272a76b59'
with HELPER.open('rb') as _stream:
    if hashlib.file_digest(_stream,'sha256').hexdigest()!=HELPER_SHA:raise ValueError('Pinned saved custody adapter')
_spec=importlib.util.spec_from_file_location('scalar_host_custody_reference',HELPER)
host=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(host)
common=host.common
need=common.need
SEQUENCE=('A','B','A')
HOST_POISON=0xa5a5a5a5
DEVICE_POISON=0xdeadbeef
STATUS='PASS_NATIVE_CHECKPOINT_SCALAR_PROTOCOL_THREE_CALLS'
# Insertion order is also the reviewed exact device-to-host operation order.
U32=dict(run_config=1,input_bits=141,input_echo_bits=141,vector_bits=423,
         local_sum_bits=9,global_sum_bits=9,scalar_bits=8,gate_status=4,
         body_status=12,wrapper_status=12,time_words=6,cumulative_errors=1)
F32=dict(precheck_result=3,ready_result=3,done_result=3)
OBSERVATIONS=tuple(U32)+tuple(F32)
POISON_FIELDS=('vector_bits','local_sum_bits','global_sum_bits','scalar_bits','gate_status','body_status')
BEFORE=('run_config','input_bits')+POISON_FIELDS
NUMERIC=('vector_bits','local_sum_bits','global_sum_bits','scalar_bits','gate_status')


def schema(raw,names):
    need(set(raw)==set(names),'Exact raw array closure')
    for name in names:
        extent=U32.get(name,F32.get(name));dtype=np.dtype('u4' if name in U32 else 'f4')
        value=raw[name]
        need(isinstance(value,np.ndarray) and value.dtype==dtype and value.shape==(8,8,extent),
             'Raw array dtype/shape '+name)


def equal(a,b):return a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()


def compare_fields(raw,expected):
    results={}
    for name in NUMERIC:
        got,want=raw[name],expected[name]
        need(got.shape==want.shape and got.dtype==want.dtype==np.uint32,'Numeric ABI '+name)
        indices=np.argwhere(got!=want);first=None
        if len(indices):
            index=tuple(int(v) for v in indices[0]);g=int(got[index]);w=int(want[index])
            first=dict(index=list(index),observed_bits=f'0x{g:08x}',expected_bits=f'0x{w:08x}')
            # Integer bit identities are authoritative; decimal formatting is not.
        results[name]=dict(words=int(got.size),mismatched_words=int(len(indices)),first_mismatch=first)
    return results


def check_epoch(raw,inputs,epoch,expected):
    schema(raw,OBSERVATIONS);issues=[]
    def check(value,label):
        if not bool(value):issues.append(label)
    comparisons=compare_fields(raw,expected)
    check(equal(raw['run_config'],np.full((8,8,1),epoch,np.uint32)),'Epoch config unchanged')
    check(equal(raw['input_bits'],inputs),'Input bits unchanged')
    check(equal(raw['input_echo_bits'],inputs),'Independent input echo unchanged')
    check(not np.any(raw['cumulative_errors']),'Sticky device error count zero')
    wrapper=np.tile(np.asarray([1,epoch,2,0,0,0,1,1,1,1,epoch,epoch],np.uint32),(8,8,1));wrapper[7,7,4:6]=1
    check(equal(raw['wrapper_status'],wrapper),'Exactly-once wrapper lifecycle')
    for name,want in [('precheck_result',[epoch,1,0]),('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:
        check(equal(raw[name],np.tile(np.asarray(want,np.float32),(8,8,1))),'Collective receipt '+name)
    for y in range(8):
        for x in range(8):
            valid=39 if (y,x)==(7,7) else 47
            status=np.asarray([1,epoch,4,3,3,valid,1,9*valid,8,0,1,1],np.uint32)
            check(equal(raw['body_status'][y,x],status),f'Body accounting ({x},{y})')
            for block in range(9):
                words=raw['vector_bits'][y,x,47*block:47*block+valid]
                magnitude=words & np.uint32(0x7fffffff)
                regular=(magnitude==0)|((magnitude>=0x00800000)&(magnitude<0x7f800000))
                check(np.all(regular),f'Normal/zero live vector ({x},{y}) block{block}')
                check(np.all(raw['vector_bits'][y,x,47*block+valid:47*(block+1)]==DEVICE_POISON),
                      f'Excluded vector padding ({x},{y}) block{block}')
    for name in ('local_sum_bits','global_sum_bits','scalar_bits'):
        magnitude=raw[name]&np.uint32(0x7fffffff)
        check(np.all((magnitude==0)|((magnitude>=0x00800000)&(magnitude<0x7f800000))), 'Normal/zero observation '+name)
    for name in ('global_sum_bits','scalar_bits','gate_status'):
        check(equal(raw[name],np.tile(raw[name][7,7],(8,8,1))),'Replicated result '+name)
    gates=raw['gate_status'];check(np.all(gates[:,:,0]==1),'Numeric valid flag')
    check(np.all(gates[:,:,1:]<=1),'Boolean gate lanes')
    check(np.array_equal(gates[:,:,3],gates[:,:,1]&gates[:,:,2]),'Joint decision grammar')
    clocks=raw['time_words'];root=clocks[7,7]
    check(np.all(clocks<=65535) and not np.any(clocks[:7]) and not np.any(clocks[7,:7]),'Root-only 16-bit clock words')
    stamp=lambda a:int(a[0])|(int(a[1])<<16)|(int(a[2])<<32)
    start,end=stamp(root[:3]),stamp(root[3:]);check(0<start<end<2**48,'Same-root causal interval')
    return dict(epoch=epoch,protocol_pass=not issues,protocol_issues=issues,fields=comparisons,
        exact_arithmetic_pass=all(v['mismatched_words']==0 for v in comparisons.values()),
        gate_flags=gates[7,7].tolist(),expected_gate_flags=expected['gate_status'][7,7].tolist(),
        root_clock=dict(start=start,end=end,cycles=end-start),
        metric='Instrumented scalar-tail READY release through DONE gather; Hq excluded, denominator included, no full-solve timing claim')


def check_capture(output,arrays,capture,result,custody,guard=lambda:None):
    need(set(capture)=={'records','calls','operations','error','stop_error'},'Capture metadata closure')
    need(capture['error'] is None and capture['stop_error'] is None,'Completed capture and SDK stop')
    need(result['status']==STATUS and result['independent_saved_audit_required'] is True,'Completed producer protocol')
    for name,value in dict(entrypoint_calls=3,call_sequence=list(SEQUENCE),runtime_sessions=1,body_SUM_calls=9,
                           total_allreduce_calls=18,native_H_calls=0,raw_record_count=6,operation_count=96).items():
        need(result[name]==value,'Fixed producer count '+name)
    need(len(capture['records'])==6 and len(capture['calls'])==len(result['calls'])==3,'Six captures/three calls')
    expected={label:exact.replay(arrays['input_'+label]) for label in ('A','B')}
    wanted_files={'capture.json','result.json'};operations=[];epochs=[];words=0;repeated=None
    for epoch,label in enumerate(SEQUENCE,1):
        guard();prefix=f'epoch-{epoch:02d}';raw=None
        for suffix,offset,names in [('-before',0,BEFORE),('',1,OBSERVATIONS)]:
            entry=capture['records'][2*(epoch-1)+offset];relative='raw/'+prefix+suffix+'.npz'
            need(set(entry)=={'label','file','complete','bytes','sha256','arrays'},'Exact raw receipt')
            need(entry['label']==prefix+suffix and entry['file']==relative and entry['complete'] is True,'Raw order/closure')
            path=output/relative;custody.bind(path,spec={k:entry[k] for k in ('bytes','sha256')})
            values=common.archive(path,set(names));schema(values,names);wanted_files.add(relative)
            need(entry['arrays']=={k:dict(shape=list(v.shape),dtype=v.dtype.str,words=v.size) for k,v in values.items()},'Exact raw inventory')
            words+=sum(v.size for v in values.values())
            if offset==0:
                need(equal(values['input_bits'],arrays['input_'+label]),'Before source input echo')
                need(np.all(values['run_config']==epoch),'Before epoch config')
                for name in POISON_FIELDS:need(np.all(values[name]==HOST_POISON),'Before host poison '+name)
            else:raw=values
        operations.extend(dict(operation='h2d',symbol=k,epoch=epoch,status='completed') for k in BEFORE)
        operations.extend(dict(operation='d2h',symbol=k,epoch=epoch,status='completed') for k in BEFORE)
        operations.append(dict(operation='launch',symbol='start',epoch=epoch,status='completed'))
        operations.extend(dict(operation='d2h',symbol=k,epoch=epoch,status='completed') for k in OBSERVATIONS)
        finding=check_epoch(raw,arrays['input_'+label],epoch,expected[label]);finding['input']=label
        verdict_path=output/(prefix+'-validation.json');verdict=custody.read(verdict_path);wanted_files.add(verdict_path.name)
        need(verdict==capture['calls'][epoch-1]==result['calls'][epoch-1],'Preserved producer verdict linkage')
        need(verdict['epoch']==epoch and verdict['input']==label and verdict['status']=='PASS_CHECKPOINT_SCALAR_PROTOCOL_CALL','Verdict identity')
        need(all(verdict[k]==finding['root_clock'][k] for k in ('start','end','cycles')),'Independent clock decode')
        need(verdict['gate_flags']==finding['gate_flags'],'Preserved gate flags')
        for k,v in dict(body_SUM_calls=3,wrapper_allreduce_calls=3,total_allreduce_calls=6,native_H_calls=0).items():
            need(verdict[k]==v,'Per-call count '+k)
        epochs.append(finding)
        if epoch==1:repeated={k:raw[k].copy() for k in NUMERIC}
        if epoch==3:finding['repeat_comparison']=compare_fields(raw,repeated)
    need(capture['operations']==operations and len(operations)==96,'Exact complete operation order')
    need(words==265536==result['observation_words'],'Full captured word count')
    observed={p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    need(observed==wanted_files,'Runtime output closure; no missing/extra/partial arrays')
    repeats=all(v['mismatched_words']==0 for v in epochs[-1]['repeat_comparison'].values())
    passed=all(v['protocol_pass'] and v['exact_arithmetic_pass'] for v in epochs) and repeats
    return dict(status='PASS_INDEPENDENT_NATIVE_SCALAR_BITS' if passed else 'FAIL_NATIVE_SCALAR_EXACT_QUALIFICATION',
        epochs=epochs,repeat_A_exact=repeats,raw_records=6,operation_receipts=96,observation_words=words,
        numeric_words_compared=86976,oracle_cases=2,H_products=0,solver_calls=0,reference_reads=0,
        tolerance_relaxation=False,complete_checkpoint_qualified=False,solver_trajectory_qualified=False,
        interpretation='Exact component qualification on two selected saved states and one repeat only. No changed-q H pairing, full native checkpoint, new solver path or comparative solve performance is established.')


def audit(args,custody,guard):
    qualified=custody.read(args.host_audit,args.host_audit_sha256)
    outer=custody.read(args.host_outer,args.host_outer_sha256)
    need(qualified['status']=='PASS_INDEPENDENT_SAVED_CHECKPOINT_SCALAR_CORPUS' and qualified['host_model_matches_integer_oracle'] is True,
         'Independent host integer-oracle qualification')
    need(qualified['checkpoints']==267 and qualified['changed_decisions']==[],'Complete original recorded-schedule gate')
    need(not (args.host_audit.parent/'final_resource_failure.json').exists(),'No host-audit terminal resource failure')
    need(outer['passed'] is True and outer['known_terminated'] is True and outer['processes']==1 and outer['returncode']==0 and
         outer['failure'] is None and not outer.get('cpu_accounting_error'),'Clean independent host-audit process')
    need(Path(outer['command'][2]).resolve()==HELPER.resolve(),'Host audit executable identity')
    options=dict(zip(outer['command'][3::2],outer['command'][4::2]))
    common.outer_receipt(outer,180,HELPER,dict(options,**{'--output':args.host_audit.parent.resolve()}))
    local=ROOT/'host/evidence-v1';manifest_path=local/'scalar-inputs-manifest.json'
    manifest=custody.read(manifest_path,qualified['fixture_manifest_sha256'])
    need(qualified['inputs'][manifest_path.resolve().as_posix()]==common.identity(manifest_path),'Qualified fixture manifest custody')
    source=local/'scalar-inputs.npz';custody.bind(source,spec=dict(bytes=manifest['arrays_bytes'],sha256=manifest['arrays_sha256']))
    need(qualified['inputs'][source.resolve().as_posix()]==common.identity(source),'Qualified input-only archive custody')
    arrays=common.archive(source,{'input_A','input_B'})
    # Remote copies are renamed, not reformatted or reconstructed.
    remote=args.evidence_root/'host/evidence-v1'
    custody.bind(remote/'manifest.json',qualified['fixture_manifest_sha256'])
    custody.bind(remote/'arrays.npz',manifest['arrays_sha256'])
    output=args.evidence_root/'runtime-output'
    capture=custody.read(output/'capture.json',args.capture_sha256)
    result=custody.read(output/'result.json',args.result_sha256)
    finding=check_capture(output,arrays,capture,result,custody,guard)
    finding.update(host_audit_sha256=args.host_audit_sha256,fixture_manifest_sha256=qualified['fixture_manifest_sha256'],
        input_archive_sha256=manifest['arrays_sha256'],native_selection=manifest['selection'],
        custody_scope='Qualified local input archive and byte-identical remote fixture plus complete runtime captures; package, retrieval, compiler, process termination and ELF reviewed separately.')
    return finding


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('evidence-root','host-audit','host-outer','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('host-audit','host-outer','capture','result'):p.add_argument('--'+name+'-sha256',required=True)
    args=p.parse_args();args.output.mkdir(exist_ok=False);guard=common.Guard(args.output,START,170);custody=common.Custody()
    sources={name:custody.bind(HERE/name) for name in ('audit_device.py','audit_host.py','replay_checkpoint.py','fp32_exact.py')}
    custody.bind(HELPER,HELPER_SHA);custody.bind(host.COMMON_PATH,host.COMMON_SHA);custody.bind(exact.f.BASE_PATH,exact.f.BASE_SHA)
    try:result=audit(args,custody,guard);custody.postcheck(guard)
    except BaseException as error:
        result=dict(status='FAIL_INDEPENDENT_NATIVE_SCALAR_EVIDENCE',error=repr(error),traceback=traceback.format_exc())
    result.update(inputs=custody.files,audit_sources=sources,resources=guard.report(),runtime=dict(python=sys.version,numpy=np.__version__))
    common.save(args.output/'result.json',result)
    try:guard.last=-float('inf');guard()
    except BaseException as error:common.save(args.output/'final_resource_failure.json',dict(error=repr(error)));return 2
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
