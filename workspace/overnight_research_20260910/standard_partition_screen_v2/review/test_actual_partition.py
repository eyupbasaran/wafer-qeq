"""Small independent audit controls; no actual capture, METIS or solver."""
import copy,importlib.util,io,json
from pathlib import Path
import unittest
import numpy as np
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('actual_partition_under_test',HERE/'audit_actual_partition.py')
a=importlib.util.module_from_spec(s);s.loader.exec_module(a)

class Tests(unittest.TestCase):
    def test_objectives_and_cardinalities(self):
        g=a.tiny_graph()
        one=a.metrics(g,np.array([0,0,0,1,1,1]),2)
        self.assertEqual((one['unweighted_cut'],one['strength_weighted_cut'],one['unit_volume']),(2,2,3))
        self.assertEqual(one['status'],'CARDINALITY_ELIGIBLE')
        two=a.metrics(g,np.array([0,0,0,0,1,1]),2)
        self.assertEqual((two['unweighted_cut'],two['strength_weighted_cut'],two['unit_volume']),(2,14,3))
        self.assertEqual(two['status'],'CARDINALITY_INELIGIBLE')
    def test_invalid_labels(self):
        for labels in (np.zeros(6),np.zeros(5,dtype=int),np.array([0,0,0,1,1,2]),np.array([-1,0,0,1,1,1]),np.zeros(6,dtype=bool)):
            with self.assertRaises(ValueError):a.metrics(a.tiny_graph(),labels,2)
    def test_six_fixed_cases_options(self):
        for case in a.CASES:
            path=a.ROOT.parent/'standard_partition_screen_v1/host/tests-v3'/('test_exact_six_cases_and_complete_raw_options'+str(a.CASES.index(case)))/'intent.json'
            record=json.loads(path.read_text())['options']
            self.assertEqual(len(a.check_options(record,case)),40)
            bad=copy.deepcopy(record);bad['raw_options'][8]=99
            with self.assertRaises(ValueError):a.check_options(bad,case)
    def test_failure_does_not_masquerade_as_success(self):
        op=dict(status='FAIL_TINY_QUALIFICATION',source_cases_started=0,source_case_wall_seconds=0.0,source_case_budget_seconds=900,local_solver_budget_remaining_seconds=900,cases=[])
        tiny=dict(status='FAIL_PARTITION_PREFLIGHT',source_metis_calls=0,error="RuntimeError('synthetic preflight failure')",traceback='Traceback (most recent call last):\n  File "partition_case.py", line 1\nRuntimeError: synthetic preflight failure')
        process=dict(status='FAIL_PROCESS',returncode=2,limit_seconds=30,wall_seconds=.7,timeout=False,memory_limit=False,output_limit=False,monitor_error=None,termination_error=None,owned_descendants_after_exit=[])
        boot=dict(outer_timeout=False,forced_kill=False,returncode=0)
        a.failure_receipts(op,tiny,process,boot)
        for field in ('timeout','monitor_error','owned_descendants_after_exit'):
            bad=copy.deepcopy(process);bad[field]=True
            with self.assertRaises(ValueError):a.failure_receipts(op,tiny,bad,boot)
        bad=copy.deepcopy(tiny);del bad['traceback']
        with self.assertRaises(ValueError):a.failure_receipts(op,bad,process,boot)
        bad=copy.deepcopy(tiny);bad['traceback']='not a traceback'
        with self.assertRaises(ValueError):a.failure_receipts(op,bad,process,boot)
        bad=copy.deepcopy(op);bad['source_cases_started']=1
        with self.assertRaises(ValueError):a.failure_receipts(bad,tiny,process,boot)
        bad=copy.deepcopy(boot);bad['outer_timeout']=True
        with self.assertRaises(ValueError):a.failure_receipts(op,tiny,process,bad)

if __name__=='__main__':
    out=HERE/'actual-partition-tests-v1';out.mkdir(exist_ok=False);log=io.StringIO()
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    report=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),audit_sha256=a.sha(HERE/'audit_actual_partition.py'),scope='Fixed small graph/options and synthetic failure receipts; no actual capture read or native calls')
    with (out/'result.json').open('x') as f:json.dump(report,f,indent=2)
    with (out/'tests.txt').open('x') as f:f.write(log.getvalue())
    print(log.getvalue());print(json.dumps(report,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
