"""Synthetic binding/import tests only; no quality products or frozen input loads."""
import hashlib
import importlib.util
from pathlib import Path
from types import CodeType, SimpleNamespace
import unittest
from unittest import mock

import pilot_quality_diagnostics as adapter


def original_module():
    spec = importlib.util.spec_from_file_location('_grid_quality_v1_adapter_test_baseline', adapter.ORIGINAL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_identity(code):
    return (code.co_code, code.co_names, code.co_varnames,
            tuple(code_identity(v) if isinstance(v, CodeType) else v for v in code.co_consts))


def binding_fixture(module):
    auditor = SimpleNamespace(PASS='PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY',
        KERNEL_SHA='1'*64, FRAGMENT_SHA='2'*64, NATIVE_SHA='3'*64,
        HELPER_PINS={'protocol': ('unused', '4'*64)})
    capture = dict(bytes=1234, sha256='a'*64)
    receipt_sha = 'b'*64
    receipt = dict(job=module.RUNTIME_JOB, returncode=0, guard_phase='awaiting_results',
                   shutdown_armed=False, files={module.CAPTURE_NAME: capture})
    audited = dict(status=auditor.PASS, capture=capture, supplied_receipt_sha256=receipt_sha,
        geometry=dict(width=50, height=30, owners=1500, local_size=2, n=3000),
        protocol_timing=dict(status='PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY', complete_capture=True),
        math=dict(hp_pass=True, h_products=[dict(epoch=1, accepted=True), dict(epoch=2, accepted=True)],
            replay=dict(status='PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY', local_contributions_checked=True,
                        global_reduction_checked=True, scalar_accuracy_certified=False)),
        local_sources={name: dict(sha256=digest) for name, digest in
            [('kernel', auditor.KERNEL_SHA), ('fragment', auditor.FRAGMENT_SHA), ('native', auditor.NATIVE_SHA)]},
        audit_helpers={'protocol': dict(sha256='4'*64)})
    return capture, receipt, receipt_sha, audited, auditor


class QualityAdapterTests(unittest.TestCase):
    def test_original_file_unchanged(self):
        before = adapter.ORIGINAL.read_bytes()
        adapter.load_original()
        self.assertEqual(adapter.ORIGINAL.read_bytes(), before)
        self.assertEqual(hashlib.sha256(before).hexdigest(), adapter.ORIGINAL_SHA)

    def test_original_file_and_sibling_paths_preserved(self):
        module = adapter.load_original()
        self.assertEqual(Path(module.__file__), adapter.ORIGINAL)
        self.assertEqual(module.__name__, adapter.MODULE_NAME)
        self.assertEqual(module.HERE, adapter.ORIGINAL.parent)
        self.assertEqual(module.AUDITOR_PATH, adapter.ORIGINAL.parent / 'audit_pilot_capture.py')
        self.assertEqual(module.quality.__code__.co_filename, str(adapter.ORIGINAL))

    def test_matching_v2_receipt_accepted(self):
        module = adapter.load_original()
        result = module.validate_binding(*binding_fixture(module))
        self.assertTrue(result['complete_audit_bound'])
        self.assertFalse(result['remote_process_custody_reverified'])

    def test_v1_receipt_rejected(self):
        module = adapter.load_original()
        args = binding_fixture(module)
        args[1]['job'] = adapter.ORIGINAL_JOB
        with self.assertRaisesRegex(ValueError, 'runtime receipt identity'):
            module.validate_binding(*args)

    def test_original_v1_module_still_has_original_gate(self):
        module = adapter.load_original()
        original = original_module()
        self.assertEqual(original.RUNTIME_JOB, adapter.ORIGINAL_JOB)
        self.assertEqual(module.RUNTIME_JOB, adapter.RUNTIME_JOB)
        self.assertTrue(original.validate_binding(*binding_fixture(original))['complete_audit_bound'])
        with self.assertRaisesRegex(ValueError, 'runtime receipt identity'):
            original.validate_binding(*binding_fixture(module))

    def test_formulas_cli_and_all_functions_unchanged(self):
        module, original = adapter.load_original(), original_module()
        for name, value in vars(original).items():
            if name.startswith('__') or name == 'RUNTIME_JOB':
                continue
            actual = getattr(module, name)
            if callable(value) and hasattr(value, '__code__'):
                self.assertEqual(code_identity(actual.__code__), code_identity(value.__code__), name)
            else:
                self.assertEqual(actual, value, name)
        self.assertEqual(module.quality.__globals__['RUNTIME_JOB'], adapter.RUNTIME_JOB)
        self.assertEqual(original.quality.__globals__['RUNTIME_JOB'], adapter.ORIGINAL_JOB)

    def test_original_tamper_rejected_before_execution(self):
        with mock.patch.object(Path, 'read_bytes', return_value=b'tampered source'), \
             mock.patch.object(adapter.importlib.util, 'module_from_spec') as loader:
            with self.assertRaisesRegex(ValueError, 'SHA256 mismatch'):
                adapter.load_original()
            loader.assert_not_called()

    def test_cli_delegates_arguments_and_returncode(self):
        delegate = mock.Mock(return_value=7)
        argv = ['--capture', 'synthetic-no-file']
        with mock.patch.object(adapter, 'load_original', return_value=SimpleNamespace(main=delegate)) as load:
            self.assertEqual(adapter.main(argv), 7)
        load.assert_called_once_with()
        delegate.assert_called_once_with(argv)

    def test_failed_v2_receipt_is_not_promoted(self):
        module = adapter.load_original()
        args = binding_fixture(module)
        args[1]['returncode'] = 2
        with self.assertRaisesRegex(ValueError, 'runtime receipt identity'):
            module.validate_binding(*args)


if __name__ == '__main__':
    unittest.main()
