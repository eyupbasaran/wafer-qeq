"""One conservative FP64 filter and exact FP32-integer fallback."""
import time
import numpy as np
def domain(q):
    return isinstance(q,np.ndarray) and q.dtype==np.float32 and q.ndim==1 and 1<=len(q)<=3000 and q.flags.c_contiguous
def exact(q):
    total=l1=0
    for value in q.view(np.uint32):
        b=int(value);e=(b>>23)&255;m=b&0x7fffff
        if e==255:raise ValueError('Nonfinite input')
        mag=m if e==0 else ((1<<23)|m)<<(e-1)
        total+=-mag if b>>31 else mag;l1+=mag
    return abs(total)*2**24<=l1,total,l1
def evaluate(q):
    if not domain(q):return dict(status='REFUSED',reason='domain',accepted=False,branch='refused'),{}
    if not np.isfinite(q).all():return dict(status='REFUSED',reason='nonfinite',accepted=False,branch='refused'),{}
    if not np.any(q):return dict(status='FINITE',accepted=True,branch='zero',tree_levels=0),{}
    start=time.perf_counter_ns();n=1<<(len(q)-1).bit_length();x=np.zeros(n,dtype=np.float64);x[:len(q)]=q
    lo=x.copy();hi=x.copy();al=np.abs(x);ah=al.copy();trace={};level=0
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
        while True:
            trace[f'level_{level}']=np.stack((lo,hi,al,ah))
            if len(lo)==1:break
            lo=np.nextafter(np.add(lo[::2],lo[1::2],dtype=np.float64),-np.inf)
            hi=np.nextafter(np.add(hi[::2],hi[1::2],dtype=np.float64),np.inf)
            al=np.nextafter(np.add(al[::2],al[1::2],dtype=np.float64),-np.inf)
            ah=np.nextafter(np.add(ah[::2],ah[1::2],dtype=np.float64),np.inf);level+=1
        sl,su,ll,lu=map(float,(lo[0],hi[0],max(0.,al[0]),ah[0]))
        abslo=0. if sl<=0<=su else min(abs(sl),abs(su));abshi=max(abs(sl),abs(su))
        tl=max(0.,float(np.nextafter(np.ldexp(np.float64(ll),-24),-np.inf)))
        tu=float(np.nextafter(np.ldexp(np.float64(lu),-24),np.inf))
    if not all(np.isfinite(v) for v in (sl,su,ll,lu,abslo,abshi,tl,tu)):raise FloatingPointError('Finite-domain bound violation')
    result=dict(status='FINITE',tree_levels=level+1,bounds={k:float(v).hex() for k,v in zip(('sum_lower','sum_upper','l1_lower','l1_upper','abs_lower','abs_upper','threshold_lower','threshold_upper'),(sl,su,ll,lu,abslo,abshi,tl,tu))},filter_wall_ns=time.perf_counter_ns()-start,fallback_wall_ns=0)
    if abshi<=tl:result.update(accepted=True,branch='fast_accept')
    elif abslo>tu:result.update(accepted=False,branch='fast_reject')
    else:
        t=time.perf_counter_ns();accepted,total,l1=exact(q)
        result.update(accepted=accepted,branch='exact_fallback',sum_units=str(total),l1_units=str(l1),fallback_wall_ns=time.perf_counter_ns()-t)
    return result,trace
