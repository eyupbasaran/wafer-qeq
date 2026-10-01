import copy
from common import *
from candidate import evaluate
from checker import check
def main():
    start=time.monotonic();rows=[];rejected=0
    for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
    for r in read(ROOT/'neutrality_reduction_decisions_20261001_v1/QUALIFICATION.json')['vectors']:
        q=np.asarray(r['bits'],dtype=np.uint32).view(np.float32);before=q.tobytes();a,t=evaluate(q);v=check(q,a,t);need(q.tobytes()==before,'No mutation');rows.append(dict(name=r['name'],result=a,audit=v))
    for name,q in [('max',np.full(3000,np.finfo(np.float32).max,dtype=np.float32)),('negative-max',np.full(3000,-np.finfo(np.float32).max,dtype=np.float32)),('minsub',np.asarray([1,0x80000001],dtype=np.uint32).view(np.float32))]:
        r,t=evaluate(q);rows.append(dict(name=name,result=r,audit=check(q,r,t)))
    probes=[]
    for span in (17,18,19,20,21):
        bs=np.full(3000,((160-span)<<23)|1,dtype=np.uint32);bs[0]=(160<<23)|1;q=bs.view(np.float32)
        r,t=evaluate(q);probes.append(dict(span=span,result=r,audit=check(q,r,t)))
    invalid=[np.zeros(0,dtype=np.float32),np.zeros(3001,dtype=np.float32),np.ones((2,2),dtype=np.float32),np.ones(3,dtype=np.float64),np.ones(8,dtype=np.float32)[::2],np.asarray([np.inf],dtype=np.float32),np.asarray([np.nan],dtype=np.float32)]
    for q in invalid:r,t=evaluate(q);check(q,r,t);need(r['status']=='REFUSED','Refuse invalid')
    q=np.asarray([1.,-1.,2**-20],dtype=np.float32);r,t=evaluate(q);check(q,r,t);bad=[]
    a=copy.deepcopy(r);a['accepted']=not a['accepted'];bad.append((a,t))
    a=copy.deepcopy(r);a['guard']['integer_width_bound']-=1;bad.append((a,t))
    a=copy.deepcopy(r);a['guard']['quantum_exponent']+=1;bad.append((a,t))
    a=copy.deepcopy(r);a['branch']='preserved_interval';bad.append((a,t))
    b={k:v.copy() for k,v in t.items()};b['totals'][0]=0.;bad.append((r,b))
    for a,b in bad:
        try:check(q,a,b)
        except (AssertionError,KeyError):rejected+=1
        else:raise ValueError('Corruption accepted')
    save(HERE/'QUALIFICATION.json',dict(status='PASS_LATTICE_FILTER_DEVELOPMENT',fixtures=rows,transition_probes=probes,invalid_refusals=len(invalid),corruption_refusals=rejected,files={p.name:sha(p) for p in HERE.glob('*.py')},wall_seconds=time.monotonic()-start,new_corpus_outcomes=0))
    print('QUALIFIED',len(rows),len(probes),len(invalid),rejected)
if __name__=='__main__':main()
