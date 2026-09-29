"""Two real candidate/source imports and in-memory transport mocks; no SDK."""
import ast,contextlib,importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import numpy as np
import derive as d
import rebind_support as rb
import compare_parent as cp
PINS={'abi6':'8a42af6e29c26b6193190cfd0f44c59277350d9bbe6eef6ee82b7450e6ea0cf6',
 'centered':'a363060c968d9e484282c9f0ede0efe1c72349bc6d8b33e3f45836c6ad702df3'}
@contextlib.contextmanager
def imported(arm):
 made=d.outputs(arm,PINS[arm]);parent=d.CHO/d.CONFIG[arm]['new']
 with tempfile.TemporaryDirectory(prefix='runtime_source_test_',dir=parent) as tmp:
  root=Path(tmp)
  for n,b in made.items():(root/n).write_bytes(b)
  oldpath=list(sys.path);oldmodules=dict(sys.modules);sys.path.insert(0,str(root))
  names=('contract','driver','prepare_fixture','check_session','finalize','prepare_outer','finalize_outer','detached','lifecycle','collector','rebind_support','compare_parent')
  for n in names:sys.modules.pop(n,None)
  try:
   import prepare_outer as p
   import finalize_outer as f
   yield root,made,p,f
  finally:
   sys.path[:]=oldpath
   for n in names:
    if n in oldmodules:sys.modules[n]=oldmodules[n]
    else:sys.modules.pop(n,None)
class Tests(unittest.TestCase):
 def test_all_source_bindings_and_same_sdk_body(self):
  for arm in PINS:
   made=d.outputs(arm,PINS[arm]);v=d.CONFIG[arm]
   self.assertIn(v['candidate'],made['contract.py'].decode());self.assertIn(v['schema'],made['driver.py'].decode())
   self.assertIn(v['compile_status'],made['driver.py'].decode())
   self.assertEqual(d.function(made['driver.py'].decode(),'run_session'),d.function(d.original(v,'driver.py').decode(),'run_session'))
   self.assertEqual(made['check_session.py'],d.original(v,'check_session.py'))
   self.assertEqual(made['finalize.py'],d.original(v,'finalize.py'))
 def test_actual_nested_imports_and_generated_transport_contracts(self):
  for arm in PINS:
   with self.subTest(arm=arm),imported(arm) as (root,made,p,f):
    self.assertEqual(p.ROOT,d.CHO.parents[2]);self.assertEqual(p.c.CANDIDATE_SHA,d.CONFIG[arm]['candidate'])
    self.assertEqual(len(p.c.PLAN),27 if arm=='abi6' else 32)
    self.assertEqual(p.bounds(1200)['outer_seconds'],1440)
    with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
     controls=p.sources('0'*64,44000,{'synthetic_source_test_only':True},1200)
    modules={}
    with tempfile.TemporaryDirectory(prefix='control_source_test_',dir=root.parent) as ctr:
     ctr=Path(ctr)
     for n,b in controls.items():(ctr/n).write_bytes(b)
     for n in ('launch_once.py','remote_once.py'):
      m=types.ModuleType(n);m.__file__=str(ctr/n);exec(compile(controls[n],m.__file__,'exec'),m.__dict__);modules[n]=m
    launch,remote=(modules[n] for n in ('launch_once.py','remote_once.py'))
    self.assertEqual(launch.TRANSPORT_CONTRACT,remote.DETACHED_CONTRACT)
    self.assertIn('simulator_fatal',controls['process_support.py'].decode())
    self.assertIn('final_simlog_scan',controls['process_support.py'].decode())
    self.assertIn('os.getuid() == 1000',controls['remote_once.py'].decode())
    self.assertEqual(launch.WORKSPACE,p.ROOT)
    self.assertIn(d.CONFIG[arm]['new'],str(launch.COMPILE));self.assertIn(d.CONFIG[arm]['new'],str(launch.CANDIDATE))
    # Existing ABI6 PARAMS already has5 exact keys; paired uses explicit5-key calls.
    if arm=='abi6':self.assertEqual(set(remote.PARAMS),{'nrows','ncols','pcols','prows','max_row_group_nnz'})
    else:self.assertEqual(controls['remote_once.py'].decode().count("{'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'}"),2)
 def test_fatal_absent_is_strict_and_not_old_result(self):
  r=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,
   timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,descendants_after_leader_exit=False)
  for arm in PINS:
   with imported(arm) as (_,_,_,f):
    with self.assertRaises(ValueError):f.clean_runtime(r)
    f.clean_runtime(r|{'simulator_fatal':None})
    with self.assertRaises(ValueError):f.clean_runtime(r|{'simulator_fatal':{'line':'@9 FATAL: test'}})
 def test_comparison_excludes_only_two_clocks(self):
  a={'final_pilot_time':np.zeros(6,dtype='u2'),'final_time_words':np.zeros(6,dtype='u2'),'final_q':np.arange(3,dtype='u4')}
  b={n:v.copy() for n,v in a.items()};b['final_pilot_time'][0]=7
  self.assertTrue(cp.compare_arrays(a,b)['all_nonclock_parent_words_equal'])
  b['final_q'][0]=9;r=cp.compare_arrays(a,b);self.assertFalse(r['all_nonclock_parent_words_equal']);self.assertEqual(r['different_arrays'],['final_q']);self.assertFalse(r['endpoint_acceptance_substituted'])
  with self.assertRaises(ValueError):cp.compare_arrays(a,{n:v for n,v in b.items() if n!='final_q'})
 def test_reviewed_fatal_transform_exact_original_and_with_host_helper(self):
  parent=rb.FATAL.parent/'packing_tax_runtime_control_v2/process_support.py';raw=parent.read_bytes()
  self.assertEqual(d.identity(rb.add_fatal(raw))['sha256'],rb.OUTPUT_SHA)
  with self.assertRaises(ValueError):rb.add_fatal(rb.add_fatal(raw))
 def test_compile_gate_not_parent_receipt_or_missing_artifact(self):
  for arm in PINS:
   with imported(arm) as (_,_,p,_):
    with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')):
     with self.assertRaises((ValueError,FileNotFoundError)):p.compile_gate('0'*64)
if __name__=='__main__':unittest.main()
