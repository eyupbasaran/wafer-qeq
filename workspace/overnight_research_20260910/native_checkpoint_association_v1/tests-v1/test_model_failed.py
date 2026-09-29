import unittest
from collections import Counter
import numpy as np
from scipy import sparse
from model import RaggedRows, BlockedRows, online32, project2, norm32, same_bits


def scalar_tree(terms):
    width = 1 << (max(1, len(terms))-1).bit_length()
    a = list(terms)+[np.float32(0)]*(width-len(terms))
    while len(a) > 1:
        a = [np.float32(a[k]+a[k+1]) for k in range(0, len(a), 2)]
    return a[0]


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.H = sparse.csr_matrix(np.asarray([
            [1, 0, 2, -3, 0, 4, 0, 0, 5],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [3, 2, 1, -4, -5, 6, 8, 9, -7]], dtype=np.float32))
        self.q = np.asarray([1, -2, 3, -4, 5, -6, 7, -8, 9], dtype=np.float32)

    def test_full_every_row_against_scalar(self):
        a = RaggedRows(self.H).apply(self.q)
        ref = []
        for row in range(3):
            lo, hi = self.H.indptr[row:row+2]
            ref.append(scalar_tree([np.float32(v*self.q[c]) for v,c in zip(self.H.data[lo:hi], self.H.indices[lo:hi])]))
        self.assertTrue(same_bits(a, np.asarray(ref, dtype=np.float32)))
        self.assertEqual(int(a.view('u4')[1]), 0)

    def test_block_partials_global_merge_and_counts(self):
        b = BlockedRows(self.H, 3, 3)
        counts = Counter()
        out, partials = b.apply(self.q, counts)
        expected = np.empty((3, 3), dtype=np.float32)
        for r in range(3):
            for x in range(3):
                lo, hi = self.H.indptr[r:r+2]
                products = [np.float32(v*self.q[c]) for v,c in zip(self.H.data[lo:hi], self.H.indices[lo:hi]) if c//3 == x]
                expected[r,x] = scalar_tree(products)
        self.assertTrue(same_bits(partials, expected))
        self.assertTrue(same_bits(out, np.asarray([scalar_tree(list(row)) for row in expected], dtype=np.float32)))
        self.assertEqual(b.stats['active_products'], self.H.nnz)
        self.assertEqual(counts['local_block_products_completed'], 3)
        self.assertEqual(counts['blocked_active_products_completed'], self.H.nnz)
        self.assertEqual(counts['blocked_global_tree_additions_completed'], 9)

    def test_association_difference_is_retained(self):
        H = sparse.csr_matrix(np.asarray([[1,1,1,1,1,0]], dtype=np.float32))
        q = np.asarray([2**24,1,-2**24,1,1,0], dtype=np.float32)
        full = RaggedRows(H).apply(q)
        blocked, _ = BlockedRows(H, 3, 2).apply(q)
        self.assertNotEqual(int(full.view('u4')[0]), int(blocked.view('u4')[0]))

    def test_online_exact_no_charge_projection(self):
        q = np.asarray([1, -1, 0, 0], dtype=np.float32)
        chi = np.asarray([1, 2, 3, 4], dtype=np.float32)
        den = np.asarray(norm32(-project2(chi)))
        hq = -chi
        before = q.copy()
        arrays, result = online32(hq, chi, q, den)
        self.assertTrue(result['candidate'])
        self.assertTrue(same_bits(q, before))
        self.assertEqual(arrays['eta32'].dtype, np.float32)
        self.assertEqual(float(arrays['eta32']), 0)
        bad_q = q.copy(); bad_q[3] = 1
        self.assertFalse(online32(hq, chi, bad_q, den)[1]['candidate'])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            RaggedRows(self.H.astype(np.float64))
        with self.assertRaises(ValueError):
            BlockedRows(self.H, 2, 3)
        with self.assertRaises(ValueError):
            RaggedRows(self.H).apply(self.q.astype(np.float64))
        with self.assertRaises(ValueError):
            online32(np.ones(3, dtype='f4'), np.ones(3, dtype='f4'), np.ones(3, dtype='f4'), np.float32(0))


if __name__ == '__main__':
    unittest.main()
