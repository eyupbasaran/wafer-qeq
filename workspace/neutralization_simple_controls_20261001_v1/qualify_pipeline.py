"""Synthetic original-gate integration, including retained numeric rejection."""
from common import *
from worker import make_op,endpoint,rss,ops
from collections import Counter
from check_proposals_v2 import replay
def main():
    q=read(HERE/'QUALIFICATION_V2.json');need(q['status']=='PASS_SYNTHETIC_FIXED_CONTROLS','Qualified fixed rules')
    H=sparse.eye(3,dtype=np.float32,format='csr')*np.float32(2);rows=[]
    vectors=[np.zeros(3,np.float32),np.array([1,-1,2**-22],np.float32),np.ones(3,np.float32),np.array([1,0,-1],np.float32)]
    for i,v in enumerate(vectors):
        chi=-np.float32(2)*v if i!=3 else np.array([3,-2,1],np.float32)
        op,den=make_op(H,chi);record,arrays=endpoint(op,den,v)
        need(op.count['H32_checkpoint']==1+sum(x['H_products'] for x in record['rules']),'Paid synthetic H census')
        for r in record['rules']:
            if r['eligible']:
                w=replay(v,r['rule'],r['proposal'])
                need((w is None)==(r['array_prefix'] is None),'Proposal absence preserved')
                if w is not None:exact(w,arrays[r['array_prefix']+'_q'],'Synthetic independent proposed vector')
            else:need(r['proposal_wall_ns']==r['H_products']==0,'No work added to unchanged baseline')
        rows.append(record)
    need(rows[0]['baseline']['accepted'] and not rows[0]['eligible'],'Zero accepted baseline')
    need(rows[1]['eligible'] and rows[2]['eligible'] and not rows[3]['eligible'],'Eligibility both positive and negative')
    need(any(x['status']=='PROPOSED_REJECTED' for r in rows for x in r['rules']),'Rejected numerical proposal retained')
    need(rss()>0,'RSS helper qualified')
    class NumericFailureFixture:
        def __init__(self):self.count=Counter()
        def online(self,q,den):
            self.count['H32_checkpoint']+=1
            if self.count['H32_checkpoint']>1:raise ops.core.NumericalBreakdown('Injected synthetic numerical failure after paid H count')
            zero=np.zeros_like(q)
            return zero,zero,zero,np.float32(0),np.sum(q,dtype=np.float32),np.sum(abs(q),dtype=np.float32),np.float32(2**-22)
    dummy=NumericFailureFixture();failure_record,_=endpoint(dummy,np.float32(1),vectors[1])
    need(all(r['status']=='NUMERIC_GATE_FAILURE' and r['H_products']==1 for r in failure_record['rules']),'Every finite numeric gate failure preserved and paid')
    save(HERE/'PIPELINE_QUALIFICATION_V2.json',dict(status='PASS_SYNTHETIC_GATE_PIPELINE',endpoints=4,rules=20,rows=rows,
        injected_numeric_failure_checks=5,numeric_failure_fixture=failure_record,
        files={p.name:sha(p) for p in HERE.glob('*.py')},real_case_proposals=0,utc=datetime.now(timezone.utc).isoformat()))
    print('PASS_SYNTHETIC_GATE_PIPELINE',4,20)
if __name__=='__main__':main()
