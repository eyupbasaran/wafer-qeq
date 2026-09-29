"""Offline conditional v2 tests. No v1 mutation, connection or new runtime attempt."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_v2_draft_test',HERE/'launch_once.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
r=launch.remote


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.proof=dict(operation_returncode=2,operation=dict(status='FAIL_RUNTIME',compile_invocations=0,runtime_sessions_requested=1))
        self.status=dict(timeout=True,known_terminated=True,returncode=-15,spawn_error=None,monitor_error=None,
                         trace_limit_exceeded=False,simlog_limit_exceeded=False,descendants_after_leader_exit=[])

    def check(self,driver=None,capture=None,names=()):
        return launch.validate_timeout_admission(self.proof,self.status,driver,capture,set(names))

    def test_explicit_terminated_timeout_admitted(self):self.check()

    def test_non_timeout_incomplete_rejected(self):
        self.status['timeout']=False
        with self.assertRaisesRegex(ValueError,'Explicit timeout'):self.check(dict(readback_complete=False))

    def test_unknown_process_custody_rejected(self):
        self.status['known_terminated']=False
        with self.assertRaisesRegex(ValueError,'termination'):self.check()

    def test_non_budget_faults_rejected(self):
        for name,value in [('spawn_error','bad'),('monitor_error','bad'),('trace_limit_exceeded',True),
                           ('simlog_limit_exceeded',True),('descendants_after_leader_exit',[123])]:
            old=self.status[name];self.status[name]=value
            with self.assertRaisesRegex(ValueError,'Budget-only'):self.check()
            self.status[name]=old

    def test_successful_operation_rejected(self):
        self.proof['operation_returncode']=0
        with self.assertRaisesRegex(ValueError,'Only failed'):self.check()

    def test_complete_readbacks_rejected_even_with_scientific_failure(self):
        for driver,capture in [(dict(readback_complete=True,status='FAIL_RESIDENT_PILOT_SESSION'),None),
                               (None,dict(result=dict(readback_complete=True))),
                               (dict(status='PASS_TERMINAL_READBACK_ONLY'),None)]:
            with self.assertRaisesRegex(ValueError,'No repeat'):self.check(driver,capture)

    def test_seven_raw_files_rejected_even_without_aggregate_capture(self):
        with self.assertRaisesRegex(ValueError,'seven terminal'):self.check(names=launch.RAW_RECORDS)
        self.check(names=set(list(sorted(launch.RAW_RECORDS))[:6]))

    def test_unknown_receipt_and_ack_pins_stop_before_reads_or_network(self):
        with patch.object(launch,'PRIOR_RECEIPT_SHA',''),patch.object(launch,'ACK_SHA',''), \
             patch.object(launch.t,'regular_bytes',side_effect=AssertionError('No local evidence access before pins')), \
             patch.object(launch.subprocess,'run',side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(ValueError,'v1 receipt pin'):launch.prior()


class PayloadAndBoundsTests(unittest.TestCase):
    def test_all_payload_bytes_except_runner_identical(self):
        old={'build/bin/a.elf':b'build','input/arrays.npz':b'input','simulator_driver.py':b'driver','remote_once.py':b'old'}
        intended=json.dumps(dict(manifest=dict(files={n:launch.t.item(raw) for n,raw in old.items()}))).encode()
        with patch.object(launch.t,'regular_bytes',return_value=intended):
            launch.require_same_payload(dict(old,**{'remote_once.py':b'new'}))
            with self.assertRaisesRegex(ValueError,'unchanged'):launch.require_same_payload(dict(old,**{'simulator_driver.py':b'changed'}))
            with self.assertRaisesRegex(ValueError,'paths'):launch.require_same_payload(dict(old,oracle=b'forbidden'))

    def test_runner_diff_only_identity_and_wall_budgets(self):
        original=(HERE.parent/'grid_runtime_v1/remote_once.py').read_text()
        expected=original.replace('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v1',
            '/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v2')
        expected=expected.replace("JOB = 'resident-grid50x30-runtime-v1-20260916'","JOB = 'resident-grid50x30-runtime-v2-20260916'")
        expected=expected.replace('runtime_seconds=1200,runner_seconds=1380,outer_seconds=1440',
            'runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640').replace('transport_seconds=1680','transport_seconds=5880')
        self.assertEqual((HERE/'remote_once.py').read_text(),expected)

    def test_new_namespace_and_nested_bounds(self):
        self.assertEqual(r.BOUNDS,dict(runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640,
            transport_seconds=5880,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024))
        self.assertEqual(r.NAMESPACE,'/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v2')
        self.assertEqual(r.JOB,'resident-grid50x30-runtime-v2-20260916')
        source=(HERE/'launch_once.py').read_text()
        self.assertIn('time.time()+6600',source)
        self.assertIn("attempt=HERE/'runtime-v2'",source)
        self.assertFalse((HERE/'runtime-v2').exists())

    def test_remote_checks_timeout_receipt_and_all_jobs_received_before_begin(self):
        code=launch.bootstrap();compile(code,'conditional-v2-bootstrap','exec')
        self.assertIn("oldstatus['timeout'] is True",code)
        self.assertIn("oldstatus['known_terminated'] is True",code)
        self.assertIn("raw_records.issubset(oldmanifest['files'])",code)
        self.assertIn("all(v['phase']=='received'",code)
        self.assertLess(code.index("oldstatus['timeout']"),code.index("guard+['begin',job]"))
        self.assertIn('child.wait(timeout=5640)',code)
        self.assertIn('time.time()+5700',code)
        self.assertNotIn("guard+['received'",code)
        self.assertNotIn("guard+['cancel'",code)

    def test_one_manual_ssh_and_no_loop_or_retry(self):
        tree=ast.parse((HERE/'launch_once.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr=='run']
        self.assertEqual(len(calls),1)
        self.assertIn('ConnectionAttempts=1',launch.SSH)
        self.assertEqual(launch.SSH[-2],'ubuntu@16.171.5.14')


if __name__=='__main__':unittest.main()
