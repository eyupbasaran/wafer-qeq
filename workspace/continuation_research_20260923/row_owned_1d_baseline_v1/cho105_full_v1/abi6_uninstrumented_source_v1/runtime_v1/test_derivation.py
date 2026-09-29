"""Source and synthetic terminal checks; no prepared native operation."""
import ast,copy,hashlib,sys,types,unittest
from pathlib import Path
from unittest import mock
import numpy as np
import derive as d
import audit,contract as c,prepare_outer as p,finalize_outer as f
import test_runtime as toy
class Tests(unittest.TestCase):
 def test_every_generated_source_authenticates(self):
  out=d.outputs()
  for n,b in out.items():self.assertEqual((d.HERE/n).read_bytes(),b,n)
  parent=d.original('audit.py').decode();child=out['audit.py'].decode()
  # Same terminal arithmetic, online rule, FP64 independent endpoint and counts.
  for name in ('audit_terminal','clock','helpers'):
   self.assertEqual(d.function(parent,name),d.function(child,name))
  old=d.function(parent,'status_audit').replace('Resident initializer prefix ','Complete resident initializer ')
  self.assertEqual(old,d.function(child,'status_audit'))
  self.assertEqual(hashlib.sha256(out['audit.py']).hexdigest(),c.AUDITOR_SHA)
 def test_full_CSR_tail_mutation_rejected_and_raw_flags_separate(self):
  fixture,capture,problem,provenance=toy.inputs_and_capture()
  self.assertEqual(c.TERMINAL['csr_values'][0],196)
  self.assertEqual(c.TERMINAL['csr_columns'][0],196)
  self.assertEqual(c.D2H_WIRE_BYTES,134680)
  terminal,proof=c.check_capture(capture,fixture)
  self.assertTrue(proof['complete_runtime_matrix_persistence_verified'])
  for n in c.PREFIX[:2]:
   bad=copy.deepcopy(capture);bad['final_'+n][-1,-1,195]^=1
   with self.assertRaisesRegex(ValueError,'Final full CSR'):c.check_capture(bad,fixture)
   bad=copy.deepcopy(capture);bad['initial_'+n][-1,-1,195]^=1
   with self.assertRaisesRegex(ValueError,'Initial full CSR'):c.check_capture(bad,fixture)
 def test_real_input_setup_does_not_run_solver(self):
  problem=audit.load_problem()
  self.assertEqual(problem['prefix']['csr_values'].shape,(35,196))
  self.assertEqual(problem['prefix']['csr_columns'].shape,(35,196))
  self.assertEqual(problem['h64'].shape,(105,105));self.assertFalse(problem['cpu_trace_loaded'])
  audit.authenticate_sources(d.HERE.parent/'candidate-v1/source')
 def test_generated_sources_depth_and_five_parameter_checks(self):
  out=p.sources('a'*64,30000,{},1200)
  remote=out['remote_once.py'].decode();launch=out['launch_once.py'].decode()
  self.assertIn("elf.inspect_build(ROOT/'build', PARAMS, fabric_width=14, offset_x=4, offset_y=1)",remote)
  self.assertIn("elf.recheck(ROOT/'build', memory, PARAMS)",remote)
  self.assertIn("'max_row_group_nnz': 196",remote)
  self.assertIn('WORKSPACE=HERE.parents[4]',launch)
  self.assertIn("COMPILE=HERE.parent/'compile_control_v1'",launch)
  self.assertIn("CANDIDATE=HERE.parent/'candidate-v1'",launch)
  self.assertIn('TRANSPORT = HERE.parents[4] /',out['acknowledge_once.py'].decode())
  self.assertIn("parents[3]/'strict_full_progress_compile_v1/collector.py'",out['collector.py'].decode())
  self.assertIn(p.SCHEMA,out['lifecycle.py'].decode())
  self.assertIn('os.getuid() == 1000',remote);self.assertNotIn('os.getuid() == 35',remote)
  for n,b in out.items():compile(b,n,'exec')
 def test_no_progress_admission_or_fixed_expected_counts(self):
  text=(d.HERE/'finalize_outer.py').read_text()
  self.assertIn('progress_instrumented=False',text);self.assertIn('QFP_progress_required=False',text)
  self.assertNotIn('actual_progress_root=',text);self.assertNotIn('qfp_lines',text)
  for s in ('updates==49','updates==52','H_products==53','H_products==57'):self.assertNotIn(s,text)
  bad=dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',native_execution_proven=False,
   exact_compile_and_runtime_custody_join_pending=True,terminal_outcome='FAIL_INDEPENDENT_ENDPOINT_GATES',
   numerical={},native_endpoint_candidate_pending_custody=False)
  status,accepted=f.classify(bad);self.assertFalse(accepted);self.assertIn('NOT_ACCEPTED',status)
  with self.assertRaises(ValueError):p.compile_gate('not-a-receipt')
if __name__=='__main__':unittest.main(verbosity=2)
