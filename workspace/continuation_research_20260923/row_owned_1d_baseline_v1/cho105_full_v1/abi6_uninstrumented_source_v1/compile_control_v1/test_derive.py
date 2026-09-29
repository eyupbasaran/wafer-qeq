import ast,re,unittest
import derive as d
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.made=d.outputs()
 def test_exact_actual_source_and_contract(self):
  cm=d.read(d.SOURCE/'candidate-v1/manifest.json');im=d.read(d.SOURCE/'candidate-v1/initializer-manifest.json')
  s=self.made['control.py'].decode();node=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources_contract')
  scope={'need':d.need,'INITIALIZER_SHA':cm['initializer_manifest']['sha256']}
  exec(ast.get_source_segment(s,node),scope);scope['verify_sources_contract'](cm,im)
  for n,v in [('QFP_progress_enabled',True),('abi_version',5),('online_relative_residual',1e-6)]:
   bad=dict(cm);bad[n]=v
   with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,im)
 def test_actual_acknowledged_parent_compile(self):
  proof=d.predecessor(d.PRIOR_RECEIPT)
  self.assertTrue(proof['source_compile_ancestry']);self.assertTrue(proof['compiler_succeeded'])
  self.assertEqual(proof['job'],d.PRIOR_JOB)
 def test_wrong_parent_receipt(self):
  for r in ('0'*64,'',None):
   with self.assertRaises(ValueError):d.predecessor(r)
 def test_bootstrap_status_scope_and_all_hashes(self):
  s,c=d.bootstrap_source();self.assertIn(d.STATUS,s);self.assertNotIn(d.OLD_STATUS,s)
  for name,raw in self.made.items():
   for val in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):self.assertEqual(len(val),64,name)
  r=self.made['remote.py'].decode()
  node=next(n for n in ast.parse(r).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='BOUNDS')
  self.assertEqual(ast.literal_eval(node.value)['compile_seconds'],600)
  self.assertIn('--max-parallelism=2',r)
  self.assertIn('<=48128',r);self.assertIn('resident_static_fit_proven=True',r)
 def test_lifecycle_source_and_local_package_source(self):
  self.assertIn(d.SCHEMA.encode(),self.made['lifecycle.py'])
  self.assertIn(b"directory=CANDIDATE/'candidate-v1'",self.made['control.py'])
  self.assertIn(b'Exact carried artifact',self.made['control.py'])
  self.assertNotIn(b'QFP_progress_enabled',self.made['lifecycle.py'])
if __name__=='__main__':unittest.main()
