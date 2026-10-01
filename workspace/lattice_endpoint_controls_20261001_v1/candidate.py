"""Monotone accurate-charge prefix; at most one adjacent step per coordinate."""
import math
import numpy as np

def propose(q,guard=lambda:None):
    if q.dtype!=np.float32 or q.ndim!=1 or not np.isfinite(q).all():
        raise ValueError('Finite one-dimensional FP32 charges required')
    counts=dict(coordinate_visits=0,accurate_sums=1,fp32_sums=0,fp32_l1=0,kept_steps=0)
    v=q.copy();total=math.fsum(float(x) for x in v);initial=total;kept=[]
    for i in range(len(v)):
        guard();counts['coordinate_visits']+=1
        if total==0.:break
        old=v[i];direction=np.float32(-np.inf if total>0 else np.inf)
        v[i]=np.nextafter(old,direction,dtype=np.float32)
        if not np.isfinite(v[i]):v[i]=old;continue
        counts['accurate_sums']+=1;s=math.fsum(float(x) for x in v)
        if not abs(s)<abs(total):v[i]=old;continue
        total=s;kept.append(i);counts['kept_steps']+=1
        counts['accurate_sums']+=1;l1=math.fsum(abs(float(x)) for x in v)
        if not l1 or abs(s)/l1>2**-24:continue
        counts['fp32_sums']+=1;counts['fp32_l1']+=1
        xi=np.divide(abs(np.sum(v,dtype=np.float32)),np.sum(abs(v),dtype=np.float32),dtype=np.float32)
        if xi<=np.float32(2**-24):
            return v,dict(counts=counts,changed_indices=kept,before_total=initial,after_total=s,xi=float(xi),
                max_change=float(np.max(abs(v.astype(np.float64)-q.astype(np.float64)))),reason='FIRST_PASSING_MONOTONE_PREFIX')
    return None,dict(counts=counts,changed_indices=kept,before_total=initial,after_total=total,reason='NO_QUALIFYING_MONOTONE_PREFIX')
