import ast,unittest
import derive as d
class Tests(unittest.TestCase):
    def test_exact_current_outputs(self):
        made=d.outputs()
        for n,raw in made.items():self.assertEqual((d.HERE/n).read_bytes(),raw)
        for n in ('audit.py','check_session.py','timestamps.py'):self.assertEqual(made[n],d.original(n))
    def test_driver_changes_only_schema_and_compile_status(self):
        new=d.outputs()['driver.py'].decode()
        old=d.original('driver.py').decode()
        self.assertEqual(new.replace('row-owned1d-vector-fill-profile-operator-source-v1','row-owned1d-naive-hp-subphase-operator-source-v1').replace('PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR','PASS_COMPILED_NAIVE_HP_SUBPHASE_OPERATOR'),old)
    def test_complete_scope(self):
        s=d.outputs()['prepare_outer.py'].decode()
        for word in ('vector_fill_compile_v1','vector_fill_runtime_control_v1','runtime_seconds=2400','runner_seconds=2580','outer_seconds=2640','transport_seconds=2880'):
            self.assertIn(word,s)
        self.assertNotIn("COMPILE_BASE=BASE/'naive_",s)
        self.assertIn('whole_operation_decision_threshold=.20',d.outputs()['finalize_outer.py'].decode())
if __name__=='__main__':unittest.main(verbosity=2)
