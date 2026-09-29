"""Tiny deterministic synthetic tests only; never opens the saved corpus."""
import unittest
import numpy as np
import host_model as m


class HostModelTests(unittest.TestCase):
    def test_exact_ownership(self):
        v=np.arange(m.N,dtype=np.float32)
        p=m.pack(v)
        self.assertEqual(p.shape,(8,8,47))
        self.assertTrue(np.array_equal(m.unpack(p),v))
        self.assertEqual(m.COUNTS[7,7],39)
        self.assertTrue(np.all(m.COUNTS.reshape(-1)[:-1]==47))
        self.assertTrue(np.all(p[7,7,39:].view('u4')==0))

    def test_masked_local_fold(self):
        v=np.ones((8,8,47),np.float32)
        v[7,7,39:]=np.nan
        self.assertTrue(np.array_equal(m.local_sum(v),m.COUNTS.astype('f4')))
        out=m.shift(v,np.float32(1))
        self.assertTrue(np.all(out.view('u4')==0))

    def test_global_order(self):
        a=np.zeros((8,8,3),np.float32)
        a[7,7,0]=np.float32(2**24)
        a[7,0,0]=np.float32(-2**24)
        a[7,1,0]=np.float32(1)
        self.assertEqual(m.global_sum(a)[0],np.float32(1))
        a=np.zeros((8,8,3),np.float32)
        a[7,7,0]=np.float32(2**24)
        a[0,7,0]=np.float32(-2**24)
        a[1,7,0]=np.float32(1)
        self.assertEqual(m.global_sum(a)[0],np.float32(1))

    def test_zero_charge_denominator(self):
        z=np.zeros(3000,np.float32)
        s=m.tail(z,z,z)
        self.assertEqual(int(s['accepted']),1)
        self.assertTrue(np.all(s['scalars'].view('u4')==0))
        orig=m.original(z,z,z)
        self.assertEqual(float(orig['eta']),0)
        self.assertEqual(float(orig['xi']),0)

    def test_finite_nonzero_fixture(self):
        chi=np.tile(np.array([1,-1],np.float32),1500)
        q=chi.copy()
        s=m.tail(q,-chi,chi)
        self.assertEqual(int(s['accepted']),1)
        self.assertEqual(float(s['scalars'][0]),0)
        self.assertEqual(float(s['scalars'][1]),float(np.sqrt(np.float32(3000))))
        self.assertTrue(np.all(s['means'].view('u4')==0))
        self.assertTrue(np.array_equal(m.project_native(q),q))
        self.assertTrue(np.array_equal(m.project_original(q),q))

    def test_bad_input_rejected(self):
        for x in (np.zeros(2999,np.float32),np.zeros(3000,np.float64),
                  np.full(3000,np.nan,np.float32)):
            with self.assertRaises(ValueError):m.pack(x)


if __name__=='__main__':unittest.main()
