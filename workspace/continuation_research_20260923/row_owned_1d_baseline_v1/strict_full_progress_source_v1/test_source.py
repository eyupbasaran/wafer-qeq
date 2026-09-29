"""In-memory source regression; no compiler, simulator or numerical trajectories."""
import re,unittest
import derive as d

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.parent,cls.source,cls.extras,_=d.parent_packet();cls.old=cls.source['kernel.csl'];cls.new=d.transform(cls.old)
 def test_exact_recovery_of_every_original_byte(self):self.assertEqual(d.undo(self.new),self.old)
 def test_only_kernel_changes_and_matrix_is_exact(self):
  m,files=d.packet(b'{"passed":true}')
  self.assertEqual([n for n in self.source if files['source/'+n]!=self.source[n]],['kernel.csl'])
  for n in ('initializer-manifest.json','matrix-arrays.npz'):self.assertEqual(files[n],self.extras[n])
  self.assertEqual(m['abi'],self.parent['abi']);self.assertEqual(m['abi_version'],5)
 def test_printer_exact_proven_body_with_only_names_prefix_changed(self):
  old,new=d.helper()
  self.assertEqual(new.replace('QFP-BEGIN','QTR-BEGIN').replace('QFP-END','QTR-END').replace('qfp_print','qtr_print').replace('qfp_root','qtr_root').replace('"QFP R "','"QTR R "'),old)
  self.assertEqual(new.count('if (IS_ROOT)'),1);self.assertNotIn('@zeros',new)
 def test_no_new_mutable_array_or_export(self):
  old,new=self.old.decode(),self.new.decode()
  for pattern in (r'(?m)^var .*$',r'@export_symbol\([^\n]+',r'(?m)^param .*$',r'(?m)^const PILOT_[^\n]+'):
   self.assertEqual(re.findall(pattern,old),re.findall(pattern,new))
  self.assertIn('PILOT_ONLINE_TOL: f32 = 5.0e-7;',new)
 def test_existing_branch_priority_and_no_new_fp_expression(self):
  text=self.new.decode()
  self.assertIn('if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { qfp_root(5, @as(u16, pilot_status[9] * 4 + 1)); pilot_finish(1); return true; }',text)
  self.assertLess(text.index('pilot_status[9] * 4 + 1'),text.index('pilot_status[9] * 4 + 3'))
  self.assertLess(text.index('pilot_status[9] * 4 + 3'),text.index('pilot_status[9] * 4 + 2'))
  self.assertIn('qfp_root(6, @as(u16, pilot_scalars[4] & 0xffff));',text)
  self.assertIn('qfp_root(7, @as(u16, pilot_scalars[4] >> 16));',text)
 def test_markers_after_counts_and_pre_unblock_honesty(self):
  text=self.new.decode()
  self.assertIn('pilot_status[5] += 1;\n            qfp_root(4,',text)
  self.assertIn('pilot_clock_at(3);\n        qfp_root(9, @as(u16, pilot_status[6]));\n        sys_mod.unblock_cmd_stream();',text)
  self.assertIn('qfp_root(2, @as(u16, pilot_status[3] * 2 + mode));\n    start_operator();',text)
  self.assertLess(text.index('if (input_bits[j] != expected)'),text.index('qfp_root(3,'))
 def test_explicit_log_bound_and_u16_encodings(self):
  self.assertEqual(1+2*400+200+3*200+2,d.MAX_MARKERS)
  self.assertLess(2*400+1,65536);self.assertLess(4*200+3,65536)
  for word in (0,0x350637bd,0x7f7fffff,0x80000000):self.assertEqual((word&65535)|((word>>16)<<16),word)
 def test_modified_parent_anchor_fails_closed(self):
  with self.assertRaises(ValueError):d.transform(self.old.replace(b'    pilot_status[6] = reason;',b'    pilot_status[6] = 9;'))
if __name__=='__main__':unittest.main(verbosity=2)
