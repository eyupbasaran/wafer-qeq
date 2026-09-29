"""Small exact-bound and input-rejection tests; no real SpMV or solver."""
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest
import numpy as np
import certify as c


class Tests(unittest.TestCase):
    def test_zero_signs_and_domain_endpoints(self):
        ex=-40;low=(ex+127)<<23;high=(32+127)<<23
        for word in (0,0x80000000,low,low|0x80000000,high,high|0x80000000):c.domain_word(word,ex)
        for word in (low-1,high+1):
            with self.assertRaisesRegex(ValueError,'outside'):c.domain_word(word,ex)

    def test_nonfinite_and_subnormal_rejected(self):
        for word in (1,0x007fffff,0x80000001,0x7f800000,0xff800000,0x7fc00001):
            with self.assertRaisesRegex(ValueError,'normal-or-zero'):c.domain_word(word,-126)

    def test_domain_lattice_boundary_and_empty_domain(self):
        self.assertEqual(c.choose_domain(-112),(32,-126))
        self.assertEqual(c.choose_domain(0),(-80,-126))
        self.assertEqual(c.choose_domain(100),(-126,-72))
        with self.assertRaisesRegex(ValueError,'Nonempty'):c.choose_domain(-113)
        with self.assertRaisesRegex(ValueError,'quantum'):c.certify_bounds(Fraction(1),1,-40,-41)

    def test_outward_ceiling_exact_and_monotone(self):
        for value in (Fraction(0),c.QUANTUM,c.QUANTUM/3,Fraction(7,13),c.power(60)+Fraction(1,7)):
            result=c.outward(value)
            self.assertGreaterEqual(result,value)
            self.assertLess(result-value,c.QUANTUM)
            self.assertEqual((result/c.QUANTUM).denominator,1)

    def test_overflow_rejected_before_acceptance(self):
        with self.assertRaisesRegex(ValueError,'overflow'):c.rounded_bound(c.MAX_FINITE+1)
        with self.assertRaisesRegex(ValueError,'overflow'):c.rounded_bound(c.MAX_FINITE)
        with self.assertRaisesRegex(ValueError,'overflow'):c.certify_bounds(c.power(100),1,100,-126)

    def test_every_branch_and_final_bound_saved(self):
        proof=c.certify_bounds(Fraction(2),3,0,-80)
        self.assertEqual(len(proof['steps']),3)
        expected={'term','previous_sum','previous_correction','updated_sum','left_difference','left_delta',
                  'right_difference','right_delta','correction','final_result'}
        for step in proof['steps']:
            self.assertEqual(set(step),expected)
            for key in expected-{'term'}:
                bound=Fraction(int(step[key]['numerator']),int(step[key]['denominator']))
                self.assertGreaterEqual(bound,0);self.assertLess(bound,c.MAX_FINITE)

    def test_small_separate_fp32_cancellation_sequence_below_bounds(self):
        # Only synthetic scalar operands, not retained matrix/vector products.
        coefficients=np.array([1.0,1.0,-1.0,1.0],dtype='<f4')
        x=np.array([2.0**24,1.0,2.0**24,-1.0],dtype='<f4')
        proof=c.certify_bounds(Fraction(1),4,0,-80)
        s=np.float32(0);corr=np.float32(0)
        exact=lambda value:c.word_value(np.array([value],dtype='<f4').view('<u4')[0])
        for index,(a,b) in enumerate(zip(coefficients,x)):
            product=np.float32(a*b);updated=np.float32(s+product)
            if abs(s)>=abs(product):difference=np.float32(s-updated);delta=np.float32(difference+product);branch='left'
            else:difference=np.float32(product-updated);delta=np.float32(difference+s);branch='right'
            corr=np.float32(corr+delta);s=updated
            step=proof['steps'][index]
            for name,value in [('updated_sum',s),(branch+'_difference',difference),(branch+'_delta',delta),('correction',corr)]:
                pin=step[name];bound=Fraction(int(pin['numerator']),int(pin['denominator']))
                self.assertLessEqual(abs(exact(value)),bound)
            # Exact product and all add/sub outputs lie on the certified lattice.
            for value in (product,s,difference,delta,corr):self.assertEqual((exact(value)/c.QUANTUM).denominator,1)
        self.assertEqual(exact(np.float32(s+corr)),0)

    def test_missing_coefficient_or_bad_csr_rejected(self):
        m=dict(format=np.array(b'csr'),shape=np.array([2,2]),data=np.array([1.,2.,3.],dtype='<f4'),
               indices=np.array([0,1,1],dtype='<i4'),indptr=np.array([0,2,3],dtype='<i4'))
        c.matrix_structure(m,rows=2,nnz=3)
        bad=dict(m);bad['data']=m['data'][:-1]
        with self.assertRaisesRegex(ValueError,'census'):c.matrix_structure(bad,rows=2,nnz=3)
        bad=dict(m);bad['indices']=np.array([0,0,1],dtype='<i4')
        with self.assertRaisesRegex(ValueError,'Unique'):c.matrix_structure(bad,rows=2,nnz=3)
        bad=dict(m);bad['data']=np.array([1.,0.,3.],dtype='<f4')
        with self.assertRaisesRegex(ValueError,'nonzero'):c.matrix_structure(bad,rows=2,nnz=3)

    def test_changed_source_identity_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'source.csl';path.write_bytes(b'frozen source')
            sha=c.identity(b'frozen source')['sha256'];self.assertEqual(c.read_pin(path,sha),b'frozen source')
            path.write_bytes(b'changed source')
            with self.assertRaisesRegex(ValueError,'identity'):c.read_pin(path,sha)


if __name__=='__main__':unittest.main(verbosity=2)
