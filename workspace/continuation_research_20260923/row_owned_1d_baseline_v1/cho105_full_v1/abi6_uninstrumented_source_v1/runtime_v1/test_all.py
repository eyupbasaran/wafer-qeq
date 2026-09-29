"""Run retained terminal/mocked SDK and additive source tests; no native work."""
import sys,unittest
sys.dont_write_bytecode=True
import test_audit,test_runtime,test_derivation
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (test_audit,test_runtime,test_derivation))
if __name__=='__main__':raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2)
