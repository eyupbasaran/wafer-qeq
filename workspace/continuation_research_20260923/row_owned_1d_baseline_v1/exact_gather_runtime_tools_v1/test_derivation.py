"""Bounded source-adapter checks, without actual receipt or control generation."""
import ast
import unittest
import derive as d


def functions(raw):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.out=d.outputs()

    def test_all_outputs_parse_and_original_pins(self):
        self.assertEqual(set(self.out),set(d.PINS))
        for n,v in self.out.items():compile(v,n,'exec');d.original(n)

    def test_exact_session_numeric_and_raw_functions_preserved(self):
        for n in ('audit.py','check_session.py','test_driver.py'):self.assertEqual(self.out[n],d.original(n))
        old,new=functions(d.original('driver.py')),functions(self.out['driver.py'])
        self.assertEqual({k for k in old if old[k]!=new[k]},{'preflight'})
        self.assertEqual(functions(d.original('contract.py')),functions(self.out['contract.py']))

    def test_frozen_new_candidate_and_manifest_bound(self):
        self.assertIn(d.CANDIDATE_SHA.encode(),self.out['contract.py'])
        self.assertIn(b'c.read(candidate_path,512*1024)',self.out['driver.py'])
        self.assertIn(b'row-owned1d-exact-gather-operator-source-v1',self.out['driver.py'])
        self.assertIn(b'SIMFAB_THREADS=5',self.out['driver.py'])

    def test_actual_compile_ack_admission_before_writes(self):
        text=self.out['prepare_runtime.py'].decode()
        self.assertLess(text.index('admission=compile_gate().require_completed_compile(receipt)'),text.index('OUT.mkdir()'))
        self.assertNotIn('COMPILE_RECEIPT=',text)
        self.assertIn(b'expected',self.out['compile_admission.py'])
        self.assertNotIn(b'ACTUAL_RECEIPT_SHA',self.out['compile_admission.py'])
        self.assertIn(b"'exact_gather_compile_v1'",self.out['compile_admission.py'])

    def test_compile_runtime_jobs_and_namespace(self):
        text=self.out['prepare_runtime.py']
        for value in (d.COMPILE_JOB,d.COMPILE_NAMESPACE,d.COMPILE_STATUS,d.JOB,d.NAMESPACE,d.RUNTIME_STATUS):self.assertIn(value.encode(),text)
        self.assertIn(b'exact_gather_runtime_control_v1',text)
        self.assertIn(b'one_q55_exact_gather_matched_screen',text)

    def test_expected_output_only_local_final_audit(self):
        for n in ('driver.py','contract.py','check_session.py','audit.py','prepare_runtime.py'):
            self.assertNotIn(d.EXPECTED_OUTPUT.encode(),self.out[n])
        self.assertIn(d.EXPECTED_OUTPUT.encode(),self.out['finalize.py'])
        self.assertIn(b'bitwise=bitwise_gate',self.out['finalize.py'])
        self.assertIn(b'classify(numeric,bitwise)',self.out['finalize.py'])

    def test_same_prefix_input_and_runtime_budget(self):
        text=self.out['prepare_runtime.py']
        self.assertIn(b"PREFIX_BASE=BASE/'runtime_tools/fixture-v1'",text)
        self.assertIn(b'4e15f3c4fb23a16799ed37b740aaf94943a51773231217935340cf48e6d11a2e',text)
        self.assertIn(b'runtime_seconds=5400',text)
        self.assertIn(b'h2d_calls=3,start_launch_calls=1,d2h_calls=26,stop_calls=1',text)

    def test_original_sources_not_modified_and_no_operational_controls(self):
        for n in d.PINS:d.original(n)
        self.assertFalse((d.BASE/'exact_gather_runtime_control_v1').exists())


if __name__=='__main__':unittest.main(verbosity=2)
