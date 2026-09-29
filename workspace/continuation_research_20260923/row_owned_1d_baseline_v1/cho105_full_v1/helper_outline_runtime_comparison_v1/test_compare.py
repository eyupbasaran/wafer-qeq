"""Synthetic comparison decisions and bit decoding; no actual runtime audit."""
import copy,unittest
import numpy as np
import compare_saved as c

SPECS=dict(aux_vectors=(54,'u4'),aux_scalars=(24,'u4'),aux_status=(32,'u4'),aux_phase_counts=(48,'u4'),csr_columns=(196,'u2'),aux_time=(6,'u2'),time_words=(6,'u2'))
def cap():return {'final_'+name:np.zeros((5,7,extent),dtype=kind) for name,(extent,kind) in SPECS.items()}
def rows():
 return [dict(arm=name,accepted=True,input_bits_sha256='same',matrix_bits_sha256={'v':'same'},resident_cycles=value,work={'H':51}) for name,value in (('centered',100),('B',110))]
STATIC=dict(saved_max_compute_text_bytes=6300,saved_max_compute_text_fraction=6300/39316,parent_max_compute_low_memory_end=44384,variant_max_compute_low_memory_end=38080)

class Tests(unittest.TestCase):
 def test_bits_all_terminal_except_clocks(self):
  left,right=cap(),cap();right['final_aux_time'][:]=7;right['final_time_words'][:]=8
  result=c.terminal_bits(left,right,SPECS);self.assertTrue(result['all_terminal_nonclock_logical_bits_identical'])
  self.assertTrue(result['final_q_bits']['equal']);self.assertNotIn('aux_time',result['arrays'])
 def test_q_scalar_counter_and_high_CSR_column_mismatches_visible(self):
  for key,index in [('aux_vectors',6),('aux_scalars',23),('aux_status',31),('aux_phase_counts',47),('csr_columns',195)]:
   left,right=cap(),cap();right['final_'+key][0,0,index]=1
   result=c.terminal_bits(left,right,SPECS);self.assertFalse(result['all_terminal_nonclock_logical_bits_identical'])
   self.assertEqual(result['arrays'][key]['unequal_words'],1)
   if key=='aux_vectors':self.assertFalse(result['final_q_bits']['equal'])
 def test_wrong_dtype_or_shape_rejected(self):
  left,right=cap(),cap();right['final_csr_columns']=right['final_csr_columns'].astype('u4')
  with self.assertRaises(ValueError):c.terminal_bits(left,right,SPECS)
 def test_accepted_slowdown_descriptive_and_signed(self):
  values=rows();bits=c.terminal_bits(cap(),cap(),SPECS);out=c.tradeoff(values,bits,STATIC)
  self.assertAlmostEqual(out['descriptive_cycle_ratio_B_over_parent'],1.1);self.assertEqual(out['extra_cycles'],10)
  self.assertEqual(out['compute_text_saved_bytes'],6300);self.assertFalse(out['timing_benchmark_qualified'])
  values[1]['resident_cycles']=90;out=c.tradeoff(values,bits,STATIC);self.assertEqual(out['extra_cycles'],-10)
 def test_nonacceptance_retained_without_cost_ratio(self):
  values=rows();values[1]['accepted']=False;out=c.tradeoff(values,c.terminal_bits(cap(),cap(),SPECS),STATIC)
  self.assertEqual(out['accepted_arms'],1);self.assertIsNone(out['descriptive_cycle_ratio_B_over_parent'])
 def test_work_or_bit_difference_not_silently_equated(self):
  values=rows();values[1]['work']['H']=52;out=c.tradeoff(values,c.terminal_bits(cap(),cap(),SPECS),STATIC)
  self.assertFalse(out['matched_observed_state_and_work'])
  left,right=cap(),cap();right['final_aux_vectors'][0,0,6]=1
  out=c.tradeoff(rows(),c.terminal_bits(left,right,SPECS),STATIC);self.assertFalse(out['matched_observed_state_and_work'])
 def test_inputs_and_denominator_must_match(self):
  values=rows();values[1]['input_bits_sha256']='different'
  with self.assertRaises(ValueError):c.tradeoff(values,c.terminal_bits(cap(),cap(),SPECS),STATIC)
  with self.assertRaises(ValueError):c.tradeoff(rows()[:1],{},STATIC)
 def test_clock_uses_root_unsigned48_without_cross_PE_subtraction(self):
  a=c.helper();clock=np.zeros((5,7,6),dtype='u2');clock[-1,-1]=[10,1,0,20,1,0]
  self.assertEqual(a.clock(clock)['cycles'],10)
  clock[0,0,0]=1
  with self.assertRaises(ValueError):a.clock(clock)
  clock[0,0,0]=0;clock[-1,-1,3:]=0
  with self.assertRaises(ValueError):a.clock(clock)

if __name__=='__main__':unittest.main(verbosity=2)
