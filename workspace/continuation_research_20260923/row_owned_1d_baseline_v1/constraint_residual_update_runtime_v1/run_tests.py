import sys,unittest
sys.dont_write_bytecode=True
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_derivation','test_outer','test_runtime','test_audit'))
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2)
