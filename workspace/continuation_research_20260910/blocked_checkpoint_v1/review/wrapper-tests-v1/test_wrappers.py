"""Mock wrappers and one live sleep/print child; no scientific inputs."""
import time
START=time.perf_counter()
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

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import launch_once as s
import launch_audit_once as a
ACTUAL_CPU=[]


class Child:
    pid=1234
    _handle=17
    def __init__(self,waits=(0,),kill_error=None,poll_override=None,advance=None):
        self.waits=list(waits);self.kill_error=kill_error;self.poll_override=poll_override
        self.done=False;self.kills=0;self.timeouts=[];self.advance=advance
    def wait(self,timeout):
        self.timeouts.append(timeout)
        value=self.waits.pop(0)
        if isinstance(value,BaseException):
            if self.advance:self.advance()
            raise value
        self.done=True;return value
    def poll(self):
        if self.poll_override is not None:return self.poll_override
        return 0 if self.done else None
    def kill(self):
        self.kills+=1
        if self.kill_error:raise self.kill_error


class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=Path(__file__).parent);self.addCleanup(self.t.cleanup)
        self.base=Path(self.t.name)
    def fake(self,child,cpu=.1,rss=1024,size=16):
        with patch.object(s.subprocess,'Popen',return_value=child) as p, \
             patch.object(s,'process_cpu',side_effect=cpu if isinstance(cpu,BaseException) else None,return_value=cpu), \
             patch.object(s,'process_rss',side_effect=rss if isinstance(rss,BaseException) else None,return_value=rss), \
             patch.object(s,'tree_bytes',return_value=size):
            r=s.run_child(['synthetic'],{},self.base,2.)
            self.assertEqual(p.call_count,1)
        return r
    def test_success_and_live_sample(self):
        c=Child([subprocess.TimeoutExpired('fake',.25),0]);r=self.fake(c)
        self.assertTrue(r['accepted']);self.assertEqual(r['resource_samples'],1)
        self.assertEqual(r['peak_sampled_rss_bytes'],1024);self.assertEqual(r['charged_cpu_seconds'],.1)
        self.assertEqual(c.kills,0);self.assertEqual(c.timeouts,[.25,.25])
    def test_rss_and_output_limits_stop_owned_child(self):
        for name,kw in [('rss',{'rss':s.RESOURCE_CAP}),('output',{'size':s.RESOURCE_CAP})]:
            self.base=self.base/name;self.base.mkdir()
            c=Child([subprocess.TimeoutExpired('fake',.25),-9]);r=self.fake(c,**kw)
            self.assertFalse(r['accepted']);self.assertEqual(c.kills,1)
            self.assertEqual(c.timeouts,[.25,10]);self.assertFalse(r['termination_ambiguous'])
    def test_cpu_limit_and_monitor_failure_stop(self):
        c=Child([subprocess.TimeoutExpired('fake',.25),-9]);r=self.fake(c,cpu=2.)
        self.assertFalse(r['accepted']);self.assertEqual(c.kills,1)
        self.base=self.base/'again';self.base.mkdir()
        c=Child([subprocess.TimeoutExpired('fake',.25),-9]);r=self.fake(c,rss=OSError('fake sampler failure'))
        self.assertIn('monitor_error',r);self.assertFalse(r['accepted']);self.assertEqual(c.kills,1)
    def test_exit_race_skips_dead_process_sample_only(self):
        c=Child([subprocess.TimeoutExpired('fake',.25),0],poll_override=0)
        r=self.fake(c,rss=OSError('already exited'))
        self.assertTrue(r['accepted']);self.assertIn('sample_exit_race',r)
        self.assertEqual(c.kills,0);self.assertNotIn('monitor_error',r)
    def test_timeout_kill_reap_ambiguity_is_bounded(self):
        now=[0.]
        c=Child([subprocess.TimeoutExpired('fake',.25),subprocess.TimeoutExpired('fake',10)],
                kill_error=OSError('fake kill failure'),advance=lambda:now.__setitem__(0,3.))
        with patch.object(s.time,'perf_counter',side_effect=lambda:now[0]):r=self.fake(c)
        self.assertFalse(r['accepted']);self.assertTrue(r['termination_ambiguous'])
        self.assertEqual(c.kills,1);self.assertEqual(c.timeouts,[.25,10])
        self.assertEqual(r['charged_cpu_seconds'],2.)
    def test_missing_complete_cpu_is_conservatively_charged(self):
        r=self.fake(Child(),cpu=OSError('fake missing CPU'))
        self.assertFalse(r['accepted']);self.assertEqual(r['charged_cpu_seconds'],2.)
    def test_fixed_stage_caps(self):
        self.assertEqual((s.CAP,s.CASE_CAP,s.AUDIT_CAP),(180.,30.,60.))
        self.assertEqual(s.CLEANUP_RESERVE+s.TAIL_RESERVE,11.)
        with self.assertRaises(ValueError):s.run_child([],{},self.base,30.1)
        with self.assertRaises(ValueError):s.run_child([],{},self.base,60.1,limit=60.)
        with self.assertRaises(ValueError):s.run_child([],{},self.base,1.,limit=90.)
    def test_new_ledger_and_association_authentication(self):
        ledger=self.base/'ledger.json'
        value=dict(schema='blocked-checkpoint-budget-v1',resident_remaining_wall_seconds=180.,
                   resident_remaining_cpu_seconds=180.,association_audit_sha256=s.ASSOCIATION_SHA)
        ledger.write_text(json.dumps(value),encoding='utf8')
        digest=s.sha(ledger)
        with patch.object(s,'LEDGER_SHA',digest):
            self.assertEqual(s.load_ledger(ledger,digest),value)
        value['resident_remaining_wall_seconds']=210.
        ledger.write_text(json.dumps(value),encoding='utf8');digest=s.sha(ledger)
        with patch.object(s,'LEDGER_SHA',digest),self.assertRaises(ValueError):s.load_ledger(ledger,digest)
        gate=self.base/'gate.json';gate.write_text('{"scientific_gate_pass":false}',encoding='utf8')
        with patch.object(s,'ASSOCIATION',gate),patch.object(s,'ASSOCIATION_SHA',s.sha(gate)),self.assertRaises(ValueError):
            s.authenticate_association()
    def test_invalid_prior_and_old_cutoff_do_not_launch(self):
        for index,prior,late in [(0,19.,False),(1,float('nan'),False),(2,23.,True)]:
            with patch.object(s,'datetime') as d,patch.object(s,'run_child') as child:
                d.now.return_value=s.CUTOFF if late else s.CUTOFF.replace(hour=11)
                code=s.launch(self.base/str(index),prior,23.,self.base/'missing','0'*64)
                self.assertEqual(code,2);child.assert_not_called()
    def test_existing_output_not_clobbered(self):
        with patch.object(s,'run_child') as child,self.assertRaises(FileExistsError):
            s.launch(self.base,23.,23.,self.base/'missing','0'*64)
        child.assert_not_called()
    def test_live_windows_process_cpu_rss_and_output(self):
        r=s.run_child([sys.executable,'-B','-c','import time; time.sleep(.4); print(7)'],dict(os.environ),self.base,2.,output_root=self.base)
        self.assertTrue(r['accepted'],r);self.assertGreaterEqual(r['resource_samples'],1)
        self.assertGreater(r['peak_sampled_rss_bytes'],0)
        self.assertEqual((self.base/'stdout.txt').read_text().strip(),'7')
        ACTUAL_CPU.append(r['process_cpu_seconds'])


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=Path(__file__).parent);self.addCleanup(self.t.cleanup)
        self.base=Path(self.t.name)
    def test_no_prior_reset_and_no_child_on_preflight_failure(self):
        source=dict(aggregate_wall_seconds=40.,aggregate_cpu_seconds=41.)
        ledger=dict(resident_remaining_wall_seconds=180.,resident_remaining_cpu_seconds=180.)
        with patch.object(a,'authenticate_sources'),patch.object(a,'completed_source',return_value=source), \
             patch.object(s,'load_ledger',return_value=ledger),patch.object(s,'run_child') as child:
            code=a.launch(self.base/'out',self.base/'run','x',39.,42.,self.base/'ledger','x')
            self.assertEqual(code,2);child.assert_not_called()
    def test_audit_cap_one_child_and_explicit_false_scientific_disposition(self):
        source=dict(aggregate_wall_seconds=30.,aggregate_cpu_seconds=30.)
        ledger=dict(resident_remaining_wall_seconds=180.,resident_remaining_cpu_seconds=180.)
        def child(argv,env,capture,allowance,**kw):
            self.assertLessEqual(allowance,60.);self.assertEqual(kw['limit'],60.)
            self.assertEqual(env['OPENBLAS_NUM_THREADS'],'1')
            output=Path(argv[argv.index('--output')+1]);output.mkdir()
            report=dict(status='PASS_INDEPENDENT_BLOCKED_TRACE_AUDIT',source_outer_sha256='synthetic',
                source_solver_calls_by_audit=0,source_trajectory_count=1,auditor_sha256=a.AUDIT_PINS['audit_actual.py'],
                trace_auditor_sha256=a.AUDIT_PINS['audit_trace.py'],audit_whole_process_cpu_seconds=.1,
                scientific_gate_pass=False,audit_H_equivalents=7)
            (output/'result.json').write_text(json.dumps(report),encoding='utf8')
            return dict(accepted=True,charged_cpu_seconds=.25,process_cpu_seconds=.25,child_pid=1234)
        with patch.object(a,'authenticate_sources'),patch.object(a,'completed_source',return_value=source), \
             patch.object(s,'load_ledger',return_value=ledger),patch.object(s,'run_child',side_effect=child) as p, \
             patch.object(s,'sha',return_value='synthetic'),patch.object(a,'START',time.perf_counter()):
            code=a.launch(self.base/'out',self.base/'run','synthetic',35.,36.,self.base/'ledger','synthetic')
            self.assertEqual(code,0);self.assertEqual(p.call_count,1)
        r=json.loads((self.base/'out/result.json').read_text())
        self.assertFalse(r['scientific_gate_pass']);self.assertEqual(r['terminalization_charge_seconds'],1.)
        self.assertEqual(r['aggregate_cpu_seconds'],36.+r['launcher_process_cpu_seconds']+.25+1.)
    def test_incomplete_source_and_false_hash_rejected(self):
        run=self.base/'run';run.mkdir()
        (run/'result.json').write_text('{"status":"FAIL_RUNTIME"}',encoding='utf8')
        (run/'intent.json').write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):a.completed_source(run,s.sha(run/'result.json'))
        with self.assertRaises(ValueError):a.completed_source(run,'0'*64)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--audit-only',action='store_true');args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    suite=unittest.TestSuite()
    for group in ([AuditTests] if args.audit_only else [Tests,AuditTests]):suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(group))
    with (args.output/'tests.txt').open('x',encoding='utf8') as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    receipt=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        scope='Synthetic/mock metadata and one live sleep/print child only; no source trajectory, actual audit, SSH or scientific arrays',
        wall_seconds=time.perf_counter()-START,whole_parent_cpu_seconds=time.process_time(),
        actual_child_cpu_seconds=sum(ACTUAL_CPU),total_cpu_seconds=time.process_time()+sum(ACTUAL_CPU),
        failures=[(str(t),e) for t,e in r.failures+r.errors],
        source_sha256={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in [Path(__file__),ROOT/'launch_once.py',ROOT/'launch_audit_once.py']})
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2,allow_nan=False)
    print(json.dumps(receipt));return 0 if r.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
