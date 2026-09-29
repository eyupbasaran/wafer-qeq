import unittest
import numpy as np
import derive as d
import scalar_model as m
class Tests(unittest.TestCase):
 def test_complete_actual_centered_source_and_only_fixed_qualifiers(self):
  meta,files,carried=d.source();self.assertEqual(len(files),39);self.assertEqual(len(carried),4)
  for variant,v in d.VARIANTS.items():
   new=d.transform(files['kernel.csl'],variant);old=files['kernel.csl']
   self.assertEqual(len(new)-len(old),9*len(v['functions']))
   for name in v['functions']:new=new.replace(('noinline fn '+name+'(').encode(),('fn '+name+'(').encode(),1)
   self.assertEqual(new,old)
  self.assertNotIn(b'noinline fn checked(',d.transform(files['kernel.csl'],'B'))
  self.assertNotIn(b'noinline fn fp_add(',d.transform(files['kernel.csl'],'A'))
 def test_unapproved_third_or_changed_parent_rejected(self):
  _,f,_=d.source()
  with self.assertRaises(ValueError):d.transform(f['kernel.csl'],'C')
  with self.assertRaises(ValueError):d.transform(f['kernel.csl']+b' ','A')
 def test_helper_fixed_native_bodies_and_synchronous_lifetime(self):
  _,f,_=d.source();s=f['kernel.csl'].decode()
  for exact in ('return checked(ac[0]);','@fadds(dst, src0, src1);','@fmuls(dst, left, src1);',
   'if (aux_status[7] < 65535) { aux_status[7] += 1; }',
   'if (status[2] < 65535) { status[2] += 1; }',
   'if (operator_lifecycle[3] < 65535) { operator_lifecycle[3] += 1; }'):
   self.assertIn(exact,s)
  for name in ('checked','fp_add','fp_mul'):
   body=s.split('fn '+name+'(',1)[1].split('\n}',1)[0]
   self.assertNotIn('allreduce(',body);self.assertNotIn('async',body);self.assertNotIn('@activate',body)
 def test_finite_zero_signs_and_separate_rounding(self):
  c=[0,0,0]
  self.assertEqual(int(m.checked(np.float32(-0.),c).view('u4')),0x80000000)
  self.assertEqual(int(m.mul(-0.,1.,c).view('u4')),0x80000000)
  self.assertEqual(m.add(2**25,-2**25,c),np.float32(0))
  p=m.mul(np.float32(1+2**-12),np.float32(1-2**-12),c)
  self.assertEqual(p,np.float32(1-2**-24));self.assertEqual(c,[0,0,0])
 def test_nonfinite_subnormal_and_overflow_error_all_three_counters(self):
  for v in (np.float32(np.nan),np.float32(np.inf),np.float32(-np.inf),np.array([1],dtype='u4').view('f4')[0]):
   c=[0,2,65535];self.assertEqual(int(m.checked(v,c).view('u4')),0);self.assertEqual(c,[1,3,65535])
  for fn,args in ((m.add,(np.finfo('f4').max,np.finfo('f4').max)),(m.mul,(np.finfo('f4').max,2.)),(m.mul,(0.,np.inf))):
   c=[0,0,0];self.assertEqual(fn(*args,c),np.float32(0));self.assertEqual(c,[1,1,1])
 def test_finite_invalid_operands_not_claimed_as_new_checks(self):
  # Existing checked() inspects the result only. Do not invent operand gates.
  c=[0,0,0];self.assertEqual(m.mul(np.array([1],dtype='u4').view('f4')[0],0.,c),np.float32(0));self.assertEqual(c,[0,0,0])
if __name__=='__main__':unittest.main(verbosity=2)
