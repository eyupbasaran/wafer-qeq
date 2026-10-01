"""Independent exact-rational subtree and decision audit. No candidate imports."""
import math,struct
from fractions import Fraction as F
import numpy as np
def same(a,b):return struct.pack('>d',a)==struct.pack('>d',b)
def rounded(a,b,direction):return math.nextafter(float(F(a)+F(b)),direction)
def check(q,result,trace):
    valid=isinstance(q,np.ndarray) and q.dtype==np.float32 and q.ndim==1 and 1<=len(q)<=3000 and q.flags.c_contiguous
    if not valid:
        assert result==dict(status='REFUSED',reason='domain',accepted=False,branch='refused') and not trace;return dict(valid=False)
    if not np.isfinite(q).all():
        assert result==dict(status='REFUSED',reason='nonfinite',accepted=False,branch='refused') and not trace;return dict(valid=False)
    leaves=[F(float(v)) for v in q];total=sum(leaves,F());l1=sum(map(abs,leaves),F());accepted=abs(total)*2**24<=l1
    truth=dict(valid=True,accepted=accepted,sum_rational=str(total),l1_rational=str(l1),margin_rational=str(l1-abs(total)*2**24))
    if not l1:
        assert result==dict(status='FINITE',accepted=True,branch='zero',tree_levels=0) and not trace;return truth
    size=1<<(len(q)-1).bit_length();xs=leaves+[F()]*(size-len(q));ax=list(map(abs,xs));levels=size.bit_length()
    assert result['status']=='FINITE' and result['tree_levels']==levels and set(trace)=={f'level_{i}' for i in range(levels)}
    leaf=trace['level_0'];assert leaf.shape==(4,size) and leaf.dtype==np.float64
    expected=np.zeros(size,dtype=np.float64);expected[:len(q)]=q
    assert leaf[0].tobytes()==leaf[1].tobytes()==expected.tobytes()
    assert leaf[2].tobytes()==leaf[3].tobytes()==np.abs(expected).tobytes()
    checks=0
    for level in range(levels):
        arr=trace[f'level_{level}'];assert arr.dtype==np.float64 and arr.shape==(4,len(xs)) and np.isfinite(arr).all()
        for j,(s,a) in enumerate(zip(xs,ax)):
            assert F(float(arr[0,j]))<=s<=F(float(arr[1,j]))
            assert F(float(arr[2,j]))<=a<=F(float(arr[3,j]));checks+=2
        if level==levels-1:break
        nxt=trace[f'level_{level+1}']
        for row,direction in ((0,-math.inf),(1,math.inf),(2,-math.inf),(3,math.inf)):
            for j in range(len(xs)//2):assert same(float(nxt[row,j]),rounded(float(arr[row,2*j]),float(arr[row,2*j+1]),direction))
        xs=[xs[j]+xs[j+1] for j in range(0,len(xs),2)];ax=[ax[j]+ax[j+1] for j in range(0,len(ax),2)]
    root=trace[f'level_{levels-1}'];sl,su,rawll,lu=map(float,root[:,0]);ll=max(0.,rawll)
    abslo=0. if sl<=0<=su else min(abs(sl),abs(su));abshi=max(abs(sl),abs(su))
    tl=max(0.,math.nextafter(float(F(ll)/2**24),-math.inf));tu=math.nextafter(float(F(lu)/2**24),math.inf)
    bounds=dict(zip(('sum_lower','sum_upper','l1_lower','l1_upper','abs_lower','abs_upper','threshold_lower','threshold_upper'),(sl,su,ll,lu,abslo,abshi,tl,tu)))
    assert result['bounds']=={k:v.hex() for k,v in bounds.items()}
    assert F(abslo)<=abs(total)<=F(abshi) and F(tl)<=l1/2**24<=F(tu)
    branch='fast_accept' if abshi<=tl else ('fast_reject' if abslo>tu else 'exact_fallback')
    assert result['branch']==branch and result['accepted']==accepted
    if branch=='fast_accept':assert accepted
    if branch=='fast_reject':assert not accepted
    if branch=='exact_fallback':
        assert F(int(result['sum_units']),2**149)==total and F(int(result['l1_units']),2**149)==l1
    return dict(truth,enclosure_checks=checks,branch=branch)
