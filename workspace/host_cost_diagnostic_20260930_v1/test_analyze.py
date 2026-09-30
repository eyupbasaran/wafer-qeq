import unittest
import analyze as a

class Tests(unittest.TestCase):
    def test_solve_gain_overwhelmed(self):
        b=dict(input_and_ordering=1,factor_construction=0,operator_setup=1,history=0,solve=10)
        c=dict(input_and_ordering=1,factor_construction=8,operator_setup=1,history=0,solve=3)
        d=a.decompose(c,b)
        self.assertEqual(d['total_delta_seconds'],1)
        self.assertEqual(d['solve_saving_seconds'],7)
        self.assertGreater(d['nonsolve_offset_fraction'],1)
    def test_zero_saving_not_divided(self):
        b={k:1 for k in a.GROUPS};self.assertIsNone(a.decompose(b,b)['nonsolve_offset_fraction'])
    def test_component_sum_rejected(self):
        with self.assertRaises(ValueError):a.same(1,2)
    def test_gate_needs_all_pairs(self):
        self.assertFalse(a.gate([11,1,11],[10,10,10]))
    def test_gate_needs_separation(self):
        self.assertFalse(a.gate([1,8,9],[2,10,12]))
    def test_gate_pass(self):self.assertTrue(a.gate([1,1,1],[2,2,2]))

if __name__=='__main__':unittest.main()
