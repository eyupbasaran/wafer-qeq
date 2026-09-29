import unittest
import numpy as np
from scipy import sparse
import screen as s

class FactorTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(5); a=rng.standard_normal((9,9))
        self.h=a.T@a+np.diag(np.arange(1,10))
        self.l,self.u,self.t,self.f,self.ft=s.factors(sparse.csr_matrix(self.h))
        self.fmat=self.f(np.eye(9))
        d=1/np.diag(self.h); self.b=np.diag(d)-np.outer(d,d)/d.sum()
    def test_factor_matches_constrained_jacobi(self):
        np.testing.assert_allclose(self.fmat@self.fmat.T,self.b,atol=1e-14)
    def test_transpose_and_constraint(self):
        np.testing.assert_allclose(self.ft(np.eye(9)),self.fmat.T,atol=1e-14)
        np.testing.assert_allclose(np.ones(9)@self.fmat,0,atol=1e-14)
    def test_preconditioned_eigen_correspondence(self):
        k=self.ft(self.h@self.fmat)
        w,v=np.linalg.eigh(k); z=self.f(v[:,1:])
        np.testing.assert_allclose(self.b@self.h@z,z*w[1:],atol=1e-13)
        self.assertLess(abs(w[0]),1e-13)
        self.assertGreater(w[1],0)
    def test_lift_only_changes_null_direction(self):
        k=self.ft(self.h@self.fmat); lift=100
        w=np.linalg.eigvalsh(k+lift*np.outer(self.u,self.u))
        np.testing.assert_allclose(w[:-1],np.linalg.eigvalsh(k)[1:],atol=1e-13)
        self.assertAlmostEqual(w[-1],lift,places=12)
    def test_physical_coarse_basis_is_exact(self):
        c=s.prior(); k=self.ft(self.h@self.fmat); w,v=np.linalg.eigh(k)
        apply,state=c.balanced(sparse.csr_matrix(self.h),self.f(v[:,-3:]),lambda r:self.b@r)
        for z,az in zip(state['z'].T,state['az'].T):
            np.testing.assert_allclose(apply(az),z,atol=1e-13)

if __name__=='__main__': unittest.main()
