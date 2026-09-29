"""Read-only actual admission replay and bounded fault mutations; no native calls."""
import copy
import unittest
import compile_admission as a

class Admission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = a.adapted()
        cls.names = ['retrieval-manifest.json', 'operation.json', 'logs/compile.status.json',
            'memory.json', 'initialized-memory.json', 'package-manifest.json', 'candidate-manifest.json']
        cls.values = [cls.m.read(cls.m.ROOT / name) for name in cls.names]
        cls.values += [cls.m.read(a.BASE / 'attempt-v1/result.json'),
            cls.m.read(a.BASE / 'acknowledgement-v1/result.json')]

    def test_actual_read_only_receipt(self):
        value = a.require_completed_compile(a.ACTUAL_RECEIPT_SHA)
        self.assertEqual(value['status'], 'PASS_EXACT_ROW_OWNED1D_COMPILE_AND_ACK')
        self.assertEqual(value['static_memory_end'], 35952)
        self.assertFalse(value['full_solver_fit'])

    def test_explicit_receipt_required(self):
        for bad in ('', '0' * 64, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.require_completed_compile(bad)

    def test_faults_fail_closed(self):
        for index, key, bad in [(0,'job','other'),(1,'compile_invocations',2),
            (1,'runtime_sessions_requested',1),(1,'candidate_manifest_sha256','0'*64),
            (2,'known_terminated',False),(2,'timeout',True),(3,'max_low_memory_end',48129),
            (4,'logical_elements_checked',2623999),(4,'matrix_bytes_checked',7875999),
            (5,'remote_namespace','/wrong'),(7,'receipt_sha256','0'*64),
            (8,'returncode',1),(8,'shutdown_timer_cancelled',False),
            (8,'ssh_known_terminated',False),(8,'acknowledged_operation_status','FAIL_COMPILE')]:
            values = copy.deepcopy(self.values); values[index][key] = bad
            with self.subTest(index=index,key=key), self.assertRaises(ValueError):
                self.m.validate(a.ACTUAL_RECEIPT_SHA, *values)

    def test_source_inventory_closed(self):
        values = copy.deepcopy(self.values)
        values[6]['sources'].pop(next(iter(values[6]['sources'])))
        with self.assertRaises(ValueError): self.m.validate(a.ACTUAL_RECEIPT_SHA,*values)

if __name__ == '__main__': unittest.main()
