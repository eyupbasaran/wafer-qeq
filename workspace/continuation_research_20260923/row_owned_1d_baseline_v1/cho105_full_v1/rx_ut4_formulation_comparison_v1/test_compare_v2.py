import copy,hashlib,unittest
from pathlib import Path
import compare_saved as parent
import compare_saved_v2 as v2

class Tests(unittest.TestCase):
 def test_live_source_join_without_final_results(self):
  m=v2.implementation();a=m.helper();rd=a.Reader();r=m.source_join(a,rd);rd.finish()
  self.assertEqual(r['root_coordinate'],[6,4]);self.assertEqual(set(r['arms']),{'projected','centered'})
  files=[str(p).replace('\\','/') for p in rd.files]
  self.assertTrue(any('/centered_rx_ut4_source_v1/runtime_v2/source-binding.json' in p for p in files))
  self.assertFalse(any('/centered_rx_ut4_source_v1/runtime_v1/' in p for p in files))
  self.assertFalse(any('/native-final-audit-' in p for p in files))
 def test_only_centered_evidence_identity_changes(self):
  before=parent.helper();after=v2.implementation().helper()
  self.assertEqual(before.ARMS['projected'],after.ARMS['projected'])
  wanted=dict(before.ARMS['centered'],**v2.CENTERED_PATHS)
  self.assertEqual(wanted,after.ARMS['centered']);self.assertEqual(before.PARENTS,after.PARENTS)
  self.assertEqual(v2.implementation().BINDINGS['projected'],parent.BINDINGS['projected'])
 def test_live_correction_inventory_and_unchanged_scientific_helpers(self):
  m=v2.implementation();a=m.helper();rd=a.Reader();base=m.CHO/'centered_rx_ut4_source_v1'
  old=rd.json(base/'runtime_v1/source-binding.json',parent.BINDINGS['centered'])
  new=rd.json(base/'runtime_v2/source-binding.json',v2.CENTERED_BINDING)
  changed=[k for k in old['sources'] if old['sources'][k]!=new['sources'][k]]
  self.assertEqual(changed,['prepare_outer.py','finalize_outer.py','validate_actual.py'])
  for k in ['contract.py','driver.py','check_session.py','compare_parent.py','finalize.py']:
   self.assertEqual(old['sources'][k],new['sources'][k]);rd.read(base/'runtime_v2'/k,new['sources'][k])
  rd.finish()
 def test_parent_path_and_scientific_functions_preserved(self):
  raw=v2.PARENT.read_bytes();text=v2.adapted_source(raw)
  self.assertIn("old/'runtime_control_v1/runtime-v1/retrieved'",text)
  self.assertNotIn("base/'runtime_v1",text);self.assertNotIn("base/'runtime_control_v1",text)
  before=raw.decode();start='def comparison(rows):';end='def compare(projected_sha,centered_sha,output):'
  self.assertEqual(before.split(start)[1].split(end)[0],text.split(start)[1].split(end)[0])
  with self.assertRaises(ValueError):v2.adapted_source(raw+b'\n')
 def test_failed_or_unaccepted_arm_has_no_ratio(self):
  m=v2.implementation();rows=[dict(arm=n,accepted=True,input_bits_sha256='same',matrix_bits_sha256='same',resident_cycles=100+i,
    work={'counts_are_actual_terminal_census':True},parent_nonclock_parity={'all_nonclock_parent_words_equal':True}) for i,n in enumerate(m.CONFIG)]
  self.assertEqual(m.comparison(rows),parent.comparison(rows))
  for bad in ({'evidence_join_failed':True},{'accepted':False}):
   q=copy.deepcopy(rows);q[1].update(bad);self.assertEqual(m.comparison(q)['ratios'],[])
 def test_actual_final_hashes_still_required(self):
  with self.assertRaises(ValueError):v2.compare(None,'x',v2.HERE/'never-created-v2.json')

if __name__=='__main__':unittest.main()
