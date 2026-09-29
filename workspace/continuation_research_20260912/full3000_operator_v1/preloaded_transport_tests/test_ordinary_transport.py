"""Six bounded offline ordinary-only transport checks; no SSH or SDK calls."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import ordinary_runtime_once as launcher
import runtime_once as transport
from test_transport import synthetic_compile, identity


def fixture(root):
    compiled, prior, numerical, audit, path = synthetic_compile(root)
    audit['status'] = 'PASS_ORDINARY_OPERATOR_PRELAUNCH_AUDIT'
    for key, name in (('driver', 'driver.py'), ('capture_audit', 'audit.py'),
                      ('source_inspector', 'audit_attempt.py'), ('qualification_gate', 'GATE.md')):
        audit[key] = identity(BASE / 'ordinary_known_answer_v1' / name)
    audit['initializer_inspector'] = identity(BASE / 'preloaded_storage_v2/elf_initializers.py')
    audit['initialized_memory_sha256'] = identity(BASE / 'preloaded_storage_v2/initialized-memory.json')['sha256']
    path.write_text(json.dumps(audit))
    return compiled, prior, numerical, audit, path


class OrdinaryTransportTests(unittest.TestCase):
    def test_accept_actual_preserved_compile_failure_and_successful_compiler(self):
        prior = launcher.verify_compile(BASE / 'preloaded-compile-v1')
        self.assertEqual(prior['receipt'], '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173')
        self.assertEqual(prior['job'], 'preloaded-compile-v1-full3000-operator')
        proof = json.loads((BASE / 'preloaded_storage_v2/storage-certificate.json').read_text())
        self.assertEqual(proof['status'], 'PASS_LOCAL_REQUALIFIED_COMPILED_MATRIX_STORAGE_V2')
        self.assertTrue(proof['original_failure_preserved'])
        self.assertEqual(proof['corrected_inspector'], identity(BASE / 'preloaded_storage_v2/elf_initializers.py'))
        self.assertEqual(proof['corrected_proof'], identity(BASE / 'preloaded_storage_v2/initialized-memory.json'))

    def test_any_other_compile_failure_is_rejected(self):
        root = BASE / 'preloaded-compile-v1'
        result = json.loads((root / 'result.json').read_text())
        original = dict(receipt_sha256=result['receipt_sha256'], operation_returncode=2,
                        operation=json.loads((root / 'retrieved/operation.json').read_text()))
        for kind in ('different_error', 'different_status', 'different_receipt', 'different_exit', 'unexpected_runtime'):
            with self.subTest(kind=kind):
                changed = copy.deepcopy(original)
                if kind == 'different_error': changed['operation']['error'] = 'unrelated failure'
                elif kind == 'different_status': changed['operation']['status'] = 'FAIL_COMPILE'
                elif kind == 'different_receipt': changed['receipt_sha256'] = 'f' * 64
                elif kind == 'different_exit': changed['operation_returncode'] = 0
                else: changed['operation']['runtime_sessions_requested'] = 1
                with patch.object(launcher.s, 'verify_return', return_value=changed):
                    with self.assertRaises(ValueError):
                        launcher.verify_compile(root)

    def test_frozen_payload_is_ordinary_only_and_binds_v2_storage(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            compiled, prior, numerical, audit, path = fixture(root)
            target = root / 'ordinary-runtime-v999'
            packed = {}

            def pack(files):
                packed.update(files)
                return b'synthetic no-execution package'

            with patch.object(launcher, 'verify_compile', return_value=prior), \
                 patch.object(transport, 'check_preflight', return_value=numerical), \
                 patch.object(transport, 'pack', side_effect=pack):
                _, manifest, _ = launcher.freeze(target, compiled, path)
            self.assertEqual(manifest['qualification_scope'], 'ordinary-chi-known-answer-v1')
            self.assertEqual(manifest['initializer_revision'], 'stored-symbol-prefix-v2')
            self.assertEqual(manifest['runtime_sessions'], 1)
            self.assertEqual(manifest['compile_invocations'], 0)
            self.assertEqual(manifest['files']['elf_initializers_v2.py'], audit['initializer_inspector'])
            self.assertEqual(manifest['files']['provenance/initialized-memory-v2.json']['sha256'], audit['initialized_memory_sha256'])
            self.assertIn('provenance/original-initializer-inspector.py', packed)
            self.assertFalse(any('oracle' in name or name.endswith('.csl') for name in packed))
            self.assertFalse(json.loads((target / 'intent.json').read_text())['arm_shutdown'])

    def test_changed_source_or_proof_fails_before_attempt_write(self):
        for field in ('driver', 'capture_audit', 'protocol_checker', 'qualification_gate', 'source_inspector',
                      'initializer_inspector', 'build_files', 'initialized_memory_sha256', 'initializer_manifest_sha256'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                compiled, prior, numerical, audit, path = fixture(root)
                audit[field] = {'bytes': 1, 'sha256': 'f' * 64} if isinstance(audit[field], dict) else 'f' * 64
                path.write_text(json.dumps(audit))
                target = root / 'ordinary-runtime-v999'
                with patch.object(launcher, 'verify_compile', return_value=prior), \
                     patch.object(transport, 'check_preflight', return_value=numerical), \
                     patch.object(launcher.subprocess, 'run') as processes:
                    with self.assertRaises(ValueError):
                        launcher.freeze(target, compiled, path)
                    self.assertFalse(target.exists())
                    processes.assert_not_called()

    def test_failed_or_timed_out_transport_requests_only_one_process(self):
        for outcome in ('failure', 'timeout'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as td:
                target = Path(td) / 'ordinary-runtime-v999'
                manifest = dict(remote_namespace='/unused/synthetic-runtime', deadline_epoch=1, files={})
                prior = dict(job='synthetic-prior', namespace='/unused/synthetic-prior', receipt='0' * 64)

                def freeze(*args):
                    target.mkdir()
                    return b'fake', manifest, prior

                fake = (subprocess.CompletedProcess(args=[], returncode=255) if outcome == 'failure'
                        else subprocess.TimeoutExpired(cmd='MOCK SSH', timeout=2280))
                kw = dict(return_value=fake) if outcome == 'failure' else dict(side_effect=fake)
                with patch.object(launcher, 'freeze', side_effect=freeze), \
                     patch.object(launcher.subprocess, 'run', **kw) as calls, patch('builtins.print'):
                    self.assertEqual(launcher.launch(target, Path(td), Path(td)), 2)
                    self.assertEqual(calls.call_count, 1)
                    self.assertEqual(calls.call_args.kwargs['timeout'], 2280)
                result = json.loads((target / 'result.json').read_text())
                self.assertEqual(result['status'], 'FAIL_TRANSPORT')
                self.assertFalse(result['automatic_retry'])
                self.assertFalse(result['arm_shutdown'])

    def test_runtime_contract_bounds_and_guard_handoff(self):
        source = (BASE / 'ordinary_runtime_remote.py').read_text()
        tree = ast.parse(source)
        compile(source, 'ordinary-runtime-remote', 'exec')
        contract = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'contract')
        expected = {k.arg: ast.literal_eval(k.value) for k in contract.keywords}
        self.assertEqual(expected['status'], 'PASS_PRELOADED_ORDINARY_CHI_PROTOCOL_ONLY')
        self.assertEqual(expected['entrypoint_calls'], 1)
        self.assertEqual(expected['runtime_sessions'], 1)
        self.assertEqual(expected['kahan_entrypoint_calls'], 0)
        self.assertEqual(expected['matrix_h2d_operations'], 0)
        self.assertEqual(source.count("support.command('runtime'"), 1)
        self.assertNotIn("support.command('compile'", source)
        self.assertIn('type(driver.get(k)) is type(v)', source)
        self.assertIn('from elf_initializers_v2 import inspect_build', source)
        code = launcher.bootstrap()
        compile(code, 'ordinary-bootstrap', 'exec')
        self.assertLess(code.index("guard+['begin',job]"), code.index("guard+['received',prior_job"))
        self.assertNotIn("guard+['received',job", code)
        self.assertIn('time.monotonic()+2040', code)
        self.assertIn('time.time()+2100<deadline_epoch', code)
        self.assertEqual(launcher.BOUNDS['runtime_seconds'], 1800)
        self.assertEqual(launcher.BOUNDS['runner_seconds'], 1980)
        self.assertEqual(launcher.BOUNDS['outer_seconds'], 2040)
        self.assertEqual(launcher.BOUNDS['transport_seconds'], 2280)


if __name__ == '__main__':
    print(json.dumps(dict(scope='Offline transport contracts only; no real SSH or scientific execution',
          sources={str(path.relative_to(BASE)): identity(path) for path in (
              Path(__file__), BASE / 'ordinary_runtime_once.py', BASE / 'ordinary_runtime_remote.py',
              BASE / 'ordinary_known_answer_v1/audit_attempt.py')}), indent=2), flush=True)
    unittest.main(verbosity=2)
