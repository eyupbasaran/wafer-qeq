"""Frozen bounded saved-vector study. Candidate has no reference access."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import sys,time,json,hashlib
from pathlib import Path
from fractions import Fraction
from datetime import datetime,timezone
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'neutralized_controls_20261001_v1';INPUT=ROOT/'matched_projected_controls_20261001_v1'
sys.path.insert(0,str(OLD))
from common import load,read,sha,save,need,base
import io_contract as io
sys.path.insert(0,str(HERE))
from candidate import propose

def fraction(v):return sum((Fraction(float(x)) for x in v),Fraction())
def pair(f):return [f.numerator,f.denominator]
def h_replay(H,values,guard):
    result=np.zeros_like(values)
    for row in range(H.shape[0]):
        if row%32==0:guard()
        total=np.zeros(len(values),dtype=np.float32);c=np.zeros_like(total)
        for j in range(H.indptr[row],H.indptr[row+1]):
            prod=np.multiply(H.data[j],values[:,H.indices[j]],dtype=np.float32)
            y=np.subtract(prod,c,dtype=np.float32);t=np.add(total,y,dtype=np.float32)
            c=np.subtract(np.subtract(t,total,dtype=np.float32),y,dtype=np.float32);total=t
        result[:,row]=total
    return result

def main():
    start=time.monotonic()
    def guard():
        need(time.monotonic()-start<100,'Inner bound')
        need(datetime.now(timezone.utc)<datetime(2026,10,1,8,55,tzinfo=timezone.utc),'Closure reserve')
    guard();out=HERE/'evidence-v1';out.mkdir()
    terminal=read(OLD/'evidence-v1/AuO-r0/terminal.json');need(terminal['record_count']==14,'All fourteen exposed returns')
    freeze=read(OLD/'FREEZE.json');pins=dict(freeze['files']);sources=[]
    for entry in terminal['frames']:
        rp=OLD/'evidence-v1'/entry['result_path'];need(sha(rp)==entry['result_sha256'],'Original record')
        r=read(rp);tp=OLD/'evidence-v1'/r['trace_path'];need(sha(tp)==r['trace_sha256'],'Original trace')
        sources.append((r,tp));pins[rp.relative_to(ROOT).as_posix()]=sha(rp);pins[tp.relative_to(ROOT).as_posix()]=sha(tp)
    for name in ('run.py','candidate.py','PROTOCOL.json','generate.py'):
        path=HERE/name;pins[path.relative_to(ROOT).as_posix()]=sha(path)
    for path,pin in pins.items():need(sha(ROOT/path)==pin,'Immutable dependency '+path)
    save(HERE/'FREEZE.json',dict(files=pins,utc=datetime.now(timezone.utc).isoformat(),before_candidate_generation=True))
    idx=io.index('AuO');frames={f['step']:f for f in idx['frames']};results=[];stored={};Hcount=0
    audit=load('lattice_independent_gate',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');audit.guard=guard
    active=base.old_candidate('cho')
    # All proposals and full online checks precede separate reference loading.
    for r,tp in sources:
        guard();step=r['step'];H,chi=io.load_frame(frames[step],idx['n'])
        with np.load(tp,allow_pickle=False) as z:
            q=z['checkpoint_q'][1].copy();saved_h=z['checkpoint_Hq'][1].copy()
        B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);op=active.TimedJacobi(H,chi,B,B.copy(),'kahan_hq')
        den=op.norm(-op.project(chi,'initial_denominator',2),'recursive_denominator')
        vals=[q];checks=[]
        def evaluate(v):
            hp,raw,res,eta,s,l1,xi=op.online(v,den)
            checks.append(dict(eta=float(eta),xi=float(xi),charge=float(s),l1=float(l1),
                accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))))
            return hp,raw,res
        arrays=[evaluate(q)]
        need(arrays[0][0].tobytes()==saved_h.tobytes(),'Original full H reproduced')
        need(all(checks[0][k]==r['checkpoints'][1][k] for k in ('eta','xi','charge','l1','accepted')),'Original gate reproduced')
        proposal=dict(reason='UNCHANGED_NO_TRIGGER',counts={})
        if checks[0]['eta']<=float(np.float32(5e-7)) and checks[0]['xi']>2**-24:
            v,proposal=propose(q,guard)
            if v is not None:
                changed=np.flatnonzero(v!=q);need(len(changed)>0,'At least one changed coordinate')
                need(changed.tolist()==proposal['changed_indices'],'Exact prefix support')
                for at in changed:
                    direction=np.float32(np.inf if v[at]>q[at] else -np.inf)
                    need(v[at]==np.nextafter(q[at],direction,dtype=np.float32),'Each changed coordinate is one FP32 neighbor')
                exact0=fraction(q);exact1=fraction(v);L1=fraction(abs(v))
                need(abs(exact1)<abs(exact0) and abs(exact1)*2**24<=L1,'Strict exact improvement and exact neutrality')
                proposal['exact_before']=pair(exact0);proposal['exact_after']=pair(exact1)
                vals.append(v);arrays.append(evaluate(v))
        independent=h_replay(H,np.stack(vals),guard)
        den2=audit.norm32(-audit.p2(chi));need(den2==den,'Independent denominator')
        for j,v in enumerate(vals):
            hp,raw,res=arrays[j];need(independent[j].tobytes()==hp.tobytes(),'Every Kahan H bitwise replayed')
            raw2=np.add(independent[j],chi,dtype=np.float32);res2=-audit.p2(raw2)
            eta=np.divide(audit.norm32(res2),den2,dtype=np.float32)
            xi=np.divide(abs(np.sum(v,dtype=np.float32)),np.sum(abs(v),dtype=np.float32),dtype=np.float32)
            need(raw2.tobytes()==raw.tobytes() and res2.tobytes()==res.tobytes(),'Independent residual arrays')
            need(float(eta)==checks[j]['eta'] and float(xi)==checks[j]['xi'],'Independent scalar replay')
            exact=fraction(v);L1=fraction(abs(v));checks[j]['exact_sum']=pair(exact)
            checks[j]['exact_neutrality_pass']=bool(abs(exact)*2**24<=L1)
        need(op.count['H32_checkpoint']==len(vals),'All original and extra H paid')
        Hcount+=len(vals);stored[f'q_{step}']=np.stack(vals);stored[f'Hq_{step}']=independent
        results.append(dict(step=step,source_trace_sha256=r['trace_sha256'],checks=checks,proposal=proposal,counts=dict(op.count)))
    # Independent quality phase cannot influence any candidate selection above.
    refs={f['step']:f for f in read(INPUT/'references-v1/AuO/INDEX.json')['frames']}
    for row in results:
        guard();step=row['step'];H,chi=io.load_frame(frames[step],idx['n']);ref=refs[step];rp=INPUT/ref['path']
        need(sha(rp)==ref['sha256'],'Separate reference identity')
        with np.load(rp,allow_pickle=False) as z:gold=z['q_reference']
        for j,v in enumerate(stored[f'q_{step}']):row['checks'][j]['independent_quality']=audit.quality(H,chi.astype(np.float64),v.astype(np.float64),gold)
    with (out/'arrays.npz').open('xb') as f:np.savez_compressed(f,**stored)
    save(out/'RESULT.json',dict(status='COMPLETE_EXPOSED_SAVED_VECTOR_PROBE',rows=results,source_vectors=len(results),
        baseline_rejected=sum(not r['checks'][0]['accepted'] for r in results),
        proposals=sum(len(r['checks'])==2 for r in results),
        repaired_joint_pass=sum(len(r['checks'])==2 and r['checks'][-1]['accepted'] and r['checks'][-1]['independent_quality']['joint_pass'] for r in results),
        original_H_and_candidate_H=Hcount,independent_replay_H=Hcount,arrays_sha256=sha(out/'arrays.npz'),freeze_sha256=sha(HERE/'FREEZE.json'),
        candidate_solves=0,wall_seconds=time.monotonic()-start,original_rejections_unchanged=True,
        limitation='Exposed development vectors only; no general repair guarantee, complete solver, method timing or native result'))
    print(json.dumps({k:v for k,v in read(out/'RESULT.json').items() if k!='rows'},indent=2))
if __name__=='__main__':main()
