"""Small local structural checks; never loads SDK or actual experiment outputs."""
import unittest

import numpy as np
from scipy import sparse

import analyze


class StructuralTests(unittest.TestCase):
    def fixture(self):
        rows = np.array([0, 0, 1, 2, 2, 4, 5])
        cols = np.array([0, 5, 3, 0, 2, 4, 1])
        data = np.array([1, -2, 3, 4, 5, 6, -7], dtype=np.float32)
        return sparse.csr_matrix((data, (rows, cols)), shape=(6, 6))

    def test_inverse_bits_and_coordinates(self):
        matrix = self.fixture()
        p = np.array([4, 1, 5, 3, 0, 2])
        new = matrix[p, :][:, p].tocsr()
        new.sort_indices()
        result = analyze.inverse_checks(matrix, new, p)
        self.assertTrue(result['independent_coordinate_inverse_exact'])
        self.assertEqual(result['fp32_coefficients_checked'], 7)

    def test_one_bit_corruption_fails(self):
        matrix = self.fixture()
        new = matrix.copy()
        new.data.view(np.uint32)[2] ^= np.uint32(1)
        with self.assertRaisesRegex(ValueError, 'coefficient bits'):
            analyze.inverse_checks(matrix, new, np.arange(6))

    def test_duplicate_permutation_fails(self):
        matrix = self.fixture()
        with self.assertRaisesRegex(ValueError, 'Bijection'):
            analyze.inverse_checks(matrix, matrix, np.array([0, 1, 2, 3, 4, 4]))

    def test_counts_empty_blocks_and_axis_order(self):
        counts = analyze.block_counts(self.fixture(), 3, 2)
        np.testing.assert_array_equal(counts['nnz'], [[2, 2, 1], [1, 0, 1]])
        np.testing.assert_array_equal(counts['occupied_rows'], [[2, 2, 1], [1, 0, 1]])
        np.testing.assert_array_equal(counts['occupied_columns'], [[1, 2, 1], [1, 0, 1]])
        np.testing.assert_array_equal(counts['max_column_nnz'], [[2, 1, 1], [1, 0, 1]])

    def test_predeclared_cases(self):
        self.assertEqual(analyze.CASES, (('identity', None), ('seed_0', 0), ('seed_1', 1), ('seed_2', 2)))


if __name__ == '__main__':
    unittest.main()
