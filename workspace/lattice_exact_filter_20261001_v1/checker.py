"""Independent frexp/Fraction proof checker, never production bit decoder."""
import math
from fractions import Fraction as F
from common import OLD,load,np
oldcheck=load('lattice_preserved_checker',OLD/'checker.py')
def check(q,r,t):
    domain=isinstance(q,np.ndarray) and q.dtype==np.float32 and q.ndim==1 and 1<=q.size<=3000 and q.flags.c_contiguous
    if not domain:
        assert r==dict(status='REFUSED',reason='domain',accepted=False,branch='refused') and not t;return dict(refused=True)
    if not all(math.isfinite(float(v)) for v in q):
        assert r==dict(status='REFUSED',reason='nonfinite',accepted=False,branch='refused') and not t;return dict(refused=True)
    xs=[F(float(v)) for v in q];s=sum(xs,F());l=sum(map(abs,xs),F());ok=abs(s)*2**24<=l
    if not l:
        assert r==dict(status='FINITE',accepted=True,branch='zero') and not t;return dict(accepted=True,exact=True,nodes=0)
    nonzero=[float(v) for v in q if v!=0];exponents=[math.frexp(abs(v))[1] for v in nonzero]
    quantum=min(max(e-24,-149) for e in exponents);maximum=max(-126,max(exponents));c=math.ceil(math.log2(len(q))) if len(q)>1 else 0
    width=maximum-quantum+c;g=r['guard']
    minfield=0 if any(abs(v)<2.**-126 for v in nonzero) else min(exponents)+126
    maxfield=0 if max(abs(v) for v in nonzero)<2.**-126 else max(exponents)+126
    assert g==dict(n=len(q),minimum_field=minfield,maximum_field=maxfield,quantum_exponent=quantum,ceil_log2_n=c,integer_width_bound=width)
    assert r['status']=='FINITE' and r['accepted']==ok
    if width<=53:
        assert r['branch']==('exact_fp64_accept' if ok else 'exact_fp64_reject') and set(t)=={'totals'}
        a=t['totals'];assert a.dtype==np.float64 and a.shape==(3,)
        unit=F(2)**quantum;integers=[x/unit for x in xs]
        assert all(v.denominator==1 for v in integers)
        assert sum(map(abs,integers),F())<2**width<=2**53
        assert [F(float(v)) for v in a]==[s,l,l/2**24]
        return dict(accepted=ok,exact=True,nodes=0,integer_width=width)
    assert r['branch']=='preserved_interval'
    inner=oldcheck.check(q,r['interval_result'],t)
    assert r['interval_result']['accepted']==ok
    return dict(accepted=ok,exact=True,fallback_audit=inner)
