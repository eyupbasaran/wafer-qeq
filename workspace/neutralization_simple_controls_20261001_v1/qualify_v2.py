"""Synthetic-only control and independent reconstruction qualification."""
import numpy as np
from common import *
from proposals import propose
from check_proposals_v2 import replay,cast32,accurate
def main():
    mx=np.finfo(np.float32).max;eps=np.float32(2**-24)
    vectors=[np.zeros(3,np.float32),np.array([1,-1,eps],np.float32),
        np.array([1,1,-1,-1,eps],np.float32),np.array([-2,2,eps],np.float32),
        np.array([0,mx,mx],np.float32),np.array([mx,mx,0],np.float32),
        np.array([mx,mx,mx],np.float32),np.array([mx,mx,-mx],np.float32)]
    rows=[];refusals=0;none=0
    for i,q in enumerate(vectors):
        for rule in RULES:
            with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
                v,r=propose(q,rule);w=replay(q,rule,r)
            need((v is None)==(w is None),'Independent proposal existence')
            if v is not None:exact(v,w,'Exact independent proposal')
            else:none+=1;refusals+=int(r['reason']=='NONFINITE_PROPOSAL')
            rows.append(dict(vector=i,rule=rule,record=r,has_proposal=v is not None))
    need(none>0 and refusals>=4,'Both no-candidate and cast-overflow fixtures')
    for x in (1+2**-24,1+3*2**-24,-1-2**-24,-1-3*2**-24):cast32(x)
    v,r=propose(np.array([-2,2,eps],np.float32),'maxabs');need(r['index']==0,'First absolute maximum tie')
    need(accurate(np.zeros(3,np.float32))['exact_neutrality_pass'],'Zero exact neutrality')
    save(HERE/'QUALIFICATION_V2.json',dict(status='PASS_SYNTHETIC_FIXED_CONTROLS',comparisons=len(rows),tie_cast_checks=4,
        nonfinite_refusals=refusals,no_candidate_outcomes=none,rows=rows,
        files={p.name:sha(p) for p in HERE.glob('*.py')},real_case_proposals=0,utc=datetime.now(timezone.utc).isoformat()))
    print('PASS_SYNTHETIC_FIXED_CONTROLS',len(rows),refusals,none)
if __name__=='__main__':main()
