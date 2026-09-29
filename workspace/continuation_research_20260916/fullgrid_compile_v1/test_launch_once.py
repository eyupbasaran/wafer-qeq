"""Offline-only full-grid source, custody and process-bound tests."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fullgrid_compile_test', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
remote = launch.remote


class FullGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            cls.payload, cls.generated = launch.payload(HERE.parent / 'grid_pilot_v1/full-candidate-50x30-v1')
        cls.candidate = {name: cls.payload[name] for name in cls.generated['files']}

    def test_actual_payload_and_selected_qualification(self):
        self.assertEqual(len(self.generated['files']), 1513)
        self.assertEqual(len(self.generated['sources']), 1509)
        self.assertEqual(len(self.payload) + 1, 1523)
        self.assertIsNone(self.generated['selected_owners'])
        self.assertNotIn('source/stub.csl', self.payload)
        self.assertLess(sum(map(len, self.payload.values())), launch.t.MAX_PAYLOAD)

    def check_modified_manifest(self, **changes):
        generation = dict(self.generated, **changes)
        raw = json.dumps(generation).encode()
        with patch.object(remote, 'CANDIDATE_MANIFEST_SHA', remote.item(raw)['sha256']):
            return remote.validate_candidate(self.candidate, raw)

    def test_stub_or_selected_claim_rejected(self):
        for fields in [dict(selected_owners=[0]), dict(stub_count=1),
                       dict(real_owner_count=1499), dict(stub_grid_must_never_run=True)]:
            with self.assertRaisesRegex(ValueError, 'All 1500 real'):
                self.check_modified_manifest(**fields)

    def test_wrong_geometry_rejected(self):
        with self.assertRaisesRegex(ValueError, '50x30 L2'):
            self.check_modified_manifest(geometry=dict(self.generated['geometry'], width=40))

    def test_manifest_or_source_tampering_rejected(self):
        raw = self.payload['candidate-manifest.json']
        with self.assertRaises(ValueError):
            remote.validate_candidate(self.candidate, raw + b' ')
        changed = dict(self.candidate, **{'source/kernel.csl': b'changed'})
        with self.assertRaisesRegex(ValueError, 'outer candidate'):
            remote.validate_candidate(changed, raw)

    def lineage(self, files=None, selected=None, layout=None, audit=None):
        return remote.validate_selected_lineage(
            self.candidate if files is None else files,
            self.payload['provenance/selected-manifest.json'] if selected is None else selected,
            self.payload['provenance/selected-layout.csl'] if layout is None else layout,
            self.payload['provenance/selected-linked-audit.json'] if audit is None else audit)

    def test_lineage_requires_exact_selected_manifest_and_audit(self):
        for kwargs in [dict(selected=b'{}'), dict(audit=b'{}'), dict(layout=b'changed')]:
            with self.assertRaises(ValueError):
                self.lineage(**kwargs)

    def test_lineage_rejects_changed_computation(self):
        files = dict(self.candidate, **{'source/kernel.csl': b'changed'})
        with self.assertRaisesRegex(ValueError, 'computational'):
            self.lineage(files=files)

    def test_lineage_rejects_other_layout_changes(self):
        files = dict(self.candidate, **{'source/layout.csl': self.candidate['source/layout.csl'] + b'\n'})
        with self.assertRaisesRegex(ValueError, '1493 stub-to-kernel'):
            self.lineage(files=files)

    def test_completed_direct_prior_only(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            prior = launch.prior()
        self.assertEqual(prior['receipt_sha256'], remote.SELECTED_RECEIPT_SHA)
        self.assertEqual(prior['job'], 'resident-grid50x30-compile-v1-20260916')
        self.assertEqual(launch.JOB, 'resident-grid50x30-fullcompile-v1-20260916')

    def test_exact_bounded_one_compiler_and_one_ssh(self):
        self.assertEqual(remote.BOUNDS, dict(compile_seconds=1800, runner_seconds=1980,
                                            outer_seconds=2040, transport_seconds=2220))
        for filename, owner, method, expected in [('remote_once.py', 'support', 'command', 1),
                                                  ('launch_once.py', 'subprocess', 'run', 1)]:
            tree = ast.parse((HERE / filename).read_text())
            calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                     and isinstance(n.func.value, ast.Name) and n.func.value.id == owner and n.func.attr == method]
            self.assertEqual(len(calls), expected)
            if owner == 'support': self.assertEqual(calls[0].args[2].value, 1800)
        self.assertEqual(launch.SSH[-2], 'ubuntu@16.171.5.14')
        self.assertIn('ConnectionAttempts=1', launch.SSH)
        self.assertEqual(remote.NAMESPACE, '/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-fullcompile-v1')

    def test_fresh_deadline_and_custody_bootstrap(self):
        source = (HERE / 'launch_once.py').read_text()
        self.assertIn('time.time() + 2700', source)
        code = launch.bootstrap()
        self.assertIn('child.wait(timeout=2040)', code)
        self.assertIn('time.time()+2100', code)
        self.assertIn("labels in ([],['compile'])", code)
        self.assertIn('len(files)<=4096', code)
        self.assertIn("'ld.lld'", code)
        self.assertNotIn("guard+['received'", code)
        self.assertNotIn('SdkRuntime', (HERE / 'remote_once.py').read_text())


if __name__ == '__main__':
    unittest.main()
