"""Small independently enumerated capacity cases; no production counting."""
import unittest
import numpy as np
from scipy import sparse
import count as c


def reference(rows,cols,shape,block_rows,block_cols):
    height,width = shape[0]//block_rows,shape[1]//block_cols
    buckets = [[] for _ in range(height*width)]
    for row,col in zip(rows,cols):
        buckets[int(row)//block_rows*width+int(col)//block_cols].append((int(row),int(col)))
    return tuple(np.asarray([len(b) if key == 0 else len({p[key-1] for p in b}) for b in buckets],dtype='<i8')
                 for key in (0,2,1))


class TestCount(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.m = c.method()

    def test_01_frozen_closed_geometries(self):
        p,_ = c.frozen_plan()
        self.assertEqual(len(p['geometries_in_frozen_order']),6)
        self.assertEqual(len(set(c.GEOMETRIES)),6)
        self.assertTrue(all(w*h == 1000 and min(w,h) >= 10 for w,h in c.GEOMETRIES))

    def test_02_independent_set_counts_for_multiple_aspects(self):
        rng = np.random.default_rng(9)
        for _ in range(6):
            mask = rng.random((12,12)) < .3
            rows,cols = np.nonzero(mask)
            for height,width in ((1,6),(2,3),(3,2),(6,1)):
                actual = self.m.count_blocks(rows,cols,(12,12),12//height,12//width)
                expected = reference(rows,cols,(12,12),12//height,12//width)
                for a,b in zip(actual,expected): self.assertTrue(np.array_equal(a,b))

    def test_03_empty_and_full_rectangular_blocks(self):
        rows,cols = np.nonzero(np.ones((12,12),dtype=bool))
        z,cols_count,rows_count = self.m.count_blocks(rows,cols,(12,12),4,6)
        self.assertTrue(np.all(z == 24) and np.all(cols_count == 6) and np.all(rows_count == 4))
        empty = np.array([],dtype='<i8')
        self.assertTrue(all(not np.any(a) for a in self.m.count_blocks(empty,empty,(12,12),4,6)))

    def test_04_transposed_coordinates_exchange_active_axes(self):
        rows = np.asarray([0,0,1,5,7,10,11],dtype='<i8')
        cols = np.asarray([1,2,2,4,3,9,0],dtype='<i8')
        z,cx,ry = self.m.count_blocks(rows,cols,(12,12),4,6)
        zz,cc,rr = self.m.count_blocks(cols,rows,(12,12),6,4)
        self.assertTrue(np.array_equal(z.reshape(3,2).T,zz.reshape(2,3)))
        self.assertTrue(np.array_equal(cx.reshape(3,2).T,rr.reshape(2,3)))
        self.assertTrue(np.array_equal(ry.reshape(3,2).T,cc.reshape(2,3)))

    def test_05_duplicate_bounds_and_nondivisible_rejected(self):
        for rows,cols,br,bc in (([0,0],[1,1],4,6),([12],[0],4,6),([0],[-1],4,6),([0],[0],5,6)):
            with self.assertRaises(ValueError):
                self.m.count_blocks(np.asarray(rows,dtype='<i8'),np.asarray(cols,dtype='<i8'),(12,12),br,bc)

    def test_06_uniform_nine_array_formula_and_axis_asymmetry(self):
        self.assertEqual(self.m.matrix_bytes(1380,75,120),8976)
        self.assertEqual(self.m.matrix_bytes(3258,75,120),20244)
        self.assertEqual(self.m.matrix_bytes(10,3,5),94)
        self.assertEqual(self.m.matrix_bytes(10,5,3)-self.m.matrix_bytes(10,3,5),8)


if __name__ == '__main__': unittest.main(verbosity=2)
