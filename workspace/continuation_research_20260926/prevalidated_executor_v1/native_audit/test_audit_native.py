"""Local unit/synthetic tests only; never creates a qualified native result."""
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

import audit_native as a


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.deps = a.dependencies()
        cls.root, cls.pipeline, cls.adapter, cls.remote, cls.pins = cls.deps
        cls.c = cls.root.c
        cls.candidates = {}
        for arm in a.CANDIDATES:
            path = a.EXPERIMENT / 'candidate-v1' / arm / 'manifest.json'
            raw = a.read(path)
            cls.candidates[arm] = (path, raw, cls.c.closed_json(raw))

    def temp(self):
        directory = tempfile.TemporaryDirectory(prefix='SYNTHETIC-test-', dir=a.HERE)
        self.addCleanup(directory.cleanup)
        return Path(directory.name)

    def admission(self, arm, path=None, raw=None, candidate=None):
        if path is None:
            path, raw, candidate = self.candidates[arm]
        return dict(schema='matched-geometric-two-H-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION',
                    arm=arm, fixture_manifest_sha256=self.c.FIXTURE_SHA, initializer_archive_sha256=self.c.INITIALIZER_SHA,
                    all_initializers_verified=True, stored_compute_images=1000, compile_ack_verified=True,
                    max_low_memory_end=40000, max_low_load_end=40000, source_manifest_sha256=a.identity(raw)['sha256'],
                    source_inventory=candidate['sources'], evidence_files={str(path): a.identity(raw)})

    def saved(self, value):
        path = self.temp() / 'SYNTHETIC-admission.json'
        path.write_text(json.dumps(value), encoding='utf8')
        return path, a.identity(a.read(path))['sha256']

    def status_operation(self):
        status = dict(status='PASS_COMMAND', returncode=0, known_terminated=True, wall_seconds=1.0,
                      timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,
                      simulator_fatal=None, hostlog_limit_exceeded=False, monitor_error=None,
                      termination=None, spawn_error=None, descendants_after_leader_exit=[])
        op = dict(status='PASS_MATCHED3000_TWO_H_READBACK_ONLY', compile_invocations=0,
                  runtime_sessions_requested=1, known_terminated=True, runtime_returncode=0,
                  simulator_fatal=None, all_input_files_preserved=True)
        return status, op

    def test_all_reviewed_dependency_pins_are_actual_64_digit_hashes(self):
        for name, sha in self.pins.items():
            self.assertRegex(sha, '^[0-9a-f]{64}$')
            self.assertEqual(a.identity(a.read(a.WINDOW / name))['sha256'], sha)

    def test_new_policy_candidate_gate_accepts_exact_both_manifests(self):
        # A unit test of only the policy gate; this does not prove compilation.
        for arm in a.CANDIDATES:
            path, sha = self.saved(self.admission(arm))
            admission, candidate = a.policy_admission(path, sha, arm, self.pipeline)
            self.assertEqual(candidate['execution_policy'], a.POLICY)
            self.assertEqual(admission['source_manifest_sha256'], a.CANDIDATES[arm])

    def test_old_natural_manifests_and_admissions_rejected(self):
        for arm in a.CANDIDATES:
            old_path = a.WINDOW / 'operator_source_v1/natural_arithmetic_preview_v1/candidate-v1' / arm / 'manifest.json'
            old_raw = a.read(old_path)
            old = self.c.closed_json(old_raw)
            path, sha = self.saved(self.admission(arm, old_path, old_raw, old))
            with self.assertRaisesRegex(ValueError, 'old-natural admission forbidden'):
                a.policy_admission(path, sha, arm, self.pipeline)
            with self.assertRaisesRegex(ValueError, 'execution policy'):
                a.policy_fields(old, arm)

    def test_mismatched_fault_model_and_policy_rejected(self):
        candidate = copy.deepcopy(self.candidates['sparse'][2])
        candidate['fault_model'] = 'Same debug detection as before'
        with self.assertRaisesRegex(ValueError, 'fault model'):
            a.policy_fields(candidate, 'sparse')
        candidate['fault_model'] = a.FAULT
        candidate['execution_policy'] = 'old-checked'
        with self.assertRaisesRegex(ValueError, 'execution policy'):
            a.policy_fields(candidate, 'sparse')

    def test_wrong_or_missing_admission_SHA_and_synthetic_admission_rejected(self):
        path, sha = self.saved(self.admission('dense'))
        for wrong in [None, '', '0' * 64, sha[:-1]]:
            with self.assertRaises(ValueError):
                a.policy_admission(path, wrong, 'dense', self.pipeline)
        admission = self.admission('dense')
        admission['synthetic_only'] = True
        path, sha = self.saved(admission)
        with self.assertRaisesRegex(ValueError, 'synthetic native admission'):
            a.policy_admission(path, sha, 'dense', self.pipeline)

    def test_closed_inventory_rejects_extra_missing_corrupt_or_unsafe_member(self):
        folder = self.temp()
        (folder / 'payload').write_bytes(b'fixed')
        receipt = dict(files={'payload': a.identity(b'fixed')})
        raw = json.dumps(receipt).encode()
        (folder / 'retrieval-manifest.json').write_bytes(raw)
        self.assertEqual(a.closed_inventory(folder, receipt, raw, self.c), 2)
        (folder / 'extra').write_bytes(b'extra')
        with self.assertRaisesRegex(ValueError, 'Closed complete'):
            a.closed_inventory(folder, receipt, raw, self.c)
        (folder / 'extra').unlink()
        (folder / 'payload').write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError, 'Closed complete'):
            a.closed_inventory(folder, receipt, raw, self.c)
        (folder / 'payload').unlink()
        with self.assertRaisesRegex(ValueError, 'Closed complete'):
            a.closed_inventory(folder, receipt, raw, self.c)
        with self.assertRaisesRegex(ValueError, 'Canonical receipt'):
            a.closed_inventory(folder, dict(files={'../escape': a.identity(b'x')}), b'{}', self.c)

    def test_every_runtime_failure_flag_rejected(self):
        status, op = self.status_operation()
        a.clean_sdk(status, op)
        for key in ('timeout', 'trace_limit_exceeded', 'simlog_limit_exceeded', 'simulator_fatal',
                    'hostlog_limit_exceeded', 'monitor_error', 'termination', 'spawn_error', 'descendants_after_leader_exit'):
            changed = dict(status, **{key: 'present'})
            with self.assertRaisesRegex(ValueError, 'supervision failure'):
                a.clean_sdk(changed, op)
        for count in [0, 2, True]:
            with self.assertRaisesRegex(ValueError, 'one-session'):
                a.clean_sdk(status, dict(op, runtime_sessions_requested=count))

    def test_clean_terminal_binds_actual_ack_content_and_transport(self):
        status, op = self.status_operation()
        ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job='SYNTHETIC-ONLY', receipt_sha256='a' * 64,
                   all_jobs_received=True, remote_evidence_modified=False, shutdown_requested=False, deadline_uptime=None)
        transport = dict(automatic_retry=False, ssh_processes_requested=1, returncode=0, ssh_known_terminated=True)
        self.root.clean_terminal(status, op, ack, dict(ack), transport, 'SYNTHETIC-ONLY', 'a' * 64)
        for changed in [dict(ack, receipt_sha256='b' * 64), dict(ack, all_jobs_received=False),
                        dict(ack, shutdown_requested=True)]:
            with self.assertRaises(ValueError):
                self.root.clean_terminal(status, op, changed, dict(ack), transport, 'SYNTHETIC-ONLY', 'a' * 64)
        with self.assertRaises(ValueError):
            self.root.clean_terminal(status, op, ack, ack, dict(transport, ssh_processes_requested=2), 'SYNTHETIC-ONLY', 'a' * 64)

    def test_actual_new_manifests_pass_unchanged_synthetic_numerical_pipeline(self):
        # The numerical pipeline stays pending outer custody. This test never
        # calls audit_arm/main and never emits a PASS_*NATIVE result.
        import driver
        pin = 'c91fe024ae2dacf1fb0433f96782217530204acbd372f61f07149ca22eb96884'
        self.assertEqual(a.identity(a.read(a.WINDOW / 'operator_harness_v2/test_runtime.py'))['sha256'], pin)
        from test_runtime import MockSdk
        inputs, init, _ = self.c.load_inputs(a.FIXTURE)
        oracle = self.c.arrays(self.c.read(a.FIXTURE / 'oracle-LOCAL-ONLY.npz'))
        result = {}; values = {}
        for arm in a.CANDIDATES:
            directory = self.temp()
            capture = directory / 'capture'
            capture.mkdir()
            admission = self.admission(arm)
            admission['synthetic_only'] = True
            path = directory / 'SYNTHETIC-admission.json'
            driver.save_json(path, admission)
            mock = MockSdk(inputs, init, oracle, arm)
            with redirect_stdout(io.StringIO()):
                session = driver.run_session('SYNTHETIC-ONLY', inputs, init, capture, arm, admission, mock.loader)
            driver.save_json(capture / 'result.json', session)
            result[arm], values[arm] = self.pipeline.joined_audit(capture, a.FIXTURE, arm, path, a.identity(a.read(path))['sha256'])
            self.assertTrue(result[arm]['all6000_output_words_exact'])
            self.assertTrue(result[arm]['all40000_terminal_status_words_exact'])
            self.assertFalse(result[arm]['native_execution_proven'])
        paired = self.pipeline.pair(result['dense'], result['sparse'], values['dense'], values['sparse'])
        self.assertFalse(paired['native_execution_proven'])
        self.assertFalse(paired['performance_claim_admitted'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
