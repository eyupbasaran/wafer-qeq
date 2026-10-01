"""Independent Fraction-based reconstruction; never import proposal helper."""
from fractions import Fraction as F
import math
import numpy as np
from common import need,exact,load,PARENT
prefix_check=load('independent_saved_prefix',PARENT/'repair_audit.py')
def rational_sum(values):return sum((F(float(x)) for x in values),F())
def cast32(x):
    with np.errstate(over='ignore'):v=np.float32(x)
    if not np.isfinite(v):return v
    # Independent adjacent-value nearest/ties-even test of the actual cast.
    target=F(float(x));options=[v]
    for direction in (-np.inf,np.inf):
        with np.errstate(over='ignore'):w=np.nextafter(v,np.float32(direction),dtype=np.float32)
        if np.isfinite(w):options.append(w)
    distance=abs(F(float(v))-target)
    need(all(distance<=abs(F(float(w))-target) for w in options),'Nearest representable FP32')
    ties=[w for w in options if abs(F(float(w))-target)==distance]
    if len(ties)>1:need(int(v.view('u4'))%2==0,'Ties to even')
    return v
def replay(q,rule,record,guard=lambda:None):
    if rule=='prefix':return prefix_check.replay(q,record,guard)
    guard();v=q.copy();index=None
    if rule=='mean64':
        # Explicit binary64 intermediate rounding, then independent cast check.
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
def accurate(q):
    total=rational_sum(q);l1=rational_sum(abs(float(x)) for x in q)
    return dict(total_rational=str(total),l1_rational=str(l1),
        scaled_neutrality=float(abs(total)/l1) if l1 else 0.,
        exact_neutrality_pass=bool(abs(total)*2**24<=l1))
