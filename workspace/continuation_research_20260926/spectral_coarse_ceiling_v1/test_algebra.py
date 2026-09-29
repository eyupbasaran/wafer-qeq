import unittest
import numpy as np
from scipy import sparse
import screen as s


class Algebra(unittest.TestCase):
    def setUp(self):
        self.h=np.diag(np.arange(1,7,dtype='f8'))+0.1*np.ones((6,6))
        d=1/np.diag(self.h)
        self.b=np.diag(d)-np.outer(d,d)/d.sum()
        z=s.project(np.random.default_rng(1).standard_normal((6,2)))
        self.apply,self.state=s.balanced(sparse.csr_matrix(self.h),z,lambda v:self.b@v)

    def test_formula_and_symmetry(self):
        z,y,e=(self.state[k] for k in ('z','az','e'))
        c=z@np.linalg.solve(e,z.T)
        p=np.eye(6)-np.ones((6,6))/6
        a=p@self.h@p
        expected=(np.eye(6)-c@a)@self.b@(np.eye(6)-a@c)+c
        actual=np.column_stack([self.apply(v) for v in np.eye(6)])
        np.testing.assert_allclose(actual,expected,rtol=1e-13,atol=1e-13)
        np.testing.assert_allclose(actual,actual.T,rtol=1e-13,atol=1e-13)

    def test_coarse_modes_are_solved_exactly(self):
        for z,y in zip(self.state['z'].T,self.state['az'].T):
            np.testing.assert_allclose(self.apply(y),z,rtol=1e-13,atol=1e-13)

    def test_positive_on_neutral_subspace_and_preserves_constraint(self):
        rng=np.random.default_rng(10)
        for _ in range(20):
            r=s.project(rng.standard_normal(6)); z=self.apply(r)
            self.assertGreater(float(r@z),0)
            self.assertLess(abs(float(z.sum())),1e-13)


if __name__=='__main__': unittest.main()
