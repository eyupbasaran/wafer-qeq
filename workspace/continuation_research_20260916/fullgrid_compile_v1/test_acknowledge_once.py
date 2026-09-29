"""Offline checks; no complete full-grid receipt or connection is assumed."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fullgrid_ack_test', HERE / 'acknowledge_once.py')
ack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ack)
RECEIPT = 'a' * 64


class FullAcknowledgmentTests(unittest.TestCase):
    def test_explicit_receipt_and_exact_remote_job(self):
        for receipt in ('', 'bad', 'A' * 64, 'a' * 63):
            with self.assertRaises(ValueError): ack.remote_query(receipt)
        code = ack.remote_query(RECEIPT)
        compile(code, 'offline-full-ack', 'exec')
        self.assertEqual(ack.JOB, 'resident-grid50x30-fullcompile-v1-20260916')
        self.assertIn('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-fullcompile-v1', code)
        self.assertEqual(code.count("cmd+['received',job,'--receipt',expected]"), 1)
        self.assertEqual(code.count("cmd+['cancel']"), 1)
        self.assertIn("after['state']['jobs']==expected_jobs", code)
        self.assertIn("cancelled['state']['jobs']==expected_jobs", code)

    def test_full_local_receipt_verifier_must_run(self):
        result = dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256=RECEIPT,job=ack.JOB,operation_returncode=0)
        manifest = dict(fixture='intended')
        operation = dict(status='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED',compile_passed=True,compile_labels=['compile'])
        proof = dict(receipt_sha256=RECEIPT,operation_returncode=0,operation=operation,files=3048)
        status = dict(known_terminated=True,timeout=False,returncode=0,descendants_after_leader_exit=[])
        blobs = [json.dumps(result).encode(),json.dumps(dict(manifest=manifest)).encode(),json.dumps(status).encode()]
        with patch.object(ack.launch.t,'regular_bytes',side_effect=blobs), \
             patch.object(ack.launch,'verify_return',return_value=proof) as verifier, \
             patch.object(ack.subprocess,'run',side_effect=AssertionError('No network')):
            self.assertEqual(ack.verify_local(RECEIPT),proof)
        verifier.assert_called_once_with(HERE/'compile-v1/retrieved',manifest,
            dict(job=ack.JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))

    def test_compiler_failure_cannot_be_acknowledged_by_this_helper(self):
        result=dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256=RECEIPT,job=ack.JOB,operation_returncode=2)
        proof=dict(receipt_sha256=RECEIPT,operation_returncode=2,operation=dict(status='FAIL_COMPILE'))
        with patch.object(ack.launch.t,'regular_bytes',side_effect=[json.dumps(result).encode(),b'{"manifest":{}}']), \
             patch.object(ack.launch,'verify_return',return_value=proof), \
             patch.object(ack.subprocess,'run',side_effect=AssertionError('No network')):
            with self.assertRaises(ValueError): ack.verify_local(RECEIPT)


if __name__ == '__main__': unittest.main()
