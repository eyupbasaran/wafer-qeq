"""Tiny preflight/capture/resource failures, without any child process."""
from pathlib import Path
import argparse,io,json,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import screen as s
import solver_core as core

class Tests(unittest.TestCase):
    def args(self):return SimpleNamespace(output=OUT/self._testMethodName,preparation=OUT/'unread.json',preparation_sha256='a'*64)
    def test_preparation_failure_saved_without_invented_budget(self):
        a=self.args()
        with patch.object(s,'load_preparation',side_effect=ValueError('synthetic custody hash failure')),patch.object(s.subprocess,'run') as run:
            self.assertEqual(s.run_batch(a),2)
        run.assert_not_called();r=json.loads((a.output/'batch.json').read_bytes())
        self.assertEqual(r['status'],'FAIL_BATCH_PREFLIGHT');self.assertEqual(r['cases'],[])
        self.assertIsNone(r['shared_budget']);self.assertIsNone(r['unrun_case_ids']);self.assertIn('custody hash failure',r['traceback'])
    def test_bad_partition_budget_saved_before_child(self):
        a=self.args()
        with patch.object(s,'load_preparation',return_value=(dict(partition_case_wall_seconds=900.),{},None,None)),patch.object(s.subprocess,'run') as run:
            self.assertEqual(s.run_batch(a),2)
        run.assert_not_called();self.assertEqual(json.loads((a.output/'batch.json').read_bytes())['status'],'FAIL_BATCH_PREFLIGHT')
    def batch(self,guard=None,capture_collision=False):
        a=self.args();calls=[]
        def load(*unused):
            if capture_collision:(a.output/'jacobi-capture').mkdir()
            return dict(partition_case_wall_seconds=10.),{'jacobi':np.arange(3).reshape(1,3),'identity_r3':np.arange(3).reshape(1,3)},None,None
        def fake(argv,**kw):
            name=argv[argv.index('--case-id')+1];calls.append(name);d=Path(argv[-1]);d.mkdir()
            core.write_json(d/'result.json',dict(status='PASS_TIGHT_JOINT_GATE',case_id=name,preparation_sha256=a.preparation_sha256))
            return SimpleNamespace(returncode=0)
        options=dict(side_effect=guard) if isinstance(guard,BaseException) else dict(return_value=guard or 0)
        with patch.object(s,'load_preparation',side_effect=load),patch.object(s.subprocess,'run',side_effect=fake),patch.object(s,'tree_bytes',**options):
            self.assertEqual(s.run_batch(a),2)
        return json.loads((a.output/'batch.json').read_bytes()),calls
    def test_output_limit_stops_after_first_case(self):
        r,calls=self.batch(s.CAP+1);self.assertEqual(calls,['jacobi']);self.assertEqual(r['status'],'STOPPED_OUTPUT_LIMIT')
        self.assertEqual(r['unrun_case_ids'],['identity_r3'])
    def test_output_guard_exception_preserves_ledger(self):
        r,calls=self.batch(OSError('synthetic census failure'));self.assertEqual(calls,['jacobi'])
        self.assertEqual(r['status'],'STOPPED_CAPTURE_OR_OUTPUT_GUARD_FAILURE')
        self.assertEqual(r['shared_budget']['completed_case_ids'],['jacobi']);self.assertIn('census',r['cases'][0]['capture_or_output_guard_error'])
    def test_capture_collision_stops_without_launch(self):
        r,calls=self.batch(capture_collision=True);self.assertEqual(calls,[])
        self.assertEqual(r['status'],'STOPPED_CASE_FAILURE_OR_BOUND')
        self.assertEqual(r['shared_budget']['completed_case_ids'],['jacobi']);self.assertFalse(r['cases'][0]['result_accepted'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();OUT=a.output;OUT.mkdir()
    files=[Path(__file__),s.HERE/'screen.py',s.HERE/'inputs.py'];before={f.name:core.sha(f) for f in files};stream=io.StringIO()
    r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert before=={f.name:core.sha(f) for f in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    core.write_json(OUT/'result.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=len(r.failures),errors=len(r.errors),source_hashes=before,actual_child_processes=0,
        actual_source_preparations=0,actual_source_trajectories=0,actual_metis_calls=0))
    print(stream.getvalue());raise SystemExit(0 if r.wasSuccessful() else 1)
