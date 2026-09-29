"""Offline acknowledgement scope checks; never change the guard or connect."""
import ast
import inspect
import unittest
from unittest.mock import patch
import acknowledge_once as a


class AckTests(unittest.TestCase):
    def test_query_syntax_and_exact_scope(self):
        q = a.remote_query('1'*64)
        compile(q, 'offline-ack-query', 'exec')
        self.assertIn('/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1', q)
        self.assertIn('resident-clockfix50x30-compile-v1-20260916', q)
        self.assertIn("pending[job]['exit_code']==manifest['returncode']", q)
        self.assertIn("cancelled['state']['jobs']==expected_jobs", q)
        self.assertIn("cancelled['state']['requested'] is False", q)

    def test_malformed_receipt_rejected_before_read_or_network(self):
        with (patch.object(a.launch.t, 'regular_bytes', side_effect=AssertionError('No evidence read')),
              patch.object(a.subprocess, 'run', side_effect=AssertionError('No SSH'))):
            for value in ('', '0'*63, 'G'*64):
                with self.assertRaises(ValueError): a.verify_local(value)

    def test_one_ssh_no_automatic_retry(self):
        tree = ast.parse(inspect.getsource(a.acknowledge))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and ast.unparse(n.func) == 'subprocess.run']
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.unparse(calls[0].args[0]), 'launch.SSH')
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                self.assertNotIn(calls[0], list(ast.walk(node)))

    def test_remote_only_guard_commands(self):
        tree = ast.parse(a.remote_query('1'*64))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and ast.unparse(n.func).startswith('subprocess.')]
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(n.func.attr == 'check_output' for n in calls))
        self.assertTrue(all(ast.unparse(n.args[0]).startswith('cmd + ') for n in calls))
        self.assertNotIn('SdkRuntime', a.REMOTE)
        self.assertNotIn('unlink(', a.REMOTE)


if __name__ == '__main__': unittest.main()
