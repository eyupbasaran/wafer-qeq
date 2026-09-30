"""Synthetic import, arithmetic and rejection tests before real timing."""
import numpy as np
from scipy import sparse
import builder
import audit
from common import old_candidate,need

def main():
    tested=[]
    for case in ('water','cho'):
        c=old_candidate(case);c.builder.guard=lambda:None
        H=sparse.csr_matrix(np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]],dtype=np.float32))
        graph=c.builder.mutual_pattern(H.astype(np.float64),np.arange(3),31)
        original=c.builder.build_factor(H.astype(np.float64),graph)[2]
        improved=builder.build_factor(H.astype(np.float64),graph)[2]
        chi=np.array([1.,-2.,3.],dtype=np.float32);B=np.float32(1)/H.diagonal();runs=[]
        for G in (original,improved):
            op=c.TimedFSAI(H,chi,B,B.copy(),G)
            q,status,state=c.ops.run_with_operator(op,np.zeros(3,dtype=np.float32),state={})
            need(status['status']=='ONLINE_CANDIDATE_RETURNED','Synthetic accepted online')
            runs.append((q,dict(op.count),c.ops.core.arrays(state)))
        audit.exact(runs[0][0],runs[1][0],case+' endpoint');need(runs[0][1]==runs[1][1],'Synthetic counters')
        for k in runs[0][2]:audit.exact(runs[0][2][k],runs[1][2][k],case+' trace '+k)
        tested.append(case+'_original_new_trajectory')
    need(audit.gate([.7,.71,.72],[1.,1.01,1.02])['robust_gate'],'Strong gate pass')
    need(not audit.gate([.99,1.,1.01],[1.,1.01,1.02])['robust_gate'],'Overlapping weak gate fails')
    need(not audit.gate([.5,.5,2.],[1.,1.,1.])['robust_gate'],'Unfavorable repeat retained')
    try:audit.exact(np.array([1.],dtype=np.float32),np.array([1.00001],dtype=np.float32),'mutation')
    except ValueError:pass
    else:raise ValueError('Mutated array accepted')
    tested.extend(['gate_pass','gate_overlap_rejected','unfavorable_repeat_rejected','array_mutation_rejected'])
    print('PASS_6_SYNTHETIC_CAMPAIGN_AUDIT_TESTS',tested,flush=True)

if __name__=='__main__':main()
