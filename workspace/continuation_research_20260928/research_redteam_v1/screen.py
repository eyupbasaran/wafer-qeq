"""Fixed two-sequence FP32 temporal feasibility; posthoc reference access only."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'continuation_research_20260911/linear_q_v1/candidate'
INPUT=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1'
sys.path.insert(0,str(OLD))
import driver as old
import core
START=time.perf_counter()
OUT=HERE/'screen-result-v1'
COEFF={1:[1],2:[2,-1],3:[3,-3,1],4:[4,-6,4,-1]}

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')

def guard():
    if time.perf_counter()-START>160:raise TimeoutError('160-second internal allowance')

def predict(history,order,n):
    if not history:return np.zeros(n,dtype=np.float32),[]
    k=min(order+1,len(history));coeff=COEFF[k]
    out=np.multiply(history[-1],np.float32(coeff[0]),dtype=np.float32)
    for j,c in enumerate(coeff[1:],1):
        out=np.add(out,np.multiply(history[-1-j],np.float32(c),dtype=np.float32),dtype=np.float32)
    if not np.isfinite(out).all():raise ArithmeticError('Nonfinite predictor')
    return out,coeff

def tests():
    v=lambda x:np.full(3,x,dtype=np.float32)
    assert np.array_equal(predict([],3,3)[0],v(0))
    assert np.array_equal(predict([v(2)],3,3)[0],v(2))
    assert np.array_equal(predict([v(1),v(2)],3,3)[0],v(3))
    assert np.array_equal(predict([v(0),v(1),v(4)],2,3)[0],v(9))
    assert np.array_equal(predict([v(0),v(1),v(8),v(27)],3,3)[0],v(64))
    assert np.array_equal(predict([v(1)]*4,3,3)[0],v(1))
    a=np.array([1.0000001,-4.000001,0.0],dtype=np.float32)
    b=np.array([1.0000002,4.000003,-0.0],dtype=np.float32)
    assert np.array_equal(predict([a,b],3,3)[0].view('u4'),np.subtract(np.multiply(np.float32(2),b,dtype=np.float32),a,dtype=np.float32).view('u4'))

def quality(H,chi,q,qref):
    q64=q.astype(np.float64);g=H.astype(np.float64)@q64+chi.astype(np.float64)
    r=g-math.fsum(g)/len(g);c=chi.astype(np.float64);c=c-math.fsum(c)/len(c)
    den=math.sqrt(math.fsum(float(x)*float(x) for x in c))
    eta=math.sqrt(math.fsum(float(x)*float(x) for x in r))/den
    total=math.fsum(q64);l1=math.fsum(abs(x) for x in q64);xi=abs(total)/l1 if l1 else 0.0
    err=float(np.max(np.abs(q64-qref)))
    return dict(eta=eta,max_charge_error=err,scaled_neutrality=xi,joint_pass=bool(eta<=1e-6 and err<=1e-6 and xi<=2**-24))

def main():
    OUT.mkdir();tests()
    sources=old.pins();sources.update(screen=sha(HERE/'screen.py'),plan=sha(HERE/'SCREEN_PLAN.md'))
    sequence=old.load_sequence(INPUT/'solver-sequence.json',old.SEQUENCE_SHA)
    save(OUT/'intent.json',dict(sources=sources,sequence_sha256=old.SEQUENCE_SHA,orders=[2,3],first_native_frame=1001,native_H_cutoff=12,tests=7,reference_reads_before_candidates=0))
    results=[]
    for order in (2,3):
        history=[];hist_records=[];records=[];arm=OUT/f'order-{order}';arm.mkdir()
        for entry in sequence['frames']:
            guard();step=entry['step'];bundle=INPUT/f'frame-{step}'/'solver-only'
            H,z,meta=old.load_bundle(bundle,entry['manifest_sha256'],step)
            incoming,coeff=predict(history,order,3000)
            record=dict(step=step,coefficients_newest_first=coeff,predecessors=hist_records[-len(coeff):] if coeff else [],initial_sha256=hashlib.sha256(incoming.tobytes()).hexdigest())
            state={}
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                q,stop,state=core.iterate(H,z['chi'],z['B'],z['w'],'kahan_hq',incoming,maxiter=200,state=state,guard=guard)
            record.update(stop=stop,counts=dict(state['counts']),endpoint_online=state['endpoint_online'],checkpoints=state['checkpoints'])
            record['H']=sum(v for k,v in record['counts'].items() if k.startswith('H32_'))
            record['updates']=record['counts'].get('completed_updates',0)
            record['predicted_initial_eta_online']=record['checkpoints'][0]['eta_online']
            arrays=core.arrays(state);arrays.update(screen_initial=incoming,screen_final=q)
            with (arm/f'frame-{step}.npz').open('xb') as f:np.savez_compressed(f,**arrays)
            record['trace_sha256']=sha(arm/f'frame-{step}.npz')
            record['q_sha256']=hashlib.sha256(q.tobytes()).hexdigest()
            save(arm/f'frame-{step}.json',record);records.append(record)
            print(json.dumps(dict(order=order,step=step,H=record['H'],updates=record['updates'],status=stop['status'])),flush=True)
            old.verify_bundle(bundle,entry['manifest_sha256'],step)
            if stop['status']!='ONLINE_CANDIDATE_RETURNED':break
            history.append(q.copy());hist_records.append(dict(step=step,sha256=record['q_sha256']))
            history=history[-(order+1):];hist_records=hist_records[-(order+1):]
        results.append(dict(order=order,frames=records))
    save(OUT/'candidate-result.json',dict(status='CANDIDATES_TERMINAL_NO_REFERENCE_READS',arms=results,wall_seconds=time.perf_counter()-START))
    # All candidate computation is over. Reference data cannot enter any predictor.
    for arm in results:
        accepted_prefix=True
        for record in arm['frames']:
            guard();step=record['step'];entry=sequence['frames'][step-997]
            folder=INPUT/f'frame-{step}';meta=json.loads((folder/'result.json').read_bytes())
            H,z,_=old.load_bundle(folder/'solver-only',entry['manifest_sha256'],step)
            ref=folder/'reference/reference-vectors.npz'
            if sha(ref)!=meta['outputs']['reference/reference-vectors.npz']['sha256']:raise ValueError('Reference identity')
            with np.load(ref,allow_pickle=False) as f:qref=f['q_kkt'].copy()
            ref_quality=quality(H,z['chi'],qref,qref)
            if ref_quality['eta']>1e-11 or ref_quality['scaled_neutrality']>1e-11:raise ValueError('Reference equation residual')
            with np.load(OUT/f"order-{arm['order']}"/f'frame-{step}.npz',allow_pickle=False) as f:q=f['screen_final'].copy()
            record['quality']=quality(H,z['chi'],q,qref)
            accepted_prefix=bool(accepted_prefix and record['quality']['joint_pass'] and record['stop']['status']=='ONLINE_CANDIDATE_RETURNED')
            record['accepted_history_prefix']=accepted_prefix
        ev=[r for r in arm['frames'] if r['step']>=1001]
        first=next((r for r in ev if r['step']==1001),None)
        arm['summary']=dict(complete=len(arm['frames'])==20,all_endpoints_pass=accepted_prefix,bootstrap_H=sum(r['H'] for r in arm['frames'] if r['step']<=1000),evaluation_H=sum(r['H'] for r in ev),evaluation_min_H=min((r['H'] for r in ev),default=None),evaluation_max_H=max((r['H'] for r in ev),default=None),first_evaluation_H=first['H'] if first else None,native_feasibility_screen_pass=bool(first and first['accepted_history_prefix'] and first['H']<=12))
    if old.pins()!= {k:v for k,v in sources.items() if k not in ('screen','plan')}:raise ValueError('Arithmetic sources changed')
    if sha(HERE/'screen.py')!=sources['screen'] or sha(HERE/'SCREEN_PLAN.md')!=sources['plan']:raise ValueError('Screen source changed')
    guard()
    save(OUT/'result.json',dict(status='COMPLETE_FP32_HOST_SCREEN',arms=results,wall_seconds=time.perf_counter()-START,source_pins=sources,scope='posthoc endpoint checks; no independent full recurrence replay; host model not native forecast',performance_result=False,novelty_claim=False))
    print(json.dumps([dict(order=a['order'],**a['summary']) for a in results]),flush=True)

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        if OUT.exists() and not (OUT/'failure.json').exists():save(OUT/'failure.json',dict(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.perf_counter()-START))
        raise
