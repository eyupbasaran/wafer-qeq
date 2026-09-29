"""Source and actual ancestry checks; no processes, compiler or SDK."""
import ast,json,re,unittest
import derive as d
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.made=d.outputs()
 def test_exact_source_contract_and_fixed_two_hypotheses(self):
  cm=d.read(d.SOURCE/'candidate-v1/manifest.json');im=d.read(d.SOURCE/'candidate-v1/initializer-manifest.json')
  scope={'need':d.need,'INITIALIZER_SHA':cm['carried_parent_files']['initializer-manifest.json']['sha256']}
  exec(d.source_contract(),scope);scope['verify_sources_contract'](cm,im)
  for name,value in [('abi_version',7),('final_online_eta',1e-6),('rhs_policy','wrong'),('outlined_scalar_helpers',[]),('maximum_compute_text_saving_target_bytes',1)]:
   bad=dict(cm);bad[name]=value
   with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,im)
 def test_actual_centered_compile_join(self):
  proof=d.predecessor(d.PRIOR_RECEIPT)
  self.assertTrue(proof['compiler_succeeded']);self.assertTrue(proof['component_qualified'])
  self.assertEqual(proof['operation_status'],d.PRIOR_STATUS);self.assertEqual(proof['job'],d.PRIOR_JOB)
 def test_wrong_predecessor_rejected(self):
  for receipt in ('0'*64,'',None):
   with self.assertRaises(ValueError):d.predecessor(receipt)
 def test_exact_paths_status_and_600_second_bound(self):
  control=self.made['control.py'].decode();remote=self.made['remote.py'].decode();life=self.made['lifecycle.py'].decode()
  self.assertIn("/cho105_full_v1/"+d.SOURCE.name+"'",control);self.assertIn("directory=CANDIDATE/'candidate-v1'",control)
  self.assertIn(d.STATUS,remote);self.assertIn(d.SCHEMA,life)
  for key,value in d.BOUNDS.items():self.assertIn(key+'='+str(value),remote)
  self.assertIn("'outer_seconds': 840",remote);self.assertIn('time.time()+840+180',life)
  self.assertIn('--max-parallelism=2',remote);self.assertIn('<=48128',remote);self.assertIn('resident_static_fit_proven=True',remote)
  for name,raw in self.made.items():
   for value in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):self.assertEqual(len(value),64,name)
 def test_bootstrap_retains_guard_and_matches_bounds(self):
  raw,contract=d.bootstrap_source()
  self.assertEqual(contract['outer_seconds'],840);self.assertEqual(contract['publication_margin_seconds'],180)
  self.assertEqual(contract['deadline_epoch'],1790190000)
  self.assertIn('child.wait(timeout=840)',raw);self.assertIn(d.STATUS,raw)
  self.assertNotIn('child.wait(timeout=1440)',raw);self.assertFalse(contract['arm_shutdown']);self.assertFalse(contract['automatic_retry'])
  compile(raw,'bootstrap-review-only','exec')
 def test_same_parent_source_difference_is_only_fixed_qualifiers(self):
  raw=(d.SOURCE/'candidate-v1/source/kernel.csl').read_bytes()
  parent=(d.CHO/'centered_auxiliary_source_v1/candidate-v1/source/kernel.csl').read_bytes()
  for name in d.V['functions']:raw=raw.replace(('noinline fn '+name+'(').encode(),('fn '+name+'(').encode(),1)
  self.assertEqual(raw,parent)
  self.assertEqual(d.ident((d.SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256'],d.CANDIDATE_SHA)
if __name__=='__main__':unittest.main(verbosity=2)

