import unittest
import numpy as np
import prepare as p
import audit_fixture as a

class FixtureTests(unittest.TestCase):
    def test_descriptor_round_trip(self):
        pairs=[(0,1),(1,2),(3,3),(4,4),(9,7)]
        self.assertEqual(p.encode_group(pairs),[[0,1,2],[3,3,2],[9,7,1]])
    def test_scalar_compensation(self):
        data=np.asarray([16777216.,1.,-16777216.],dtype='f4')
        q=np.ones(3,dtype='f4')
        self.assertEqual(a.scalar_row(data,np.arange(3),q),1.)
    def test_regular_rejects_subnormal(self):
        with self.assertRaises(ValueError):a.rounded(2**-130)
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):p.regular(np.array([0x7fc00000],dtype='u4'))
    def test_signed_zeros_allowed(self):
        p.regular(np.array([0,0x80000000],dtype='u4'))
    def test_group_own(self):
        local=np.zeros((25,4),dtype='u4');far=np.zeros((26,4),dtype='u4')
        local[0,0]=0b111;prefix=np.full(26,3,dtype='u2');prefix[0]=0
        got=p.group_maps(local,far,prefix,0)
        self.assertEqual(got[0],[(0,0),(1,1),(2,2)])
        self.assertTrue(all(v==[] for v in got[1:]))

if __name__=='__main__':unittest.main()
