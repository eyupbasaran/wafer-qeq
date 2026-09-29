import unittest
import derive as d
from unittest import mock

class Tests(unittest.TestCase):
    def test_exact_future_predecessor(self):
        self.assertEqual(d.b.PRIOR.name,'runtime_control_abi6_v3')
        self.assertEqual(d.PRIOR_JOB,'qeq-cho105-abi6-full-runtime-v3-20260923')
        for x in (None,'placeholder'):
            with self.assertRaises(ValueError):d.predecessor(x)
    def test_real_nested_import_and_compiler_scope(self):
        with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            out=d.outputs()
        for n,raw in out.items():compile(raw,n,'exec')
        for phrase in ('compile_seconds=1200','--max-parallelism=2',"memory['stored_compute_images']==1000", "memory['max_low_memory_end']<=48128",'data.inspect_build'):
            self.assertIn(phrase,out['remote.py'].decode())
        self.assertIn(d.PRIOR_JOB,out['control.py'].decode())
        self.assertIn('naive-hp-subphase-compile-v3',out['lifecycle.py'].decode())
        self.assertIn('os.getuid()==1000',out['remote.py'].decode())
        self.assertFalse((d.HERE/'control.py').exists())
    def test_parent_bound(self):
        self.assertEqual(d.ident(d.PARENT.read_bytes())['sha256'],d.PARENT_SHA)
        self.assertEqual(d.qualification_paths()['preserved-compile-v1-adapter'],d.PARENT)
if __name__=='__main__':unittest.main(verbosity=2)
