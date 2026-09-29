"""Synthetic-only integer rounding and fixed-layout replay qualification."""
import math
import struct
import unittest
import numpy as np
import fp32_exact as f
import replay_checkpoint as r


def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]


def synthetic(kind):
    a=np.zeros((8,8,141),np.uint32)
    for i in range(3000):
        owner,j=divmod(i,47);y,x=divmod(owner,8);v=1. if i%2==0 else -1.
        a[y,x,j]=bits(v if kind=='balanced' else 0.)
        a[y,x,47+j]=bits(-v if kind=='balanced' else v if kind=='zero_den' else 0.)
        a[y,x,94+j]=bits(0. if kind=='zero_den' else v)
    return a


class ExactTests(unittest.TestCase):
    def test_division_known_and_signed_zero(self):
        self.assertEqual(f.div_bits(bits(1),bits(3)),0x3eaaaaab)
        self.assertEqual(f.div_bits(bits(-1),bits(3)),0xbeaaaaab)
        self.assertEqual(f.div_bits(0,bits(-1)),0x80000000)
        self.assertEqual(f.div_bits(0x80000000,bits(-1)),0)
        for denominator in (0,0x80000000):
            with self.assertRaises(ValueError):f.div_bits(bits(1),denominator)

    def test_ratio_midpoints_even_and_binade(self):
        self.assertEqual(f.round_ratio(2**24+1,2**24),0x3f800000)
        self.assertEqual(f.round_ratio(2**24+3,2**24),0x3f800002)
        self.assertEqual(f.round_ratio(2**25-1,2**24),0x40000000)
        self.assertEqual(f.round_ratio(-(2**24+1),2**24),0xbf800000)

    def test_sqrt_known_and_exact_midpoints(self):
        self.assertEqual(f.sqrt_bits(bits(2)),0x3fb504f3)
        self.assertEqual(f.sqrt_bits(bits(4)),bits(2))
        self.assertEqual(f.sqrt_bits(0x80000000),0x80000000)
        self.assertEqual(f.round_sqrt_ratio((2**24+1)**2,2**48),0x3f800000)
        self.assertEqual(f.round_sqrt_ratio((2**24+3)**2,2**48),0x3f800002)
        with self.assertRaises(ValueError):f.sqrt_bits(bits(-1))

    def test_subnormal_ties_and_strict_rejection(self):
        self.assertEqual(f.round_ratio(1,1,-150),0)
        self.assertEqual(f.round_ratio(3,1,-150),2)
        self.assertEqual(f.round_ratio(-1,1,-150),0x80000000)
        self.assertEqual(f.round_sqrt_ratio(1,1,-300),0)
        self.assertEqual(f.round_sqrt_ratio(9,1,-300),2)
        with f.arithmetic_contract(require_normal_or_zero=True):
            with self.assertRaises(ValueError):f.div_bits(0x00800000,bits(2))
            with self.assertRaises(ValueError):f.round_sqrt_ratio(1,1,-254)
            with self.assertRaises(ValueError):f.add_bits(1,0)

    def test_finite_overflow_and_comparison(self):
        for value in (0x7f800000,0x7fc00000,0xff800000):
            with self.assertRaises(ValueError):f.sqrt_bits(value)
        with self.assertRaises(ValueError):f.div_bits(0x7f7fffff,bits(.5))
        self.assertTrue(f.less_equal(0,0x80000000))
        self.assertTrue(f.less_equal(bits(-1),0x80000000))
        self.assertFalse(f.less_equal(bits(1),0))
        self.assertEqual(f.add_bits(0x80000000,0x80000000),0x80000000)
        self.assertEqual(f.add_bits(bits(1),bits(-1)),0)

    def test_small_independent_float_crosscheck(self):
        # Fixed analytic synthetic domain; struct conversion is a secondary check,
        # never the implementation's rounding oracle or an actual-data operation.
        for i in range(1,81):
            a=bits(i/8);b=bits((83-i)/16)
            self.assertEqual(f.div_bits(a,b),bits((i/8)/((83-i)/16)))
            self.assertEqual(f.sqrt_bits(a),bits(math.sqrt(i/8)))

    def test_seeded_association_and_independent_lanes(self):
        a=np.zeros((8,8,3),np.uint32)
        a[7,7,0]=bits(2**24);a[7,0,0]=bits(1);a[7,1,0]=bits(-2**24)
        a[7,7,1]=bits(2**24);a[0,7,1]=bits(1);a[1,7,1]=bits(-2**24)
        a[:,:,2]=bits(1)
        self.assertEqual(r.global_sum(a),[0,0,bits(64)])
        self.assertEqual(r.fold([bits(1),bits(-2**24),bits(2**24)]),bits(1))


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs={k:synthetic(k) for k in ('balanced','zero_q','zero_den')}
        cls.replays={k:r.replay(v) for k,v in cls.inputs.items()}

    def test_balanced_and_zero_q(self):
        balanced=self.replays['balanced'];zero=self.replays['zero_q']
        self.assertEqual(balanced['scalar_bits'][7,7,6:].tolist(),[0,0])
        self.assertEqual(balanced['gate_status'][7,7].tolist(),[1,1,1,1])
        self.assertEqual(zero['scalar_bits'][7,7,6:].tolist(),[bits(1),0])
        self.assertEqual(zero['gate_status'][7,7].tolist(),[1,0,1,0])
        self.assertTrue(np.all(balanced['global_sum_bits']==balanced['global_sum_bits'][7,7]))

    def test_zero_den_and_excluded_padding(self):
        result=self.replays['zero_den']
        self.assertEqual(result['scalar_bits'][7,7,5],0)
        self.assertEqual(result['scalar_bits'][7,7,4],f.sqrt_bits(bits(3000)))
        self.assertEqual(result['scalar_bits'][7,7,6],result['scalar_bits'][7,7,4])
        self.assertEqual(result['scalar_bits'][7,7,7],0)
        for block in range(9):
            self.assertTrue(np.all(result['vector_bits'][7,7,47*block+39:47*(block+1)]==r.DEAD))
        changed=self.inputs['balanced'].copy();changed[7,7,46]=r.DEAD
        with self.assertRaisesRegex(ValueError,'padding'):r.replay(changed)

    def test_phase_fields_and_counts(self):
        result=self.replays['balanced'];packets=result['global_sum_bits'][7,7]
        self.assertEqual(packets.tolist(),[0,0,0,0,0,bits(3000),0,bits(3000),0])
        self.assertEqual(result['scalar_bits'][7,7,:4].tolist(),[0]*4)
        self.assertEqual(result['arithmetic']['divisions'],6)
        self.assertEqual(result['arithmetic']['square_roots'],2)
        self.assertEqual(result['vector_bits'].dtype,np.uint32)
        self.assertEqual(result['vector_bits'].shape,(8,8,423))


if __name__=='__main__':unittest.main()
