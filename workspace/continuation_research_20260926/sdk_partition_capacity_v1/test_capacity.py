"""Small independent count/accounting tests. No matrix-vector product."""
import unittest
import numpy as np
from scipy import sparse
import capacity as c

def simple(rows,cols,shape,br,bc):
    width=shape[1]//bc;height=shape[0]//br
    z=np.zeros(width*height,dtype='<i8');rs=[set() for _ in z];cs=[set() for _ in z]
    for row,col in zip(rows,cols):
        owner=int(row//br)*width+int(col//bc);z[owner]+=1;rs[owner].add(int(row%br));cs[owner].add(int(col%bc))
    return z,np.array(list(map(len,cs)),dtype='<i8'),np.array(list(map(len,rs)),dtype='<i8')

class Tests(unittest.TestCase):
    def test_small_independent_counts_and_sum(self):
        row=np.array([0,0,1,2,3,4,5,5],dtype='<i8');col=np.array([0,5,1,3,1,5,2,7],dtype='<i8')
        got=c.count_blocks(row,col,(6,8),3,4)
        for actual,want in zip(got,simple(row,col,(6,8),3,4)):np.testing.assert_array_equal(actual,want)
        self.assertEqual(int(got[0].sum()),8)

    def test_empty_and_full_blocks(self):
        empty=np.array([],dtype='<i8')
        for a in c.count_blocks(empty,empty,(6,8),3,4):self.assertFalse(np.any(a))
        row,col=np.indices((6,8));got=c.count_blocks(row.ravel(),col.ravel(),(6,8),3,4)
        np.testing.assert_array_equal(got[0],[12]*4);np.testing.assert_array_equal(got[1],[4]*4);np.testing.assert_array_equal(got[2],[3]*4)

    def test_random_independent_counts(self):
        rng=np.random.default_rng(9426)
        for _ in range(30):
            chosen=rng.choice(48,size=int(rng.integers(0,49)),replace=False);row,col=chosen//8,chosen%8
            for actual,want in zip(c.count_blocks(row,col,(6,8),3,4),simple(row,col,(6,8),3,4)):
                np.testing.assert_array_equal(actual,want)

    def test_duplicates_and_bounds_rejected(self):
        for rows,cols in [([0,0],[1,1]),([-1],[0]),([6],[0]),([0],[8])]:
            with self.assertRaises(ValueError):c.count_blocks(np.array(rows,dtype='<i8'),np.array(cols,dtype='<i8'),(6,8),3,4)

    def test_uniform_nine_array_formula(self):
        self.assertEqual(c.matrix_bytes(1380,75,120),8976)
        self.assertEqual(c.matrix_bytes(2165,75,120),13686)
        for bad in (True,-1,1.0):
            with self.assertRaises(ValueError):c.matrix_bytes(bad,75,120)

    def test_inverse_rejected_when_wrong(self):
        p=np.array([2,0,1],dtype='<i8');inv=np.array([1,2,0],dtype='<i8');c.permutation(p,inv,3)
        with self.assertRaises(ValueError):c.permutation(p,p,3)
        bad=inv.copy();bad[0]=bad[1]
        with self.assertRaises(ValueError):c.permutation(p,bad,3)

if __name__=='__main__':unittest.main()
