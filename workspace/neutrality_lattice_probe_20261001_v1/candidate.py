"""Reference-free one-neighbor proposal; no H, chi, gold charge or solver access."""
import math
import numpy as np

def propose(q, guard=lambda: None):
    if q.dtype != np.float32 or q.ndim != 1 or not np.isfinite(q).all():
        raise ValueError('Finite one-dimensional FP32 charges required')
    counts=dict(neighbor_scans=0,accurate_sums=1,fp32_sums=0,fp32_l1=0)
    total=math.fsum(float(x) for x in q)
    if total == 0.:
        return None,dict(counts=counts,reason='EXACTLY_ZERO_NO_STRICT_IMPROVEMENT')
    direction=np.float32(-np.inf if total > 0 else np.inf)
    for i in range(len(q)):
        guard();counts['neighbor_scans']+=1
        v=q.copy();v[i]=np.nextafter(v[i],direction,dtype=np.float32)
        if not np.isfinite(v[i]):continue
        counts['accurate_sums']+=2
        s=math.fsum(float(x) for x in v);l1=math.fsum(abs(float(x)) for x in v)
        if not abs(s)<abs(total) or not l1 or abs(s)/l1>2**-24:continue
        counts['fp32_sums']+=1;counts['fp32_l1']+=1
        s32=np.sum(v,dtype=np.float32);l32=np.sum(abs(v),dtype=np.float32)
        xi=np.divide(abs(s32),l32,dtype=np.float32)
        if xi<=np.float32(2**-24):
            return v,dict(counts=counts,index=i,delta=float(v[i])-float(q[i]),
                before_total=total,after_total=s,xi=float(xi),reason='FIRST_STRICT_CHARGE_IMPROVEMENT')
    return None,dict(counts=counts,reason='NO_QUALIFYING_SINGLE_NEIGHBOR')
