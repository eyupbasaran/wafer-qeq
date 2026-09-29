"""Toy numerical checks and actual saved endpoint reads; no real-frame solves."""
import inspect,unittest
from unittest import mock
import numpy as np
from scipy import sparse
import prepare as p
import run as r

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.ref=r.load(p.record(p.REF,p.PINS[p.REF]),'tiny_cohort_ref')
  cls.quality=r.load(p.record(p.QUALITY,p.PINS[p.QUALITY]),'tiny_cohort_quality')
 def test_actual_nine_endpoint_source_joins_without_factorization(self):
  plan=p.prospective();self.assertEqual(plan['frame_order'],[1004,1010,1016]);self.assertEqual(plan['case_order'],list(p.IDS))
  with mock.patch.object(self.ref,'compute_reference',side_effect=AssertionError('No actual source solve')):
   for frame in p.FRAMES:
    data=r.input_problem(plan['frames'][str(frame)],self.ref)
    for case in [c for c in plan['cases'] if c['frame']==frame]:
     q=r.endpoint(case,3000)
     self.assertEqual(self.quality.quality(data['h32'],data['chi32'],q,data['saved']['q_kkt']),case['prior_endpoint'])
  self.assertEqual(sum(c['prior_qualified'] for c in plan['cases']),6)
  self.assertFalse(plan['source_frame998_recomputed']);self.assertEqual(plan['source_reference_factorizations'],6)
 def test_tiny_fp64_reference_not_cast(self):
  h=sparse.csr_matrix(np.array([[4.00000003,-.2],[-.2,6.00000004]],dtype='f8'));chi=np.asarray([1.00000003,2.00000005])
  calls=[];real=self.ref.splu
  def factor(a):calls.append(a.copy());return real(a)
  counts={}
  with mock.patch.object(self.ref,'splu',side_effect=factor):a,m,g=self.ref.compute_reference(h,chi,counts=counts)
  self.assertTrue(all(g.values()));np.testing.assert_array_equal(calls[0].toarray(),h.toarray())
  self.assertFalse(np.array_equal(h.toarray(),h.astype('f4').astype('f8').toarray()))
  self.assertEqual(counts['factorizations_completed'],2);self.assertEqual(counts['scalar_rhs_solutions_completed'],3)
 def test_cast_fault_rejected(self):
  h=sparse.eye(3,format='csr',dtype='f8')*4;raw=np.zeros((3,13),dtype='f8');raw[:,0]=[1.,2.,3.];raw[:,6]=-raw[:,0];raw[:,7]=-1
  h32,v,_=self.ref.represented_inputs(h,raw,3);r.cast_check(h,raw,h32,v,self.ref)
  h32.data.view('u4')[0]^=np.uint32(1)
  with self.assertRaises(ValueError):r.cast_check(h,raw,h32,v,self.ref)
 def test_deadline_and_all_endpoints_before_single_reference_loop(self):
  text=inspect.getsource(r.run)
  self.assertEqual(text.count('ref.compute_reference('),1)
  self.assertIn("'2026-09-23T06:56:00+00:00'",text)
  self.assertLess(text.index("m==case['prior_endpoint']"),text.index('ref.compute_reference('))
  self.assertIn("out.mkdir(exist_ok=False)",text);self.assertNotIn('iterate(',text)
  self.assertEqual(p.IDS,tuple(f'frame-{f}-{a}' for f in (1004,1010,1016) for a in ('ordinary','pairwise','neumaier')))

if __name__=='__main__':unittest.main(verbosity=2)
