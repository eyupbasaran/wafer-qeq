"""Local integration and exclusive-output tests; no SDK or new scientific solve."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare_stage_b as p
from native_harness import run_protocol
from numerics import build_oracle
from test_native_harness import FakeBackend


class PreparationTests(unittest.TestCase):
    def test_candidate_and_exact_oracles_integrate(self):
        files, summary = p.prepare()
        self.assertFalse(summary['runtime_gate_ready'])
        self.assertEqual(summary['scalar_runtime_calls_executed'], 0)
        self.assertIsNone(summary['performance_result'])
        plan = json.loads(files['harness-plan.json'])
        self.assertEqual(len(plan['scalar_calls']), 8)
        self.assertFalse(plan['scalar_calls'][4]['active'])
        self.assertEqual(len(json.loads(files['numerical-oracles.json'])), 3)
        manifest = json.loads(files['candidate-manifest.json'])
        self.assertEqual(manifest['replacement_count'], 2)
        self.assertEqual(sum(v['modified'] for v in manifest['files'].values()), 1)

    def test_historical_test_double_with_exact_numerical_gate(self):
        bundle = p.load_inputs()
        oracles = {name: build_oracle(bundle['h'], c['p'], c['mask']) for name,c in bundle['cases'].items()}
        def check(label,y):
            r = oracles[label].validate_output(y)
            return dict(r, accepted=r['passed'])
        report = run_protocol(FakeBackend(bundle), bundle, check, lambda label, arrays: None)
        self.assertEqual(report['scalar_calls'], 8)
        self.assertTrue(all(r['validation']['passed'] for r in report['pair_checks']))
        self.assertTrue(all(r['validation']['device_gate_ready'] is False for r in report['pair_checks']))

    def test_existing_output_rejected_before_work(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, 'prepare') as prepare:
            with self.assertRaises(FileExistsError): p.write_preparation(tmp)
            prepare.assert_not_called()

    def test_failure_and_source_change_create_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'new'
            with patch.object(p, 'prepare', side_effect=ValueError('preflight failed')):
                with self.assertRaisesRegex(ValueError, 'preflight failed'): p.write_preparation(output)
            self.assertFalse(output.exists())
            with patch.object(p, 'snapshots', side_effect=[{'x':b'before'}, {'x':b'after'}]):
                with self.assertRaisesRegex(ValueError, 'source changed'): p.write_preparation(output)
            self.assertFalse(output.exists())

    def test_fresh_snapshot_files_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'new'
            report = p.write_preparation(output)
            for name, expected in report['files'].items():
                data = (output / name).read_bytes()
                self.assertEqual(p.sha(data), expected['sha256'])
                self.assertEqual(len(data), expected['bytes'])
            original = (output / 'preparation.json').read_bytes()
            with self.assertRaises(FileExistsError): p.write_preparation(output)
            self.assertEqual((output / 'preparation.json').read_bytes(), original)


if __name__ == '__main__': unittest.main()
