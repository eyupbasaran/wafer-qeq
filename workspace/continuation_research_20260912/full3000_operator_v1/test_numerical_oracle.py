"""Small host regressions for the predeclared numerical rules, no SDK."""
from fractions import Fraction
import unittest
import numpy as np
from scipy import sparse
import numerical_oracle as o


class NumericalOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = o.load_helper()

    def make_oracle(self, matrix, vectors):
        reference = self.helper.numerical_oracle(matrix, vectors)
        reference['kahan_bits'] = o.canonical_kahan(matrix, vectors)
        self.assertEqual(o.independent_exact_check(matrix, vectors, reference), matrix.shape[0]*2)
        return reference

    def test_separately_rounded_kahan_known_cancellation(self):
        matrix = sparse.csr_matrix(np.array([[2**24, 1, 1, -(2**24)], [1, 2, 3, 4],
                                            [0, 0, 1, 0], [0, 0, 0, 1]], dtype='f4'))
        vectors = np.ones((4, 2), dtype='f4')
        out = o.canonical_kahan(matrix, vectors).view('f4')
        self.assertEqual(out[:, 0].tolist(), [2., 10., 1., 1.])

    def test_bitwise_kahan_signed_zero_is_significant(self):
        matrix = sparse.csr_matrix((2, 2), dtype='f4')
        oracle = self.make_oracle(matrix, np.ones((2, 2), dtype='f4'))
        self.assertEqual(oracle['kahan_bits'].tolist(), [[0, 0], [0, 0]])
        bits = np.array([0x80000000, 0], dtype='u4')
        self.assertFalse(o.audit_output_bits(bits, 1, 'chi', oracle)['accepted'])
        self.assertTrue(o.audit_output_bits(bits, 0, 'chi', oracle)['accepted'])

    def test_kahan_one_ulp_corruption_fails(self):
        matrix = sparse.eye(2, format='csr', dtype='f4')
        oracle = self.make_oracle(matrix, np.ones((2, 2), dtype='f4'))
        bits = oracle['kahan_bits'][:, 0].copy()
        bits[1] ^= np.uint32(1)
        self.assertEqual(o.audit_output_bits(bits, 1, 'chi', oracle)['failed_entries'], [1])

    def test_ordinary_bound_exact_inside_outside(self):
        matrix = sparse.eye(2, format='csr', dtype='f4')
        oracle = self.make_oracle(matrix, np.ones((2, 2), dtype='f4'))
        bits = np.array([0x3f80003a, 0x3f800000], dtype='u4')
        self.assertTrue(o.audit_output_bits(bits, 0, 'chi', oracle)['accepted'])
        bits[0] = 0x3f80003b
        self.assertEqual(o.audit_output_bits(bits, 0, 'chi', oracle)['failed_entries'], [0])

    def test_exact_superaccumulator_catches_changed_reference(self):
        matrix = sparse.eye(2, format='csr', dtype='f4')
        vectors = np.ones((2, 2), dtype='f4')
        oracle = self.make_oracle(matrix, vectors)
        oracle['exact_sum_numerators'][0, 0] = '2'
        with self.assertRaisesRegex(ValueError, 'exact dot disagreement'):
            o.independent_exact_check(matrix, vectors, oracle)

    def test_input_and_output_subnormal_rejected(self):
        with self.assertRaisesRegex(ValueError, 'subnormal'):
            o.validate_regular(np.array([1], dtype='u4'), 'test')
        # This value is normal, but its unit dyadic quantum is below minnormal.
        with self.assertRaisesRegex(ValueError, 'Input common quantum'):
            o.minimum_input_quantum(np.array([0x00800001], dtype='u4'))

    def test_product_grid_failure_is_prelaunch(self):
        matrix = sparse.csr_matrix(np.eye(2, dtype='f4')*np.float32(2.0**-80))
        vectors = np.full((2, 2), np.float32(2.0**-80), dtype='f4')
        with self.assertRaisesRegex(ValueError, 'product grid'):
            self.helper.numerical_oracle(matrix, vectors)

    def test_overflow_bound_failure_is_prelaunch(self):
        matrix = sparse.csr_matrix(np.eye(2, dtype='f4')*np.float32(2.0**120))
        vectors = np.full((2, 2), 256, dtype='f4')
        with self.assertRaisesRegex(ValueError, 'Overflow certificate'):
            self.helper.numerical_oracle(matrix, vectors)

    def test_independent_word_decoding(self):
        for word in [0, 2**31, 0x00800000, 0x3f800000, 0xbf800001, 0x7f7fffff]:
            actual = np.array([word], dtype='u4').view('f4')[0]
            self.assertEqual(o.exact_fp32(word), Fraction.from_float(float(actual)))

    def test_reordered_csr_rejected(self):
        matrix = sparse.csr_matrix((np.array([1, 2], dtype='f4'), np.array([1, 0]),
                                    np.array([0, 2, 2])), shape=(2, 2))
        with self.assertRaisesRegex(ValueError, 'Canonical'):
            o.canonical_kahan(matrix, np.ones((2, 2), dtype='f4'))

    def test_output_shape_dtype_and_nonfinite_rejected(self):
        oracle = self.make_oracle(sparse.eye(2, format='csr', dtype='f4'), np.ones((2, 2), dtype='f4'))
        for bits in [np.ones((1, 2), dtype='u4'), np.ones(2, dtype='f4')]:
            with self.assertRaisesRegex(ValueError, 'Flat row-owner'):
                o.audit_output_bits(bits, 0, 'chi', oracle)
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            o.audit_output_bits(np.array([0x7f800000, 0], dtype='u4'), 0, 'chi', oracle)


if __name__ == '__main__':
    unittest.main(verbosity=2)
