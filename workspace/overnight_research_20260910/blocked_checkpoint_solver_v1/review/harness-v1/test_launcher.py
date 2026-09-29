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
        self.ledger = self.base/'ledger.json'
        self.ledger.write_text(json.dumps(dict(schema='blocked-checkpoint-budget-v1',
            resident_remaining_wall_seconds=123.,resident_remaining_cpu_seconds=122.,association_audit_sha256='a'*64)),encoding='utf8')
        self.ledger_sha = l.sha(self.ledger)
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
            with patch.object(l, 'datetime') as dt, patch.object(l, 'load_ledger', return_value=json.loads(self.ledger.read_text())), \
                 patch.object(l, 'sha', return_value='incorrect' if badpin else ''), \
                 patch.object(l, 'run_child') as child:
                dt.now.return_value=l.CUTOFF if late else l.CUTOFF.replace(hour=4,minute=0)
                code=l.launch(out,prior,0.,self.ledger,self.ledger_sha)
                self.assertEqual(code,2)
                child.assert_not_called()
            r=json.loads((out/'result.json').read_text(encoding='utf8'))
            self.assertNotEqual(r['status'],'COMPLETE_ONE_BLOCKED_CHECKPOINT_CASE')
    def test_existing_capture_never_overwritten(self):
        with patch.object(l, 'run_child') as child, self.assertRaises(FileExistsError):
            l.launch(self.base,0.,0.,self.ledger,self.ledger_sha)
        child.assert_not_called()
    def test_tiny_actual_child_cpu_includes_startup(self):
        r=l.run_child([sys.executable,'-B','-c','print(sum(range(10000)))'],dict(os.environ),self.base,2.)
        self.assertTrue(r['accepted'],r)
        self.assertGreaterEqual(r['process_cpu_seconds'],0.)
        self.assertEqual((self.base/'stdout.txt').read_text().strip(),'49995000')
        ACTUAL_CHILD_CPU.append(r['process_cpu_seconds'])

    def test_exact_ledger_schema_pin_and_positive_balances(self):
        got=l.load_ledger(self.ledger,self.ledger_sha)
        self.assertEqual(got['resident_remaining_wall_seconds'],123.)
        with self.assertRaises(ValueError):l.load_ledger(self.ledger,'0'*64)
        for patch_value in ({'resident_remaining_cpu_seconds':0}, {'resident_remaining_wall_seconds':float('nan')},
                            {'association_audit_sha256':'UNFROZEN'}, {'extra':'unexpected'}):
            value=dict(got,**patch_value)
            changed=self.base/('changed-'+str(len(list(self.base.iterdir())))+'.json')
            changed.write_text(json.dumps(value),encoding='utf8')
            with self.subTest(patch_value=patch_value),self.assertRaises(ValueError):
                l.load_ledger(changed,l.sha(changed))

    def test_case_cap_cannot_expand_to_shared_budget(self):
        self.assertEqual(l.CASE_CAP,30.)
        self.assertEqual(l.CAP,60.)
        self.assertEqual(l.CLEANUP_RESERVE+l.TAIL_RESERVE,11.)
        with patch.object(l.subprocess,'Popen') as popen,self.assertRaises(ValueError):
            l.run_child(['synthetic'],{},self.base,30.0001)
        popen.assert_not_called()

    def test_driver_failed_load_preserves_receipt_without_source_evaluation(self):
        sys.path.insert(0,str(ROOT))
        spec=importlib.util.spec_from_file_location('blocked_case_driver',ROOT/'driver.py')
        driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
        from types import SimpleNamespace
        args=SimpleNamespace(output=self.base/'driver-failure',allowance=30.,prior_wall=8.,prior_cpu=8.)
        env={n:'1' for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}
        with patch.dict(os.environ,env), patch.object(driver,'rss',return_value=1000), \
             patch.object(driver,'load_bundle',side_effect=ValueError('synthetic bundle mismatch')) as load, \
             patch.object(driver.core,'iterate') as iterate:
            code=driver.run(args)
        self.assertEqual(code,2);self.assertEqual(load.call_count,1);iterate.assert_not_called()
        record=json.loads((args.output/'result.json').read_text())
        self.assertEqual(record['status'],'FAIL_INFRASTRUCTURE_OR_EVIDENCE')
        self.assertEqual(record['case_id'],'jacobi_blocked_checkpoint')
        self.assertTrue(record['no_reference_inputs'])
        self.assertFalse((args.output/'vectors.npz').exists())

    def test_outer_success_charges_whole_process_and_fails_no_trace(self):
        out=self.base/'valid'
        origsha=l.sha
        def authenticated(p):
            p=Path(p)
            if p.name in l.PINS:return l.PINS[p.name]
            if p.name=='PLAN.md':return l.PLAN_SHA
            return origsha(p)
        def fake_child(argv,env,capture,allowance):
            self.assertLessEqual(allowance,30.)
            self.assertEqual(env['OPENBLAS_NUM_THREADS'],'1')
            self.assertEqual(argv.count('--allowance'),1)
            target=Path(argv[argv.index('--output')+1]);target.mkdir()
            (target/'vectors.npz').write_bytes(b'fake trace, never a scientific NPZ')
            value=dict(status='ITERATION_CAP',case_id='jacobi_blocked_checkpoint',bundle_sha256=l.BUNDLE_SHA,
                no_reference_inputs=True,performance_result=None,vectors_sha256=origsha(target/'vectors.npz'),case_cpu_seconds=.1)
            (target/'result.json').write_text(json.dumps(value),encoding='utf8')
            return dict(accepted=True,process_cpu_seconds=.25,charged_cpu_seconds=.25,termination_ambiguous=False)
        with patch.object(l,'datetime') as dt, patch.object(l,'sha',side_effect=authenticated), \
             patch.object(l,'run_child',side_effect=fake_child) as child, patch.object(l,'START',time.perf_counter()):
            dt.now.return_value=l.CUTOFF.replace(hour=4,minute=0)
            code=l.launch(out,3.,4.,self.ledger,self.ledger_sha)
            self.assertEqual(code,0)
            self.assertEqual(child.call_count,1)
        r=json.loads((out/'result.json').read_text())
        self.assertEqual(r['producer_status'],'ITERATION_CAP')
        self.assertEqual(r['independent_audit_status'],'PENDING')
        self.assertAlmostEqual(r['aggregate_cpu_seconds'],4.+r['launcher_process_cpu_seconds']+.25)
        self.assertAlmostEqual(r['resident_remaining_cpu_seconds'],122.-r['aggregate_cpu_seconds'])
        self.assertAlmostEqual(r['remaining_cpu_seconds'],60.-r['aggregate_cpu_seconds'])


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
