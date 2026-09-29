"""Pure packet/identity freezer tests; no complete candidate written."""
import unittest
import derive as d
import freeze_reviewed as f
class Freeze(unittest.TestCase):
 def test_both_complete_packets(self):
  for v,sha in f.REVIEWS.items():
   result,files=f.packet(v,sha);meta,old,new,carried=d.collect(v)
   self.assertEqual(len([n for n in files if n.startswith('source/')]),39)
   self.assertEqual(set(files),{'source/'+n for n in new}|d.ARTIFACTS|{'changes.diff'})
   self.assertEqual(result['schema'],d.VARIANTS[v]['schema'])
   self.assertEqual(result['immediate_parent_candidate']['manifest_sha256'],d.VARIANTS[v]['manifest'])
   self.assertEqual(result['abi'],meta['abi'])
   for n,b in carried.items():self.assertEqual(files[n],b)
   for n,b in old.items():
    if n!='kernel.csl':self.assertEqual(files['source/'+n],b)
   self.assertFalse(result['candidate_compiled']);self.assertFalse(result['native_qualified'])
 def test_explicit_review_required(self):
  for v in f.REVIEWS:
   with self.assertRaises(ValueError):f.packet(v,'0'*64)
 def test_policy_and_clocks_metadata_preserved(self):
  for v in f.REVIEWS:
   result,_=f.packet(v,f.REVIEWS[v]);meta,*_=d.collect(v)
   for n in ('abi_version','arithmetic','rhs_policy','period','online_relative_residual','offline_relative_residual','offline_charge_max','neutrality','final_online_eta','final_neutrality','max_updates_per_RHS','max_correction_rounds','max_H_traversals','QFP_progress_enabled'):
    if n in meta:self.assertEqual(result[n],meta[n])
   self.assertEqual(result['microthread_correction']['runtime_storage_added_bytes'],0)
if __name__=='__main__':unittest.main()
