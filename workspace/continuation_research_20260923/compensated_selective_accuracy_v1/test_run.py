"""Small offline arithmetic-composition checks; no SDK or network."""
import unittest
import numpy as np
from scipy import sparse
import run as r

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=r.model()
        cls.h=sparse.csr_matrix(np.array([[1e8,1,-1e8,1],[1,-1,2,-2],
                                          [3,0,4,1],[0,0,0,0]],dtype='<f4'))
        cls.q=np.ones(4,dtype='<f4')

    def test_paired_controls_equal_original_functions(self):
        for arm,parent in (('naive','naive'),('both','neumaier')):
            for lr in (False,True):
                for mr in (False,True):
                    actual,counts=r.compose(self.m,self.h,self.q,arm,lr,mr,width=2,band=2)
                    expected,oldcounts=self.m.modeled_spmv(self.h,self.q,parent,lr,mr,width=2,band=2)
                    np.testing.assert_array_equal(actual.view('u4'),expected.view('u4'))
                    np.testing.assert_array_equal(counts,oldcounts)

    def test_mixed_arms_are_exact_stage_compositions(self):
        for arm in ('owner_only','local_only'):
            local,owner=r.ARMS[arm]
            expected_partials,counts=self.m.local_partials(self.h,self.q,local,width=2,band=2)
            expected=self.m.owner_merge(expected_partials,owner)
            actual,actual_counts=r.compose(self.m,self.h,self.q,arm,width=2,band=2)
            np.testing.assert_array_equal(actual.view('u4'),expected.view('u4'))
            np.testing.assert_array_equal(actual_counts,counts)
            self.assertEqual(int(actual_counts.sum()),self.h.nnz)
            self.assertEqual(float(actual[-1]),0.0)

    def test_invalid_arm_is_not_selected_adaptively(self):
        with self.assertRaises(ValueError):r.compose(self.m,self.h,self.q,'adaptive',width=2,band=2)

if __name__=='__main__':unittest.main(verbosity=2)
