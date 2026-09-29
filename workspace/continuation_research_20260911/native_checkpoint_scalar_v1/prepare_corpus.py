"""One saved-checkpoint scalar replay/repack; zero H products or solver calls."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import time
START=time.perf_counter()
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
SHARED=BASE/'warm_start_v1/review'
COMMON_SHA='8b0751b39a652e901756b281177ef2adc9e0dbbf7661ab46f528c47670488b48'
REDUCTION_PINS={'pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
                'layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
AUDITS={
 'linear':('linear_q_v1','66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0','48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c'),
 'hybrid':('aux_seeded_projection_v1','235a73ab2b973797e30fd3d70aea56fc7072c841a426b7d897886cbaee9b4368','7617dfb6955a027d1a2c5fa4769453f27bdaf5977d46566df7807c568854b51c'),
 'reliable':('reliable_auxiliary_v1','2378772f7f6c54965b72d8b768cf421879188862bf8486dedc81882e3dd0ac7f','2e1a3ad6fdb66cfde65c7dc5a1ca98cbd3208bae2b623c11d5010306d681b1ef')}
F=np.float32


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def archive(path,arrays):
    with path.open('xb') as f:np.savez_compressed(f,**arrays)
    return dict(file=path.name,sha256=sha(path),bytes=path.stat().st_size)


def iter_entries(custody,common,guard):
    """Original independent audit maps are the authority for all selected files."""
    for arm,(folder,apin,opin) in AUDITS.items():
        root=BASE/folder
        audit=custody.read(root/'review/evidence-v1/result.json',apin)
        outer=custody.read(root/'review/launch-v1/result.json',opin)
        need(outer['passed'] and outer['known_terminated'] and outer['returncode']==0 and outer['processes']==1
             and outer['failure'] is None,'Qualified source audit lifecycle')
        need(audit.get('scientific_gate_pass',audit.get('scientific_sequence_quality_pass')) is True,
             'Source complete sequence is independently qualified')
        need([f['step'] for f in audit['frames']]==list(range(997,1017)),'Exact source twenty frames')
        need(not (root/'review/evidence-v1/final_resource_failure.json').exists(),'No source final-resource failure')
        pins=audit['inputs']
        def bind(path):
            path=path.resolve();key=path.as_posix()
            need(key in pins,'Source file present in prior audit custody '+str(path))
            custody.bind(path,spec=pins[key]);return path
        def read(path):return common.load_json(bind(path))
        for step in range(997,1017):
            guard()
            solver=BASE/f'warm_start_v1/inputs/evidence-v1/frame-{step}/solver-only'
            manifest=read(solver/'manifest.json')
            source=bind(solver/'solver-inputs.npz')
            need(sha(source)==manifest['files']['solver-inputs.npz'],'Solver chi manifest hash')
            z=common.archive(source,{'chi','B','w'})
            chi=z['chi'];need(chi.dtype==F and chi.shape==(3000,) and np.isfinite(chi).all(),'Full FP32 chi')
            if arm in ('linear','hybrid'):
                frame=root/('candidate/evidence-v1' if arm=='linear' else 'evidence-v1')/f'frame-{step}'
                if arm=='hybrid':
                    parent=read(frame/'result.json');frame=frame/'correction'
                record=read(frame/'result.json')
                if arm=='hybrid':need(sha(frame/'result.json')==parent['correction']['result_sha256'],'Parent correction link')
                path=bind(frame/'vectors.npz');need(sha(path)==record['vectors_sha256'],'Source trace archive pin')
                keys={'checkpoint_'+k for k in ('q_before','q_after','Hq32','g32','r_fresh32','eta32','charge_sum32','charge_l1_32','xi32')}|{'denominator'}
                a=common.archive(path,keys,exact=False)
                C=len(record['checkpoints'])
                for key,v in a.items():
                    shape=() if key=='denominator' else (C,3000) if key in {'checkpoint_'+k for k in ('q_before','q_after','Hq32','g32','r_fresh32')} else (C,)
                    need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Source checkpoint shape '+key)
                for index,meta in enumerate(record['checkpoints']):
                    d={name:a['checkpoint_'+key][index].copy() for name,key in
                       [('q_before','q_before'),('q','q_after'),('Hq','Hq32'),('g','g32'),('fresh','r_fresh32'),
                        ('eta','eta32'),('charge_sum','charge_sum32'),('l1','charge_l1_32'),('xi','xi32')]}
                    d.update(chi=chi.copy(),den=a['denominator'].copy())
                    d={k:np.asarray(v,dtype=F) for k,v in d.items()}
                    yield dict(arm=arm,step=step,index=index,accepted=meta['online_candidate'],
                               source_step=meta['step'],source_reasons=meta['reasons']),d
            else:
                frame=root/'evidence-v1'/f'frame-{step}';record=read(frame/'result.json')
                need(record['status']=='FIRST_ACCEPTED','Accepted reliable source frame')
                index=0
                for receipt in record['event_receipts']:
                    if receipt['kind']!='check':continue
                    mp=bind(frame/receipt['metadata_file']);need(sha(mp)==receipt['metadata_sha256'],'Reliable event metadata hash')
                    meta=common.load_json(mp)
                    path=bind(frame/receipt['arrays_file']);need(sha(path)==receipt['arrays_sha256']==meta['arrays_sha256'],'Reliable arrays chain')
                    names=set(meta['array_inventory']);a=common.archive(path,names)
                    d={name:np.asarray(a[key]) for name,key in [('q_before','qraw'),('q','q'),('Hq','Hq'),('g','g'),
                        ('fresh','r_fresh'),('eta','eta'),('charge_sum','charge_sum'),('l1','l1'),('xi','xi'),('den','den')]}
                    d['chi']=chi.copy()
                    yield dict(arm=arm,step=step,index=index,accepted=meta['metadata']['accepted'],
                               source_step=meta['metadata']['round'],source_reasons=['AUXILIARY_CHARGE_CHECK']),d
                    index+=1


def run(args):
    args.output.mkdir(exist_ok=False)
    need(sha(SHARED/'audit_common.py')==COMMON_SHA,'Pinned saved-custody helper before import')
    common=module('scalar_saved_custody',SHARED/'audit_common.py')
    guard=common.Guard(args.output,START,170)
    custody=common.Custody();rows=[];counts=Counter()
    try:
        for name,pin in [('PLAN.md',args.plan_sha256),('host_model.py',args.model_sha256),('prepare_corpus.py',args.script_sha256)]:
            custody.bind(HERE/name,pin)
        for name,pin in REDUCTION_PINS.items():
            custody.bind(HERE/'source/third_party/cerebras_allreduce'/name,pin)
        model=module('scalar_fp32_host_model',HERE/'host_model.py')
        save(args.output/'intent.json',dict(status='STARTED',H_products=0,solver_calls=0,reference_reads=0,
            expected_checkpoints=267,plan_sha256=args.plan_sha256,model_sha256=args.model_sha256,script_sha256=args.script_sha256))
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            for meta,d in iter_entries(custody,common,guard):
                guard();key=f"{meta['arm']}-{meta['step']}-{meta['index']:02d}"
                for name,v in d.items():
                    shape=(3000,) if name in ('q_before','q','Hq','chi','g','fresh') else ()
                    need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Exact selected vector '+name)
                original=model.original(d['q'],d['Hq'],d['chi'])
                model.same(model.project_original(d['q_before']),d['q'],'Original charge projection '+key)
                for name,value in original.items():model.same(value,d[name],'Original scalar control '+key+' '+name)
                accepted=bool(d['eta']<=model.TOL and d['xi']<=model.U32)
                need(type(meta['accepted']) is bool and accepted==meta['accepted'],'Original first gate '+key)
                state=model.tail(d['q'],d['Hq'],d['chi'])
                native_q=model.project_native(d['q_before'])
                changed=int(np.count_nonzero(native_q.view('u4')!=d['q'].view('u4')))
                fresh_native=np.negative(model.unpack(state['g2']),dtype=F)
                input_bits=np.concatenate([model.pack(d[name]) for name in ('q','Hq','chi')],axis=2).view('u4')
                archive_spec=archive(args.output/(key+'.npz'),dict(**d,input_bits=input_bits,native_charge_projection=native_q,
                        **{'model_'+k:v for k,v in state.items()}))
                row=dict(meta,case_id=key,archive=archive_spec,original_control_bits_match=True,
                    eta_original=float(d['eta']),xi_original=float(d['xi']),eta_shadow=float(state['scalars'][2]),
                    xi_shadow=float(state['scalars'][3]),shadow_accepted=bool(state['accepted']),
                    decision_unchanged=bool(state['accepted'])==accepted,
                    charge_projection_changed_entries=changed,requires_new_Hq=changed>0,
                    fresh_residual_changed_entries=int(np.count_nonzero(fresh_native.view('u4')!=d['fresh'].view('u4'))))
                rows.append(row);counts[meta['arm']]+=1
        need(dict(counts)==dict(linear=120,hybrid=87,reliable=60),'Full original checkpoint corpus')
        need(sum(r['accepted'] for r in rows)==60,'Sixty original accepted endpoints')
        rank={arm:i for i,arm in enumerate(AUDITS)}
        sortkey=lambda r:(abs(r['eta_original']-float(model.TOL)),rank[r['arm']],r['step'],r['index'])
        selection={label:min([r for r in rows if r['accepted']==wanted],key=sortkey)
                   for label,wanted in [('A',True),('B',False)]}
        decisions=all(r['decision_unchanged'] for r in rows)
        fixture=None
        if decisions:
            values={}
            for label,row in selection.items():
                with np.load(args.output/row['archive']['file'],allow_pickle=False) as z:
                    values['input_'+label]=z['input_bits'].copy()
            archive_spec=archive(args.output/'scalar-inputs.npz',values)
            fixture=dict(schema='native3000-checkpoint-scalar-input-v1',status='PASS_PINNED_CHECKPOINT_SCALAR_INPUT_REPACK',
                geometry=dict(nrows=3000,width=8,height=8,local_size=47),call_sequence=['A','B','A'],
                included_array_names=['input_A','input_B'],arrays_sha256=archive_spec['sha256'],arrays_bytes=archive_spec['bytes'],
                arrays_file='scalar-inputs.npz',source_pins={p:s['sha256'] for p,s in custody.files.items()},
                selection={label:dict(case_id=r['case_id'],arm=r['arm'],step=r['step'],index=r['index'],
                    original_accepted=r['accepted'],eta_original=r['eta_original']) for label,r in selection.items()},
                native_expected_outputs_included=False,reference_charges_included=False,H_products=0,solver_calls=0)
            save(args.output/'scalar-inputs-manifest.json',fixture)
        guard();custody.postcheck(guard)
        result=dict(status='PASS_FULL_SAVED_SCALAR_SHADOW' if decisions else 'COMPLETE_SHADOW_WITH_DECISION_CHANGES',
            original_adapter_pass=True,shadow_decisions_unchanged=decisions,rows=rows,counts=dict(counts),
            original_accepted=sum(r['accepted'] for r in rows),original_rejected=sum(not r['accepted'] for r in rows),
            changed_decisions=[r['case_id'] for r in rows if not r['decision_unchanged']],
            charge_projection_changed_cases=sum(r['requires_new_Hq'] for r in rows),
            selection={label:r['case_id'] for label,r in selection.items()},
            fixture_manifest_sha256=sha(args.output/'scalar-inputs-manifest.json') if fixture else None,
            independent_arithmetic_audit_required=True,complete_checkpoint_qualified=False,solver_trajectory_qualified=False,
            H_products=0,solver_calls=0,reference_reads=0,inputs=custody.files)
        rc=0 if decisions else 3
    except BaseException as error:
        result=dict(status='FAIL_SCALAR_CORPUS_PREPARATION',error=repr(error),traceback=traceback.format_exc(),rows=rows,
            H_products=0,solver_calls=0,reference_reads=0,inputs=custody.files);rc=2
    result['resources']=guard.report();result['runtime']=dict(python=sys.version,numpy=np.__version__)
    save(args.output/'result.json',result)
    try:guard.last=-float('inf');guard()
    except BaseException as error:save(args.output/'final_resource_failure.json',dict(error=repr(error)));return 2
    return rc


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    for name in ('plan','model','script'):p.add_argument('--'+name+'-sha256',required=True)
    raise SystemExit(run(p.parse_args()))
