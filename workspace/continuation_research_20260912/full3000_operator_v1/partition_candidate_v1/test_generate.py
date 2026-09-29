import unittest

import numpy as np
from scipy import sparse

import generate


class CandidateTests(unittest.TestCase):
    def fixture(self):
        # New coordinates (0,0),(2,0),(2,2), with one explicit trailing padding slot.
        p = np.array([2,0,1],dtype=np.int64)
        a = {
            'mat_vals_buf':np.array([[[1.,-2.,3.,0.]]],dtype='f4'),
            'mat_rows_buf':np.array([[[0,1,1,0]]],dtype='u2'),
            'mat_col_idx_buf':np.array([[[0,2,0]]],dtype='u2'),
            'mat_col_loc_buf':np.array([[[0,2,0]]],dtype='u2'),
            'mat_col_len_buf':np.array([[[2,1,0]]],dtype='u2'),
            'y_rows_init_buf':np.array([[[0,2,0]]],dtype='u2'),
            'local_nnz':np.array([[[3]]],dtype='u2'),
            'local_nnz_cols':np.array([[[2]]],dtype='u2'),
            'local_nnz_rows':np.array([[[2]]],dtype='u2')}
        old=sparse.csr_matrix((np.array([1.,-2.,3.],dtype='f4'),
            (p[np.array([0,2,2])],p[np.array([0,0,2])])),shape=(3,3))
        return a,p,old

    def test_independent_original_decode(self):
        a,p,old=self.fixture()
        proof=generate.original_coordinate_check(a,p,old,1,1)
        self.assertEqual(proof['recovered_entries'],3)
        self.assertTrue(proof['coefficient_bits_exact'])
        self.assertEqual(sum(proof['padding_words_by_array'].values()),6)

    def test_padding_signed_zero_rejected(self):
        a,p,old=self.fixture()
        a['mat_vals_buf'].view('u4')[0,0,3]=0x80000000
        with self.assertRaisesRegex(ValueError,'Zero padding'):
            generate.original_coordinate_check(a,p,old,1,1)

    def test_coefficient_one_bit_rejected(self):
        a,p,old=self.fixture()
        a['mat_vals_buf'].view('u4')[0,0,0]^=1
        with self.assertRaisesRegex(ValueError,'FP32 coefficient bit'):
            generate.original_coordinate_check(a,p,old,1,1)

    def test_reordered_coordinate_corruption_rejected(self):
        a,p,old=self.fixture()
        a['mat_col_idx_buf'][0,0,1]=1
        with self.assertRaisesRegex(ValueError,'original coordinate'):
            generate.original_coordinate_check(a,p,old,1,1)

    def test_single_capacity_edit(self):
        raw=b'prefix\n'+generate.CAPACITY_BEFORE+b'\nsuffix'
        new=generate.patch_capacity(raw)
        self.assertEqual(new.replace(generate.CAPACITY_AFTER,generate.CAPACITY_BEFORE),raw)
        with self.assertRaises(ValueError):generate.patch_capacity(raw+raw)

    def test_exact_capacity_and_bytes(self):
        specs=generate.MATRIX
        self.assertEqual(sum(s[0] for s in specs.values()),3108)
        self.assertEqual(sum(s[0]*(4 if s[1]=='f4' else 2) for s in specs.values()),8976)


if __name__=='__main__':
    unittest.main()
