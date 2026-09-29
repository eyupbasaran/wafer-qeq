"""Tiny synthetic arithmetic cases, including indistinguishable near-zero rows."""
from fractions import Fraction
import unittest
import numpy as np
import analyze as a


class TestAnalysis(unittest.TestCase):
    def test_exact_fp32_decoder_and_signed_zero(self):
        for word,value in ((0,0),(0x80000000,0),(0x3f800000,1),(0xbf800000,-1),
                           (0x3f7fffff,Fraction((1<<24)-1,1<<24)),(0x00800000,Fraction(1,1<<126))):
            self.assertEqual(a.exact(word),value)
        for word in (1,0x007fffff,0x7f800000,0x7fc00000):
            with self.assertRaises(ValueError): a.parts(word)

    def test_negation_normal_and_canonical_zero(self):
        original = np.asarray([0,0x80000000,0x3f800000,0xbf800000,0x00800000],dtype='<u4')
        opposite = a.negate(original)
        self.assertEqual(opposite.tolist(),[0,0,0xbf800000,0x3f800000,0x80800000])
        self.assertTrue(all(a.exact(b) == -a.exact(c) for c,b in zip(original,opposite)))

    def test_disjoint_scalar_acceptance_intervals(self):
        sep = a.separation(Fraction(1),Fraction(1))
        self.assertTrue(sep['robust_disjoint'])
        self.assertGreater(sep['gap'],0)
        # Even the nearest acceptable old output cannot pass the negative target.
        old_nearest = 1-sep['bound']
        self.assertGreater(abs(old_nearest+1),sep['bound'])

    def test_exact_cancellation_does_not_distinguish_epochs(self):
        n,s,g = a.exact_row([0x3f800000,0x3f800000],[0x3f800000,0xbf800000])
        sep = a.separation(a.dyadic(n,g),a.dyadic(s,g))
        self.assertEqual(n,0)
        self.assertFalse(sep['robust_disjoint'])
        self.assertFalse(sep['exact_center_swap_rejects'])

    def test_nearzero_nonzero_row_is_also_not_necessarily_separated(self):
        n,s,g = a.exact_row([0x3f800000,0xbf800000],[0x3f800000,0x3f7fffff])
        total,absolute = a.dyadic(n,g),a.dyadic(s,g)
        self.assertEqual(total,Fraction(1,1<<24))
        sep = a.separation(total,absolute)
        self.assertFalse(sep['robust_disjoint'])
        self.assertFalse(sep['exact_center_swap_rejects'])

    def test_exact_row_sign_identity_and_absolute_sum(self):
        coeff = [0x40000000,0xbf800000,0x3f7fffff]
        vector = np.asarray([0x3f800000,0x40000000,0x3f000000],dtype='<u4')
        n,s,g = a.exact_row(coeff,vector)
        nn,ss,gg = a.exact_row(coeff,a.negate(vector))
        self.assertEqual((nn,ss,gg),(-n,s,g))


if __name__ == '__main__':
    unittest.main(verbosity=2)
