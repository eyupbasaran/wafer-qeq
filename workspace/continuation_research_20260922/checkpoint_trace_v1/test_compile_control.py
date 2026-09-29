"""Offline transport-adapter tests; no calls to remote entrypoints."""
import ast
import json
from pathlib import Path
import unittest
import compile_control as c


class Tests(unittest.TestCase):
    def test_selected_scoped_transformation(self):
        parent=c.load('compile_selected.py').artifacts()
        adapted=c.selected_artifacts()
        self.assertEqual(set(parent),set(adapted))
        for name,raw in adapted.items():
            ast.parse(raw)
            self.assertEqual(raw.replace(b'qeq-checkpoint-trace-selected-',b'qeq-checkpoint-probe-selected-'),parent[name])

    def test_current_host_and_limits(self):
        files=c.selected_artifacts()
        self.assertIn(b'ubuntu@13.60.34.91',files['transport.generated.py'])
        self.assertIn(b'compile_seconds=240',files['transport.generated.py'])
        self.assertIn(b'ConnectionAttempts=1',files['transport.generated.py'])
        self.assertIn(b'Never relaunch existing attempt',files['transport.generated.py'])
        self.assertIn(b'selected_stub_grid_never_run=True',files['remote_compile.py'])

    def test_full_fresh_namespace_and_guard_fix(self):
        mod=c.configure_full();files=mod.artifacts()
        for name,raw in files.items():ast.parse(raw)
        local=files['transport.generated.py'].decode()
        remote=files['remote_compile.py'].decode()
        self.assertIn('qeq-checkpoint-trace-full-20260922-compile-',local)
        self.assertNotIn('qeq-checkpoint-probe-full',local)
        self.assertNotIn('qeq-checkpoint-probe-full',remote)
        self.assertIn(c.identity(c.HERE/'candidate-full-v1/manifest.json')['sha256'],local)
        self.assertIn(c.identity(c.HERE/'candidate-full-v1/manifest.json')['sha256'],remote)
        self.assertEqual(files['host_admission.py'],(c.PARENT/'full-compile-v2/host_admission.py').read_bytes())
        self.assertEqual(files['process_support.py'],(c.PARENT/'full-compile-v2/process_support.py').read_bytes())
        schema=json.loads((c.HERE/'candidate-full-v1/manifest.json').read_text())['schema']
        self.assertIn(schema.encode(),files['inspect_elf.py'])
        self.assertIn(b'compile_seconds=2400',files['transport.generated.py'])

    def test_candidate_closed(self):
        for kind in ('selected','full'):
            _,m=c.candidate(kind)
            self.assertEqual(m['stub_grid_must_never_run'],kind=='selected')
            self.assertEqual(m['reserve_bytes'],1024)
            self.assertFalse(m['performance_claimed'])


if __name__=='__main__':unittest.main(verbosity=2)
