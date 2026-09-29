"""Independent analytical tests of warm-start initialization, without real data."""
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent/'candidate'))
import core


class WarmInitialization(unittest.TestCase):
    def setUp(self):
        self.h = sparse.eye(2, dtype=np.float32, format='csr')*np.float32(2)
        self.chi = np.array([-1., 1.], dtype=np.float32)
        self.b = np.full(2, .5, dtype=np.float32)

    def run_case(self, q):
        return core.iterate(self.h, self.chi, self.b, self.b.copy(), 'kahan_hq', q_initial=q)

    def test_exact_solution_has_one_paid_check_and_no_correction(self):
        original = np.array([.5, -.5], dtype=np.float32)
        q, stop, state = self.run_case(original)
        np.testing.assert_array_equal(q, original)
        np.testing.assert_array_equal(original, [.5, -.5])
        self.assertEqual(stop['status'], 'ONLINE_CANDIDATE_RETURNED')
        self.assertEqual(state['counts']['H32_checkpoint'], 1)
        self.assertEqual(state['counts']['initial_paid_checkpoints'], 1)
        self.assertEqual(state['counts'].get('completed_updates', 0), 0)
        self.assertEqual(state['preconditioners'], [])

    def test_constraint_projection_precedes_initial_check(self):
        q, stop, state = self.run_case(np.array([3.5, 2.5], dtype=np.float32))
        np.testing.assert_array_equal(q, [.5, -.5])
        self.assertEqual(len(state['steps']), 0)
        self.assertEqual(state['counts']['H32_checkpoint'], 1)

    def test_zero_start_pays_both_checks_and_one_update(self):
        q, stop, state = self.run_case(np.zeros(2, dtype=np.float32))
        np.testing.assert_array_equal(q, [.5, -.5])
        self.assertEqual(stop['status'], 'ONLINE_CANDIDATE_RETURNED')
        self.assertEqual(state['counts']['H32_checkpoint'], 2)
        self.assertEqual(state['counts']['H32_krylov'], 1)
        self.assertEqual(state['counts']['completed_updates'], 1)

    def test_warm_residual_does_not_replace_rhs_denominator(self):
        _, _, state = self.run_case(np.array([.25, -.25], dtype=np.float32))
        np.testing.assert_array_equal(state['trace']['initial_r'][0], [.5, -.5])
        self.assertEqual(state['denominator'], np.sqrt(np.float32(2.), dtype=np.float32))

    def test_nonfinite_or_wrong_precision_initial_charge_is_rejected(self):
        for q in (np.zeros(2, dtype=np.float64), np.zeros(3, dtype=np.float32),
                  np.array([np.nan, 0.], dtype=np.float32)):
            with self.assertRaises(ValueError):
                self.run_case(q)


if __name__ == '__main__':
    unittest.main()
