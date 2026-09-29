"""Offline real-baseline validation of comparison plumbing, no remote action."""
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('comparison_validation',HERE/'compare_full.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class Tests(unittest.TestCase):
    def test_real_baseline_custody_and_math(self):
        r,build,entry,arrays=m.verify(m.BASE,5)
        self.assertEqual(r['receipt_sha256'],'dbfdf5bb3b14691e77e894da1bf2e710e6820333c07065e65fc1cef63753c75a')
        self.assertEqual(r['root_instrumented_cycles'],765425)
        self.assertEqual(len(build),1518)
        self.assertEqual(entry['bytes'],1228)
        self.assertEqual(arrays['pilot_vectors'].shape,(1500,8))
        self.assertTrue(r['audit']['math']['hp_pass'])

    def test_wrong_thread_setting_rejected(self):
        with self.assertRaisesRegex(ValueError,'Actual simulator threads'):m.verify(m.BASE,2)

    def test_new_scripts_parse(self):
        for filename in ('compare_compact.py','prepare_compact_transport.py','compact_audit.py'):
            compile((HERE/filename).read_text(),filename,'exec')

if __name__=='__main__':unittest.main()
