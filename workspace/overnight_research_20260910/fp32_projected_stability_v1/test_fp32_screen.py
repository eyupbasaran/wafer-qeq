import unittest
import numpy as np
from scipy import sparse
from fp32_screen import Arithmetic,make_base,apply_base,iterate,serialize_state,endpoint,classify


class Tests(unittest.TestCase):
    def setUp(self):
        H=np.diag(np.arange(7,13,dtype=np.float32))
        for i in range(5):H[i,i+1]=H[i+1,i]=np.float32(.5)
        self.H=sparse.csr_matrix(H);self.chi=np.array([1,5,2,8,3,9],dtype=np.float32)
        self.perm=np.arange(6);self.ones=np.ones(6,dtype=np.float32)

    def test_scalar_dtypes_and_control_precision(self):
        v=np.array([1e8,1,-1e8],dtype=np.float32)
        for arm,R in [('fp32',np.float32),('fp64_scalar',np.float64)]:
            a=Arithmetic(arm)
            for x in (a.sum(v),a.dot(v,v),a.div(1,3),a.sqrt(2),a.norm(v)):
                self.assertEqual(x.dtype,np.dtype(R))
            self.assertEqual(a.project(v).dtype,np.float32)
        self.assertEqual(Arithmetic('fp32').sum(v),0)
        self.assertEqual(Arithmetic('fp64_scalar').sum(v),1)

    def test_stored_block_symmetry_spd_and_inverse(self):
        B,info=make_base(self.H,self.perm,'strength6')
        np.testing.assert_array_equal(B,B.transpose(0,2,1))
        self.assertGreater(info['minimum_stored_inverse_eigenvalue'],0)
        actual=apply_base(B,self.perm,self.chi)
        ref=np.linalg.solve(self.H.toarray().astype(float),self.chi.astype(float))
        np.testing.assert_allclose(actual,ref,rtol=2e-7,atol=2e-8)
        negative=-self.H
        with self.assertRaisesRegex(ValueError,'SPD'):make_base(negative,self.perm,'strength6')

    def test_block_action_has_separate_rounding_not_fma(self):
        B=np.zeros((1,6,6),dtype=np.float32);x=np.ones(6,dtype=np.float32)
        B[0,0,0]=np.float32(1+2**-23);B[0,0,1]=np.float32(-1)
        x[0]=np.float32(1-2**-23)
        got=apply_base(B,self.perm,x)
        self.assertEqual(got[0],0.)
        self.assertNotEqual(float(B[0,0,0])*float(x[0])-1,0.)

    def test_small_constrained_reference_and_trace_dtypes(self):
        K=np.block([[self.H.toarray().astype(float),np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]])
        ref=np.linalg.solve(K,np.r_[-self.chi.astype(float),0.])[:6]
        for kind in ('jacobi','strength6'):
            B,_=make_base(self.H,self.perm,kind);w=apply_base(B,self.perm,self.ones)
            for arm,R in [('fp32',np.float32),('fp64_scalar',np.float64)]:
                q,stop,state=iterate(self.H,self.chi,B,self.perm,w,arm,1e-6)
                self.assertEqual(stop['reason'],'RECURSIVE_TARGET')
                np.testing.assert_allclose(q,ref,atol=5e-7,rtol=5e-7)
                arrays=serialize_state(state);k=state['counts']['completed_updates']
                for key in ('q','r','p','Hp','PHp','z'):self.assertEqual(arrays[key].dtype,np.float32)
                for key in ('rho','alpha','beta','pHp','pPHp','recursive_eta'):self.assertEqual(arrays[key].dtype,np.dtype(R))
                self.assertEqual(arrays['q'].shape[0],k+1);self.assertEqual(arrays['p'].shape[0],k)
                self.assertEqual(state['counts']['krylov_H_applications'],k)
                for i in range(k):
                    expected=np.add(arrays['q'][i],np.multiply(np.float32(arrays['alpha'][i]),arrays['p'][i],dtype=np.float32),dtype=np.float32)
                    np.testing.assert_array_equal(arrays['q'][i+1],expected)

    def test_false_recursive_success_is_not_accepted(self):
        self.assertEqual(classify('RECURSIVE_TARGET',3e-7,1e-8),'RECURSIVE_TARGET_TRUE_ETA_FAIL')
        self.assertEqual(classify('RECURSIVE_TARGET',3e-9,1e-8),'VERIFIED_TRUE_STATIONARITY_TARGET')
        self.assertEqual(classify('MAXITER',3e-9,1e-8),'ITERATION_CAP')

    def test_final_verifier_uses_centered_gradient(self):
        q=np.zeros(6,dtype=np.float32);constant=np.full(6,4.,dtype=np.float32)
        metrics,g,raw=endpoint(self.H,constant,q,np.zeros(6))
        np.testing.assert_array_equal(g,np.zeros(6));self.assertEqual(metrics['true_eta'],0)
        self.assertGreater(np.linalg.norm(raw),0)

    def test_negative_curvature_and_invalid_constraint_denominator(self):
        for arm in ('fp32','fp64_scalar'):
            state={}
            with self.assertRaisesRegex(ValueError,r'p\^T H p'):
                iterate(-self.H,self.chi,self.ones,self.perm,self.ones,arm,1e-6,state=state)
            self.assertLess(state['trace']['pHp'][0],0)
            with self.assertRaisesRegex(ValueError,'denominator'):
                iterate(self.H,self.chi,self.ones,self.perm,-self.ones,arm,1e-6)

    def test_signed_zero_and_constant_projected_rhs(self):
        for arm in ('fp32','fp64_scalar'):
            a=Arithmetic(arm);v=np.array([-0.,0.,-0.,0.,-0.,0.],dtype=np.float32)
            np.testing.assert_array_equal(a.project(v).view(np.uint32),v.view(np.uint32))
            q,stop,state=iterate(self.H,np.ones(6,dtype=np.float32),self.ones,self.perm,self.ones,arm,1e-6)
            np.testing.assert_array_equal(q,np.zeros(6));self.assertEqual(stop['reason'],'EXACT_ZERO_PROJECTED_RHS')
            self.assertEqual(state['counts']['krylov_H_applications'],0)

    def test_nonfinite_arithmetic_fails_and_cap_does_not_extend(self):
        with np.errstate(over='raise',invalid='raise'):
            with self.assertRaises(FloatingPointError):Arithmetic('fp32').dot(np.full(2,1e30,dtype=np.float32),np.full(2,1e30,dtype=np.float32))
        q,stop,state=iterate(self.H,self.chi,self.ones,self.perm,self.ones,'fp32',1e-8,maxiter=1)
        self.assertEqual(stop['reason'],'MAXITER');self.assertEqual(state['counts']['completed_updates'],1)
        self.assertEqual(len(state['trace']['beta']),0)


if __name__=='__main__':unittest.main(verbosity=2)
