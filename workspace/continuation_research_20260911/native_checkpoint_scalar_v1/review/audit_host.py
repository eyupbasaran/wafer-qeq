"""Independent saved-corpus scalar audit: zero H products, solves or references.

Producer code is authenticated but never imported. Prior qualified audit maps
bind original checkpoint arrays; exact integer replay binds every proposed bit.
NumPy reductions are used only to recheck the ORIGINAL NumPy-association control.
"""
import os
for _k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_k]='1'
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
import replay_checkpoint as exact

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BASE=ROOT.parent
COMMON_PATH=BASE/'warm_start_v1/review/audit_common.py'
COMMON_SHA='8b0751b39a652e901756b281177ef2adc9e0dbbf7661ab46f528c47670488b48'
with COMMON_PATH.open('rb') as _s:
    if hashlib.file_digest(_s,'sha256').hexdigest()!=COMMON_SHA:raise ValueError('Pinned independent custody helper')
_spec=importlib.util.spec_from_file_location('checkpoint_independent_custody',COMMON_PATH)
common=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(common)
need=common.need
F=np.float32
SOURCE_AUDITS={
 'linear':('linear_q_v1','66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0','48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c'),
 'hybrid':('aux_seeded_projection_v1','235a73ab2b973797e30fd3d70aea56fc7072c841a426b7d897886cbaee9b4368','7617dfb6955a027d1a2c5fa4769453f27bdaf5977d46566df7807c568854b51c'),
 'reliable':('reliable_auxiliary_v1','2378772f7f6c54965b72d8b768cf421879188862bf8486dedc81882e3dd0ac7f','2e1a3ad6fdb66cfde65c7dc5a1ca98cbd3208bae2b623c11d5010306d681b1ef')}
DATA_KEYS={'q_before','q','Hq','chi','g','fresh','eta','charge_sum','l1','xi','den'}
MODEL_KEYS={'g0','g1','c1','g2','c2','g2_square','c2_square','local_packets','global_packets','means','scalars','accepted'}
PRODUCER_PINS={'PLAN.md':'afbc92eeb3fa5bbba7090d9457c237e0676d7cd263a2c3f7719cd0aa5b5ec9df',
 'host_model.py':'4ef3f16a9210064fc80b399f00ddcd25642fbbc549aedd50715f7ff8e7930d77',
 'prepare_corpus.py':'79d789d30f6912606f0af0921b27107b8caf4a5af7c376367c4342157da516c4'}
REDUCTION_PINS={'pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
 'layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}


def same(got,want,label):
    need(isinstance(got,np.ndarray) and isinstance(want,np.ndarray) and got.shape==want.shape and
         got.dtype==want.dtype and got.tobytes()==want.tobytes(),'Exact array bits '+label)


def check_data(d):
    need(set(d)==DATA_KEYS,'Closed selected source array names')
    for name,v in d.items():
        shape=(3000,) if name in ('q_before','q','Hq','chi','g','fresh') else ()
        need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Finite FP32 source ABI '+name)


def source_inventory(values,inventory):
    need(set(values)==set(inventory),'Earlier event inventory closure')
    for key,value in values.items():
        need(inventory[key]==dict(shape=list(value.shape),dtype=str(value.dtype)),'Earlier event inventory')


def original_control(d):
    """Old association only; independent implementation, no producer import."""
    def project(v):
        out=v.copy()
        for _ in range(2):
            total=np.sum(np.ascontiguousarray(out),dtype=F)
            out=np.subtract(out,np.divide(total,F(3000),dtype=F),dtype=F)
        return out
    def norm(v):return np.sqrt(np.sum(np.multiply(v,v,dtype=F),dtype=F),dtype=F)
    q=project(d['q_before']);same(d['q'],q,'Original charge projection')
    g=np.add(d['Hq'],d['chi'],dtype=F);fresh=np.negative(project(g),dtype=F)
    den=norm(np.negative(project(d['chi']),dtype=F));num=norm(fresh)
    eta=np.divide(num,den,dtype=F) if den else num
    sq=np.sum(np.ascontiguousarray(q),dtype=F);l1=np.sum(np.abs(q),dtype=F)
    need(l1!=0 or np.all(q==0),'Original zero L1 rule')
    xi=np.divide(np.abs(sq),l1,dtype=F) if l1 else F(0)
    for name,want in dict(g=g,fresh=fresh,den=den,eta=eta,charge_sum=sq,l1=l1,xi=xi).items():
        same(d[name],np.asarray(want,dtype=F),'Original '+name)
    return bool(eta<=F(5e-7) and xi<=F(2**-24))


def source_entries(custody,guard):
    """Rebuild the selection from fixed accepted audit custody, not new rows."""
    for arm,(folder,audit_pin,outer_pin) in SOURCE_AUDITS.items():
        root=BASE/folder
        prior=custody.read(root/'review/evidence-v1/result.json',audit_pin)
        outer=custody.read(root/'review/launch-v1/result.json',outer_pin)
        need(outer['passed'] is True and outer['known_terminated'] is True and outer['processes']==1 and
             outer['returncode']==0 and outer['failure'] is None,'Qualified earlier audit process')
        need(prior.get('scientific_gate_pass',prior.get('scientific_sequence_quality_pass')) is True,
             'Qualified complete earlier sequence')
        need([v['step'] for v in prior['frames']]==list(range(997,1017)),'Twenty prior frames')
        need(not (root/'review/evidence-v1/final_resource_failure.json').exists(),'No earlier final-resource failure')
        def bind(path):
            pin=prior['inputs'].get(path.resolve().as_posix());need(pin is not None,'Earlier custody membership')
            custody.bind(path,spec=pin);return path
        def read(path):return common.load_json(bind(path))
        for step in range(997,1017):
            guard()
            solver=BASE/f'warm_start_v1/inputs/evidence-v1/frame-{step}/solver-only'
            manifest=read(solver/'manifest.json');inp=bind(solver/'solver-inputs.npz')
            need(common.identity(inp)['sha256']==manifest['files']['solver-inputs.npz'],'Bound chi input')
            chi=common.archive(inp,{'chi','B','w'})['chi']
            if arm in ('linear','hybrid'):
                frame=root/('candidate/evidence-v1' if arm=='linear' else 'evidence-v1')/f'frame-{step}'
                parent=read(frame/'result.json')
                if arm=='hybrid':frame=frame/'correction';record=read(frame/'result.json')
                else:record=parent
                if arm=='hybrid':need(common.identity(frame/'result.json')['sha256']==parent['correction']['result_sha256'],'Correction result linkage')
                path=bind(frame/'vectors.npz');need(common.identity(path)['sha256']==record['vectors_sha256'],'Earlier trace linkage')
                fields=dict(q_before='q_before',q='q_after',Hq='Hq32',g='g32',fresh='r_fresh32',
                            eta='eta32',charge_sum='charge_sum32',l1='charge_l1_32',xi='xi32')
                a=common.archive(path,{'checkpoint_'+v for v in fields.values()}|{'denominator'},exact=False)
                count=len(record['checkpoints'])
                for key,v in a.items():
                    shape=() if key=='denominator' else (count,3000) if key in {'checkpoint_'+fields[k] for k in ('q_before','q','Hq','g','fresh')} else (count,)
                    need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Complete earlier checkpoint array '+key)
                for index,meta in enumerate(record['checkpoints']):
                    d={k:np.asarray(a['checkpoint_'+v][index]).copy() for k,v in fields.items()}
                    d.update(chi=chi.copy(),den=a['denominator'].copy());check_data(d)
                    yield dict(arm=arm,step=step,index=index,accepted=meta['online_candidate'],
                               source_step=meta['step'],source_reasons=meta['reasons']),d
            else:
                frame=root/'evidence-v1'/f'frame-{step}';record=read(frame/'result.json')
                need(record['status']=='FIRST_ACCEPTED','Earlier accepted reliable frame')
                index=0
                for receipt in record['event_receipts']:
                    if receipt['kind']!='check':continue
                    mp=bind(frame/receipt['metadata_file']);meta=common.load_json(mp)
                    need(common.identity(mp)['sha256']==receipt['metadata_sha256'],'Earlier event JSON linkage')
                    ap=bind(frame/receipt['arrays_file'])
                    need(common.identity(ap)['sha256']==receipt['arrays_sha256']==meta['arrays_sha256'],'Earlier event NPZ linkage')
                    a=common.archive(ap,set(meta['array_inventory']))
                    source_inventory(a,meta['array_inventory'])
                    fields=dict(q_before='qraw',q='q',Hq='Hq',g='g',fresh='r_fresh',eta='eta',charge_sum='charge_sum',l1='l1',xi='xi',den='den')
                    d={k:np.asarray(a[v]).copy() for k,v in fields.items()};d['chi']=chi.copy();check_data(d)
                    yield dict(arm=arm,step=step,index=index,accepted=meta['metadata']['accepted'],
                               source_step=meta['metadata']['round'],source_reasons=['AUXILIARY_CHARGE_CHECK']),d
                    index+=1


def match_model(a):
    """All host-model arrays versus independently rounded native-layout arrays."""
    need(set(a)==DATA_KEYS|{'input_bits','native_charge_projection'}|{'model_'+k for k in MODEL_KEYS},'Closed corpus NPZ ABI')
    inp=np.concatenate([exact.pack(a[k]) for k in ('q','Hq','chi')],axis=2)
    same(a['input_bits'],inp,'Contiguous input ownership/padding')
    replay=exact.replay(inp)
    valid=np.arange(3008).reshape(8,8,47)<3000
    vector_map=dict(g0=0,g1=1,g2=2,c1=3,c2=4,g2_square=7,c2_square=8)
    for name,block in vector_map.items():
        bits=replay['vector_bits'][:,:,47*block:47*(block+1)].copy();bits[~valid]=0
        same(a['model_'+name],bits.view(F),'Model vector '+name)
    locals_=replay['local_sum_bits'].reshape(8,8,3,3).transpose(2,0,1,3).copy().view(F)
    globals_=replay['global_sum_bits'][7,7].reshape(3,3).copy().view(F)
    s=replay['scalar_bits'][7,7]
    scalars=np.asarray([s[4],s[5],s[6],s[7],replay['global_sum_bits'][7,7,2],
                        replay['global_sum_bits'][7,7,5],replay['global_sum_bits'][7,7,6],replay['global_sum_bits'][7,7,7]],np.uint32).view(F)
    for key,want in dict(local_packets=locals_,global_packets=globals_,means=s[:4].copy().view(F),scalars=scalars,
                         accepted=np.asarray(replay['gate_status'][7,7,3],np.uint32)).items():
        same(a['model_'+key],want,'Model '+key)
    projected=exact.project(a['q_before']);same(a['native_charge_projection'],projected,'Shadow charge projection (not reused Hq)')
    fresh=replay['vector_bits'][:,:,235:282].reshape(-1)[:3000].copy().view(F)
    return dict(shadow_accepted=bool(replay['gate_status'][7,7,3]),eta_shadow=float(scalars[2]),xi_shadow=float(scalars[3]),
                charge_projection_changed_entries=int(np.count_nonzero(projected.view('u4')!=a['q'].view('u4'))),
                fresh_residual_changed_entries=int(np.count_nonzero(fresh.view('u4')!=a['fresh'].view('u4'))),
                arithmetic=replay['arithmetic'])


def audit(args,guard,custody):
    corpus=args.corpus.resolve();result=custody.read(corpus/'result.json',args.corpus_sha256)
    outer=custody.read(args.outer,args.outer_sha256)
    need(not (corpus/'final_resource_failure.json').exists(),'No producer final resource failure')
    need(result['status']=='PASS_FULL_SAVED_SCALAR_SHADOW' and result['original_adapter_pass'] is True and
         result['shadow_decisions_unchanged'] is True,'Complete prospective host dispatch gate')
    # Root-bound outer receipt commits the exact source arguments before import.
    command=outer['command'];tail=command[3:]
    need(len(tail)%2==0 and len(set(tail[::2]))==len(tail[::2]),'Unique producer CLI')
    options=dict(zip(tail[::2],tail[1::2]))
    need(set(options)=={'--output','--plan-sha256','--model-sha256','--script-sha256'},'Exact producer CLI')
    common.outer_receipt(outer,180,ROOT/'prepare_corpus.py',dict(options,**{'--output':corpus}))
    for name,opt in [('PLAN.md','--plan-sha256'),('host_model.py','--model-sha256'),('prepare_corpus.py','--script-sha256')]:
        need(options[opt]==PRODUCER_PINS[name],'Fixed pre-execution producer source '+name)
        custody.bind(ROOT/name,options[opt])
    for name,pin in REDUCTION_PINS.items():custody.bind(ROOT/'source/third_party/cerebras_allreduce'/name,pin)
    intent=custody.read(corpus/'intent.json')
    need(intent==dict(status='STARTED',H_products=0,solver_calls=0,reference_reads=0,expected_checkpoints=267,
                     plan_sha256=options['--plan-sha256'],model_sha256=options['--model-sha256'],script_sha256=options['--script-sha256']),
         'Producer intent exact schema')
    need(result['H_products']==result['solver_calls']==result['reference_reads']==0,'No new H/solver/reference work')
    need(result['independent_arithmetic_audit_required'] is True and result['complete_checkpoint_qualified'] is False and
         result['solver_trajectory_qualified'] is False,'Correct component scope')
    for path,spec in result['inputs'].items():guard();custody.bind(Path(path),spec=spec)
    rows=result['rows'];need(len(rows)==267,'All267 selected checkpoints')
    expected_files={'intent.json','result.json','scalar-inputs.npz','scalar-inputs-manifest.json'}
    summaries=[];counts=Counter();selected_inputs={};source_count=0
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
        for i,(meta,d) in enumerate(source_entries(custody,guard)):
            guard();source_count+=1;row=rows[i];key=f"{meta['arm']}-{meta['step']}-{meta['index']:02d}"
            need(all(row[k]==v for k,v in meta.items()) and row['case_id']==key,'Independent source case/order/reason')
            need(type(meta['accepted']) is bool and original_control(d)==meta['accepted'],'Original control gate')
            rec=row['archive'];need(set(rec)=={'file','sha256','bytes'} and rec['file']==key+'.npz','Closed case receipt')
            path=corpus/rec['file'];custody.bind(path,spec={k:rec[k] for k in ('bytes','sha256')});expected_files.add(rec['file'])
            a=common.archive(path,DATA_KEYS|{'input_bits','native_charge_projection'}|{'model_'+k for k in MODEL_KEYS})
            for name,v in d.items():same(a[name],v,'Source-bound '+key+' '+name)
            findings=match_model(a)
            need(row['original_control_bits_match'] is True,'Original control assertion')
            need(row['eta_original']==float(d['eta']) and row['xi_original']==float(d['xi']),'Original scalar JSON')
            for name in ('shadow_accepted','eta_shadow','xi_shadow','charge_projection_changed_entries','fresh_residual_changed_entries'):
                need(row[name]==findings[name],'Independent summary '+name)
            need(row['requires_new_Hq']==(findings['charge_projection_changed_entries']>0),'Changed-q H boundary')
            need(row['decision_unchanged']==(meta['accepted']==findings['shadow_accepted']),'Shadow decision change flag')
            counts[meta['arm']]+=1;summaries.append(dict(meta,case_id=key,**findings))
            if key in result['selection'].values():selected_inputs[key]=a['input_bits'].copy()
    need(source_count==267 and dict(counts)==dict(linear=120,hybrid=87,reliable=60)==result['counts'],'Complete corpus counts')
    accepted=sum(v['accepted'] for v in summaries)
    need(accepted==60==result['original_accepted'] and 267-accepted==207==result['original_rejected'],'All accepted/rejected states')
    changed=[v['case_id'] for v in summaries if v['accepted']!=v['shadow_accepted']]
    need(result['changed_decisions']==changed==[],'Unchanged full recorded-schedule decisions')
    changed_q=sum(v['charge_projection_changed_entries']>0 for v in summaries)
    need(result['charge_projection_changed_cases']==changed_q,'Charge-projection summary')
    rank={'linear':0,'hybrid':1,'reliable':2}
    byid={r['case_id']:r for r in rows}
    sortkey=lambda r:(abs(r['eta_original']-float(F(5e-7))),rank[r['arm']],r['step'],r['index'])
    selection={label:min((r for r in rows if r['accepted']==wanted),key=sortkey)['case_id'] for label,wanted in [('A',True),('B',False)]}
    need(result['selection']==selection,'Prospective closest original metadata stress cases')
    manifest=custody.read(corpus/'scalar-inputs-manifest.json',result['fixture_manifest_sha256'])
    need(manifest['schema']=='native3000-checkpoint-scalar-input-v1' and manifest['status']=='PASS_PINNED_CHECKPOINT_SCALAR_INPUT_REPACK', 'Scalar fixture schema')
    need(manifest['geometry']==dict(nrows=3000,width=8,height=8,local_size=47) and manifest['call_sequence']==['A','B','A'],'Fixed native fixture mapping')
    need(manifest['included_array_names']==['input_A','input_B'] and manifest['arrays_file']=='scalar-inputs.npz','Input-only fixture closure')
    need(manifest['native_expected_outputs_included'] is False and manifest['reference_charges_included'] is False and
         manifest['H_products']==manifest['solver_calls']==0,'No expected/reference or H work in native fixture')
    need(manifest['source_pins']=={p:s['sha256'] for p,s in result['inputs'].items()},'Fixture input custody set')
    selected_path=corpus/'scalar-inputs.npz';custody.bind(selected_path,spec=dict(bytes=manifest['arrays_bytes'],sha256=manifest['arrays_sha256']))
    selected=common.archive(selected_path,{'input_A','input_B'})
    for label,key in selection.items():
        row=byid[key];same(selected['input_'+label],selected_inputs[key],'Selected native input '+label)
        need(manifest['selection'][label]==dict(case_id=key,arm=row['arm'],step=row['step'],index=row['index'],
             original_accepted=row['accepted'],eta_original=row['eta_original']),'Native selection context')
    observed={p.relative_to(corpus).as_posix() for p in corpus.rglob('*') if p.is_file()}
    need(observed==expected_files,'Complete exclusive producer output closure')
    return dict(status='PASS_INDEPENDENT_SAVED_CHECKPOINT_SCALAR_CORPUS',counts=dict(counts),checkpoints=267,
        accepted=accepted,rejected=267-accepted,changed_decisions=changed,charge_projection_changed_cases=changed_q,
        selection=selection,fixture_manifest_sha256=result['fixture_manifest_sha256'],rows=summaries,
        H_products=0,solver_calls=0,reference_reads=0,host_model_matches_integer_oracle=True,
        requires_native_exact_bit_qualification=True,complete_checkpoint_qualified=False,solver_trajectory_qualified=False,
        scope='Saved q and matching Hq fixed. New charge projection is diagnostic only; changed q requires new Hq. Stored-schedule agreement cannot requalify a changed solver path.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('corpus','outer','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('corpus','outer'):p.add_argument('--'+name+'-sha256',required=True)
    args=p.parse_args();args.output.mkdir(exist_ok=False)
    guard=common.Guard(args.output,START,170);custody=common.Custody()
    audit_sources={name:custody.bind(HERE/name) for name in ('audit_host.py','replay_checkpoint.py','fp32_exact.py')}
    custody.bind(COMMON_PATH,COMMON_SHA);custody.bind(exact.f.BASE_PATH,exact.f.BASE_SHA)
    try:
        result=audit(args,guard,custody);custody.postcheck(guard)
    except BaseException as error:
        result=dict(status='FAIL_INDEPENDENT_SAVED_CHECKPOINT_SCALAR_CORPUS',error=repr(error),traceback=traceback.format_exc())
    result.update(inputs=custody.files,resources=guard.report(),runtime=dict(python=sys.version,numpy=np.__version__),
        audit_sources=audit_sources,
        qualified_helper_sha256=exact.f.BASE_SHA,custody_helper_sha256=COMMON_SHA)
    common.save(args.output/'result.json',result)
    try:guard.last=-float('inf');guard()
    except BaseException as error:common.save(args.output/'final_resource_failure.json',dict(error=repr(error)));return 2
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
