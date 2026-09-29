"""Fake process/watchdog gates only. Never launches a process or SDK."""
from pathlib import Path
from unittest.mock import patch
import contextlib
import importlib.util
import io
import json
import sys
import unittest

HERE=Path(__file__).resolve().parent;CASE=HERE.parents[1];sys.path.insert(0,str(CASE))
spec=importlib.util.spec_from_file_location('review_runner',CASE/'remote_runner.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
OUT=HERE/'runner-evidence-v1';OUT.mkdir();PIN=r.sha(CASE/'remote_runner.py')


class FakeProcess:
    count=0;latest=None;fault=None;rc=0
    def __init__(self,args,**kw):
        FakeProcess.count+=1;FakeProcess.latest=self;self.args=args;self.kw=kw;self.pid=777;self.waits=0
        assert kw['start_new_session'] is True
    def wait(self,timeout):
        self.waits+=1
        if self.fault=='wait' and self.waits==1:raise RuntimeError('monitor synthetic')
        return self.rc
    def poll(self):return self.rc


class Tests(unittest.TestCase):
    def setUp(self):
        FakeProcess.count=0;FakeProcess.fault=None;FakeProcess.rc=0
        self.root=OUT/self._testMethodName;self.root.mkdir();(self.root/'logs').mkdir()
        self.stack=contextlib.ExitStack()
        self.stack.enter_context(patch.object(r,'ROOT',self.root))
        self.stack.enter_context(patch.object(r,'DEADLINE',1e20))
        self.stack.enter_context(patch.object(r.subprocess,'Popen',FakeProcess))
        self.kill=self.stack.enter_context(patch.object(r.os,'killpg',create=True))
    def tearDown(self):self.stack.close()
    def test_success_single_process_and_status(self):
        self.assertTrue(r.command('compile',['fake-compiler'],180,self.root));self.assertEqual(FakeProcess.count,1)
        rec=json.loads((self.root/'logs/compile.status.json').read_bytes());self.assertEqual(rec['returncode'],0)
        self.assertFalse(rec['timeout']);self.kill.assert_not_called()
    def test_nonzero_single_process_no_retry(self):
        FakeProcess.rc=2;self.assertFalse(r.command('compile',['fake'],180,self.root));self.assertEqual(FakeProcess.count,1)
    def test_deadline_never_launches(self):
        with patch.object(r,'DEADLINE',0):self.assertFalse(r.command('runtime',['fake'],600,self.root))
        self.assertEqual(FakeProcess.count,0)
        self.assertEqual(json.loads((self.root/'logs/runtime.status.json').read_bytes())['status'],'NOT_STARTED_DEADLINE')
    def test_simlog_gate_terminates_and_preserves(self):
        with (self.root/'sim.log').open('xb') as f:f.write(b'x'*(1024*1024+1))
        self.assertFalse(r.command('runtime',['fake'],600,self.root));self.assertEqual(FakeProcess.count,1)
        self.kill.assert_called_once_with(777,r.signal.SIGTERM)
        rec=json.loads((self.root/'logs/runtime.status.json').read_bytes());self.assertTrue(rec['simlog_limit_exceeded'])
        self.assertTrue((self.root/'sim.log').exists());self.assertTrue((self.root/'trace-state.json').exists())
    def test_monitor_exception_terminates_and_fails(self):
        FakeProcess.fault='wait';self.assertFalse(r.command('compile',['fake'],180,self.root));self.assertEqual(FakeProcess.count,1)
        self.kill.assert_called_once_with(777,r.signal.SIGTERM)
        rec=json.loads((self.root/'logs/compile.status.json').read_bytes());self.assertIn('monitor synthetic',rec['monitor_error'])
    def test_zero_runtime_no_traces_inventory(self):
        self.assertTrue(r.command('runtime',['fake'],600,self.root));self.assertEqual(FakeProcess.count,1)
        state=json.loads((self.root/'trace-state.json').read_bytes());self.assertEqual(state['files'],[])
        self.assertEqual(state['total_bytes'],0)


stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
assert r.sha(CASE/'remote_runner.py')==PIN
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
with (OUT/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),runner_sha256=PIN,test_sha256=r.sha(Path(__file__)),actual_processes_launched=0),f,indent=2)
print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
