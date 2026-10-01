"""Independent exact rational sums with explicit FP64 decision rounding."""
from fractions import Fraction as F
import numpy as np
from common import need
from check_proposals import cast32,rational_sum,accurate
def prefix_replay(q,record,guard=lambda:None):
    v=q.copy();s=rational_sum(v);total=float(s);initial=total;kept=[];selected=None
    counts=dict(coordinate_visits=0,accurate_sums=1,fp32_sums=0,fp32_l1=0,kept_steps=0)
    for i in range(len(v)):
        guard();counts['coordinate_visits']+=1
        if total==0.:break
        old=v[i]
        with np.errstate(over='ignore'):nxt=np.nextafter(old,np.float32(-np.inf if total>0 else np.inf),dtype=np.float32)
        if not np.isfinite(nxt):continue
        counts['accurate_sums']+=1
        trial=s+F(float(nxt))-F(float(old));rounded=float(trial)
        # math.fsum returns a binary64 value, not the unrounded rational sum.
        if not abs(rounded)<abs(total):continue
        s=trial;total=rounded;v[i]=nxt;kept.append(i);counts['kept_steps']+=1;counts['accurate_sums']+=1
        l1=float(rational_sum(abs(float(x)) for x in v))
        if not l1 or abs(total)/l1>2**-24:continue
        counts['fp32_sums']+=1;counts['fp32_l1']+=1
        with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
            xi=np.divide(abs(np.sum(v,dtype=np.float32)),np.sum(abs(v),dtype=np.float32),dtype=np.float32)
        if xi<=np.float32(2**-24):selected=v.copy();break
    need(record['counts']==counts and record['changed_indices']==kept,'FP64-rounded full scan and kept steps')
    need(record['before_total']==initial and record['after_total']==total,'Explicit FP64-rounded accurate totals')
    if selected is None:need(record['reason']=='NO_QUALIFYING_MONOTONE_PREFIX','Honest no-candidate outcome')
    else:
        need(record['reason']=='FIRST_PASSING_MONOTONE_PREFIX' and record['xi']==float(xi),'First qualifying rounded-decision prefix')
        need(record['max_change']==float(np.max(abs(v.astype(np.float64)-q.astype(np.float64)))),'Maximum perturbation')
    return selected
def replay(q,rule,record,guard=lambda:None):
    if rule=='prefix':return prefix_replay(q,record,guard)
    guard();v=q.copy();index=None
    if rule=='mean64':
        mean=float(rational_sum(q))/len(q)
        v=np.asarray([cast32(float(x)-mean) for x in q],dtype=np.float32)
    else:
        index=0 if rule=='first' else len(q)-1 if rule=='last' else next(i for i,x in enumerate(q) if abs(float(x))==max(abs(float(y)) for y in q))
        v[index]=cast32(-float(rational_sum(x for i,x in enumerate(q) if i!=index)))
    need(record['index']==index,'Fixed coordinate with first-max tie break')
    if not np.isfinite(v).all():need(record['reason']=='NONFINITE_PROPOSAL','Honest overflow refusal');return None
    need(record['reason']=='ONE_FIXED_PROPOSAL','One prescribed proposal')
    need(record['changed_indices']==np.flatnonzero(v.view('u4')!=q.view('u4')).tolist(),'Exact changed coordinates')
    need(record['max_change']==float(np.max(abs(v.astype(np.float64)-q.astype(np.float64)))),'Exact maximum perturbation')
    return v
