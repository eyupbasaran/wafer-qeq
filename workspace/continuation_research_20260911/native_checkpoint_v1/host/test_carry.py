"""Synthetic order/state corruption tests, without loading scientific fixtures."""
import unittest
import numpy as np
from carry_model import carry,decode
from qualify_carry import canonical,load_oracle,PINS

def fixture(terms):
    blocks={(y,x):[] for y in range(8) for x in range(8)};rows=[]
    for row,col,value in terms:
        f=np.float32(value);blocks[row//24,col//24].append((row%24,col%24,f))
        rows.append((row,col,int(np.asarray(f).view('u4'))))
    for entries in blocks.values():entries.sort(key=lambda e:(e[1],e[0]))
    return blocks,sorted(rows)

class Tests(unittest.TestCase):
    def setUp(self):self.fp=load_oracle();self.q=np.ones(192,dtype='f4').view('u4')
    def test_canonical_prefixes_and_interleaved_rows(self):
        blocks,rows=fixture([(0,0,2**24),(0,1,1),(0,24,1),(17,0,3),(17,24,-2),(191,191,7)])
        c=carry(blocks,self.q);o=canonical(rows,self.q,self.fp)
        np.testing.assert_array_equal(c['prefix_bits'],o['prefix_bits'])
        np.testing.assert_array_equal(c['output_bits'],o['output_bits'])
        self.assertEqual(c['products'],6)
    def test_empty_blocks_preserve_both_states(self):
        blocks,_=fixture([(0,0,2**24),(0,1,1)])
        c=carry(blocks,self.q)['prefix_bits']
        self.assertNotEqual(int(c[0,0,0,1]),0)
        for x in range(1,8):np.testing.assert_array_equal(c[0,x],c[0,0])
    def test_reset_correction_changes_result(self):
        blocks,_=fixture([(0,0,2**24),(0,1,1),(0,24,1)])
        good=carry(blocks,self.q)['output_bits'][0]
        # The broken boundary loses the -1 correction from the first block.
        bad=np.add(np.float32(2**24),np.float32(1),dtype='f4').view('u4')
        self.assertNotEqual(int(good),int(bad))
    def test_reversed_blocks_changes_result(self):
        blocks,_=fixture([(0,0,2**26),(0,1,1),(0,24,-2**26)])
        wrong={(y,x):blocks[y,7-x] for y in range(8) for x in range(8)}
        self.assertNotEqual(int(carry(blocks,self.q)['output_bits'][0]),int(carry(wrong,self.q)['output_bits'][0]))
    def test_final_sum_plus_correction_is_wrong(self):
        blocks,_=fixture([(0,0,2**24),(0,1,1)])
        got=carry(blocks,self.q);s,c=map(int,got['prefix_bits'][0,7,0])
        self.assertNotEqual(self.fp.add_bits(s,c),int(got['output_bits'][0]))
    def test_dense_row_mapping_not_compressed_slot(self):
        a={}
        for name,n,dtype in [('mat_vals_buf',200,'f4'),('mat_rows_buf',200,'u2'),
            ('mat_col_loc_buf',24,'u2'),('mat_col_len_buf',24,'u2'),('mat_col_idx_buf',24,'u2'),
            ('y_rows_init_buf',24,'u2'),('local_nnz',1,'u2'),('local_nnz_cols',1,'u2'),('local_nnz_rows',1,'u2')]:
            a['input_'+name]=np.zeros((8,8,n),dtype=dtype)
        for name in ('local_nnz','local_nnz_cols','local_nnz_rows','mat_col_len_buf'):a['input_'+name][0,0,0]=1
        a['input_mat_vals_buf'][0,0,0]=2;a['input_y_rows_init_buf'][0,0,0]=17
        blocks,rows=decode(a);self.assertEqual(rows[0][:2],(17,0))
        got=carry(blocks,self.q)['output_bits'].view('f4')
        self.assertEqual(got[17],2);self.assertEqual(got[0],0)
        a['input_mat_rows_buf'][0,0,0]=17
        with self.assertRaises(ValueError):decode(a)
    def test_nonfinite_rejected(self):
        blocks,_=fixture([(0,0,1)])
        q=self.q.copy();q[0]=0x7f800000
        with self.assertRaises(ValueError):carry(blocks,q)
        with self.assertRaises(ValueError):carry(blocks,self.q[:2])
    def test_exact_oracle_rejects_underflow(self):
        blocks,rows=fixture([(0,0,2**-126)])
        q=self.q.copy();q[0]=np.asarray(np.float32(0.5)).view('u4')
        with self.assertRaises(ValueError):canonical(rows,q,self.fp)
    def test_fixed_archive_pin(self):
        self.assertEqual(PINS['arrays.npz'],'9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18')
        self.assertEqual(len(PINS['arrays.npz']),64)

if __name__=='__main__':unittest.main(verbosity=2)
