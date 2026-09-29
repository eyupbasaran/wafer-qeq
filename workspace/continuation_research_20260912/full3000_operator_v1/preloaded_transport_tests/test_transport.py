"""Offline preloaded transport regressions; all process/SSH calls are mocked.

These tests exercise prospective binding and custody behavior with synthetic
compile evidence. They do not qualify scientific input, ELFs, or a real runtime.
"""
import ast
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import preloaded_runtime_once as launcher
import runtime_once as transport
from test_runtime_transport import return_fixture


def identity(path):
    return transport.item(path.read_bytes())


def synthetic_compile(root):
    """Small compile evidence; verify_compile is mocked at this boundary."""
    attempt = root / 'compile-fixture'
    retrieved = attempt / 'retrieved'
    retrieved.mkdir(parents=True)
    payload = {'build/bin/fixture.elf': b'synthetic ELF, never parsed or run',
               'process_support.py': b'# synthetic support\n',
               'elf_gate.py': b'# synthetic inspector\n',
               'elf_initializers.py': b'# synthetic initializer inspector\n',
               'initializer-manifest.json': b'{"fixture":true}',
               'memory.json': b'{"memory":"synthetic"}',
               'initialized-memory.json': b'{"initialized":"synthetic"}'}
    for name, raw in payload.items():
        path = retrieved / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    proof = dict(files={name: transport.item(raw) for name, raw in payload.items()})
    proof_path = retrieved / 'retrieval-manifest.json'
    proof_path.write_text(json.dumps(proof))
    prior = dict(job='compile-fixture-job', namespace='/unused/synthetic-prior',
                 receipt=identity(proof_path)['sha256'])
    preflight = dict(sha256='a' * 64)
    audit = dict(status='PASS_PRELOADED_OPERATOR_PRELAUNCH_AUDIT',
                 compile_receipt_sha256=prior['receipt'], input_arrays_sha256=transport.INPUT_SHA,
                 source_ancestry_verified=True, numerical_preflight_sha256=preflight['sha256'],
                 driver=identity(BASE / 'preloaded_known_answer_v1/driver.py'),
                 capture_audit=identity(BASE / 'preloaded_known_answer_v1/audit.py'),
                 protocol_checker=identity(BASE / 'protocol_validation.py'),
                 qualification_gate=identity(BASE / 'preloaded_known_answer_v1/GATE.md'),
                 source_inspector=identity(BASE / 'preloaded_known_answer_v1/audit_attempt.py'),
                 build_files={n: e for n, e in proof['files'].items() if n.startswith('build/')},
                 initialized_memory_sha256=identity(retrieved / 'initialized-memory.json')['sha256'],
                 initializer_manifest_sha256=identity(retrieved / 'initializer-manifest.json')['sha256'])
    audit_path = root / 'prelaunch-audit.json'
    audit_path.write_text(json.dumps(audit))
    return attempt, prior, preflight, audit, audit_path


class PreloadedTransportTests(unittest.TestCase):
    def test_prospective_freeze_binds_closed_build_and_excludes_oracle_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            compiled, prior, numerical, audit, audit_path = synthetic_compile(root)
            target = root / 'preloaded-runtime-v999'
            packed = {}

            def fake_pack(files):
                packed.update(files)
                return b'synthetic transport archive, no execution'

            with patch.object(launcher, 'verify_compile', return_value=prior), \
                 patch.object(transport, 'check_preflight', return_value=numerical), \
                 patch.object(transport, 'pack', side_effect=fake_pack):
                _, manifest, returned_prior = launcher.freeze(target, compiled, audit_path)
            self.assertEqual(returned_prior, prior)
            self.assertEqual(manifest['prelaunch_audit_sha256'], identity(audit_path)['sha256'])
            self.assertEqual(manifest['files']['simulator_driver.py'], audit['driver'])
            self.assertEqual(manifest['files']['fixture/arrays.npz']['sha256'], transport.INPUT_SHA)
            self.assertEqual(manifest['compile_invocations'], 0)
            self.assertEqual(manifest['runtime_sessions'], 1)
            self.assertEqual(manifest['matrix_source'], 'compiled-initializers')
            self.assertFalse(any('oracle' in name or name.endswith('.csl') for name in packed))
            self.assertEqual(set(manifest['files']), set(packed) - {'package-manifest.json'})
            self.assertFalse(json.loads((target / 'intent.json').read_text())['arm_shutdown'])
            with patch.object(launcher, 'verify_compile', return_value=prior), \
                 patch.object(transport, 'check_preflight', return_value=numerical), \
                 patch.object(transport, 'pack', side_effect=fake_pack):
                with self.assertRaises(FileExistsError):
                    launcher.freeze(target, compiled, audit_path)

    def test_stale_prospective_bindings_fail_before_attempt_write(self):
        for field in ('driver', 'capture_audit', 'protocol_checker', 'qualification_gate',
                      'source_inspector', 'build_files',
                      'initialized_memory_sha256', 'initializer_manifest_sha256'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                compiled, prior, numerical, audit, audit_path = synthetic_compile(root)
                audit[field] = {'bytes': 1, 'sha256': 'f' * 64} if isinstance(audit[field], dict) else 'f' * 64
                audit_path.write_text(json.dumps(audit))
                target = root / 'preloaded-runtime-v999'
                with patch.object(launcher, 'verify_compile', return_value=prior), \
                     patch.object(transport, 'check_preflight', return_value=numerical), \
                     patch.object(launcher.subprocess, 'run') as processes:
                    with self.assertRaises(ValueError):
                        launcher.freeze(target, compiled, audit_path)
                    self.assertFalse(target.exists())
                    processes.assert_not_called()

    def test_one_failed_or_timed_out_transport_never_retries_or_arms(self):
        for outcome in ('failure', 'timeout'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as td:
                target = Path(td) / 'preloaded-runtime-v999'
                manifest = dict(remote_namespace='/unused/synthetic-runtime', deadline_epoch=1, files={})
                prior = dict(job='synthetic-prior', namespace='/unused/synthetic-prior', receipt='0' * 64)

                def freeze(*args):
                    target.mkdir()
                    return b'fake', manifest, prior

                fake = (subprocess.CompletedProcess(args=[], returncode=255) if outcome == 'failure'
                        else subprocess.TimeoutExpired(cmd='MOCK SSH', timeout=2880))
                kw = dict(return_value=fake) if outcome == 'failure' else dict(side_effect=fake)
                with patch.object(launcher, 'freeze', side_effect=freeze), \
                     patch.object(launcher.subprocess, 'run', **kw) as calls, patch('builtins.print'):
                    self.assertEqual(launcher.launch(target, Path(td), Path(td)), 2)
                    self.assertEqual(calls.call_count, 1)
                    self.assertEqual(calls.call_args.kwargs['timeout'], 2880)
                result = json.loads((target / 'result.json').read_text())
                self.assertEqual(result['status'], 'FAIL_TRANSPORT')
                self.assertEqual(result['ssh_processes_requested'], 1)
                self.assertFalse(result['automatic_retry'])
                self.assertFalse(result['arm_shutdown'])
                self.assertFalse((target / 'retrieved').exists())

    def test_guard_handoff_order_and_monitored_watchdog_are_runtime_only(self):
        code = launcher.bootstrap()
        compile(code, 'reviewed-preloaded-bootstrap', 'exec')
        begin = code.index("guard+['begin',job]")
        received = code.index("guard+['received',prior_job")
        namespace_write = code.index('root.mkdir(mode=0o700)')
        self.assertLess(begin, received)
        self.assertLess(received, namespace_write)
        self.assertIn("ack['state']['jobs'][job]['phase']=='active'", code)
        self.assertIn("ack['state']['deadline_uptime'] is None", code)
        self.assertIn("status.read_text())['known_terminated'] is True", code)
        self.assertLess(code.index("status.read_text())['known_terminated'] is True"),
                        code.index("guard+['finish',job"))
        tree = ast.parse(code)
        verbs = []
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.left, ast.Name) and node.left.id == 'guard':
                verbs.append(ast.literal_eval(node.right.elts[0]))
        self.assertEqual(sorted(verbs), ['begin', 'finish', 'received', 'status'])
        self.assertIn("guard+['received',prior_job,'--receipt',prior_receipt]", code)
        self.assertNotIn("guard+['received',job", code)
        self.assertIn('time.monotonic()+2640', code)
        self.assertIn('time.monotonic()+60', code)
        self.assertIn('f.read(4096)', code)
        self.assertIn('time.time()+2700<deadline_epoch', code)
        self.assertIn('ConnectionAttempts=1', transport.SSH)

    def test_runner_watchdog_contract_and_prelaunch_schema_agree(self):
        remote_source = (BASE / 'preloaded_runtime_remote.py').read_text()
        module = ast.parse(remote_source)
        assignment = next(n for n in module.body if isinstance(n, ast.Assign)
                          and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'BOUNDS')
        remote_bounds = {keyword.arg: ast.literal_eval(keyword.value)
                         for keyword in assignment.value.keywords if keyword.arg != 'trace_limit_bytes'}
        self.assertEqual(remote_bounds, {k:v for k,v in launcher.BOUNDS.items() if k != 'trace_limit_bytes'})
        b = launcher.BOUNDS
        self.assertLess(b['runtime_seconds'] + 120, b['runner_seconds'])
        self.assertLess(b['runner_seconds'], b['outer_seconds'])
        self.assertLess(b['outer_seconds'] + 120, b['transport_seconds'])
        self.assertEqual(remote_source.count("support.command('runtime'"), 1)
        self.assertNotIn("support.command('compile'", remote_source)
        self.assertIn('matrix_h2d_operations=0', remote_source)
        self.assertIn('type(driver.get(k)) is type(v)', remote_source)
        audit_source = (BASE / 'preloaded_known_answer_v1/audit_attempt.py').read_text()
        self.assertIn("package['prelaunch_audit_sha256']", audit_source)
        self.assertNotIn("package['preflight_sha256']", audit_source)

    def test_retrieved_capture_rejects_unresolved_custody_and_changed_build(self):
        for defect in ('custody', 'build'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'return'
                intended, completion, _ = return_fixture(root)
                path = root / ('logs/runtime.status.json' if defect == 'custody' else 'build/bin/out.elf')
                path.write_bytes(b'{"known_terminated":false}' if defect == 'custody' else b'changed ELF')
                receipt = json.loads((root / 'retrieval-manifest.json').read_text())
                receipt['files'][path.relative_to(root).as_posix()] = identity(path)
                (root / 'retrieval-manifest.json').write_text(json.dumps(receipt))
                with self.assertRaises(ValueError):
                    transport.verify_return(root, intended, completion['job'], completion)


if __name__ == '__main__':
    print(json.dumps(dict(scope='Offline transport contracts only; no real SSH or scientific execution',
          sources={str(path.relative_to(BASE)): identity(path) for path in (
              Path(__file__), BASE / 'preloaded_runtime_once.py', BASE / 'preloaded_runtime_remote.py',
              BASE / 'runtime_once.py', BASE / 'io_diagnostic_once.py',
              BASE / 'preloaded_known_answer_v1/audit_attempt.py')}), indent=2), flush=True)
    unittest.main(verbosity=2)
