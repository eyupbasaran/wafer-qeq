"""Tiny pure static-accounting regressions; no actual result evaluation."""
import unittest
import evaluate as e

def rows(new=33172):
 return [dict(owner=i,parent_text_bytes=39316,variant_text_bytes=new,parent_low_memory_end=44384,variant_low_memory_end=38240) for i in range(35)]

class Tests(unittest.TestCase):
 def test_fixed6144_boundary(self):
  exact=e.classify(rows());self.assertTrue(exact['preset_static_target_met']);self.assertEqual(exact['saved_max_compute_text_bytes'],6144)
  self.assertFalse(e.classify(rows(33173))['preset_static_target_met'])
 def test_growing_text_is_failure_not_unsigned_saving(self):
  result=e.classify(rows(40000));self.assertFalse(result['preset_static_target_met']);self.assertEqual(result['saved_max_compute_text_bytes'],-684)
 def test_maximum_not_mean_and_complete_owner_denominator(self):
  values=rows(30000);values[-1]['variant_text_bytes']=39316
  self.assertFalse(e.classify(values)['preset_static_target_met'])
  for bad in (values[:-1],values[:-1]+[dict(values[0])]):
   with self.assertRaises(ValueError):e.classify(bad)
 def test_wrong_common_parent_rejected(self):
  with self.assertRaises(ValueError):e.classify([dict(x,parent_text_bytes=39264) for x in rows()])
 def test_only_named_qualifiers(self):
  parent=b'fn checked(a) { return a; }\nfn fp_add(a,b) { return a+b; }\nfn fp_mul(a,b) { return a*b; }'
  a=parent.replace(b'fn checked(',b'noinline fn checked(')
  b=parent.replace(b'fn fp_add(',b'noinline fn fp_add(').replace(b'fn fp_mul(',b'noinline fn fp_mul(')
  e.source_difference(parent,a,('checked',));e.source_difference(parent,b,('fp_add','fp_mul'))
  for altered in (a+b' ',a.replace(b'return a;',b'return 0;'),b):
   with self.assertRaises(ValueError):e.source_difference(parent,altered,('checked',))
 def test_compiler_command_normalization_only_output(self):
  a=['cslc','--arch=wse3','-o','old','--max-parallelism=2'];b=['cslc','--arch=wse3','-o','new','--max-parallelism=2']
  self.assertEqual(e.normalize_command(a),e.normalize_command(b))
  self.assertNotEqual(e.normalize_command(a),e.normalize_command(b[:-1]+['--max-parallelism=3']))
  with self.assertRaises(ValueError):e.normalize_command(['cslc'])
 def test_symbol_presence_and_size_changes_explicit(self):
  changes=e.symbol_changes({'x':dict(bytes=100),'same':dict(bytes=2)},{'y':dict(bytes=90),'same':dict(bytes=2)})
  self.assertEqual(set(changes),{'x','y'});self.assertIsNone(changes['x']['variant']);self.assertIsNone(changes['y']['parent'])

if __name__=='__main__':unittest.main(verbosity=2)
