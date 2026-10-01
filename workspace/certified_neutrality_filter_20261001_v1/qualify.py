"""Development-only fixtures, domain refusals and auditor negative controls."""
import copy,platform,sys
from common import *
from candidate import evaluate,exact
from checker import check
def main():
    start=time.monotonic();rows=[];negative=0
    old=read(OLD/'QUALIFICATION.json')
    for row in old['vectors']:
        q=np.array(row['bits'],dtype=np.uint32).view(np.float32);before=q.tobytes();r,t=evaluate(q);a=check(q,r,t)
        need(q.tobytes()==before,'No mutation');rows.append(dict(name=row['name'],result=r,audit=a))
    invalid=[np.zeros(0,dtype=np.float32),np.zeros(3001,dtype=np.float32),np.ones((2,2),dtype=np.float32),np.ones(3,dtype=np.float64),np.ones(8,dtype=np.float32)[::2]]
    for q in invalid:
        r,t=evaluate(q);check(q,r,t);need(r['reason']=='domain','Strict domain refusal')
    probe=np.asarray([1.,-1.,2**-25],dtype=np.float32);r,t=evaluate(probe);check(probe,r,t)
    mutations=[]
    v=copy.deepcopy(r);v['accepted']=not v['accepted'];mutations.append((v,t))
    v=copy.deepcopy(r);v['branch']='exact_fallback' if v['branch']!='exact_fallback' else 'fast_accept';mutations.append((v,t))
    v=copy.deepcopy(r);v['bounds']['sum_lower']='0x1.0000000000000p+10';mutations.append((v,t))
    tt={k:v.copy() for k,v in t.items()};tt['level_1'][0,0]=10.;mutations.append((r,tt))
    tt={k:v.copy() for k,v in t.items()};tt['level_0'][2,0]=-1.;mutations.append((r,tt))
    for bad,bt in mutations:
        try:check(probe,bad,bt)
        except (AssertionError,KeyError):negative+=1
        else:raise ValueError('Auditor accepted corrupted evidence')
    # Exact integer fallback is cross-checked against Fraction via the full checker
    # on extreme finite inputs, not only the ambiguous boundary fixtures.
    from fractions import Fraction as F
    maxq=np.full(3000,np.finfo(np.float32).max,dtype=np.float32)
    for q in (maxq,-maxq,np.asarray([np.finfo(np.float32).smallest_subnormal],dtype=np.float32)):
        ok,s,l=exact(q);xs=[F(float(v)) for v in q];need(F(s,2**149)==sum(xs,F()) and F(l,2**149)==sum(map(abs,xs),F()),'Exact extreme totals')
        need(abs(s).bit_length()<=289 and l.bit_length()<=289 and (abs(s)<<24).bit_length()<=313,'Domain storage bounds')
    save(HERE/'QUALIFICATION.json',dict(status='PASS_FILTER_DEVELOPMENT_QUALIFICATION',named_fixtures=rows,domain_refusals=len(invalid),corruption_refusals=negative,
        integer_extreme_tests=3,wall_seconds=time.monotonic()-start,numpy=np.__version__,python=sys.version,platform=platform.platform(),files={p.name:sha(p) for p in HERE.glob('*.py')}))
    print('PASS_FILTER_DEVELOPMENT_QUALIFICATION',len(rows),len(invalid),negative,flush=True)
if __name__=='__main__':main()
