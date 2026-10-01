"""Six fixed reductions. No reference reads or charge modifications."""
import math
from fractions import Fraction
import numpy as np
POLICIES=('numpy32','serial32','kahan32','pairwise32','fsum64','rational')
def bits(x):return int(np.asarray(x,dtype=np.float32).view(np.uint32))
def reduce32(q,policy):
    if policy=='numpy32':return np.sum(np.ascontiguousarray(q,dtype=np.float32),dtype=np.float32)
    if policy=='pairwise32':
        a=np.zeros(1<<(len(q)-1).bit_length(),dtype=np.float32);a[:len(q)]=q
        while len(a)>1:a=np.add(a[::2],a[1::2],dtype=np.float32)
        return a[0]
    s=np.float32(0);c=np.float32(0)
    for x in q:
        if policy=='serial32':s=np.add(s,x,dtype=np.float32)
        else:
            y=np.subtract(x,c,dtype=np.float32);t=np.add(s,y,dtype=np.float32)
            c=np.subtract(np.subtract(t,s,dtype=np.float32),y,dtype=np.float32);s=t
    return s
def evaluate(q,policy):
    if q.dtype!=np.float32 or q.ndim!=1 or not len(q):raise ValueError('Closed nonempty FP32 vector')
    if policy not in POLICIES:raise ValueError(policy)
    if not np.isfinite(q).all():return dict(status='INVALID',accepted=False,reason='nonfinite_input')
    try:
        if policy=='rational':
            xs=[Fraction(float(x)) for x in q];s=sum(xs,Fraction());l=sum(map(abs,xs),Fraction())
            return dict(status='FINITE',accepted=abs(s)*2**24<=l,sum_rational=str(s),l1_rational=str(l))
        if policy=='fsum64':
            s=math.fsum(map(float,q));l=math.fsum(abs(float(x)) for x in q);r=abs(s)/l if l else 0.
            if not all(math.isfinite(x) for x in (s,l,r)):raise FloatingPointError()
            return dict(status='FINITE',accepted=r<=2**-24,sum_hex=s.hex(),l1_hex=l.hex(),ratio_hex=r.hex())
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            s=reduce32(q,policy);l=reduce32(np.abs(q),policy)
            r=np.divide(np.abs(s),l,dtype=np.float32) if l!=0 else np.float32(0)
            if not all(np.isfinite(x) for x in (s,l,r)):raise FloatingPointError()
            if l==0 and np.any(q!=0):raise FloatingPointError()
        return dict(status='FINITE',accepted=bool(r<=np.float32(2**-24)),sum_bits=bits(s),l1_bits=bits(l),ratio_bits=bits(r))
    except (FloatingPointError,OverflowError):return dict(status='INVALID',accepted=False,reason='nonfinite_intermediate')
