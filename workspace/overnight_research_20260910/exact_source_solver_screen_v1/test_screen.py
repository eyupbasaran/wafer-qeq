"""Small host-only correctness tests, unrelated to full-water case selection."""
import unittest
import numpy as np
from scipy import sparse
from screen import make_preconditioner,observed_cg


class ScreenTests(unittest.TestCase):
    def setUp(self):
        dense=np.diag(np.arange(7,13,dtype=float))
        for i in range(5):dense[i,i+1]=dense[i+1,i]=0.5
        self.matrix=sparse.csr_matrix(dense)

    def test_small_inverse_actions(self):
        for order in ('identity','atom_morton','strength6_seed'):
            for block in (1,3,6):
                apply,info=make_preconditioner(self.matrix,block,order)
                v=np.arange(1.,7.)
                expected=np.concatenate([np.linalg.solve(self.matrix[i:i+block,i:i+block].toarray(),v[i:i+block]) for i in range(0,6,block)])
                np.testing.assert_allclose(apply(v),expected,rtol=1e-14,atol=1e-14)
                self.assertGreater(info['minimum_block_eigenvalue'],0)

    def test_cg_counts_curvature_and_true_residual(self):
        apply,_=make_preconditioner(self.matrix,3,'identity')
        rhs=np.arange(1.,7.)
        x,counts,trace=observed_cg(self.matrix,rhs,apply,1e-12)
        self.assertEqual(counts['cg_info'],0)
        self.assertEqual(counts['iterations'],len(trace['p_H_p']))
        self.assertTrue(np.all(trace['p_H_p']>0))
        self.assertLess(np.linalg.norm(self.matrix@x-rhs)/np.linalg.norm(rhs),1e-12)

    def test_negative_curvature_fails_with_partial_audit(self):
        state={}
        with self.assertRaisesRegex(ValueError,'p\^T H p'):
            observed_cg(-self.matrix,np.ones(6),lambda v:v,1e-6,audit_state=state)
        self.assertEqual(len(state['curvature']),1)
        self.assertLess(state['curvature'][0],0)

    def test_negative_preconditioner_fails(self):
        with self.assertRaisesRegex(ValueError,'M\^-1'):
            observed_cg(self.matrix,np.ones(6),lambda v:-v,1e-6)

    def test_invalid_block_or_asymmetry(self):
        with self.assertRaises(ValueError):make_preconditioner(self.matrix,2,'identity')
        asymmetric=self.matrix.copy();asymmetric[0,1]=1
        with self.assertRaises(ValueError):make_preconditioner(asymmetric,3,'identity')

    def test_raw_minus_ones_charge_sign(self):
        h=self.matrix.toarray();chi=np.arange(1.,7.)
        s=np.linalg.solve(h,-chi);t=np.linalg.solve(h,-np.ones(6))
        u=s.sum()/t.sum();q=s-u*t;lam=-u
        self.assertLess(abs(q.sum()),1e-14)
        np.testing.assert_allclose(h@q+chi+lam,0,atol=1e-14)


if __name__=='__main__':unittest.main(verbosity=2)
