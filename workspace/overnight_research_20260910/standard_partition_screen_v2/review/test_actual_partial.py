"""Synthetic audit controls only; no actual evidence read or native calls."""
from pathlib import Path
import copy,importlib.util,io,json,unittest
HERE=Path(__file__).resolve().parent
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
a=load('partial_partition_auditor','audit_actual_partial.py')
old=load('prior_partition_audit_tests','test_actual_partition.py');old.a=a

class TimeoutTests(unittest.TestCase):
    def receipt(self):
        return dict(status='FAIL_PROCESS',timeout=True,returncode=143,args=['python','case'],limit_seconds=120,
          wall_seconds=120.2,memory_limit=False,output_limit=False,monitor_error=None,termination_error=None,
          owned_descendants_after_exit=[],peak_sampled_rss_bytes=100000000,peak_sampled_namespace_bytes=4000000)
    def test_expected_timeout(self):a.check_timeout(self.receipt(),['python','case'])
    def test_non_timeout_or_bad_cleanup_rejected(self):
        for key,value in [('timeout',False),('returncode',0),('returncode',-9),('termination_error','bad'),
          ('owned_descendants_after_exit',[1]),('memory_limit',True),('monitor_error','bad'),('limit_seconds',121),
          ('wall_seconds',119.9),('wall_seconds',float('nan')),('peak_sampled_rss_bytes',3*1024**3)]:
            r=self.receipt();r[key]=value
            with self.assertRaises(ValueError):a.check_timeout(r,['python','case'])
    def test_wrong_invocation_rejected(self):
        with self.assertRaises(ValueError):a.check_timeout(self.receipt(),['python','different'])

if __name__=='__main__':
    out=HERE/'actual-partial-tests-v1';out.mkdir();stream=io.StringIO()
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.Tests),unittest.defaultTestLoader.loadTestsFromTestCase(TimeoutTests)])
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    report=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),
      audit_sha256=a.sha(HERE/'audit_actual_partial.py'),scope='Synthetic graph/options/timeout controls only; no actual capture read or native calls')
    with (out/'result.json').open('x') as f:json.dump(report,f,indent=2)
    with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
    print(stream.getvalue());print(json.dumps(report,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
