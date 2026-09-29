import unittest
import numpy as np
from scipy import sparse
from projected_screen import project,constrained_inverse,observed_projected_cg,helpers


class ProjectedTests(unittest.TestCase):
    def setUp(self):
        self.h=np.diag(np.arange(7.,13.))
        for i in range(5):self.h[i,i+1]=self.h[i+1,i]=.5
        self.h=sparse.csr_matrix(self.h);self.chi=np.array([1.,5.,2.,8.,3.,9.])

    def test_projection_and_constrained_inverse(self):
        apply=lambda v:v/self.h.diagonal()
        C,w,d=constrained_inverse(apply,6)
        dense=np.column_stack([C(v) for v in np.eye(6)])
        np.testing.assert_allclose(dense,dense.T,atol=1e-16,rtol=1e-15)
        np.testing.assert_allclose(dense@np.ones(6),0,atol=1e-16)
        v=project(self.chi);self.assertGreater(v@C(v),0)
        np.testing.assert_allclose(project(project(v)),v,atol=2e-15)
        # Explicit constrained block KKT inverse, not P B P.
        M=np.diag(self.h.diagonal());K=np.block([[M,np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]])
        exact=np.linalg.solve(K,np.r_[self.chi,0.])[:6]
        np.testing.assert_allclose(C(self.chi),exact,atol=2e-16,rtol=2e-15)

    def test_small_quadratic_against_kkt(self):
        old=helpers()
        for order in ('identity','atom_morton','strength6_seed'):
            for block in (1,6):
                apply,_=old.make_preconditioner(self.h,block,order)
                q,tr,count,stop=observed_projected_cg(self.h,self.chi,apply,1e-12)
                K=np.block([[self.h.toarray(),np.ones((6,1))],[np.ones((1,6)),np.zeros((1,1))]])
                ref=np.linalg.solve(K,np.r_[-self.chi,0.])[:6]
                np.testing.assert_allclose(q,ref,atol=2e-14,rtol=1e-13)
                self.assertEqual(stop['reason'],'RECURSIVE_TARGET')
                self.assertLess(abs(sum(q)),1e-14)
                self.assertLess(np.linalg.norm(project(self.h@q+self.chi))/np.linalg.norm(project(self.chi)),1e-12)
                k=count['completed_updates']
                self.assertEqual(len(tr['q']),k+1);self.assertEqual(len(tr['p']),k)
                self.assertEqual(count['krylov_H_applications'],k)
                self.assertEqual(count['operator_output_projections'],k)
                self.assertEqual(count['constrained_preconditioner_actions'],k)
                self.assertEqual(len(tr['beta']),k-1)
                for i in range(k):
                    np.testing.assert_array_equal(tr['q'][i]+tr['alpha'][i]*tr['p'][i],tr['q'][i+1])
                    np.testing.assert_array_equal(tr['r'][i]-tr['alpha'][i]*tr['PHp'][i],tr['r'][i+1])

    def test_restriction_positive_without_full_spd(self):
        n=6;P=np.eye(n)-np.ones((n,n))/n
        H=sparse.csr_matrix(2*P-np.ones((n,n))/n)
        q,_,_,stop=observed_projected_cg(H,self.chi,lambda v:v,1e-12)
        np.testing.assert_allclose(q,-project(self.chi)/2,atol=1e-15)
        self.assertEqual(stop['reason'],'RECURSIVE_TARGET')

    def test_constant_chi_zero_rhs(self):
        q,trace,count,stop=observed_projected_cg(self.h,np.full(6,3.),lambda v:v,1e-8)
        np.testing.assert_array_equal(q,np.zeros(6));self.assertEqual(count['krylov_H_applications'],0)
        self.assertEqual(stop['reason'],'EXACT_ZERO_PROJECTED_RHS')

    def test_negative_curvature_preserved(self):
        state={}
        with self.assertRaisesRegex(ValueError,r'p\^T H p'):
            observed_projected_cg(-self.h,self.chi,lambda v:v,1e-6,state=state)
        self.assertLess(state['trace']['pHp'][0],0)
        self.assertEqual(state['counters']['krylov_H_applications'],1)

    def test_bad_constraint_denominator(self):
        with self.assertRaisesRegex(ValueError,'denominator'):constrained_inverse(lambda v:-v,6)

    def test_bad_projected_preconditioner_curvature(self):
        # Positive constraint mode but negative on its orthogonal complement.
        def B(v):return -v+2*np.mean(v)
        with self.assertRaisesRegex(ValueError,r'r\^T C r'):
            observed_projected_cg(self.h,self.chi,B,1e-6)

    def test_maxiter_no_silent_extension(self):
        q,tr,count,stop=observed_projected_cg(self.h,self.chi,lambda v:v,1e-14,maxiter=1)
        self.assertEqual(stop['reason'],'MAXITER');self.assertEqual(count['completed_updates'],1)
        self.assertEqual(len(tr['beta']),0)


if __name__=='__main__':unittest.main(verbosity=2)
