import unittest
import derive as d

class Tests(unittest.TestCase):
    def test_only_exact_closed_abi6v2_predecessor(self):
        self.assertEqual(d.PRIOR_JOB,'qeq-cho105-abi6-full-runtime-v2-20260923')
        self.assertEqual(d.PRIOR_NAMESPACE,'/home/ubuntu/qeq-cho105-abi6-full-20260923-runtime-v2')
        self.assertEqual(d.b.PRIOR.name,'runtime_control_abi6_v2')
        for x in (None,'placeholder'):
            with self.assertRaises(ValueError):d.predecessor(x)

    def test_fixed_compiler_and_initializer_gates(self):
        out=d.outputs()
        for n,s in out.items():compile(s,n,'exec')
        r=out['remote.py'].decode()
        for phrase in ('compile_seconds=1200','--max-parallelism=2',"memory['stored_compute_images']==1000", "memory['max_low_memory_end']<=48128",'data.inspect_build'):
            self.assertIn(phrase,r)
        self.assertIn(d.PRIOR_JOB,out['control.py'].decode())
        self.assertIn('naive-hp-subphase-compile-v2',out['lifecycle.py'].decode())
        self.assertFalse((d.HERE/'control.py').exists())

    def test_parent_preserved_and_qualification_bound(self):
        self.assertEqual(d.ident(d.PARENT.read_bytes())['sha256'],d.PARENT_SHA)
        self.assertEqual(d.qualification_paths()['preserved-compile-v1-adapter'],d.PARENT)

if __name__=='__main__':unittest.main(verbosity=2)
