import unittest
import numpy as np
from scipy import sparse
import objective_diagnostic as d

class Tests(unittest.TestCase):
    def test_gap_identity_without_large_objective_subtraction(self):
        h=sparse.diags([2.,3.,4.],format='csr');chi=np.asarray([1.,-3.,2.])
        ref=np.asarray([0.5,-0.5,0.]);q=np.asarray([0.3,-0.1,0.2])
        result=d.diagnostics(h,chi,q,ref)
        objective=lambda x:float(chi@x+0.5*x@(h@x))
        self.assertAlmostEqual(result['raw_objective_difference'],objective(q)-objective(ref),places=14)
        self.assertAlmostEqual(result['neutralized_objective_difference'],objective(d.project64(q))-objective(d.project64(ref)),places=14)
    def test_constraint_linear_term_not_discarded(self):
        h=sparse.eye(2,format='csr');ref=np.asarray([1.,-1.]);chi=np.asarray([2.,4.]);q=ref+0.25
        result=d.diagnostics(h,chi,q,ref)
        self.assertEqual(result['raw_linear_objective_difference'],1.5)
        self.assertEqual(result['neutralized_objective_difference'],0)
        np.testing.assert_array_equal(q,ref+0.25)

if __name__=='__main__':unittest.main(verbosity=2)
