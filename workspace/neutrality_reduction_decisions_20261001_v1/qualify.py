"""Bounded synthetic-only arithmetic and classification qualification."""
import random, platform, sys
from common import *
from policies import evaluate,bits
import integer_audit as audit
def val(b):return np.array([b],dtype=np.uint32).view(np.float32)[0]
def observed(fn):
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):return bits(fn())
    except FloatingPointError:return 'overflow'
def expected(fn):
    try:return fn()
    except FloatingPointError:return 'overflow'
def main():
    start=time.monotonic();rng=random.Random(202610010538);count=0
    fixed=[0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x3f800000,0x3f800001,0x33800000,0x33000000,0x7f7fffff,0xff7fffff]
    pairs=[(a,b) for a in fixed for b in fixed]
    pairs += [(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(20000)]
    for a,b in pairs:
        if (a&0x7f800000)==0x7f800000 or (b&0x7f800000)==0x7f800000:continue
        need(time.monotonic()-start<120,'Synthetic qualification bound')
        need(observed(lambda:np.add(val(a),val(b),dtype=np.float32))==expected(lambda:audit.add(a,b)),'Independent addition')
        need(observed(lambda:np.subtract(val(a),val(b),dtype=np.float32))==expected(lambda:audit.sub(a,b)),'Independent subtraction')
        if audit.unit(b):
            need(observed(lambda:np.divide(np.abs(val(a)),np.abs(val(b)),dtype=np.float32))==expected(lambda:audit.ratio(abs(audit.unit(a)),abs(audit.unit(b)))),'Independent division')
        count+=1
    # The exact boundary vector is [1, u, -(1-u)], u=2^-24.
    vectors={
        'zero':[0], 'negative_zero':[0x80000000], 'mixed_zero':[0,0x80000000],
        'cancel':[0x3f800000,0xbf800000], 'lost_small':[0x3f800000,0x33800000,0xbf800000],
        'subnormal_cancel':[1,0x80000001], 'subnormal_nonneutral':[1,1,0x80000001],
        'tie_even':[0x3f800000,0x33800000], 'tie_odd':[0x3f800001,0x33800000],
        'padded_tree':[0x3f800000,0xbf800000,1],
        'exact_boundary':[0x3f800000,0x33800000,0xbf7fffff],
        'above_boundary_minsub':[0x3f800000,0x33800000,0xbf7fffff,1],
        'below_boundary_minsub':[0x3f800000,0x33800000,0xbf7fffff,0x80000001],
        'overflow_cancellation':[0x7f7fffff,0x7f7fffff,0xff7fffff,0xff7fffff],
        'overflow_L1':[0x7f7fffff,0xff7fffff],
        'positive_inf':[0x7f800000], 'negative_inf':[0xff800000], 'nan':[0x7fc00001]}
    rows=[]
    for name,bs in vectors.items():
        q=np.array(bs,dtype=np.uint32).view(np.float32);before=q.tobytes();out={}
        for policy in POLICIES:
            out[policy]=evaluate(q,policy);audit.check(bs,policy,out[policy]);need(q.tobytes()==before,'No vector mutation')
        truth=None if not np.isfinite(q).all() else audit.oracle(bs)
        rows.append(dict(name=name,bits=bs,truth=truth,policies=out))
    save(HERE/'QUALIFICATION.json',dict(status='PASS_SYNTHETIC_INTEGER_AUDIT',scalar_pairs=count,scalar_tests='add/subtract and nonzero-denominator division',vectors=rows,
        numpy=np.__version__,python=sys.version,platform=platform.platform(),wall_seconds=time.monotonic()-start,
        files={p.name:sha(p) for p in HERE.glob('*.py')}))
    print('PASS_SYNTHETIC_INTEGER_AUDIT',count,len(rows),flush=True)
if __name__=='__main__':main()
