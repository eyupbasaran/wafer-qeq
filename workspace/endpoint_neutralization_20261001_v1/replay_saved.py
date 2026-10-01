"""All ten saved-state complete gates, independent Kahan replay, no solver."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,time,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'matched_projected_controls_20261001_v1'
sys.path.insert(0,str(OLD))
from common import base,read,sha,need,save,load
import io_contract as io
START=time.monotonic();OUT=HERE/'saved-full-gate-v1';OUT.mkdir()
def guard():need(time.monotonic()-START<90,'Saved-state replay bound')
protocol=read(HERE/'PROTOCOL.json');r=read(OLD/'evidence-v1/AuO-r0/projected-jacobi/frame-6/result.json')
need(r['trace_sha256']==protocol['source_trace_sha256'] and sha(OLD/'evidence-v1'/r['trace_path'])==r['trace_sha256'],'Original rejected trace')
p=read(OLD/'saved-neutrality-probe-v1/RESULT.json');sp=OLD/'saved-neutrality-probe-v1/states.npz'
need(sha(sp)==p['states_sha256'],'All saved probe vectors')
with np.load(sp,allow_pickle=False) as z:
    names=[f'additional_p2_{i}' for i in range(9)]+['original_library_cast'];values=np.stack([z[n] for n in names])
info=io.index('AuO');H,chi=io.load_frame(next(f for f in info['frames'] if f['step']==6),info['n'])
with np.load(OLD/'evidence-v1'/r['trace_path'],allow_pickle=False) as z:need(z['final_q'].tobytes()==values[0].tobytes(),'Exact original output')
active=base.old_candidate('cho');B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
op=active.TimedJacobi(H,chi,B,B.copy(),'kahan_hq')
den=op.norm(-op.project(chi,'initial_denominator',2),'recursive_denominator')
records=[];hq=[];grads=[];resids=[]
for name,v in zip(names,values):
    guard();hp,raw,res,eta,charge,l1,xi=op.online(v,den)
    hq.append(hp.copy());grads.append(raw.copy());resids.append(res.copy())
    records.append(dict(state=name,eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),online_gate=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))))
hq=np.stack(hq);independent=np.zeros_like(hq)
# Independent traversal: each CSR row, batch over ten vectors. No grouped-row
# candidate implementation or sparse library reduction is reused.
for row in range(H.shape[0]):
    if row%32==0:guard()
    total=np.zeros(len(names),dtype=np.float32);correction=np.zeros_like(total)
    for at in range(H.indptr[row],H.indptr[row+1]):
        prod=np.multiply(H.data[at],values[:,H.indices[at]],dtype=np.float32)
        adjusted=np.subtract(prod,correction,dtype=np.float32)
        updated=np.add(total,adjusted,dtype=np.float32)
        correction=np.subtract(np.subtract(updated,total,dtype=np.float32),adjusted,dtype=np.float32);total=updated
    independent[:,row]=total
need(independent.tobytes()==hq.tobytes(),'All ten independent Kahan H products bitwise equal')
a=load('saved_full_gate_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=guard
den2=a.norm32(-a.p2(chi));need(den2.tobytes()==np.asarray(den).tobytes(),'Denominator replay')
for j,v in enumerate(values):
    raw=np.add(independent[j],chi,dtype=np.float32);res=-a.p2(raw)
    eta=np.divide(a.norm32(res),den2,dtype=np.float32);s=np.sum(v,dtype=np.float32);l1=np.sum(abs(v),dtype=np.float32);xi=np.divide(abs(s),l1,dtype=np.float32)
    need(raw.tobytes()==grads[j].tobytes() and res.tobytes()==resids[j].tobytes(),'Full gradient/residual replay')
    need(float(eta)==records[j]['eta'] and float(xi)==records[j]['xi'],'Independent gate scalars')
need(records[0]['eta']==r['checkpoints'][-1]['eta'] and records[0]['xi']==r['checkpoints'][-1]['xi'] and not records[0]['online_gate'],'Preserved original rejection')
need(op.count['H32_checkpoint']==10,'Every H charged')
with (OUT/'arrays.npz').open('xb') as f:np.savez_compressed(f,charges=values,Hq=hq,independent_Hq=independent,gradient=np.stack(grads),residual=np.stack(resids))
save(OUT/'RESULT.json',dict(status='PASS_COMPLETE_SAVED_GATE_REPLAY',records=records,H_products=10,independent_H_products=10,
    first_passing_additional_P2=next((i for i,x in enumerate(records[:9]) if x['online_gate']),None),counts=dict(op.count),
    arrays_sha256=sha(OUT/'arrays.npz'),protocol_sha256=sha(HERE/'PROTOCOL.json'),script_sha256=sha(Path(__file__)),
    source_trace_sha256=r['trace_sha256'],original_rejection_unchanged=True,candidate_solves=0,wall_seconds=time.monotonic()-START,
    limitation='Post-hoc exposed saved vectors; not newly accepted solver runs, unseen validation or a timing comparison'))
print(json.dumps(records,indent=2))
