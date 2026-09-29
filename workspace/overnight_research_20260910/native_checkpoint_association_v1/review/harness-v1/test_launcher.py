"""Fake process lifecycle plus one tiny non-scientific local child."""
import time
START = time.perf_counter()
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('association_launch', ROOT/'launch_once.py')
l = importlib.util.module_from_spec(spec)
spec.loader.exec_module(l)
ACTUAL_CHILD_CPU = []


class Child:
    pid = 424242
    _handle = 7
    def __init__(self, waits=(0,), poll=0, kill_error=None):
        self.waits, self.polled, self.kill_error = list(waits), poll, kill_error
        self.timeouts, self.kills = [], 0
    def wait(self, timeout):
        self.timeouts.append(timeout)
        value = self.waits.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value
    def poll(self):
        return self.polled
    def kill(self):
        self.kills += 1
        if self.kill_error:
            raise self.kill_error


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
    def run_fake(self, child, cpu=.25):
        with patch.object(l.subprocess, 'Popen', return_value=child) as popen, \
             patch.object(l, 'process_cpu', side_effect=cpu if isinstance(cpu,BaseException) else None,
                          return_value=cpu):
            result = l.run_child(['synthetic'], {}, self.base, 2.)
            self.assertEqual(popen.call_count, 1)
        return result
    def test_success_and_exact_cpu(self):
        c = Child()
        r = self.run_fake(c)
        self.assertTrue(r['accepted'])
        self.assertFalse(r['termination_ambiguous'])
        self.assertEqual(r['charged_cpu_seconds'], .25)
        self.assertEqual(c.timeouts, [2.])
        self.assertEqual(c.kills, 0)
    def test_timeout_single_kill_and_bounded_reap(self):
        c = Child([subprocess.TimeoutExpired('x',2), -9], poll=-9)
        r = self.run_fake(c)
        self.assertFalse(r['accepted'])
        self.assertFalse(r['termination_ambiguous'])
        self.assertEqual(c.timeouts, [2.,10])
        self.assertEqual(c.kills, 1)
        self.assertEqual(r['charged_cpu_seconds'], .25)
    def test_ambiguous_kill_wait_never_implicit_unbounded_wait(self):
        c = Child([subprocess.TimeoutExpired('x',2),subprocess.TimeoutExpired('x',10)],
                  poll=None, kill_error=OSError('synthetic kill failure'))
        r = self.run_fake(c)
        self.assertFalse(r['accepted'])
        self.assertTrue(r['termination_ambiguous'])
        self.assertIn('kill_error', r)
        self.assertIn('termination_error', r)
        self.assertEqual(c.timeouts, [2.,10])
        self.assertEqual(r['charged_cpu_seconds'], 2.)
    def test_missing_cpu_and_nonzero_exit_fail_closed(self):
        r = self.run_fake(Child(), OSError('CPU unavailable'))
        self.assertFalse(r['accepted'])
        self.assertEqual(r['charged_cpu_seconds'], 2.)
        other = self.base/'second'
        other.mkdir()
        self.base = other
        r = self.run_fake(Child([2],poll=2))
        self.assertFalse(r['accepted'])
        self.assertEqual(r['returncode'],2)
    def test_cutoff_pin_and_invalid_prior_do_not_start_child(self):
        for label, prior, late, badpin in [('late',0.,True,False),('badpin',0.,False,True),('nan',float('nan'),False,False)]:
            out=self.base/label
            with patch.object(l, 'datetime') as dt, patch.object(l, 'sha', return_value='incorrect' if badpin else ''), \
                 patch.object(l, 'run_child') as child:
                dt.now.return_value=l.CUTOFF if late else l.CUTOFF.replace(hour=4,minute=0)
                code=l.launch(out,prior,0.)
                self.assertEqual(code,2)
                child.assert_not_called()
            r=json.loads((out/'result.json').read_text(encoding='utf8'))
            self.assertNotEqual(r['status'],'COMPLETE_ONE_SAVED_ASSOCIATION_EVALUATION')
    def test_existing_capture_never_overwritten(self):
        with patch.object(l, 'run_child') as child, self.assertRaises(FileExistsError):
            l.launch(self.base,0.,0.)
        child.assert_not_called()
    def test_tiny_actual_child_cpu_includes_startup(self):
        r=l.run_child([sys.executable,'-B','-c','print(sum(range(10000)))'],dict(os.environ),self.base,2.)
        self.assertTrue(r['accepted'],r)
        self.assertGreaterEqual(r['process_cpu_seconds'],0.)
        self.assertEqual((self.base/'stdout.txt').read_text().strip(),'49995000')
        ACTUAL_CHILD_CPU.append(r['process_cpu_seconds'])


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    with (a.output/'tests.txt').open('x',encoding='utf8') as f:
        r=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        scope='Mock process/receipt failures and one tiny sum child only; no source arrays, evaluator, SSH or simulator',
        wall_seconds=time.perf_counter()-START,whole_parent_cpu_seconds=time.process_time(),
        actual_child_cpu_seconds=sum(ACTUAL_CHILD_CPU),total_cpu_seconds=time.process_time()+sum(ACTUAL_CHILD_CPU),
        failures=[(str(t),e) for t,e in r.failures+r.errors],
        source_sha256={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in [Path(__file__),ROOT/'launch_once.py']})
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2,allow_nan=False)
    print(json.dumps(receipt));return 0 if r.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
