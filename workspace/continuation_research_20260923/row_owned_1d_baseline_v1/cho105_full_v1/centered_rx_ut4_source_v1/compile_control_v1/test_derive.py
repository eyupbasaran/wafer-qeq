"""Actual preserved candidate/parent and in-memory compiler-contract tests."""
import json,unittest
import derive as d
class Adapter(unittest.TestCase):
 def test_actual_candidate_and_all_source_contracts(self):
  cm=d.candidate();made=d.outputs();im=d.read(d.SOURCE/'candidate-v1/initializer-manifest.json')
  for name in ('control.py','remote.py'):
   s=made[name].decode();import ast
   node=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources_contract')
   scope=dict(need=d.need,INITIALIZER_SHA=d.ident((d.SOURCE/'candidate-v1/initializer-manifest.json').read_bytes())['sha256'])
   exec(compile(ast.get_source_segment(s,node),name+':contract','exec'),scope)
   scope['verify_sources_contract'](cm,im)
   broken=dict(cm,microthread_correction=dict(cm['microthread_correction'],RX_microthread=2))
   with self.assertRaises(ValueError):scope['verify_sources_contract'](broken,im)
   wrong=dict(cm,schema='wrong')
   with self.assertRaises(ValueError):scope['verify_sources_contract'](wrong,im)
 def test_parent_receipt_and_ack_replayed(self):
  p=d.predecessor(d.PRIOR_RECEIPT)
  self.assertTrue(p['known_terminated'] and p['exact_ACK_verified'] and p['compiler_succeeded'])
  self.assertEqual(p['operation_status'],d.OLD_STATUS)
  with self.assertRaises(ValueError):d.predecessor('0'*64)
 def test_fixed_compiler_and_fresh_names(self):
  made=d.outputs();s=made['remote.py'].decode();life=made['lifecycle.py'].decode()
  self.assertIn(d.JOB,s);self.assertIn(d.NAMESPACE,s);self.assertIn(d.STATUS,s)
  self.assertNotEqual(d.JOB,d.PRIOR_JOB);self.assertNotEqual(d.NAMESPACE,d.PRIOR_NAMESPACE)
  self.assertIn('600',s);self.assertIn('48128',s)
  self.assertIn('derive.bootstrap_source()',life)
  self.assertIn(d.SCHEMA,life)
  self.assertEqual(made['collector.py'],(d.PARENT/'collector.py').read_bytes())
  self.assertEqual(made['elf_initializers.py'],(d.PARENT/'elf_initializers.py').read_bytes())
if __name__=='__main__':unittest.main()
