import ast,json,re,unittest
import derive as d
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.made=d.outputs()
 def test_exact_candidate_contract(self):
  cm=d.read(d.SOURCE/'candidate-v1/manifest.json');im=d.read(d.SOURCE/'candidate-v1/initializer-manifest.json')
  scope={'need':d.need,'INITIALIZER_SHA':cm['carried_parent_files']['initializer-manifest.json']['sha256']}
  exec(d.source_contract(),scope);scope['verify_sources_contract'](cm,im)
  for n,v in [('abi_version',7),('final_online_eta',1e-6),('rhs_policy','wrong'),('aux_launch_h_outlined',not d.V['outlined'])]:
   bad=dict(cm);bad[n]=v
   with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,im)
 def test_actual_parent_compile_and_component_join(self):
  proof=d.predecessor(d.PRIOR_RECEIPT)
  self.assertTrue(proof['compiler_succeeded']);self.assertTrue(proof['component_qualified'])
  self.assertEqual(proof['job'],d.PRIOR_JOB)
  self.assertEqual(proof['operation_status'],'PASS_COMPILED_CHO105_PAIRED_AUXILIARY')
 def test_wrong_predecessor_rejected(self):
  for r in ('0'*64,'',None):
   with self.assertRaises(ValueError):d.predecessor(r)
 def test_exact_source_paths_status_and_bounds(self):
  s=self.made['control.py'].decode();r=self.made['remote.py'].decode();life=self.made['lifecycle.py'].decode()
  self.assertIn("/cho105_full_v1/"+d.SOURCE.name+"'",s)
  self.assertIn("directory=CANDIDATE/'candidate-v1'",s)
  self.assertIn(d.STATUS,r);self.assertIn(d.SCHEMA,life)
  self.assertIn('compile_seconds=1200',r);self.assertIn('--max-parallelism=2',r);self.assertIn('<=48128',r)
  self.assertIn('resident_static_fit_proven=True',r)
  for name,raw in self.made.items():
   for val in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):self.assertEqual(len(val),64,name)
 def test_bootstrap_matches_variant_and_is_not_runtime(self):
  source,contract=d.bootstrap_source()
  self.assertIn(d.STATUS,source)
  self.assertNotIn('PASS_COMPILED_CHO105_PAIRED_OPERATOR',source)
  compile(source,'stubbed-only-bootstrap','exec')
  self.assertGreater(contract['deadline_epoch'],0)
if __name__=='__main__':unittest.main()
