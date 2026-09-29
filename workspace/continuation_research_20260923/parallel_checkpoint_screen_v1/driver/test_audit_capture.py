"""Synthetic authenticated-return replay tests; no SDK, compiler, or H product."""
import contextlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np

import audit_capture as a
import derive
import driver as d
import test_driver as driver_tests

HERE = Path(__file__).resolve().parent


def overwrite(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf8')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


class CaptureAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        driver_tests.DriverTests.setUpClass()
        cls.op = driver_tests.DriverTests.op
        cls.matrix = driver_tests.DriverTests.matrix

    def evidence(self, root):
        case = driver_tests.DriverTests()
        case.setUp()
        local = root / 'local-case'
        local.mkdir()
        result, output = case.session(local)
        self.assertEqual(result['status'], d.STATUS)
        retrieved = root / 'retrieved'
        retrieved.mkdir()
        shutil.copytree(output, retrieved / 'output')
        shutil.copytree(local / 'fixture', retrieved / 'checkpoint')
        (retrieved / 'build').mkdir()
        (retrieved / 'provenance').mkdir()
        compiled = derive.PARENT.parent / 'permutation-compile-v1/retrieved/retrieval-manifest.json'
        shutil.copyfile(compiled, retrieved / 'provenance/compile-receipt.json')
        for source, target in [('driver.py', 'simulator_driver.py'), ('operator_driver.py', 'operator_driver.py'),
                               ('protocol_validation.py', 'protocol_validation.py')]:
            shutil.copyfile(HERE / source, retrieved / target)
        fixture = local / 'fixture'
        fixture_sha = d.sha(fixture / 'native-manifest.json')
        operation = {'status': 'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY', 'compile_invocations': 0,
                     'runtime_sessions_requested': 1, 'start_entrypoints_max': 1, 'H_applications_max': 1,
                     'checkpoint_update': 55, 'automatic_retry': False, 'cleanup': False,
                     'full_solver_executed': False, 'numerical_correctness_proven': False,
                     'numerical_audit_required': True, 'performance_claimed': False,
                     'known_terminated': True, 'runtime_returncode': 0,
                     'driver_result_status': d.STATUS, 'geometry': [40, 25]}
        overwrite(retrieved / 'operation.json', operation)
        (retrieved / 'logs').mkdir()
        runtime = {'status': 'PASS_COMMAND', 'known_terminated': True, 'returncode': 0,
                   'timeout': False, 'trace_limit_exceeded': False, 'simlog_limit_exceeded': False,
                   'hostlog_limit_exceeded': False, 'monitor_error': None, 'termination': None,
                   'spawn_error': None, 'descendants_after_leader_exit': [],
                   'args': [a.SDK, '-B', a.NAMESPACE + '/simulator_driver.py', '--build', a.NAMESPACE + '/build',
                            '--matrix-fixture', a.NAMESPACE + '/fixture', '--checkpoint-fixture', a.NAMESPACE + '/checkpoint',
                            '--fixture-manifest-sha256', fixture_sha, '--compile-receipt',
                            a.NAMESPACE + '/provenance/compile-receipt.json', '--checkpoint-update', '55',
                            '--output', a.NAMESPACE + '/output']}
        overwrite(retrieved / 'logs/runtime.status.json', runtime)
        packaged = {path.relative_to(retrieved).as_posix(): a.identity(path, d) for path in retrieved.rglob('*')
                    if path.is_file() and not path.relative_to(retrieved).as_posix().startswith(('output/', 'logs/'))
                    and path.name != 'operation.json'}
        package = {'schema': 'parallel-checkpoint55-screen-v1', 'remote_namespace': a.NAMESPACE,
                   'compile_invocations': 0, 'runtime_sessions': 1, 'start_entrypoints_max': 1,
                   'H_applications_max': 1, 'automatic_retry': False, 'files': packaged}
        overwrite(retrieved / 'package-manifest.json', package)
        return retrieved, fixture, fixture_sha

    def receipt(self, retrieved):
        files = {path.relative_to(retrieved).as_posix(): a.identity(path, d) for path in retrieved.rglob('*')
                 if path.is_file() and path.name != 'retrieval-manifest.json'}
        value = {'job': a.JOB, 'returncode': 0, 'guard_phase': 'awaiting_results', 'shutdown_armed': False,
                 'files': files, 'excluded_temporary_files': {}}
        overwrite(retrieved / 'retrieval-manifest.json', value)
        return d.sha(retrieved / 'retrieval-manifest.json')

    def rebind_output_chain(self, retrieved):
        output = retrieved / 'output'
        capture = read(output / 'capture.json')
        for record in capture['records']:
            record.update(a.identity(output / record['path'], d))
        overwrite(output / 'capture.json', capture)
        execution = read(output / 'execution-manifest.json')
        execution.update(capture_manifest_sha256=d.sha(output / 'capture.json'),
                         output_npz_sha256=d.sha(output / 'outputs.npz'),
                         output_npz_bytes=(output / 'outputs.npz').stat().st_size)
        overwrite(output / 'execution-manifest.json', execution)
        result = read(output / 'result.json')
        result.update(execution_manifest_sha256=d.sha(output / 'execution-manifest.json'),
                      output_npz_sha256=d.sha(output / 'outputs.npz'))
        overwrite(output / 'result.json', result)

    def replay(self, retrieved, fixture, fixture_sha, receipt=None):
        pin = self.receipt(retrieved) if receipt is None else receipt
        binding = {'receipt_sha256': d.COMPILE_RECEIPT_SHA, 'authenticated_original_files': 1}
        with mock.patch.object(a, 'local_driver', return_value=d), \
             mock.patch.object(d, 'verify_build', return_value=binding), \
             mock.patch.object(d, 'load_operator', return_value=self.op), \
             mock.patch.object(self.op, 'load_fixture', return_value=self.matrix):
            return a.audit(retrieved, pin, fixture, fixture_sha)

    @contextlib.contextmanager
    def setup_evidence(self):
        with tempfile.TemporaryDirectory(prefix='audit-offline-', dir=HERE) as temp:
            yield self.evidence(Path(temp))

    def test_synthetic_complete_return_protocol_replays(self):
        with self.setup_evidence() as values:
            result = self.replay(*values)
            self.assertEqual(result['status'], a.STATUS)
            self.assertTrue(result['protocol_replayed'])
            self.assertEqual(result['ordinary_entrypoints'], 1)
            self.assertFalse(result['numerical_acceptance_proven'])
            self.assertFalse(result['performance_claim'])
            self.assertFalse(result['current_50x30_qualified'])
            self.assertFalse(result['acknowledgement_verified_by_this_helper'])

    def test_wrong_expected_receipt_fails(self):
        with self.setup_evidence() as values:
            self.receipt(values[0])
            with self.assertRaisesRegex(ValueError, 'Receipt bound'):
                self.replay(*values, receipt='0' * 64)

    def test_extra_launch_fails_even_rebound_hashes(self):
        with self.setup_evidence() as values:
            capture_path = values[0] / 'output/capture.json'
            capture = read(capture_path)
            capture['operations'].append({'operation': 'launch', 'symbol': 'start', 'epoch': 2, 'mode': 0, 'complete': True})
            overwrite(capture_path, capture)
            self.rebind_output_chain(values[0])
            with self.assertRaisesRegex(ValueError, 'Exactly one complete'):
                self.replay(*values)

    def test_raw_protocol_error_fails_with_rebound_hashes(self):
        with self.setup_evidence() as values:
            path = values[0] / 'output/raw/call-1.npz'
            arrays = a.load_npz(path, d)
            arrays['native_status'][0, 0, 0] = 999
            with path.open('wb') as stream:
                np.savez_compressed(stream, **arrays)
            self.rebind_output_chain(values[0])
            with self.assertRaisesRegex(ValueError, 'Protocol/input mismatch'):
                self.replay(*values)

    def test_exported_output_must_equal_raw_bits(self):
        with self.setup_evidence() as values:
            path = values[0] / 'output/outputs.npz'
            arrays = a.load_npz(path, d)
            arrays['hq_permuted'][0, 0] = np.float32(1.0)
            with path.open('wb') as stream:
                np.savez_compressed(stream, **arrays)
            self.rebind_output_chain(values[0])
            with self.assertRaisesRegex(ValueError, 'exactly raw native output'):
                self.replay(*values)

    def test_timeout_rejected(self):
        with self.setup_evidence() as values:
            path = values[0] / 'logs/runtime.status.json'
            runtime = read(path)
            runtime['timeout'] = True
            overwrite(path, runtime)
            with self.assertRaisesRegex(ValueError, 'Successful SDK process: timeout'):
                self.replay(*values)

    def test_success_exit_without_known_termination_rejected(self):
        with self.setup_evidence() as values:
            path = values[0] / 'logs/runtime.status.json'
            runtime = read(path)
            runtime['known_terminated'] = False
            overwrite(path, runtime)
            with self.assertRaisesRegex(ValueError, 'known_terminated'):
                self.replay(*values)

    def test_stop_error_rejected(self):
        with self.setup_evidence() as values:
            path = values[0] / 'output/capture.json'
            capture = read(path)
            capture['stop_error'] = 'simulated stop error'
            overwrite(path, capture)
            self.rebind_output_chain(values[0])
            with self.assertRaisesRegex(ValueError, 'Clean complete capture: stop_error'):
                self.replay(*values)

    def test_changed_executed_driver_rejected(self):
        with self.setup_evidence() as values:
            root = values[0]
            path = root / 'simulator_driver.py'
            path.write_bytes(path.read_bytes() + b'\n# changed\n')
            package = read(root / 'package-manifest.json')
            package['files']['simulator_driver.py'] = a.identity(path, d)
            overwrite(root / 'package-manifest.json', package)
            with self.assertRaisesRegex(ValueError, 'Frozen executed driver'):
                self.replay(*values)

    def test_extra_output_file_rejected(self):
        with self.setup_evidence() as values:
            (values[0] / 'output/extra-retry.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'Closed successful screen outputs'):
                self.replay(*values)

    def test_wrong_process_checkpoint_argument_rejected(self):
        with self.setup_evidence() as values:
            path = values[0] / 'logs/runtime.status.json'
            runtime = read(path)
            runtime['args'][runtime['args'].index('--checkpoint-update') + 1] = '54'
            overwrite(path, runtime)
            with self.assertRaisesRegex(ValueError, 'Exact single-case process arguments'):
                self.replay(*values)

    def test_saved_protocol_verdict_is_recomputed(self):
        with self.setup_evidence() as values:
            path = values[0] / 'output/call-1-protocol.json'
            saved = read(path)
            saved['instrumented_cycles'] += 1
            overwrite(path, saved)
            with self.assertRaisesRegex(ValueError, 'Independent protocol replay'):
                self.replay(*values)

    def test_integer_substituted_for_boolean_rejected(self):
        with self.assertRaises(ValueError):
            a.typed({'done': 1}, {'done': True}, 'test')

    def test_unsafe_receipt_paths_rejected(self):
        for bad in ('../outside', '/absolute', 'C:/outside', 'safe\\bad', 'a/../b'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.safe_path(HERE, bad)


if __name__ == '__main__':
    unittest.main()
