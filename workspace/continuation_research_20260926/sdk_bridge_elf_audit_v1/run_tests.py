"""Run bounded local read-only initializer/admission test suites."""
import unittest
import test_audit
import test_admission

suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(test_audit),
                          unittest.defaultTestLoader.loadTestsFromModule(test_admission)])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 2)
