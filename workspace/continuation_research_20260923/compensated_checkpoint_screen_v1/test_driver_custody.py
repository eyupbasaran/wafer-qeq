"""Replay the existing adversarial driver/custody tests with new compiled binding.

No SDK, remote process or H multiplication. One real build-binding test replaces
the parent's old-build test; all other driver/custody cases are inherited.
"""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import derive as derivation


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def main():
    here = Path(__file__).resolve().parent
    old = derivation.OLD / 'driver'
    driver = load(here / 'driver/driver.py', 'compensated_driver_under_test')
    audit = load(here / 'driver/audit_capture.py', 'compensated_audit_under_test')
    parent_derive = load(old / 'derive.py', 'original_checkpoint_driver_derivation')
    with patch.dict(sys.modules, {'driver': driver, 'derive': parent_derive, 'audit_capture': audit}):
        tests = load(old / 'test_driver.py', 'compensated_inherited_driver_tests')
        with patch.dict(sys.modules, {'test_driver': tests}):
            audits = load(old / 'test_audit_capture.py', 'compensated_inherited_custody_tests')
    # Test code's HERE controls only temporary files and fixture/source reads.
    # Keep its old fixture/test context; the actual driver reads its new siblings.
    def actual_compensated_build(self):
        compiled = derivation.COMPILE
        result = driver.verify_build(compiled / 'build', compiled / 'retrieval-manifest.json')
        self.assertEqual(result['receipt_sha256'], driver.COMPILE_RECEIPT_SHA)
        self.assertGreater(result['authenticated_original_files'], 1000)
        arrays = self.op.load_fixture(parent_derive.PARENT.parent / 'partition_candidate_v1/input-v1')
        self.assertEqual(arrays['global_rhs_bits'].shape, (3000, 2))
    tests.DriverTests.test_actual_reusable_build_receipt_and_matrix_fixture = actual_compensated_build
    # Synthetic custody evidence copies the executed files via HERE. Redirect
    # those reads to the derived driver directory while retaining test temp paths.
    audits.HERE = here / 'driver'
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.loadTestsFromTestCase(tests.DriverTests),
                               loader.loadTestsFromTestCase(audits.CaptureAuditTests)])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
