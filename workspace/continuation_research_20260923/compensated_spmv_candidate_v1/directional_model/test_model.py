"""Directional arithmetic/ownership tests only; no SDK or native experiment."""
import unittest
import numpy as np
from scipy import sparse
import model as m


class DirectionalTests(unittest.TestCase):
    def test_explicit_own_chunk_and_direction_counts(self):
        # Six columns per block, two-entry chunks, row bands of four rows.
        h=sparse.csr_matrix(np.ones((12,12),dtype='f4'));q=np.ones(12,dtype='f4')
        for own in ('north','south'):
            part,count,states=m.local_partials(h,q,own,width=2,band=6,row_band=4,chunk=2)
            self.assertTrue(np.all(part==6))
            for row in range(12):
                cut=(row//4)*2+(0 if own=='north' else 2)
                np.testing.assert_array_equal(count['north'][row],[6-cut]*2)
                np.testing.assert_array_equal(count['south'][row],[cut]*2)
            self.assertEqual(int(count['north'].sum()+count['south'].sum()),h.nnz)

    def test_sparse_zero_directions_and_blocks(self):
        h=sparse.csr_matrix(np.diag(np.arange(1,13,dtype='f4')));q=np.ones(12,dtype='f4')
        for own,owner in m.VARIANTS:
            value,count,_=m.modeled_spmv(h,q,own,owner,width=2,band=6,row_band=4,chunk=2)
            np.testing.assert_array_equal(value,np.arange(1,13,dtype='f4'))
            self.assertEqual(int(count['north'].sum()+count['south'].sum()),12)

    def test_manual_direction_order_and_pair_merge(self):
        h=sparse.csr_matrix(np.tile(np.array([2**25,1,-2**25,2,-3,4],dtype='f4'),(6,1)))
        q=np.ones(6,dtype='f4')
        for own in ('north','south'):
            partial,_,states=m.local_partials(h,q,own,width=1,band=6,row_band=2,chunk=2)
            for row in range(6):
                cut=(row//2)*2+(0 if own=='north' else 2)
                north=h.toarray()[row,cut:][::-1];south=h.toarray()[row,:cut]
                expected=[]
                for terms in (north,south):
                    s=np.zeros((),dtype='f4');c=np.zeros((),dtype='f4')
                    for term in terms:s,c=m.PRIMITIVE.update(s,c,np.asarray(term),'neumaier')
                    expected.extend([s,c])
                for field,word in zip(('sN','cN','sS','cS'),expected):
                    self.assertEqual(states[field][row,0].view('u4'),word.view('u4'))
                merged=m.PRIMITIVE.accumulate(np.array(expected,dtype='f4'),'neumaier')
                self.assertEqual(partial[row,0].view('u4'),merged.view('u4'))

    def test_permutation_roundtrip(self):
        original=sparse.csr_matrix(np.diag(np.arange(1,13,dtype='f4')))
        q=np.arange(12,dtype='f4');p=np.array([11,2,1,0,9,8,7,3,4,6,5,10]);inverse=np.argsort(p)
        h=original[p,:][:,p].tocsr();h.sort_indices()
        value,_,_=m.modeled_spmv(h,q[p],'north','ascending',width=2,band=6,row_band=4,chunk=2)
        np.testing.assert_array_equal(value[inverse],original@q)

    def test_zero_matrix(self):
        h=sparse.csr_matrix((12,12),dtype='f4')
        value,counts,_=m.modeled_spmv(h,np.ones(12,dtype='f4'),'south','descending',width=2,band=6,row_band=4,chunk=2)
        self.assertFalse(value.any());self.assertFalse(counts['north'].any());self.assertFalse(counts['south'].any())

    def test_wrong_geometry_rejected(self):
        with self.assertRaises(ValueError):m.local_partials(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f4'),'north',width=2,band=6,row_band=3,chunk=2)

    def test_wrong_own_assignment_rejected(self):
        with self.assertRaises(ValueError):m.local_partials(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f4'),'auto',width=2,band=6,row_band=4,chunk=2)

    def test_wrong_owner_order_rejected(self):
        with self.assertRaises(ValueError):m.modeled_spmv(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f4'),'north','random',width=2,band=6,row_band=4,chunk=2)

    def test_fp64_input_rejected(self):
        with self.assertRaises(ValueError):m.local_partials(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f8'),'north',width=2,band=6,row_band=4,chunk=2)

    def test_frozen_variant_count_and_thresholds(self):
        self.assertEqual(m.VARIANTS,(('north','ascending'),('north','descending'),('south','ascending'),('south','descending')))
        thresholds=m.PRIMITIVE.load_screen().thresholds()
        self.assertEqual(thresholds['projected_product_screen_budget'],5e-7)
        self.assertEqual(thresholds['online_residual'],5e-7)
        self.assertEqual(thresholds['endpoint_residual'],1e-6)
        self.assertEqual(thresholds['endpoint_charge_max_abs'],1e-6)
        self.assertEqual(thresholds['endpoint_scaled_neutrality'],2**-24)


if __name__=='__main__':unittest.main(verbosity=2)
