"""Pure-Python restricted witness checks; importing the script does not load OpenMM."""
import math
import unittest
from reproduce import zero_witness


class WitnessTests(unittest.TestCase):
    def test_eight_tolerances(self):
        x = zero_witness([0.0, -0.0], .0008, .0001)
        self.assertEqual(x['verdict'], 'proven_violation')
        self.assertEqual(x['exact_residual_over_tolerance'], '8')

    def test_boundary(self):
        self.assertEqual(zero_witness([0, 0], .0001, .0001)['verdict'], 'no_violation_detected')

    def test_sign_symmetry(self):
        self.assertEqual(zero_witness([0, 0], -.0008, .0001), zero_witness([0, 0], .0008, .0001))

    def test_nonzero_is_inconclusive(self):
        x = zero_witness([1e-30, -1e-30], .0008, .0001)
        self.assertEqual(x['verdict'], 'not_applicable_nonzero_charge')
        self.assertFalse(x['certifies_acceptance'])

    def test_nonfinite_rejected(self):
        for x in [math.inf, -math.inf, math.nan]:
            with self.assertRaises(ValueError):
                zero_witness([x, 0], .0008, .0001)

    def test_bad_lengths(self):
        for q in [[], [0], [0, 0, 0]]:
            with self.assertRaises(ValueError):
                zero_witness(q, .0008, .0001)

    def test_bad_tolerance(self):
        for tolerance in [0, -1, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                zero_witness([0, 0], .0008, tolerance)


if __name__ == '__main__':
    unittest.main()
