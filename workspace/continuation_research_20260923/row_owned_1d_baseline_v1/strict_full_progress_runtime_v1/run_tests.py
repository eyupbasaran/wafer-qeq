"""All bounded source/mock tests; no SDK/runtime preparation."""
import sys,unittest
sys.dont_write_bytecode=True
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name)
    for name in ('test_derivation','test_outer','test_audit','test_runtime'))
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2)
