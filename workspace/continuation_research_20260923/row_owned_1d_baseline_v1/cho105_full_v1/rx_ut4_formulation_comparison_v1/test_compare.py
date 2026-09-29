import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import compare_saved as c
class Tests(unittest.TestCase):
 def test_actual_frozen_source_only_no_runtime_results(self):
  a=c.helper();rd=a.Reader();r=c.source_join(a,rd);rd.finish()
  self.assertEqual(set(r['arms']),{'projected','centered'});self.assertEqual(r['root_coordinate'],[6,4])
  self.assertTrue(all(x['exact_resource_only_delta'] for x in r['arms'].values()))
  self.assertFalse(any('/native-final-audit-' in p.replace('\\','/') for p in rd.files))
 def rows(self):
  return [dict(arm=n,accepted=True,input_bits_sha256='same',matrix_bits_sha256={'v':'same'},resident_cycles=100 if n=='projected' else 150,
    work={'counts_are_actual_terminal_census':True},parent_nonclock_parity={'all_nonclock_parent_words_equal':True}) for n in c.CONFIG]
 def test_comparison_requires_two_accepted_matching_arms(self):
  rows=self.rows();r=c.comparison(rows);self.assertEqual(r['ratios'][0]['cycle_ratio'],1.5);self.assertFalse(r['statistical_speedup_established'])
  for key in ('accepted','evidence_join_failed'):
   q=copy.deepcopy(rows);q[1][key]=False if key=='accepted' else True;r=c.comparison(q);self.assertEqual(r['ratios'],[]);self.assertIsNone(r['fastest_accepted_arm'])
  q=copy.deepcopy(rows);q[0]['input_bits_sha256']='wrong'
  with self.assertRaises(ValueError):c.comparison(q)
 def test_compute_footprint_separates_sdk_image(self):
  owners=[dict(owner=i,file=str(i),sha256=str(i),bytes=100) for i in range(35)]
  images=[dict(file=str(i),sha256=str(i),bytes=100,allocated_low_sections=[dict(name='.text',bytes=1000+i)],low_memory_end=2000+i) for i in range(35)]
  images.append(dict(file='sdk',low_memory_end=35952,allocated_low_sections=[dict(name='.text',bytes=30000)]))
  memory=dict(images=images,max_low_memory_end=35952);r=c.footprint(memory,dict(images=owners))
  self.assertEqual(r['max_compute_text_bytes'],1034);self.assertEqual(r['max_compute_low_memory_end'],2034);self.assertEqual(r['all_stored_images_max_low_memory_end'],35952)
  with self.assertRaises(ValueError):c.footprint(memory,dict(images=owners[:-1]))
 def test_existing_count_helper_zero_payload_validation_distinction(self):
  a=c.helper();s=np.zeros(24,dtype='u4');K=49;C=4;H=K+C;S=5*K+12*C+5
  for i,v in {0:1,1:0,2:101,3:H,4:H,5:K,6:1,7:0,8:S,9:C,10:C-1,11:K,12:C,18:S,23:6}.items():s[i]=v
  cap=dict(final_pilot_status=np.tile(s,(5,7,1)),final_operator_lifecycle=np.tile(np.array([H,H,H,0],dtype='u4'),(5,7,1)))
  r=a.projected_work(cap,dict(updates=K,checkpoints=C,H_products=H,pilot_SUMs=S))
  self.assertEqual(r['executed_mathematical_SUM_values'],240);self.assertEqual(r['solver_validation_only_ADD_calls'],58)
 def test_nonclock_parity_is_separate_from_acceptance(self):
  a=c.helper();rd=a.Reader();path=c.CHO/'rx_ut4_runtime_tools_v1/compare_parent.py'
  m=a.module(rd,path,c.PARITY_SHA,'toy_parity');x={'final_aux_time':np.zeros(6,dtype='u2'),'final_time_words':np.zeros(6,dtype='u2'),'final_q':np.array([1],dtype='u4')}
  y={k:v.copy() for k,v in x.items()};y['final_aux_time'][0]=1;self.assertTrue(m.compare_arrays(x,y)['all_nonclock_parent_words_equal'])
  y['final_q'][0]=2;self.assertFalse(m.compare_arrays(x,y)['all_nonclock_parent_words_equal'])
  rows=self.rows();rows[1]['parent_nonclock_parity']['all_nonclock_parent_words_equal']=False
  self.assertEqual(c.comparison(rows)['status'],'PASS_DESCRIPTIVE_CORRECTED_NATIVE_PAIR')
 def test_no_placeholder_final_sha(self):
  with self.assertRaises(ValueError):c.compare(None,'x',c.HERE/'never-created.json')
if __name__=='__main__':unittest.main()
