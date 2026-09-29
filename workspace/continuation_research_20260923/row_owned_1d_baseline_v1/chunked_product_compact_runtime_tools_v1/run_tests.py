"""Run only local synthetic compact-adapter tests."""
import unittest
import test_adapter
import test_driver

suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (test_adapter,test_driver))
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 2)
