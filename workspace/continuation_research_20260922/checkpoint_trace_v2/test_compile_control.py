"""Offline v2 namespace, reserve, and retained-control checks."""
import ast
import json
from pathlib import Path
import unittest
import compile_control as c


class Tests(unittest.TestCase):
    def test_selected_exact_namespace_only(self):
        original = c.load('compile_selected.py').artifacts()
        generated = c.selected_artifacts()
        self.assertEqual(set(original), set(generated))
        for name, raw in generated.items():
            ast.parse(raw)
            self.assertEqual(raw.replace(b'qeq-checkpoint-trace2-selected-', b'qeq-checkpoint-probe-selected-'), original[name])
        self.assertIn(b'ubuntu@13.60.34.91', generated['transport.generated.py'])
        self.assertIn(b'compile_seconds=240', generated['transport.generated.py'])
        self.assertIn(b'ConnectionAttempts=1', generated['transport.generated.py'])
        self.assertIn(b'selected_stub_grid_never_run=True', generated['remote_compile.py'])

    def test_full_namespace_and_fixed_guard(self):
        files = c.configure_full().artifacts()
        for raw in files.values():
            ast.parse(raw)
        for name in ('transport.generated.py', 'remote_compile.py'):
            self.assertNotIn(b'qeq-checkpoint-probe-full', files[name])
            self.assertNotIn(b'qeq-checkpoint-trace-full', files[name])
            self.assertIn(c.identity(c.HERE/'candidate-full-v1/manifest.json')['sha256'].encode(), files[name])
        self.assertIn(b'qeq-checkpoint-trace2-full-20260922-compile-', files['transport.generated.py'])
        self.assertIn(b'compile_seconds=2400', files['transport.generated.py'])
        self.assertEqual(files['host_admission.py'], (c.PARENT/'full-compile-v2/host_admission.py').read_bytes())
        self.assertEqual(files['process_support.py'], (c.PARENT/'full-compile-v2/process_support.py').read_bytes())
        self.assertIn(b'qeq-checkpoint-progress-trace-source-v2', files['inspect_elf.py'])

    def test_closed_candidate_and_reserve(self):
        for kind in ('selected', 'full'):
            _, manifest = c.candidate(kind)
            self.assertEqual(manifest['schema'], 'qeq-checkpoint-progress-trace-source-v2')
            self.assertEqual(manifest['reserve_bytes'], 1024)
            self.assertEqual(manifest['static_limit_bytes'], 48128)
            self.assertEqual(manifest['stub_grid_must_never_run'], kind == 'selected')
            self.assertFalse(manifest['performance_claimed'])
        self.assertEqual(c.HERE.name, 'checkpoint_trace_v2')
        c.preflight('selected')


if __name__ == '__main__':
    unittest.main(verbosity=2)
