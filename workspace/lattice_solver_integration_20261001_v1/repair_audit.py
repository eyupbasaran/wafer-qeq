"""Independent exact rational prefix reconstruction, no candidate helper import."""
from fractions import Fraction
import numpy as np
from common import need
def replay(q,record,guard=lambda:None):
    v=q.copy();total=sum((Fraction(float(x)) for x in v),Fraction())
    initial=total;L1=sum((abs(Fraction(float(x))) for x in v),Fraction())
    counts=dict(coordinate_visits=0,accurate_sums=1,fp32_sums=0,fp32_l1=0,kept_steps=0);kept=[];selected=None
    for i in range(len(v)):
        guard();counts['coordinate_visits']+=1
        if not total:break
        old=v[i];nxt=np.nextafter(old,np.float32(-np.inf if total>0 else np.inf),dtype=np.float32)
        if not np.isfinite(nxt):continue
        counts['accurate_sums']+=1
        change=Fraction(float(nxt))-Fraction(float(old));newtotal=total+change
        if not abs(newtotal)<abs(total):continue
        total=newtotal;L1+=abs(Fraction(float(nxt)))-abs(Fraction(float(old)));v[i]=nxt
        kept.append(i);counts['kept_steps']+=1;counts['accurate_sums']+=1
        if not L1 or abs(total)*2**24>L1:continue
        counts['fp32_sums']+=1;counts['fp32_l1']+=1
        xi=np.divide(abs(np.sum(v,dtype=np.float32)),np.sum(abs(v),dtype=np.float32),dtype=np.float32)
        if xi<=np.float32(2**-24):selected=v.copy();break
    need(record['counts']==counts and record['changed_indices']==kept,'Independent full scan and kept-step ledger')
    need(record['before_total']==float(initial) and record['after_total']==float(total),'Exact rational totals agree with candidate fsum')
    if selected is not None:
        need(abs(total)<abs(initial) and abs(total)*2**24<=L1,'Strict true-charge improvement and exact neutrality')
        need(record['reason']=='FIRST_PASSING_MONOTONE_PREFIX' and record['xi']==float(xi),'First qualifying prefix selected')
        need(record['max_change']==float(np.max(abs(v.astype(np.float64)-q.astype(np.float64)))),'Maximum representable perturbation')
    else:need(record['reason']=='NO_QUALIFYING_MONOTONE_PREFIX','Honest no-candidate outcome')
    return selected
