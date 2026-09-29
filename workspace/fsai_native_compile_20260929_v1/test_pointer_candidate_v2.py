"""Regression against generic SDK pointer type rejection; source-only checks."""
import importlib.util,json,re,unittest
from pathlib import Path
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('v1_source_tests',H/'test_source.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.C=H/'candidate-v2'
class PointerTests(unittest.TestCase):
    def test_generic_mp_calls_are_explicit_pointer_identifiers(self):
        s=(m.C/'source/kernel.csl').read_text()
        variables=set(re.findall(r'var (\w+): \[\*\]u32 = &\w+;',s))
        self.assertTrue({'export_fsai_tx','export_fsai_rx'}<=variables)
        self.assertNotIn('mp.recv_message(&',s)
        self.assertNotIn('&fsai_tx, 5',s)
        self.assertIn('mp.recv_message(export_fsai_rx,',s)
        self.assertIn('export_fsai_tx, 5, .{ .activate = MP_COMPLETE }',s)
    def test_only_two_call_arguments_changed(self):
        old=(H/'candidate-v1/source/kernel.csl').read_text()
        new=(m.C/'source/kernel.csl').read_text()
        expected=old.replace('&fsai_tx, 5, .{ .activate = MP_COMPLETE }','export_fsai_tx, 5, .{ .activate = MP_COMPLETE }').replace('mp.recv_message(&fsai_rx,','mp.recv_message(export_fsai_rx,')
        self.assertEqual(expected,new)
        a=json.loads((H/'candidate-v1/manifest.json').read_text())['sources']
        b=json.loads((m.C/'manifest.json').read_text())['sources']
        self.assertEqual([n for n in a if a[n]!=b[n]],['kernel.csl'])
if __name__=='__main__':
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(m.SourceTests),unittest.defaultTestLoader.loadTestsFromTestCase(PointerTests)])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
