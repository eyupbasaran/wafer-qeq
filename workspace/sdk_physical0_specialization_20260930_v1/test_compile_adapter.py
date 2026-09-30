"""Local inspection tests only. Importing does not prepare or launch a job."""
import unittest
import compile_once as c


class AdapterTests(unittest.TestCase):
    def test_01_exact_derivation_and_syntax(self):
        source=c.derived_source()
        compile(source,'derived-test','exec')
        self.assertNotIn('candidate[\'abi\']==31',source)
        self.assertNotIn('accumulation_policy',source)
        self.assertIn("cm['abi']==28",source)
        self.assertIn('len(actual)==1009',source)

    def test_02_deadlines_and_one_shot(self):
        m=c.derive()
        self.assertLess(m.FREEZE+4380,m.END)
        self.assertEqual(m.END,1790731800)
        source=c.derived_source()
        for text in ('assert not OUT.exists()', 'max_compile_invocations=1',
                     'simulator_authorized=False', 'compile_seconds=1200',
                     'outer_supervisor_seconds=1440', "observed['observed_epoch']<120"):
            self.assertIn(text,source)

    def test_03_remote_geometry_and_no_runtime(self):
        m=c.derive()
        raw=m.pinned('remote_compile.py').decode()
        for text in ("'nrows': 3000", "'pcols': 40", "'prows': 25", "--fabric-dims=47,27",
                     "runtime_sessions_requested=0", "<=48128", 'reserve_bytes=1024'):
            self.assertIn(text,raw)
        self.assertNotIn('SdkRuntime(',raw)

    def test_04_all_dependency_pins(self):
        m=c.derive()
        for name in m.PINS:m.pinned(name)


if __name__=='__main__':unittest.main(verbosity=2)
