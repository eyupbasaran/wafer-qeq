"""Deferred freezer admission tests, no candidate generation."""
import json,unittest
from unittest import mock
import derive as d
class Tests(unittest.TestCase):
 def test_preview_explicit_hash_required(self):
  for v in d.VARIANTS:
   with self.assertRaises(ValueError):d.candidate_contents(v,'0'*64)
 def test_prepared_contents_preserve_centered_inputs_and_closed_source(self):
  # The bounded freezer-test result is its own future admission artifact.
  real=d.read
  def reading(p):
   return b'prospective freezer-test fixture' if str(p).endswith('freezer-tests-v1/result.json') else real(p)
  for v,settings in d.VARIANTS.items():
   preview=d.CHO/settings['directory']/'review-v1/manifest.json';pin=d.identity(real(preview))['sha256']
   with mock.patch.object(d,'read',side_effect=reading):meta,files,carried=d.candidate_contents(v,pin)
   self.assertEqual(len(files),39);self.assertEqual(len(carried),4)
   self.assertEqual(meta['immediate_parent_candidate']['manifest_sha256'],d.PARENT_SHA)
   self.assertEqual(meta['rhs_policy'],'centered first-projection cached chi')
   self.assertEqual(meta['outlined_scalar_helpers'],list(settings['functions']))
   self.assertFalse(meta['native_qualified']);self.assertEqual(meta['maximum_compute_text_saving_target_bytes'],6144)
   self.assertFalse((d.CHO/settings['directory']/'candidate-v1').exists())
if __name__=='__main__':unittest.main(verbosity=2)
