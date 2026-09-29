"""Independent tiny tests of the prospective zero-storage gate; no real inputs."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'validation_v2'))
import sparse_validation as sv


def assemble(values):
    rows = np.array([0, 0, 1])
    cols = np.array([1, 2, 2])
    matrix = sparse.coo_matrix((np.r_[np.full(3, 2.), values, values],
        (np.r_[np.arange(3), rows, cols], np.r_[np.arange(3), cols, rows])), shape=(3, 3)).tocsr()
    matrix.eliminate_zeros()
    matrix.sort_indices()
    return matrix


def check(left, right, candidate=None):
    left, right = np.array(left), np.array(right)
    frame = SimpleNamespace(ids=np.arange(1, 4), edge_values=left,
        edge_rows=np.array([[0, 1], [0, 2], [1, 2]]))
    source = assemble(left)
    other = assemble(right) if candidate is None else candidate
    before_source = (source.indptr.copy(), source.indices.copy(), source.data.copy())
    before_other = (other.indptr.copy(), other.indices.copy(), other.data.copy())
    result = sv.zero_storage_equivalence(frame, source, other, {'values':right})
    for matrix, before in ((source, before_source), (other, before_other)):
        for actual, expected in zip((matrix.indptr, matrix.indices, matrix.data), before):
            np.testing.assert_array_equal(actual, expected)
    return result


class StorageTests(unittest.TestCase):
    def test_all_zero_masks_both_directions_leave_inputs_unchanged(self):
        for a in range(8):
            for b in range(8):
                left = [1e-14 if a & (1 << k) else 0. for k in range(3)]
                right = [1e-14 if b & (1 << k) else 0. for k in range(3)]
                result = check(left, right)
                self.assertTrue(result['equivalent'])
                self.assertEqual(result['exact_pattern'], a == b)
                self.assertEqual(result['observed_csr_support_mismatch_entries'], 2*(a ^ b).bit_count())

    def test_at_tolerance_passes_above_tolerance_fails(self):
        self.assertTrue(check([sv.MATRIX_ATOL,0.,0.],[0.,0.,0.])['equivalent'])
        self.assertFalse(check([np.nextafter(sv.MATRIX_ATOL, np.inf),0.,0.],[0.,0.,0.])['equivalent'])

    def test_missing_nonzero_pair_is_not_explained_by_small_magnitude(self):
        self.assertFalse(check([1e-14,0.,0.],[1e-14,0.,0.], assemble([0.,0.,0.]))['equivalent'])

    def test_wrong_support_direction_and_spurious_entries_fail(self):
        self.assertFalse(check([1e-14,0.,0.],[0.,0.,0.],assemble([1e-14,0.,0.]))['equivalent'])
        self.assertFalse(check([0.,0.,0.],[0.,0.,0.],assemble([0.,1e-14,0.]))['equivalent'])

    def test_missing_diagonal_and_asymmetry_fail(self):
        missing_diag = assemble([0.,0.,0.])
        missing_diag[0,0] = 0.
        missing_diag.eliminate_zeros()
        self.assertFalse(check([0.,0.,0.],[0.,0.,0.],missing_diag)['equivalent'])
        asymmetric = assemble([1e-14,0.,0.])
        asymmetric[1,0] = 0.
        asymmetric.eliminate_zeros()
        self.assertFalse(check([0.,0.,0.],[1e-14,0.,0.],asymmetric)['equivalent'])


if __name__ == '__main__':
    unittest.main()
