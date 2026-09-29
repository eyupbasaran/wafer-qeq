import unittest
import analyze as a


class Tests(unittest.TestCase):
    def test_timestamp(self):
        self.assertEqual(a.timestamp([53293, 3, 0])-a.timestamp([7754, 0, 0]), 242147)
        with self.assertRaises(ValueError):
            a.timestamp([0, 65536, 0])

    def test_phase_widths_and_logical_counts(self):
        catalog = {'a': [{'sums': ['x']}, {'sums': ['x', 'y']}], 'b': [{'sums': ['x', 'y', 'z']}]}
        widths = a.phase_widths(catalog, [('a', 2), ('b', 3)])
        self.assertEqual(dict(widths), {1: 2, 2: 2, 3: 3})
        a.reconcile(widths, dict(prospective_sum_phases=7, logical_scalar_sums=15))

    def test_count_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            a.reconcile({1: 3}, dict(prospective_sum_phases=3, logical_scalar_sums=4))

    def test_interval_subtraction_direction(self):
        self.assertEqual(a.conditional_interval(100, 5, (2, 6), (-3, 7)), [67, 97])
        with self.assertRaises(ValueError):
            a.conditional_interval(100, 5, (6, 2), (0, 0))

    def test_negative_h_difference(self):
        self.assertEqual(a.conditional_interval(-10, 4, (0, 3), (-2, 5)), [-24, -5])

    def test_pinned_inputs_present(self):
        reader = a.Reader()
        for path in a.PINS:
            reader.get(path)
        reader.verify()


if __name__ == '__main__':
    unittest.main()
