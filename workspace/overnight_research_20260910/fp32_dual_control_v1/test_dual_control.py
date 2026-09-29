import unittest
import numpy as np
from scipy import sparse
from dual_control import shared,iterate,trace_arrays,true_residual,classify,reconstruct


class Tests(unittest.TestCase):
    def setUp(self):
        H=np.diag(np.arange(7,13,dtype=np.float32))
        for i in range(5):H[i,i+1]=H[i+1,i]=np.float32(.5)
        self.H=sparse.csr_matrix(H);self.chi=np.array([1,5,2,8,3,9],dtype=np.float32)
        self.perm=np.arange(6);self.helper=shared()

    def test_small_spd_scalar_solves_and_dtype(self):
        for kind in ('jacobi','strength6'):
            B,_=self.helper.make_base(self.H,self.perm,kind)
            for arm,R in [('fp32',np.float32),('fp64_scalar',np.float64)]:
                for b in (-self.chi,-np.ones(6,dtype=np.float32)):
                    x,stop,state=iterate(self.H,b,B,self.perm,arm,1e-6)
                    ref=np.linalg.solve(self.H.toarray().astype(float),b.astype(float))
                    np.testing.assert_allclose(x,ref,rtol=2e-6,atol=2e-7)
                    self.assertEqual(stop['reason'],'RECURSIVE_TARGET')
                    tr=trace_arrays(state);k=state['counts']['completed_updates']
                    self.assertEqual(len(tr['x']),k+1);self.assertEqual(len(tr['p']),k)
                    self.assertEqual(state['counts']['krylov_H_applications'],k)
                    self.assertEqual(state['counts']['inverse_actions'],k)
                    self.assertEqual(state['counts']['recurrence_projections'],0)
                    for key in ('x','r','p','Hp','z'):self.assertEqual(tr[key].dtype,np.float32)
                    for key in ('rho','alpha','beta','pHp','recursive_eta'):self.assertEqual(tr[key].dtype,np.dtype(R))
                    for i in range(k):
                        expected=np.add(tr['x'][i],np.multiply(np.float32(tr['alpha'][i]),tr['p'][i],dtype=np.float32),dtype=np.float32)
                        np.testing.assert_array_equal(tr['x'][i+1],expected)

    def test_raw_sign_and_charge_algebra(self):
        H=self.H.toarray().astype(float)
        s=np.linalg.solve(H,-self.chi.astype(float)).astype(np.float32)
        t=np.linalg.solve(H,-np.ones(6)).astype(np.float32)
        K=np.block([[H,np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]])
        ref=np.linalg.solve(K,np.r_[-self.chi.astype(float),0.])[:6]
        for arm in ('fp32','fp64_scalar'):
            q,u,u32,info=reconstruct(s,t,arm)
            np.testing.assert_allclose(q,ref,atol=2e-7,rtol=2e-7)
            a=self.helper.Arithmetic(arm)
            expected_u=a.div(a.sum(s),a.sum(t))
            self.assertEqual(u,expected_u);self.assertEqual(u32,np.float32(expected_u))
            expected=np.subtract(s,np.multiply(np.float32(expected_u),t,dtype=np.float32),dtype=np.float32)
            np.testing.assert_array_equal(q.view(np.uint32),expected.view(np.uint32))
            self.assertGreater(info['denominator_to_absolute_sum_ratio'],.99)

    def test_false_recursive_true_failure_classification(self):
        self.assertEqual(classify('RECURSIVE_TARGET',2e-6,1e-6),'RECURSIVE_TARGET_TRUE_RHS_FAIL')
        self.assertEqual(classify('RECURSIVE_TARGET',2e-7,1e-6),'VERIFIED_TRUE_RHS_TARGET')
        self.assertEqual(classify('MAXITER',2e-7,1e-6),'ITERATION_CAP')

    def test_true_residual_independent_of_recursion(self):
        x=np.zeros(6,dtype=np.float32);b=-self.chi
        r,ratio=true_residual(self.H,b,x)
        np.testing.assert_array_equal(r,b.astype(float));self.assertEqual(ratio,1.)

    def test_negative_curvature_and_inverse(self):
        ones=np.ones(6,dtype=np.float32)
        with self.assertRaisesRegex(ValueError,r'p\^T H p'):iterate(-self.H,self.chi,ones,self.perm,'fp32',1e-6)
        with self.assertRaisesRegex(ValueError,r'r\^T B r'):iterate(self.H,self.chi,-ones,self.perm,'fp32',1e-6)

    def test_zero_rhs_and_fixed_cap(self):
        ones=np.ones(6,dtype=np.float32)
        x,stop,state=iterate(self.H,np.zeros(6,dtype=np.float32),ones,self.perm,'fp32',1e-6)
        self.assertEqual(stop['reason'],'EXACT_ZERO_RHS');self.assertEqual(state['counts']['krylov_H_applications'],0)
        x,stop,state=iterate(self.H,self.chi,ones,self.perm,'fp32',1e-8,maxiter=1)
        self.assertEqual(stop['reason'],'MAXITER');self.assertEqual(state['counts']['completed_updates'],1)
        self.assertEqual(len(state['trace']['beta']),0)

    def test_nonfinite_and_cancelling_denominator(self):
        s=np.ones(6,dtype=np.float32);t=np.array([-1,1,-1,1,-1,1],dtype=np.float32)
        with self.assertRaisesRegex(ValueError,'denominator'):reconstruct(s,t,'fp32')
        s[0]=np.inf
        with self.assertRaisesRegex(ValueError,'denominator'):reconstruct(s,-np.ones(6,dtype=np.float32),'fp64_scalar')


if __name__=='__main__':unittest.main(verbosity=2)
