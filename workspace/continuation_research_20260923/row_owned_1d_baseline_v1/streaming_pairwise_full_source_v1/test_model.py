"""All row lengths and bounded fixtures only; no production matrix/solver run."""
import hashlib
import json
from pathlib import Path
import unittest
import numpy as np
import model as m

HERE=Path(__file__).resolve().parent
FIXTURE=HERE.parents[1]/'compensated_arithmetic_probe_v1/numerics/fixture-v1'


class Tests(unittest.TestCase):
    def same(self,a,b,stack=None):
        x,old=m.old.row(a,b);y,new=m.row(a,b,stack)
        self.assertEqual(np.asarray(x,dtype='f4').tobytes(),np.asarray(y,dtype='f4').tobytes())
        self.assertEqual(old,{k:new[k] for k in old})
        self.assertLessEqual(new['highest_stack_index'],9)
        self.assertEqual(new['additions'],new['leaves']-1)

    def test_every_length_0_through512_adversarial_FP32_words(self):
        pattern=np.asarray([2**25,1,-2**25,3,-7,2**-20,-2**-20,0],dtype='f4')
        a=np.resize(pattern,512);b=np.resize(np.asarray([1,-1,2,.5],dtype='f4'),512)
        for n in range(513):self.same(a[:n],b[:n])

    def test_every_length_tree_association_symbolic(self):
        for n in range(513):
            leaves=1
            while leaves<n:leaves*=2
            # Distinct tokens include every padded position; +0 does not hide a topology difference.
            canonical=list(range(leaves))
            while len(canonical)>1:canonical=[(canonical[i],canonical[i+1]) for i in range(0,len(canonical),2)]
            stack=[None]*10
            for j in range(leaves):
                carry=j;occupied=j;level=0
                while occupied&1:
                    self.assertIsNotNone(stack[level]);carry=(stack[level],carry);occupied//=2;level+=1
                stack[level]=carry
            self.assertEqual(stack[leaves.bit_length()-1],canonical[0])

    def test_powers_nonpowers_signed_zero_and_separate_products(self):
        for n in (1,2,3,7,8,9,31,32,33,127,128,129,255,256,257,511,512):
            a=np.zeros(n,dtype='f4');a[::2]=np.float32(-0.0)
            b=np.ones(n,dtype='f4');b[1::3]=-1
            self.same(a,b)
        a=np.asarray([-1,1+2**-23],dtype='f4');b=np.asarray([1,1-2**-23],dtype='f4')
        self.same(a,b);self.assertEqual(m.row(a,b)[0],np.float32(0))

    def test_deterministic_mixed_magnitudes(self):
        rng=np.random.default_rng(20260923)
        for n in (3,17,105,192,449,511,512):
            a=(rng.integers(-127,128,n)*np.exp2(rng.integers(-12,13,n))).astype('f4')
            b=np.exp2(rng.integers(-5,6,n)).astype('f4');self.same(a,b)

    def test_pinned_real_row_block_and_adversarial_fixture(self):
        raw=(FIXTURE/'native-manifest.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'9a15a2ed7cf5d555fe2ae598366b84a50bc4564ca4edc064f37c5005467250cc')
        manifest=json.loads(raw);archive=(FIXTURE/'native-inputs.npz').read_bytes()
        self.assertEqual(hashlib.sha256(archive).hexdigest(),manifest['input_archive']['sha256'])
        self.assertEqual(len(archive),manifest['input_archive']['bytes'])
        with np.load(FIXTURE/'native-inputs.npz',allow_pickle=False) as values:
            for i,n in enumerate(values['input_lengths']):
                self.same(values['input_a_bits'][i,:n].view('f4'),values['input_b_bits'][i,:n].view('f4'))

    def test_reused_stack_reset_no_lost_terms(self):
        stack=np.full(10,np.float32(np.nan),dtype='f4')
        for n in (512,1,0,3,511,0,257):
            a=np.arange(n,dtype='f4')-128;b=np.ones(n,dtype='f4');self.same(a,b,stack)
            self.assertTrue(np.isfinite(stack).all())

    def test_same_valid_domain_fail_closed(self):
        bad_cases=[(np.ones(513,dtype='f4'),np.ones(513,dtype='f4')),
            (np.asarray([np.inf],dtype='f4'),np.ones(1,dtype='f4')),
            (np.asarray([np.nan],dtype='f4'),np.ones(1,dtype='f4')),
            (np.asarray([np.finfo('f4').tiny/2],dtype='f4'),np.ones(1,dtype='f4')),
            (np.asarray([np.finfo('f4').max],dtype='f4'),np.asarray([2],dtype='f4')),
            (np.asarray([np.finfo('f4').max]*2,dtype='f4'),np.ones(2,dtype='f4'))]
        for a,b in bad_cases:
            for fn in (m.old.row,m.row):
                with self.assertRaises(ValueError):fn(a,b)
        with self.assertRaises(ValueError):m.row(np.ones(1,dtype='f4'),np.ones(1,dtype='f4'),np.zeros(9,dtype='f4'))


if __name__=='__main__':unittest.main(verbosity=2)
