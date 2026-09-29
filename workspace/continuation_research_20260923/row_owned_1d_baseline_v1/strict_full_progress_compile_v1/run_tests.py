"""One bounded local test process; no remote operation."""
import unittest
suite=unittest.defaultTestLoader.discover('.',pattern='test_*.py')
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2)
