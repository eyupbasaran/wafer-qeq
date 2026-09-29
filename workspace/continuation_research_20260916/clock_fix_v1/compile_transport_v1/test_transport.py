"""Offline transport-scope and closed-custody regressions; never contact the VM."""
import ast
import copy
import inspect
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import launch_once as l


class TransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('subprocess.run', side_effect=AssertionError('No network/process in offline review')):
            cls.files, cls.generation = l.payload(l.HERE.parent / 'candidate-full-v1')
            cls.prior = l.prior()
        cls.bootstrap = l.bootstrap()

    def test_real_payload(self):
        self.assertIsNone(self.generation['selected_owners'])
        self.assertEqual(self.generation['real_owner_count'], 1500)
        self.assertEqual(self.generation['stub_count'], 0)
        self.assertIn('clock_contract.py', self.files)
        self.assertLessEqual(len(self.files) + 1, 2048)

    def test_current_acknowledged_predecessor(self):
        self.assertEqual(self.prior['receipt_sha256'], l.remote.PRIOR_RECEIPT_SHA)
        self.assertEqual(self.prior['reverified_files'], 1554)
        self.assertIn('runtime-v2', self.prior['namespace'])

    def test_unchanged_compiler_bounds(self):
        self.assertEqual(l.remote.BOUNDS, dict(compile_seconds=1800, runner_seconds=1980,
                                             outer_seconds=2040, transport_seconds=2220))

    def test_new_scope_and_namespace(self):
        self.assertEqual(l.remote.NAMESPACE, '/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1')
        self.assertNotEqual(l.remote.NAMESPACE, l.PRIOR_NAMESPACE)
        self.assertIn('ConnectionAttempts=1', l.SSH)
        self.assertIn('StrictHostKeyChecking=yes', l.SSH)
        self.assertEqual(l.SSH[-2], 'ubuntu@16.171.5.14')

    def test_one_local_ssh_call_no_retry_loop(self):
        a = ast.parse(inspect.getsource(l.launch))
        calls = [n for n in ast.walk(a) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == 'subprocess']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].func.attr, 'run')
        self.assertEqual(ast.unparse(calls[0].args[0]), 'SSH')
        for n in ast.walk(a):
            if isinstance(n, (ast.For, ast.While)):
                self.assertNotIn(calls[0], list(ast.walk(n)))

    def test_one_remote_compiler_and_no_runtime(self):
        a = ast.parse(inspect.getsource(l.remote.main))
        commands = [n for n in ast.walk(a) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and ast.unparse(n.func) == 'support.command']
        self.assertEqual(len(commands), 1)
        self.assertEqual(ast.literal_eval(commands[0].args[0]), 'compile')
        self.assertEqual(ast.literal_eval(commands[0].args[2]), 1800)
        self.assertNotIn('SdkRuntime', inspect.getsource(l.remote))

    def test_bootstrap_custody_and_bounds(self):
        compile(self.bootstrap, 'offline-reviewed-bootstrap', 'exec')
        self.assertIn("oldreceipt=oldroot/'retrieval-manifest.json'", self.bootstrap)
        self.assertIn("digest(oldreceipt)==prior_receipt", self.bootstrap)
        self.assertIn('child.wait(timeout=2040)', self.bootstrap)
        self.assertIn('time.time()+2100<deadline_epoch', self.bootstrap)
        self.assertIn("operation['scientific_entrypoints']==0", self.bootstrap)
        self.assertIn("'New durable compile job disarms shutdown before writes'", self.bootstrap)

    def test_manifest_tamper_rejected(self):
        files = {n: self.files[n] for n in self.generation['files']}
        raw = self.files['candidate-manifest.json']
        with self.assertRaises(ValueError): l.remote.validate_candidate(files, raw + b'\n')

    def test_preparation_helper_tamper_rejected(self):
        producers = {'contract.py': self.files['clock_contract.py'] + b'\n',
                     'prepare.py': self.files['provenance/clock/prepare.py']}
        with self.assertRaises(ValueError):
            l.remote.validate_clock_lineage({}, b'', b'', b'', b'', producers, None)


class ReceiptTests(unittest.TestCase):
    def fixture(self, root, mutate=None):
        manifest = {'files': {'input.txt': l.t.item(b'exact input')}}
        op = dict(compile_labels=['compile'], compile_invocations=1,
                  runtime_sessions_requested=0, scientific_entrypoints=0)
        files = {'input.txt': b'exact input', 'package-manifest.json': json.dumps(manifest).encode(),
                 'operation.json': json.dumps(op).encode(),
                 'logs/compile.status.json': json.dumps(dict(known_terminated=True)).encode()}
        if mutate: mutate(files)
        for name, raw in files.items():
            p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
        receipt = dict(job=l.JOB, returncode=0, guard_phase='awaiting_results', shutdown_armed=False,
                       files={n: l.t.item(raw) for n, raw in files.items()})
        (root / 'retrieval-manifest.json').write_text(json.dumps(receipt))
        complete = dict(job=l.JOB, returncode=0, guard_phase='awaiting_results', shutdown_armed=False)
        return manifest, complete

    def test_closed_receipt(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); m, c = self.fixture(root)
            self.assertEqual(l.verify_return(root, m, c)['job'], l.JOB)

    def test_extra_file_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); m, c = self.fixture(root); (root / 'extra').write_bytes(b'no')
            with self.assertRaises(ValueError): l.verify_return(root, m, c)

    def test_changed_input_rejected_even_with_receipt(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); m, c = self.fixture(root, lambda f: f.update({'input.txt': b'wrong input'}))
            with self.assertRaises(ValueError): l.verify_return(root, m, c)

    def test_unknown_termination_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            m, c = self.fixture(root, lambda f: f.update({'logs/compile.status.json': b'{"known_terminated": false}'}))
            with self.assertRaises(ValueError): l.verify_return(root, m, c)

    def test_wrong_completion_job_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); m, c = self.fixture(root); c['job'] = 'other'
            with self.assertRaises(ValueError): l.verify_return(root, m, c)


if __name__ == '__main__': unittest.main()
