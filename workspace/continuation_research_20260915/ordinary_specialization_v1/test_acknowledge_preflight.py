"""Three focused local-only checks; never execute the acknowledgement main."""
import ast
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ordinary_ack_under_test', HERE / 'acknowledge_preflight_once.py')
ack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ack)


class AcknowledgementTests(unittest.TestCase):
    def test_full_local_receipt_reverified_without_network(self):
        with patch.object(ack.subprocess, 'run', side_effect=AssertionError('Network forbidden')):
            proof = ack.verify_local()
        self.assertEqual(proof['receipt_sha256'], ack.RECEIPT)
        self.assertEqual(proof['files'], 1023)

    def test_remote_exact_identity_and_receipt_only_scope(self):
        compile(ack.REMOTE, 'ack-scope', 'exec')
        self.assertIn("job='" + ack.JOB + "'", ack.REMOTE)
        self.assertIn("expected='" + ack.RECEIPT + "'", ack.REMOTE)
        self.assertIn('/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v1', ack.REMOTE)
        self.assertIn("('cslc','ld.lld','simfab','simulator','apptainer','singularity')", ack.REMOTE)
        self.assertIn('others(before)==others(after)', ack.REMOTE)
        self.assertIn("op['compile_invocations']==0 and op['compile_labels']==[]", ack.REMOTE)
        self.assertIn("('logs','tmp','objects','pilot/build')", ack.REMOTE)
        self.assertIn("ValueError('Resource headroom')", ack.REMOTE)
        self.assertIn('disk_free_bytes=3190247424', ack.REMOTE)
        self.assertEqual(ack.REMOTE.count("cmd+['received',job,'--receipt',expected]"), 1)
        calls = [n for n in ast.walk(ast.parse(ack.REMOTE)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess']
        self.assertEqual([n.func.attr for n in calls], ['check_output', 'check_output'])
        for forbidden in ('SdkRuntime', 'support.command(', '.unlink(', '.rename(', "['begin'", "['finish'", "['arm'", 'systemctl'):
            self.assertNotIn(forbidden, ack.REMOTE)

    def test_one_ssh_and_local_verification_before_capture(self):
        raw = (HERE / 'acknowledge_preflight_once.py').read_text()
        tree = ast.parse(raw)
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess' and n.func.attr == 'run']
        self.assertEqual(len(calls), 1)
        self.assertEqual(ack.launch.SSH[-2], 'ubuntu@13.60.240.29')
        self.assertIn('ConnectionAttempts=1', ack.launch.SSH)
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        self.assertEqual(main.body[0].value.func.id, 'verify_local')
        self.assertIn('out.mkdir(exist_ok=False)', raw)


if __name__ == '__main__':
    unittest.main()
