"""Focused local tests only; no frozen-matrix census or external process."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np
from scipy import sparse

SPEC = importlib.util.spec_from_file_location('grid_fit_census', Path(__file__).with_name('analyze.py'))
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class CensusTests(unittest.TestCase):
    def test_exact_predeclared_geometries(self):
        self.assertEqual(M.GEOMETRIES, ((40, 25), (50, 30), (60, 25), (50, 40), (60, 50), (100, 30)))

    def test_storage_formula(self):
        self.assertEqual(M.matrix_bytes(1380, 75, 120), 8976)
        self.assertEqual(M.matrix_bytes(953, 60, 100), 6284)
        with self.assertRaises(ValueError):
            M.matrix_bytes(-1, 2, 3)
        with self.assertRaises(ValueError):
            M.matrix_bytes(True, 2, 3)

    def test_native_lanes_and_tag_bound(self):
        for width, height, expected in ((40, 25, 3), (50, 30, 2), (60, 25, 2), (60, 50, 1), (100, 30, 1)):
            result = M.geometry_contract(3000, width, height)
            self.assertEqual(result['lanes_per_owner'], expected)
            self.assertTrue(result['integral_native_owner_lanes'])
            self.assertEqual(result['current_10bit_owner_tag_sufficient'], (width, height) == (40, 25))

    def test_nonintegral_2000_owner_case_is_not_silently_rounded(self):
        result = M.geometry_contract(3000, 50, 40)
        self.assertIsNone(result['lanes_per_owner'])
        self.assertFalse(result['integral_native_owner_lanes'])
        self.assertTrue(result['padding_and_inactive_lane_masking_required'])

    def test_mask_height_flag_and_invalid_bands(self):
        self.assertFalse(M.geometry_contract(3000, 60, 50)['retained_private_hq_gather_mask_fits_u32'])
        self.assertTrue(M.geometry_contract(3000, 100, 30)['retained_private_hq_gather_mask_fits_u32'])
        with self.assertRaises(ValueError):
            M.geometry_contract(3000, 41, 25)

    def test_model_is_never_fit_certificate(self):
        result = M.memory_models((953, 60, 100), 51094)
        self.assertEqual(result['matrix_bytes_saved_per_PE'], 2692)
        self.assertEqual(result['four_native_train_pairs_bytes_saved_per_PE'], 480)
        self.assertEqual(result['matrix_only_selected_raw_projection_bytes'], 48402)
        self.assertEqual(result['matrix_and_train_selected_raw_projection_bytes'], 47922)
        self.assertEqual(result['raw_model_minus_linked_gate_bytes'], -206)
        self.assertFalse(result['is_linked_endpoint'])
        self.assertFalse(result['fit_proven'])

    def test_frozen_helper_synthetic_counts_independently_checked(self):
        helper = M.load_helper()
        rows = np.array([0, 0, 1, 3, 4, 4, 6, 7])
        cols = np.array([0, 7, 1, 4, 0, 4, 6, 2])
        matrix = sparse.csr_matrix((np.arange(1, 9, dtype=np.float32), (rows, cols)), shape=(8, 8))
        helper.validate_csr(matrix)
        result = helper.block_counts(matrix, 4, 2)
        self.assertEqual(int(result['nnz'].sum()), 8)
        self.assertEqual(result['nnz'].tolist(), [[2, 0, 1, 1], [1, 1, 1, 1]])

    def test_exact_permutation_inverse_with_coefficient_bits(self):
        helper = M.load_helper()
        original = sparse.diags(np.arange(1, 9, dtype=np.float32), format='csr')
        p = np.array([7, 2, 1, 6, 0, 5, 4, 3])
        matrix = original[p, :][:, p].tocsr()
        matrix.sort_indices()
        self.assertTrue(helper.inverse_checks(original, matrix, p)['csr_inverse_exact'])
        matrix.data[0] += np.float32(1)
        with self.assertRaises(ValueError):
            helper.inverse_checks(original, matrix, p)


if __name__ == '__main__':
    unittest.main(verbosity=2)
