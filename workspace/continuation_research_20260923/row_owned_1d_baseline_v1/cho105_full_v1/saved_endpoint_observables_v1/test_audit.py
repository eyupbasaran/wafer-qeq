import unittest
import numpy as np
import audit_saved as a

class Tests(unittest.TestCase):
    def test_independent_force_sign_and_duplicate_edge(self):
        q=np.array([.5,.5]);edge=(0,1,np.array([1.,0.,0.]),1.,-2.)
        f=a.explicit_force(q,[edge,edge]);np.testing.assert_array_equal(f,[[-1.,0,0],[1.,0,0]])
    def test_changed_metric_is_rejected(self):
        with self.assertRaises(ValueError):a.close(1e-6,2e-6,'mutated force')
        with self.assertRaises(ValueError):a.close(float('nan'),0.,'nonfinite')
    def test_fsum_matches_cancelled_product(self):
        self.assertEqual(a.dot([1.,1.,1.],[1e20,1.,-1e20]),1.)
if __name__=='__main__':unittest.main(verbosity=2)
