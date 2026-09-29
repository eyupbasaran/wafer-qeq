import ast,unittest
import derive as d

class Tests(unittest.TestCase):
    def test_exact_generated_files_and_science_preserved(self):
        made=d.outputs()
        for n,raw in made.items():self.assertEqual((d.HERE/n).read_bytes(),raw)
        for n in d.UNCHANGED:self.assertEqual(made[n],d.original(n))

    def test_all_compile_runtime_and_comparison_identities(self):
        made=d.outputs();s=made['prepare_outer.py'].decode()
        for expected in ('vector_fill_compile_v2','vector_fill_runtime_control_v2',
            'qeq-vector-fill-profile-compile-v2-20260923','qeq-vector-fill-profile-20260923-compile-v2',
            'qeq-vector-fill-profile-runtime-v2-20260923','qeq-vector-fill-profile-20260923-runtime-v2',
            'runtime_seconds=2400','runner_seconds=2580','outer_seconds=2640','transport_seconds=2880'):
            self.assertIn(expected,s)
        self.assertNotIn('vector_fill_compile_v1',s)
        self.assertNotIn('vector_fill_runtime_control_v1',s)
        for n in ('compare_saved.py','finalize_outer.py'):self.assertIn('vector-fill-profile-final-audit-v2',made[n].decode())
        self.assertIn('whole_operation_decision_threshold=.20',made['finalize_outer.py'].decode())

    def test_generated_module_paths_and_qualification_loop(self):
        import prepare_outer as p
        self.assertEqual(p.COMPILE_BASE,d.HERE.parent/'vector_fill_compile_v2')
        self.assertEqual(p.OUT,d.HERE.parent/'vector_fill_runtime_control_v2')
        self.assertEqual(p.parent().COMPILE_BASE,p.COMPILE_BASE)
        self.assertEqual(p.parent().COMPILE_JOB,p.COMPILE_JOB)
        self.assertEqual(p.driver_contract()['gather_replica_reads'],0)
        for receipt in ('','placeholder'):
            with self.assertRaises((ValueError,FileNotFoundError)):p.compile_gate(receipt)

if __name__=='__main__':unittest.main(verbosity=2)
