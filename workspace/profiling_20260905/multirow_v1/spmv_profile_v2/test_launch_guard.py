"""Local launch-prerequisite tests using synthetic receipts and mocked transport.

No SSH, packaging, SDK, compiler or scientific execution. Temporary receipt
files exercise control flow only and are never treated as device evidence.
"""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


SOURCE = Path(__file__).with_name('manage.py')
MACRO_PACKAGE_PIN = '4354f9209c34cb56958abee5ccea7bb3376fe96b4ea59e9a3ff5c2fecc268f1f'


def load_manager(optimization=0):
    module = types.ModuleType('synthetic_spmv_launch_guard_manager')
    module.__file__ = str(SOURCE.resolve())
    exec(compile(SOURCE.read_bytes(), str(SOURCE), 'exec', optimize=optimization), module.__dict__)
    return module


def fixture(root, *, analysis_missing=False, check_missing=False,
            analysis_change=None, check_change=None):
    here = root / 'spmv_profile_v2'
    here.mkdir()
    macro = root / 'raw_timeline_v1/analysis-v1'
    macro.mkdir(parents=True)
    analysis = {'status': 'eight-captures-validated',
                'comparison': {'all_attribution_gates_pass': True}}
    if analysis_change:
        analysis_change(analysis)
    analysis_bytes = json.dumps(analysis, sort_keys=True).encode()
    check = {'status': 'passed',
             'analysis_sha256': hashlib.sha256(analysis_bytes).hexdigest(),
             'package_manifest_sha256': MACRO_PACKAGE_PIN,
             'comparison': {'all_attribution_gates_pass': True}}
    if check_change:
        check_change(check)
    for name, value, missing in (
            ('analysis.json', analysis_bytes, analysis_missing),
            ('independent-recheck-v1.json', json.dumps(check, sort_keys=True).encode(), check_missing)):
        if not missing:
            with (macro / name).open('xb') as stream:
                stream.write(value)
    with (here / 'package-v1.tar.gz').open('xb') as stream:
        stream.write(b'SYNTHETIC ARCHIVE BYTES; NOT A DEPLOYABLE PACKAGE')
    return here, macro


class LaunchGuardTests(unittest.TestCase):
    def patched_manager(self, stack, here, *, returncode=0, error=None):
        manager = load_manager()
        transport = Mock(return_value=types.SimpleNamespace(
            returncode=returncode, stdout=b'{"synthetic": true}', stderr=b''), side_effect=error)
        stack.enter_context(patch.object(manager, 'HERE', here))
        stack.enter_context(patch.object(manager, 'subprocess', types.SimpleNamespace(run=transport)))
        stack.enter_context(patch.object(manager, 'print', Mock(), create=True))
        return manager, transport

    def rejection_case(self, **changes):
        with tempfile.TemporaryDirectory(prefix='qeq-spmv-launch-guard-') as temporary, ExitStack() as stack:
            here, _ = fixture(Path(temporary), **changes)
            manager, transport = self.patched_manager(stack, here)
            with self.assertRaises((AssertionError, FileNotFoundError)):
                manager.deploy()
            transport.assert_not_called()
            self.assertFalse((here / 'launch-intent-v1.json').exists())
            self.assertFalse((here / 'deploy-v1.json').exists())

    def test_missing_macro_analysis_or_check_blocks_transport(self):
        for missing in ('analysis_missing', 'check_missing'):
            with self.subTest(missing=missing):
                self.rejection_case(**{missing: True})

    def test_incomplete_macro_blocks_transport(self):
        self.rejection_case(analysis_change=lambda value: value.update(status='partial'))

    def test_failed_macro_gates_block_transport(self):
        for failed in (False, 1):
            with self.subTest(gate=failed):
                self.rejection_case(analysis_change=lambda value: value['comparison'].update(
                    all_attribution_gates_pass=failed))

    def test_failed_independent_status_blocks_transport(self):
        self.rejection_case(check_change=lambda value: value.update(status='failed'))

    def test_failed_independent_gates_block_transport(self):
        for failed in (False, 1):
            with self.subTest(gate=failed):
                self.rejection_case(check_change=lambda value: value['comparison'].update(
                    all_attribution_gates_pass=failed))

    def test_mismatched_independent_analysis_hash_blocks_transport(self):
        self.rejection_case(check_change=lambda value: value.update(analysis_sha256='0' * 64))

    def test_wrong_macro_package_pin_blocks_transport(self):
        self.rejection_case(check_change=lambda value: value.update(package_manifest_sha256='0' * 64))

    def test_existing_launch_intent_blocks_transport_without_clobber(self):
        with tempfile.TemporaryDirectory(prefix='qeq-spmv-launch-guard-') as temporary, ExitStack() as stack:
            here, _ = fixture(Path(temporary))
            intent = here / 'launch-intent-v1.json'
            preserved = b'preserved earlier attempt\x00\xff'
            with intent.open('xb') as stream:
                stream.write(preserved)
            manager, transport = self.patched_manager(stack, here)
            with self.assertRaises(FileExistsError):
                manager.deploy()
            transport.assert_not_called()
            self.assertEqual(intent.read_bytes(), preserved)
            self.assertFalse((here / 'deploy-v1.json').exists())

    def transport_case(self, returncode=0, error=None):
        with tempfile.TemporaryDirectory(prefix='qeq-spmv-launch-guard-') as temporary, ExitStack() as stack:
            here, macro = fixture(Path(temporary))
            manager, transport = self.patched_manager(stack, here, returncode=returncode, error=error)
            if returncode or error:
                with self.assertRaises(SystemExit) as caught:
                    manager.deploy()
                self.assertEqual(caught.exception.code, 1)
            else:
                manager.deploy()
            self.assertEqual(transport.call_count, 1)
            archive = here / 'package-v1.tar.gz'
            self.assertEqual(transport.call_args.args,
                             (manager.remote(manager.LAUNCH, manager.REMOTE_ROOT, manager.sha(archive)),))
            self.assertEqual(transport.call_args.kwargs,
                             {'input': archive.read_bytes(), 'capture_output': True, 'timeout': 120})
            intent = json.loads((here / 'launch-intent-v1.json').read_text())
            self.assertFalse(intent['automatic_retry'])
            self.assertEqual(intent['scope'], '4-builds-8-matched-spmv-captures')
            self.assertEqual(intent['archive_sha256'], manager.sha(archive))
            self.assertEqual(intent['prerequisite_macro_analysis_sha256'], manager.sha(macro / 'analysis.json'))
            self.assertEqual(intent['prerequisite_macro_independent_check_sha256'],
                             manager.sha(macro / 'independent-recheck-v1.json'))
            record = json.loads((here / 'deploy-v1.json').read_text())
            self.assertEqual(record['returncode'], None if error else returncode)
            if error:
                self.assertIn('error', record)
                self.assertEqual(record['remote_state'], 'unknown; inspect read-only')
            preserved = {name: (here / name).read_bytes()
                         for name in ('launch-intent-v1.json', 'deploy-v1.json')}
            with self.assertRaises(FileExistsError):
                manager.deploy()
            self.assertEqual(transport.call_count, 1)
            for name, data in preserved.items():
                self.assertEqual((here / name).read_bytes(), data)

    def test_valid_prerequisites_permit_one_transport_and_no_reentry(self):
        self.transport_case()

    def test_failed_transport_exit_is_preserved_without_retry(self):
        self.transport_case(returncode=255)

    def test_transport_timeout_is_preserved_without_retry(self):
        self.transport_case(error=subprocess.TimeoutExpired(['synthetic-ssh'], 120))

    def test_optimized_bytecode_rejected_before_io_or_transport(self):
        for operation in ('deploy', 'package'):
            with self.subTest(operation=operation), ExitStack() as stack:
                manager = load_manager(optimization=1)
                transport, sha = Mock(), Mock(side_effect=AssertionError('Unexpected file read'))
                stack.enter_context(patch.object(manager, 'sys', types.SimpleNamespace(
                    flags=types.SimpleNamespace(optimize=1))))
                stack.enter_context(patch.object(manager, 'subprocess', types.SimpleNamespace(run=transport)))
                stack.enter_context(patch.object(manager, 'sha', sha))
                with self.assertRaisesRegex(RuntimeError, 'assertions enabled'):
                    getattr(manager, operation)()
                transport.assert_not_called()
                sha.assert_not_called()


if __name__ == '__main__':
    unittest.main()
