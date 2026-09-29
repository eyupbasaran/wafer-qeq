import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import stabilize as s


class Tests(unittest.TestCase):
    def setUp(self):
        A=np.diag(np.arange(7,13,dtype=np.float32))
        for i in range(5):A[i,i+1]=A[i+1,i]=np.float32(.5)
        self.H=sparse.csr_matrix(A);self.chi=np.array([1,5,2,8,3,9],dtype=np.float32)
        self.ids=np.arange(6);self.B=(1/A.diagonal().astype(float)).astype(np.float32);self.w=self.B.copy()
        self.ref=np.linalg.solve(np.block([[A.astype(float),np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]]),np.r_[-self.chi.astype(float),0])[:6]

    def run_small(self,policy='M',tol=1e-6,**kw):
        return s.iterate(self.H,self.chi,self.B,self.ids,self.w,policy,tol,reference=self.ref,**kw)

    def large(self,policy):
        n=40;H=sparse.diags(np.geomspace(1,1000,n).astype(np.float32)).tocsr()
        chi=np.sin(np.arange(n)).astype(np.float32);B=np.ones(n,dtype=np.float32);ids=np.arange(n)
        return s.iterate(H,chi,B,ids,B,policy,1e-12,maxiter=17)

    def test_fixed_two_pass_arithmetic_and_counts(self):
        op=s.Ops(self.H,self.chi,self.B,self.ids,self.w)
        v=np.array([1e6,-1e6,1.,2.,3.,4.],dtype=np.float32)
        expected=v.copy()
        for _ in range(2):expected=np.subtract(expected,np.divide(np.sum(expected,dtype=np.float32),np.float32(6),dtype=np.float32),dtype=np.float32)
        got=op.project(v,'test',2)
        np.testing.assert_array_equal(got.view(np.uint32),expected.view(np.uint32));self.assertEqual(got.dtype,np.float32)
        self.assertEqual(op.count['projection32_test'],2);self.assertEqual(op.count['sum32_projection_test'],2)

    def test_unchanged_constrained_inverse(self):
        op=s.Ops(self.H,self.chi,self.B,self.ids,self.w);r=op.project(-self.chi,'test',2);d=np.sum(self.w,dtype=np.float32)
        y,z,rho=op.precondition(r,d)
        expected_y=np.multiply(self.B,r,dtype=np.float32)
        c=np.divide(np.sum(expected_y,dtype=np.float32),d,dtype=np.float32)
        expected_z=np.subtract(expected_y,np.multiply(self.w,c,dtype=np.float32),dtype=np.float32)
        np.testing.assert_array_equal(y,expected_y);np.testing.assert_array_equal(z,expected_z)
        self.assertEqual(rho,np.sum(np.multiply(r,z,dtype=np.float32),dtype=np.float32))

    def test_small_kkt_and_native_trace_dtypes(self):
        for policy in s.POLICIES:
            q,stop,state=self.run_small(policy)
            self.assertEqual(stop['status'],'VERIFIED_JOINT_NUMERICAL_TARGET')
            np.testing.assert_allclose(q,self.ref,atol=2e-7,rtol=2e-6)
            for key,value in s.arrays(state).items():
                if key.startswith('step_') or key in ('prec_r','prec_y','prec_z','prec_rho','ordinary_beta'):
                    self.assertEqual(value.dtype,np.float32,key)
            self.assertTrue(s.joint(state['endpoint'],1e-6))

    def test_checkpoint_raw_gradient_matches_changed_q(self):
        q,stop,state=self.run_small('R32')
        for qafter,raw in zip(state['trace']['checkpoint_q_after'],state['trace']['checkpoint_raw64']):
            np.testing.assert_array_equal(raw,self.H.astype(float)@qafter.astype(float)+self.chi.astype(float))
        np.testing.assert_array_equal(q,state['trace']['checkpoint_q_after'][-1])

    def test_periodic_candidate_coalescing(self):
        self.assertEqual(s.reasons('R32',16,1e-9,1e-8,16),['PERIOD16','RECURSIVE_CANDIDATE','CAP'])
        self.assertEqual(s.reasons('M',16,1.,1e-8,500),[])
        self.assertEqual(s.reasons('R64',32,1.,1e-8,500),['PERIOD16'])
        self.assertEqual(s.reasons('R64',17,1.,1e-8,500),[])

    def test_restart_has_no_beta_and_source_residual_is_consistent(self):
        _,_,state=self.large('R32');a=s.arrays(state)
        self.assertTrue(state['checkpoints'][0]['restart']);self.assertEqual(state['checkpoints'][0]['step'],16)
        self.assertNotIn(16,a['ordinary_beta_step'].tolist())
        np.testing.assert_array_equal(a['step_r_before'][16],a['replacement_r32'][0])
        np.testing.assert_array_equal(a['step_q_before'][16],a['checkpoint_q_after'][0])
        fresh=state['op'].H@a['checkpoint_q_after'][0]+state['op'].chi
        np.testing.assert_array_equal(fresh,a['replacement_g32'][0])
        self.assertEqual(state['steps'][15]['transition'],'RESTART')

    def test_precision_specific_extra_H_and_reuse(self):
        for policy in ('R32','R64'):
            _,_,state=self.large(policy);c=state['counts'];cp=state['checkpoints']
            self.assertEqual(c['H64_certificate'],len(cp));self.assertEqual(c['H32_krylov'],17)
            self.assertEqual(c['H32_replacement'],c['restarts'] if policy=='R32' else 0)
            self.assertEqual(c['projection32_charge_checkpoint'],2*len(cp))
            self.assertEqual(c['projection32_replacement'],2*c['restarts'])

    def test_M_preserves_failed_canonical_candidate_without_continuation(self):
        real=s.Ops.certificate
        def false(op,q,purpose='certificate'):
            m,g,r=real(op,q,purpose);m['true_eta']=.1;return m,g,r
        with patch.object(s.Ops,'certificate',false):q,stop,state=self.run_small('M',1e-4)
        self.assertEqual(stop['status'],'MAINTAINED_CANDIDATE_TRUE_CHECK_FAIL')
        self.assertEqual(state['counts']['restarts'],0);self.assertEqual(len(state['checkpoints']),1)
        self.assertEqual(state['checkpoints'][0]['reasons'],['RECURSIVE_CANDIDATE'])

    def test_joint_requires_both_gates(self):
        self.assertTrue(s.joint({'true_eta':1e-7,'charge_sum_scaled_l1':s.U32},1e-6))
        self.assertFalse(s.joint({'true_eta':1e-5,'charge_sum_scaled_l1':0},1e-6))
        self.assertFalse(s.joint({'true_eta':0,'charge_sum_scaled_l1':2*s.U32},1e-6))

    def test_zero_rhs_and_no_unnecessary_H32(self):
        q,stop,state=s.iterate(self.H,np.full(6,3,dtype=np.float32),self.B,self.ids,self.w,'R32',1e-6)
        self.assertEqual(stop['reason'],'ZERO_PROJECTED_RHS');self.assertEqual(state['counts']['H32_krylov'],0)
        self.assertEqual(state['counts']['base_inverse_actions'],0);np.testing.assert_array_equal(q,0.)

    def test_negative_curvature_and_invalid_inverse_fail_without_repair(self):
        state={}
        with self.assertRaisesRegex(ValueError,r'p\^T H p'):
            s.iterate(-self.H,self.chi,self.B,self.ids,self.w,'R32',1e-6,state=state)
        self.assertEqual(state['counts']['H32_krylov'],1);self.assertEqual(state['counts']['restarts'],0)
        with self.assertRaisesRegex(ValueError,'Positive finite setup'):
            s.iterate(self.H,self.chi,-self.B,self.ids,-self.w,'R64',1e-6)

    def test_cap_and_nonfinite_input(self):
        _,stop,state=self.run_small('R64',1e-8,maxiter=1)
        self.assertEqual(stop['status'],'ITERATION_CAP');self.assertEqual(state['counts']['completed_updates'],1)
        self.assertEqual(state['counts']['restarts'],0);self.assertNotIn('ordinary_beta',state['trace'])
        chi=self.chi.copy();chi[0]=np.inf
        with self.assertRaisesRegex(ValueError,'Finite operator'):
            s.iterate(self.H,chi,self.B,self.ids,self.w,'M',1e-6)


if __name__=='__main__':unittest.main(verbosity=2)
