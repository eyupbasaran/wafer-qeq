"""Offline transport regressions. No SDK, SSH, compiler or simulator execution."""
import ast
import base64
import copy
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import runtime_once as launcher


def archive(entries):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        for name, value in entries:
            member = tarfile.TarInfo(name)
            if isinstance(value, bytes):
                member.size = len(value)
                tar.addfile(member, io.BytesIO(value))
            else:
                member.type = value[0]
                member.linkname = '/outside'
                tar.addfile(member)
    return buf.getvalue()


def return_fixture(root, runtime=True):
    operation = dict(status='PASS_RUNTIME_PROTOCOL_ONLY', compile_invocations=0,
                     runtime_sessions_requested=int(runtime))
    frozen = {'simulator_driver.py': b'fixture only', 'build/bin/out.elf': b'ELF fixture only'}
    intended = dict(files={name: launcher.item(data) for name, data in frozen.items()})
    files = dict(frozen)
    files['package-manifest.json'] = json.dumps(intended).encode()
    files['operation.json'] = json.dumps(operation).encode()
    if runtime:
        files['logs/runtime.status.json'] = json.dumps(dict(known_terminated=True)).encode()
    completion = dict(job='runtime-v999-full3000-operator', returncode=0,
                      guard_phase='awaiting_results', shutdown_armed=False)
    manifest = dict(completion, files={n: launcher.item(v) for n, v in files.items()},
                    excluded_temporary_files={})
    files['retrieval-manifest.json'] = json.dumps(manifest).encode()
    launcher.unpack_evidence(archive(list(files.items())), root)
    return intended, completion, files


class RuntimeTransportTests(unittest.TestCase):
    def test_actual_preflight_identity_and_local_only_references(self):
        checked = launcher.check_preflight(launcher.HERE / 'numerical-oracle-v1/manifest.json')
        self.assertEqual(checked['sha256'], '6d00cff4c20eb3e34ec98b2761109c84d32b2d921eb279fcc9c567334fb652f3')
        self.assertEqual(checked['acceptance_bound_depth'], 117)
        self.assertIn('oracle_archive', checked)

    def test_exact_actual_compiled_payload(self):
        files = launcher.payload_files()
        self.assertEqual(sum(n.startswith('build/') for n in files), 1018)
        self.assertEqual(launcher.sha(files['fixture/arrays.npz']), launcher.INPUT_SHA)
        self.assertFalse(any('oracle' in n or n.endswith('.csl') for n in files))
        self.assertNotIn('compile_remote.py', files)

    def test_safe_archive_unpack_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / 'new'
            raw = archive([('folder/file', b'bytes')])
            launcher.unpack_evidence(raw, target)
            self.assertEqual((target / 'folder/file').read_bytes(), b'bytes')
            with self.assertRaises(FileExistsError):
                launcher.unpack_evidence(raw, target)

    def test_noncanonical_paths_rejected_before_target_creation(self):
        for name in ('../escape', '/absolute', 'C:relative', 'a\\b', 'a/./b', './a', '.'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as td:
                target = Path(td) / 'new'
                with self.assertRaises(ValueError):
                    launcher.unpack_evidence(archive([(name, b'x')]), target)
                self.assertFalse(target.exists())

    def test_duplicate_symlink_and_hardlink_rejected(self):
        for entries in ([('a', b'x'), ('a', b'y')], [('a', (tarfile.SYMTYPE,))], [('a', (tarfile.LNKTYPE,))]):
            with self.subTest(entries=entries), tempfile.TemporaryDirectory() as td:
                with self.assertRaises(ValueError):
                    launcher.unpack_evidence(archive(entries), Path(td) / 'new')

    def test_unpacked_budget_rejected(self):
        with tempfile.TemporaryDirectory() as td, patch.object(launcher, 'MAX_RETURN', 3):
            with self.assertRaises(ValueError):
                launcher.unpack_evidence(archive([('a', b'four')]), Path(td) / 'new')

    def test_complete_return_authentication(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'return'
            intended, completion, _ = return_fixture(root)
            result = launcher.verify_return(root, intended, completion['job'], completion)
            self.assertEqual(result['operation']['runtime_sessions_requested'], 1)
            self.assertEqual(result['operation_returncode'], 0)

    def test_changed_original_and_missing_file_rejected(self):
        for action in ('changed', 'missing', 'extra'):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'return'
                intended, completion, _ = return_fixture(root)
                if action == 'changed':
                    (root / 'simulator_driver.py').write_bytes(b'changed')
                elif action == 'missing':
                    (root / 'simulator_driver.py').unlink()
                else:
                    (root / 'extra').write_bytes(b'extra')
                with self.assertRaises(ValueError):
                    launcher.verify_return(root, intended, completion['job'], completion)

    def test_termination_and_shutdown_contracts_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'return'
            intended, completion, files = return_fixture(root)
            for key, value in (('shutdown_armed', True), ('job', 'other'), ('guard_phase', 'countdown')):
                altered = dict(completion, **{key: value})
                with self.assertRaises(ValueError):
                    launcher.verify_return(root, intended, completion['job'], altered)
            status = root / 'logs/runtime.status.json'
            status.write_text(json.dumps(dict(known_terminated=False)))
            manifest = json.loads((root / 'retrieval-manifest.json').read_text())
            manifest['files']['logs/runtime.status.json'] = launcher.item(status.read_bytes())
            (root / 'retrieval-manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'termination'):
                launcher.verify_return(root, intended, completion['job'], completion)

    def test_single_ssh_no_guard_acknowledgement(self):
        module = ast.parse(Path(launcher.__file__).read_text())
        popens = [n for n in ast.walk(module) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Attribute) and n.func.attr == 'Popen']
        self.assertEqual(len(popens), 1)
        tree = ast.parse(launcher.BOOTSTRAP)
        guard_verbs = []
        for n in ast.walk(tree):
            if isinstance(n, ast.BinOp) and isinstance(n.left, ast.Name) and n.left.id == 'guard':
                guard_verbs.append(ast.literal_eval(n.right.elts[0]))
        self.assertEqual(sorted(guard_verbs), ['begin', 'finish', 'status'])
        self.assertIn('ConnectionAttempts=1', launcher.SSH)
        self.assertIn("state['state']['phase']!='poweroff_requested'", launcher.BOOTSTRAP)
        self.assertNotIn("not state['state']['requested']", launcher.BOOTSTRAP)

    def test_failed_transport_is_one_process_without_retry(self):
        with tempfile.TemporaryDirectory() as td:
            attempt = Path(td) / 'runtime-v999'
            manifest = dict(remote_namespace='/unused', deadline_epoch=1, files={})

            def fake_freeze(*args):
                attempt.mkdir()
                return b'fake package', manifest

            class FailedProcess:
                returncode = 255

                def communicate(self, *args, **kwargs):
                    pass

                def poll(self):
                    return self.returncode

            with (patch.object(launcher, 'freeze', fake_freeze), patch.object(
                    launcher.subprocess, 'Popen', return_value=FailedProcess()) as popen,
                    patch('builtins.print')):
                self.assertEqual(launcher.launch(attempt, Path(td) / 'unused'), 2)
                self.assertEqual(popen.call_count, 1)
            result = json.loads((attempt / 'result.json').read_text())
            self.assertEqual(result['status'], 'FAIL_TRANSPORT')
            self.assertFalse(result['acknowledge_guard'])
            self.assertFalse(result['arm_shutdown'])

    def test_watchdog_nesting_and_runtime_command_scope(self):
        bounds = launcher.BOUNDS
        self.assertLess(bounds['runtime_seconds'] + 20, bounds['runner_seconds'])
        self.assertLess(bounds['runner_seconds'], bounds['outer_seconds'])
        self.assertLess(bounds['outer_seconds'] + 90, bounds['transport_seconds'])
        source = (launcher.HERE / 'runtime_remote.py').read_text()
        compile(source, 'runtime_remote.py', 'exec')
        self.assertNotIn('FRONTEND', source)
        self.assertNotIn('--arch=', source)
        self.assertEqual(source.count("support.command('runtime'"), 1)
        self.assertNotIn("support.command('compile'", source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
