import math
import unittest
from contracts import identical_charge_pair_witness as pair
from contracts import zero_charge_witness as zero


class ContractTests(unittest.TestCase):
    def test_zero_false_success(self):
        self.assertEqual(zero([0,0],[-2,2],1)['verdict'],'proven_violation')

    def test_exact_boundary_not_flagged(self):
        self.assertEqual(zero([0,0],[-1,1],1)['verdict'],'no_violation_detected')

    def test_common_potential_gauge_is_projected(self):
        self.assertEqual(zero([0,0],[9,11],1)['verdict'],'no_violation_detected')

    def test_nonzero_is_not_certified(self):
        r=zero([-.1,.1],[-2,2],1)
        self.assertEqual(r['verdict'],'not_applicable_nonzero_charge')
        self.assertFalse(r['certifies_acceptance'])

    def test_pair_has_independent_contradiction(self):
        self.assertEqual(pair([-.1,.1],[-.1,.1],[-1,1],[-4,4],1)['verdict'],'proven_inconsistent_pair')

    def test_pair_boundary_allowed(self):
        self.assertEqual(pair([-.1,.1],[-.1,.1],[-1,1],[-3,3],1)['verdict'],'no_contradiction_detected')

    def test_pair_with_distinct_charges_not_flagged(self):
        self.assertEqual(pair([-.1,.1],[-.2,.2],[-1,1],[-4,4],1)['verdict'],'not_applicable_different_charges')

    def test_pair_gauge_only_not_flagged(self):
        self.assertEqual(pair([-.1,.1],[-.1,.1],[-1,1],[99,101],1)['verdict'],'no_contradiction_detected')

    def test_subnormal_exact_arithmetic(self):
        tiny=math.ulp(0.0)
        self.assertEqual(zero([0,0],[-2*tiny,2*tiny],tiny)['verdict'],'proven_violation')

    def test_invalid_inputs(self):
        for q,v,t in [([],[],1),([0],[0,0],1),([math.nan],[0],1),([0],[math.inf],1),([0],[0],0)]:
            with self.assertRaises(ValueError):zero(q,v,t)


if __name__=='__main__':unittest.main()
