"""Tiny arithmetic/interface checks; no frozen source-case execution."""
import unittest
import numpy as np
import run

class Tests(unittest.TestCase):
    def test_cancellation_witness(self):
        m=run.model();p=np.array([[1e8,1.0]],dtype=np.float32);chi=np.array([-1e8],dtype=np.float32)
        g,_=run.gradients(m,p,chi)
        self.assertEqual(float(g['rounded_then_chi'][0]),0.)
        self.assertEqual(float(g['owner_seed_chi'][0]),1.)
    def test_ordinary_exact_and_gauge(self):
        m=run.model();p=np.array([[2,3],[4,5]],dtype=np.float32);chi=np.array([3,5],dtype=np.float32)
        g,mean=run.gradients(m,p,chi)
        self.assertEqual(float(mean),4.)
        np.testing.assert_array_equal(g['owner_seed_chi'],[8.,14.])
        np.testing.assert_array_equal(g['owner_seed_centered_chi'],[4.,10.])
        self.assertEqual(set(g),set(run.ARMS))
        for v in g.values():self.assertEqual(v.dtype,np.float32)
    def test_reverse_finite(self):
        m=run.model();p=np.array([[1e8,1.,-1e8],[2.,3.,4.]],dtype=np.float32);chi=np.array([0.,1.],dtype=np.float32)
        for reverse in (False,True):
            g,_=run.gradients(m,p,chi,reverse)
            np.testing.assert_array_equal(g['owner_seed_chi'],[1.,10.])
    def test_invalid_precision_rejected(self):
        with self.assertRaises(ValueError):run.gradients(run.model(),np.ones((2,2),dtype=np.float32),np.ones(2,dtype=np.float64))

if __name__=='__main__':unittest.main()
