"""Post-evaluation algebra witness; does not change the frozen experiment."""
import unittest
import numpy as np

class GaugeTest(unittest.TestCase):
    def test_raw_non_neutral_gap_changes_but_quadratic_does_not(self):
        h=np.array([[4.,1.],[1.,3.]]);reference=np.array([.2,-.2]);q=reference+np.array([1e-4,2e-4])
        chi=-h@reference-2.;shift=7.;error=q-reference
        def gap(v):return float(v@q+.5*q@h@q-v@reference-.5*reference@h@reference)
        before=q.copy();self.assertAlmostEqual(gap(chi+shift)-gap(chi),shift*error.sum(),places=14)
        quadratic=.5*error@h@error
        self.assertAlmostEqual(gap(chi),quadratic-2.*error.sum(),places=14)
        self.assertAlmostEqual(gap(chi+shift),quadratic-(2.-shift)*error.sum(),places=14)
        np.testing.assert_array_equal(q,before)
if __name__=='__main__':unittest.main(verbosity=2)
