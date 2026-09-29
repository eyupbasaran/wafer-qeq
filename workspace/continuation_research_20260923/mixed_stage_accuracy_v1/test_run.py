"""Small composition tests; never starts the full host screen on import."""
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

    def test_mixed_pairs_equal_explicit_stage_composition(self):
        for name,(local,owner) in r.ARMS.items():
            for lr in (False,True):
                for mr in (False,True):
                    partials,counts=self.m.local_partials(self.h,self.q,local,lr,width=2,band=2)
                    expected=self.m.owner_merge(partials,owner,mr)
                    actual,actual_counts=r.compose(self.m,self.h,self.q,name,lr,mr,width=2,band=2)
                    np.testing.assert_array_equal(actual.view('u4'),expected.view('u4'))
                    np.testing.assert_array_equal(counts,actual_counts)
                    self.assertEqual(int(counts.sum()),self.h.nnz)

    def test_finish_conventions_are_distinct(self):
        total=np.asarray([4.0],dtype='f4');correction=np.asarray([0.25],dtype='f4')
        np.testing.assert_array_equal(self.m.finish(total,correction,'kahan'),total)
        np.testing.assert_array_equal(self.m.finish(total,correction,'neumaier'),np.asarray([4.25],dtype='f4'))

    def test_no_adaptive_arm_or_control_product_recalculation(self):
        self.assertEqual(set(r.ARMS),{'local_kahan_owner_neumaier','local_neumaier_owner_kahan'})
        with self.assertRaises(ValueError):r.compose(self.m,self.h,self.q,'both_kahan',width=2,band=2)

if __name__=='__main__':unittest.main(verbosity=2)
