"""Exact rounding and compact arithmetic regression checks; no SDK/network."""
from fractions import Fraction
import unittest
import numpy as np
import fixture as f


class PrimitiveTests(unittest.TestCase):
    def test_normal_exact_roundtrip(self):
        for word in (0x00800000,0x3eaaaaab,0x3f7ffffe,0x3f800000,0x3f800001,0x4c000000,0x7f7fffff):
            for sign in (0,f.SIGN):self.assertEqual(f.rounded(f.exact(word|sign)),word|sign)
    def test_ties_even(self):
        self.assertEqual(f.rounded(Fraction(1)+Fraction(1,2**24)),0x3f800000)
        self.assertEqual(f.rounded(Fraction(1)+Fraction(3,2**24)),0x3f800002)
        self.assertEqual(f.rounded(-Fraction(1)-Fraction(3,2**24)),0xbf800002)
    def test_binade_carry(self):
        self.assertEqual(f.rounded(Fraction(2)-Fraction(1,2**24)),0x40000000)
    def test_signed_zero(self):
        self.assertEqual(f.add(f.SIGN,f.SIGN),f.SIGN)
        self.assertEqual(f.add(0,f.SIGN),0)
        self.assertEqual(f.sub(f.SIGN,0),f.SIGN)
        self.assertEqual(f.sub(f.SIGN,f.SIGN),0)
        self.assertEqual(f.mul(f.SIGN,0xbf800000),0)
        self.assertEqual(f.mul(0,0xbf800000),f.SIGN)
    def test_separate_rounding_discriminator(self):
        self.assertEqual(f.mul(0x3f800001,0x3f7ffffe),0x3f800000)
        self.assertEqual(f.add(0xbf800000,f.mul(0x3f800001,0x3f7ffffe)),0)
        fused=f.rounded(f.exact(0xbf800000)+f.exact(0x3f800001)*f.exact(0x3f7ffffe))
        self.assertNotEqual(fused,0)
        self.assertEqual(f.exact(fused),-Fraction(1,2**46))
    def test_nonexact_multiplication(self):
        a=0x3eaaaaab
        self.assertNotEqual(f.exact(f.mul(a,a)),f.exact(a)**2)
    def test_reject_bad_range(self):
        for word in (1,0x007fffff,0x7f800000,0x7fc00000,-1,2**32):
            with self.assertRaises(ValueError):f.exact(word)
        with self.assertRaises(ValueError):f.rounded(Fraction(1,2**127))
        with self.assertRaises(ValueError):f.rounded(Fraction(2**128))


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs,cls.cases,cls.sources=f.make_inputs()
        cls.expected=f.evaluate(cls.inputs['input_a_bits'],cls.inputs['input_b_bits'],cls.inputs['input_lengths'])
    def test_exact_vs_numpy_all_intermediates(self):
        other=f.evaluate(self.inputs['input_a_bits'],self.inputs['input_b_bits'],self.inputs['input_lengths'],numpy=True)
        for name in self.expected:np.testing.assert_array_equal(other[name],self.expected[name])
    def test_frozen_lengths_and_real_samples(self):
        self.assertEqual(self.inputs['input_lengths'].tolist(),[3,3,3,4,4,0,11,9])
        self.assertEqual(self.cases[6]['permuted_row'],0);self.assertEqual(self.cases[7]['permuted_row'],1499)
        self.assertEqual(self.cases[6]['column_block'],0);self.assertEqual(self.cases[7]['column_block'],20)
        for case in self.cases[6:]:self.assertEqual(case['permuted_columns'],sorted(case['permuted_columns']))
    def test_cancellation_controls_and_final_correction(self):
        self.assertEqual(self.expected['final_bits'][0].tolist(),[0,0,0,0,0x3f800000,0x3f800000])
        self.assertEqual(int(self.expected['final_bits'][1,-1]),0xbf800000)
        self.assertEqual(int(self.expected['final_bits'][2,-1]),0x3f800000)
    def test_empty_case_reset(self):
        self.assertTrue(np.all(self.expected['trace_bits'][5]==f.POISON))
        self.assertTrue(np.all(self.expected['final_bits'][5]==0))
    def test_padding_sentinel_and_input_zero(self):
        for case,length in enumerate(self.inputs['input_lengths']):
            self.assertTrue(np.all(self.expected['trace_bits'][case,int(length):]==f.POISON))
            self.assertTrue(np.all(self.inputs['input_a_bits'][case,int(length):]==0))
            self.assertTrue(np.all(self.inputs['input_b_bits'][case,int(length):]==0))
    def test_both_branch_paths(self):
        bits=self.expected['trace_bits'][:,:,6]
        self.assertEqual(set(bits[bits!=f.POISON].tolist()),{0,1})
    def test_full_words_count(self):
        self.assertEqual(self.expected['trace_bits'].size,1792);self.assertEqual(self.expected['final_bits'].size,48)


if __name__=='__main__':unittest.main(verbosity=2)
