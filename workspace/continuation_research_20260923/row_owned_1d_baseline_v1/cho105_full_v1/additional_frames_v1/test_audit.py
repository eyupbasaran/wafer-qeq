"""Synthetic saved-arithmetic/ledger checks; no real-frame trajectory or LU."""
import copy,unittest
import numpy as np
from scipy import sparse
import prepare,data,run_case,audit_saved as audit
from test_source import source_plan

def projected_case(policy):
    h=sparse.eye(105,format='csr',dtype='f4')*np.float32(2);chi=np.resize(np.array([-1,0,1],dtype='f4'),105);b=np.full(105,.5,dtype='f4')
    core=run_case.projected(source_plan(),policy,lambda:None);q,stop,s=core.iterate(h,chi,b,b.copy(),'csr',state={},guard=lambda:None)
    r=dict(status=stop['status'],matrix_nnz=105,counts=s['counts'],steps=s['steps'],checkpoints=s['checkpoints'],preconditioners=s.get('preconditioners',[]),prospective_reduction_phases=s['op'].reduction_phases,fullrow_model_calls=s['op'].fullrow_model_calls)
    return core.arrays(s),r,chi

class Tests(unittest.TestCase):
    def test_projected_both_policy_replay_dynamic_nnz(self):
        q=audit.projected_helper()
        for policy in prepare.POLICIES[:2]:
            arrays,r,chi=projected_case(policy);x=q.ledger(r,'frame-7-'+policy);self.assertEqual(x['H'],2)
            self.assertEqual(q.checkpoint_replay(arrays,r,chi)['checkpoints_replayed'],1)
            r['matrix_nnz']=4239
            with self.assertRaises(ValueError):q.ledger(r,'frame-7-'+policy)
    def test_saved_checkpoint_bit_mutation_rejected(self):
        q=audit.projected_helper();a,r,chi=projected_case('strict_p2');a['checkpoint_r_fresh32'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):q.checkpoint_replay(a,r,chi)
    def test_auxiliary_full_independent_toy_replay(self):
        p=source_plan();adapter=run_case.auxiliary(p);h=sparse.diags(np.linspace(1,2,105,dtype='f4'),format='csr');v=dict(chi=np.resize(np.array([-1,0,1],dtype='f4'),105),B=np.ones(105,dtype='f4'),w=np.ones(105,dtype='f4'));events=[]
        def emit(k,l,a,m):events.append(({n:x.copy() for n,x in a.items()},copy.deepcopy(m)))
        r=adapter.run(h,v,prepare.checked(p['dependencies']['auxiliary_kernel']).read_bytes(),emit=emit);r['kernel_events']=r.pop('events')
        a=data.load(*prepare.PINS['auxiliary_auditor'],'additional_test_saved_aux');m,calls=a.helpers();z=np.zeros((4,105),dtype='f4')
        out=m.audit_frame_events(h,v,z,z,events,r);m.exact(r['counts'],out['kernel_counts'],'Exact all counters');self.assertEqual(calls,r['fullrow_model_calls']);self.assertEqual(out['status'],'FIRST_ACCEPTED')
        bad=copy.deepcopy(events);next(x for x,meta in bad if meta['kind']=='solve')['Hd'].view('u4')[0,0]^=np.uint32(1)
        m,_=a.helpers()
        with self.assertRaises(ValueError):m.audit_frame_events(h,v,z,z,bad,r)
    def test_no_hidden_factorization_or_trajectory(self):
        s=(prepare.HERE/'audit_saved.py').read_text()
        for word in ('compute_reference(','.iterate(','.run_frame(','.run('):self.assertNotIn(word,s)
        self.assertIn('case_denominator=9',s);self.assertIn('AUDITED_INCOMPLETE_OR_FAILED_OUTCOME_RETAINED',s)
    def test_quality_keeps_charge_gate(self):
        q=audit.projected_helper();h=sparse.eye(105,format='csr');chi=np.zeros(105,dtype='f8');chi[0]=1;chi[1]=-1;ref=-chi;bad=ref.copy();bad[0]+=2e-6;bad[1]-=2e-6
        m=q.quality(h,chi,bad,ref);self.assertFalse(m['offline_joint_pass']);self.assertFalse(m['charge_pass'])
if __name__=='__main__':unittest.main(verbosity=2)
