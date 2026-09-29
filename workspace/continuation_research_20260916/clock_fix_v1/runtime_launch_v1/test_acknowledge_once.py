"""Offline runtime-custody acknowledgment tests, including failed science and timeout."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_ack_test',HERE/'acknowledge_once.py')
ack=importlib.util.module_from_spec(spec);spec.loader.exec_module(ack)
RECEIPT='a'*64


class RuntimeAcknowledgmentTests(unittest.TestCase):
    def test_exact_mechanical_adaptation_of_reviewed_runtime_v2(self):
        original=(HERE.parents[1]/'grid_runtime_v2/acknowledge_once.py').read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
            '5c8dc4c904a5493a6e935e8532a8b69731204ee91372a0c275b9a0ccc379fd07')
        expected=original.decode().replace('TRANSPORT = HERE.parents[1] /','TRANSPORT = HERE.parents[2] /')
        expected=expected.replace('resident-grid50x30-runtime-v2-20260916','resident-clockfix50x30-runtime-v1-20260916')
        expected=expected.replace('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v2',
                                  '/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-runtime-v1')
        expected=expected.replace("attempt = HERE / 'runtime-v2'","attempt = HERE / 'runtime-v1'")
        self.assertEqual((HERE/'acknowledge_once.py').read_text().rstrip(),expected.rstrip())

    def check(self,operation_status='FAIL_RUNTIME',sessions=1,known=True,returncode=-15):
        operation=dict(status=operation_status,compile_invocations=0,runtime_sessions_requested=sessions)
        result=dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256=RECEIPT,job=ack.JOB,operation_returncode=2)
        proof=dict(receipt_sha256=RECEIPT,operation_returncode=2,operation=operation,files=1540)
        status=dict(known_terminated=known,returncode=returncode,timeout=True,
                    descendants_after_leader_exit=[321],termination=dict(known_terminated=True))
        blobs=[json.dumps(result).encode(),b'{"manifest":{}}']
        if sessions:blobs.append(json.dumps(status).encode())
        with patch.object(ack.t,'regular_bytes',side_effect=blobs),patch.object(ack.t,'verify_return',return_value=proof) as verify, \
             patch.object(ack.subprocess,'run',side_effect=AssertionError('No network')):
            actual=ack.verify_local(RECEIPT)
        verify.assert_called_once_with(HERE/'runtime-v1/retrieved',{},ack.JOB,
            dict(job=ack.JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
        return actual

    def test_failed_science_and_safely_terminated_timeout_are_deliverable(self):
        for verdict in ('FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY','PASS_RUNTIME_TERMINAL_READBACK_ONLY'):
            self.assertEqual(self.check(verdict)['operation']['status'],verdict)

    def test_preflight_without_sdk_is_deliverable(self):
        with patch.object(Path,'exists',return_value=False):
            self.assertEqual(self.check('FAIL_PREFLIGHT',sessions=0)['operation']['runtime_sessions_requested'],0)

    def test_unknown_termination_or_wrong_session_count_rejected(self):
        for kwargs in [dict(known=False),dict(returncode=None),dict(sessions=2),dict(sessions=True),
                       dict(operation_status='FAIL_PREFLIGHT',sessions=1)]:
            with self.assertRaises(ValueError):self.check(**kwargs)

    def test_unrecorded_session_rejected(self):
        with patch.object(Path,'exists',return_value=True):
            with self.assertRaisesRegex(ValueError,'unrecorded SDK'):self.check('FAIL_PREFLIGHT',sessions=0)

    def test_remote_custody_logic_accepts_same_failed_process(self):
        code=ack.REMOTE
        body=code[code.index("op=verified_record('operation.json')"):code.index('\ndef census():')]
        operation=dict(status='FAIL_RUNTIME',compile_invocations=0,runtime_sessions_requested=1)
        status=dict(known_terminated=True,returncode=-15,timeout=True)
        scope=dict(need=ack.t.need,manifest={'returncode':2},
                   verified_record=lambda name:operation if name=='operation.json' else status)
        exec(body,scope)
        status['known_terminated']=False
        with self.assertRaises(ValueError):exec(body,scope)

    def test_explicit_receipt_and_exact_job_guard_transitions(self):
        for value in ('','bad','A'*64,'a'*63):
            with self.assertRaises(ValueError):ack.remote_query(value)
        code=ack.remote_query(RECEIPT);compile(code,'offline-runtime-ack','exec')
        self.assertIn('/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-runtime-v1',code)
        self.assertEqual(code.count("cmd+['received',job,'--receipt',expected]"),1)
        self.assertEqual(code.count("cmd+['cancel']"),1)
        self.assertIn("pending[job]['exit_code']==manifest['returncode']",code)
        self.assertIn("after['state']['jobs']==expected_jobs",code)
        self.assertIn("cancelled['state']['jobs']==expected_jobs",code)
        self.assertIn("'cslc','ld.lld','simfab'",code)
        self.assertIn('scientific_success_required=False',code)

    def test_one_bounded_strict_ssh_only(self):
        tree=ast.parse((HERE/'acknowledge_once.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr=='run']
        self.assertEqual(len(calls),1)
        self.assertEqual(next(k.value.value for k in calls[0].keywords if k.arg=='timeout'),100)
        self.assertEqual(ack.SSH[-2],'ubuntu@16.171.5.14')
        for flag in ('ConnectionAttempts=1','StrictHostKeyChecking=yes','HostKeyAlias=13.48.56.68'):
            self.assertIn(flag,ack.SSH)


if __name__=='__main__':unittest.main()

