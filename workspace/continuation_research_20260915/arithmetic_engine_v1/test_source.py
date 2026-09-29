import unittest
import generation as g
class Tests(unittest.TestCase):
    def test_complete_actual_source_and_reverse(self):
        m,files,extra=g.plan()
        self.assertEqual(len(files),1010)
        self.assertEqual(g.reverse(files['kernel.csl']),(g.PARENT/'candidate-v1/source/kernel.csl').read_bytes())
        self.assertEqual(m['changed_files'],['kernel.csl'])
        self.assertTrue(m['stub_grid_must_never_run'])
        self.assertEqual(m['supported_modes'],[0])
        self.assertEqual(files['kernel.csl'].count(b'noinline fn '),2)
        self.assertNotIn(b'@mov32(pilot_dst, pilot_src1);',files['kernel.csl'])
    def test_operation_order_mutation_rejected(self):
        bad=g.AFTER.replace(b'@fadds(pilot_dst, pilot_src0, pilot_src1);',b'@fadds(pilot_dst, pilot_src1, pilot_src0);')
        with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,bad)
    def test_division_guard_mutation_rejected(self):
        for old,new in ((b'pilot_divs >= 19',b'pilot_divs > 19'),(b'b == 0.0',b'b < 0.0'),
                        (b'pilot_divs += 1;',b'pilot_divs += 2;')):
            with self.subTest(old=old):
                with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,g.AFTER.replace(old,new))
    def test_opcode_mutation_rejected(self):
        with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,g.AFTER.replace(b'pilot_binary(1, a, b)',b'pilot_binary(2, a, b)'))
    def test_scratch_rebinding_rejected(self):
        with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,g.AFTER.replace(b'@load_to_dsr(pilot_src0, pilot_ad);',b'@load_to_dsr(pilot_src0, pilot_bd);'))
    def test_diagnostic_tail_reordering_rejected(self):
        bad=g.AFTER.replace(b'pilot_divs += 1;',b'pilot_divs += 1; pilot_error();')
        with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,bad)
    def test_exact_frozen_parent_required(self):
        raw=(g.PARENT/'candidate-v1/source/kernel.csl').read_bytes()
        with self.assertRaises(ValueError):g.transform(raw+b'\n',g.PARENT_KERNEL_SHA)
    def test_subtraction_sign_order_preserved(self):
        with self.assertRaises(ValueError):g.semantic_proof(g.BEFORE,g.AFTER.replace(b'pilot_add(a, pilot_neg(b))',b'pilot_add(pilot_neg(a), b)'))
if __name__=='__main__':unittest.main(verbosity=2)
