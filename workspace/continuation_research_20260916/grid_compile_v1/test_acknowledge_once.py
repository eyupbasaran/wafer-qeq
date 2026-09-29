"""Offline-only receipt acknowledgment contract checks."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('grid_ack_test', HERE / 'acknowledge_once.py')
ack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ack)
RECEIPT = 'f9e3d5d79351aafae112d9b9a021cb465d16afdfeeee7695ea44974f60fca911'


class TestReceiptAcknowledgment(unittest.TestCase):
    def test_actual_custody_without_network(self):
        with patch.object(ack.subprocess, 'run', side_effect=AssertionError('Network forbidden in test')):
            result = ack.verify_local(RECEIPT)
        self.assertEqual(result['files'], 3046)
        self.assertEqual(result['receipt_sha256'], RECEIPT)

    def test_wrong_receipt_rejected_before_capture_or_network(self):
        with patch.object(ack.subprocess, 'run', side_effect=AssertionError('Network forbidden in test')):
            with self.assertRaises(ValueError):
                ack.verify_local('0' * 64)
        for value in ('', 'bad', 'A' * 64, "'; print('bad')"):
            with self.assertRaises(ValueError):
                ack.remote_query(value)

    def test_exact_bounded_remote_operations(self):
        query = ack.remote_query(RECEIPT)
        compile(query, 'offline-ack', 'exec')
        self.assertEqual(query.count("cmd+['received',job,'--receipt',expected]"), 1)
        self.assertEqual(query.count("cmd+['cancel']"), 1)
        self.assertIn("after['state']['jobs']==expected_jobs", query)
        self.assertIn("cancelled['state']['jobs']==expected_jobs", query)
        self.assertIn("'cslc','ld.lld','simfab'", query)
        self.assertIn('signal.alarm(85)', query)
        self.assertNotIn("cmd+['poweroff'", query)
        self.assertNotIn("cmd+['begin'", query)


if __name__ == '__main__':
    unittest.main()
