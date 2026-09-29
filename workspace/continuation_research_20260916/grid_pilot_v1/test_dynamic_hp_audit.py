import unittest
from dynamic_hp_audit import audit_csr, float_bits as bits, UnsupportedCase


class DynamicHpTests(unittest.TestCase):
    def test_exact_two_rows(self):
        result = audit_csr([0, 2, 3], [0, 1, 1], [bits(2), bits(-1), bits(3)],
                           [bits(4), bits(5)], [bits(3), bits(15)])
        self.assertTrue(result['accepted'])
        self.assertEqual(result['max_absolute_error'], 0)

    def test_output_mismatch(self):
        result = audit_csr([0, 1], [0], [bits(2)], [bits(3)], [bits(6.1)])
        self.assertFalse(result['accepted'])
        self.assertEqual(result['failed_entries'], [0])

    def test_zero_row_requires_exact_zero(self):
        self.assertTrue(audit_csr([0, 0], [], [], [bits(3)], [0x80000000])['accepted'])
        self.assertFalse(audit_csr([0, 0], [], [], [bits(3)], [bits(1)])['accepted'])

    def test_cancellation(self):
        self.assertTrue(audit_csr([0, 2, 2], [0, 1], [bits(2), bits(-2)],
                                  [bits(3), bits(3)], [bits(0), bits(0)])['accepted'])

    def test_subnormal_input(self):
        with self.assertRaisesRegex(UnsupportedCase, 'subnormal'):
            audit_csr([0, 1], [0], [bits(1)], [1], [bits(0)])

    def test_subnormal_output(self):
        with self.assertRaisesRegex(UnsupportedCase, 'subnormal'):
            audit_csr([0, 1], [0], [bits(1)], [bits(1)], [1])

    def test_nonfinite(self):
        with self.assertRaisesRegex(UnsupportedCase, 'Nonfinite'):
            audit_csr([0, 1], [0], [bits(1)], [0x7f800000], [bits(0)])

    def test_unsupported_product_grid(self):
        with self.assertRaisesRegex(UnsupportedCase, 'Product grid'):
            audit_csr([0, 1], [0], [bits(2.0**-80)], [bits(2.0**-80)], [bits(0)])

    def test_unsupported_input_quantum(self):
        with self.assertRaisesRegex(UnsupportedCase, 'Input common quantum'):
            audit_csr([0, 1], [0], [0x00800001], [bits(1)], [0x00800001])

    def test_overflow_margin(self):
        with self.assertRaisesRegex(UnsupportedCase, 'overflow'):
            audit_csr([0, 1], [0], [0x7f7fffff], [bits(1)], [0x7f7fffff])

    def test_sorted_unique(self):
        with self.assertRaisesRegex(UnsupportedCase, 'Sorted unique'):
            audit_csr([0, 2], [0, 0], [bits(1), bits(1)], [bits(1)], [bits(2)])

    def test_reject_negative_pointer(self):
        with self.assertRaises(UnsupportedCase):
            audit_csr([0, -1, 1], [0], [bits(1)], [bits(1), bits(1)], [bits(0), bits(0)])

    def test_bound_brackets(self):
        self.assertTrue(audit_csr((0, 1), [0], [bits(1)], [bits(1)], [bits(1) + 56])['accepted'])
        self.assertFalse(audit_csr((0, 1), [0], [bits(1)], [bits(1)], [bits(1) + 57])['accepted'])


if __name__ == '__main__':
    unittest.main()

