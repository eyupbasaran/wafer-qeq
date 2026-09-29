"""Inherited source/toy checks plus an exact one-line clock correction test."""
import unittest
import derive_clock_v2 as revised
from test_source_mirror import SourceMirrorTests


class RevisedSourceMirrorTests(SourceMirrorTests):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = revised.derive()
        cls.kernel = cls.new['kernel.csl'].decode()

    def test_only_clock_enable_removed_from_preserved_preview(self):
        _, previous = revised.parent.derive()
        self.assertEqual(self.new['kernel.csl'].decode().replace(revised.AFTER, revised.BEFORE),
                         previous['kernel.csl'].decode())
        self.assertEqual({n for n in previous if previous[n] != self.new[n]}, {'kernel.csl'})
        self.assertEqual(self.kernel.count('timestamp.enable_tsc();'), 1)
        self.assertIn('timestamp.enable_tsc(); aux_clock_at(0);\n    aux_reduce(100, 0.0, 0.0);', self.kernel)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RevisedSourceMirrorTests)
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
