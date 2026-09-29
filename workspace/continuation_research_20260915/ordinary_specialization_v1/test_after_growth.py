import ast,importlib.util,json,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
new=load('growth_launcher',HERE/'launch_after_growth.py')
oldtests=load('preserved_source_tests',HERE/'test_launch_once.py')
oldtests.launch=new;oldtests.remote=new.remote
class GrowthTests(unittest.TestCase):
    def test_unchanged_remote_except_prior_receipt_and_namespace(self):
        expected=(HERE/'remote_once.py').read_bytes().replace(
            b'd61f46bddaa429f61c8ff29fd34e1d59293e9f6558a81d702e32fbfca7407b5d',
            b'8cddf6254a6f3e7d986abefe6df936bb48cc1d1cb59914d1cdaf17aa31b50ef6').replace(
            b'/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v1',
            b'/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v2')
        self.assertEqual(expected,(HERE/'remote_after_growth.py').read_bytes())
    def test_prior_failure_and_complete_custody(self):
        with patch.object(new.subprocess,'run',side_effect=AssertionError('No network')):
            prior=new.prior();files,_,g=new.payload(HERE/'candidate-v1')
        self.assertEqual(prior['job'],'resident-ordinary-specialized-compile-v1-20260915')
        self.assertEqual(g['output_kernel']['sha256'],'b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7')
        self.assertEqual(files['remote_once.py'],(HERE/'remote_after_growth.py').read_bytes())
    def test_old_attempt_cannot_be_reused(self):
        with self.assertRaises(ValueError):new.launch(HERE/'candidate-v1',HERE/'compile-v1')
    def test_growth_completed_and_identity(self):
        r=json.loads((HERE/'disk-growth-v1/result.json').read_text())
        self.assertEqual(r['status'],'PASS_ROOT_EXT4_EXPANDED');self.assertGreater(r['free_bytes'],20*1024**3)
        self.assertTrue(r['shutdown_cancelled'])
    def test_single_process_and_preserved_deadline(self):
        tree=ast.parse((HERE/'launch_after_growth.py').read_text())
        calls=[x for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)
               and isinstance(x.func.value,ast.Name) and x.func.value.id=='subprocess' and x.func.attr=='run']
        self.assertEqual(len(calls),1);self.assertEqual(new.SSH[-2],'ubuntu@13.60.240.29')
        self.assertEqual(new.SESSION_DEADLINE_EPOCH,1789478100)
        self.assertEqual(new.remote.BOUNDS['compile_seconds'],240)
        self.assertIn("guard+['begin',job]",new.bootstrap())
        self.assertNotIn("guard+['received'",new.bootstrap())
def load_tests(loader,tests,pattern):
    tests.addTests(loader.loadTestsFromTestCase(oldtests.SourceTests));return tests
if __name__=='__main__':unittest.main(verbosity=2)
