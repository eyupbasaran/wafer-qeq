"""Small arithmetic/ownership tests; no frozen matrix products or native work."""
import unittest
import numpy as np
from scipy import sparse
import model as m


def scalar_kahan(terms):
    s=np.float32(0);c=np.float32(0)
    for value in terms:
        y=np.float32(value-c);t=np.float32(s+y);c=np.float32(np.float32(t-s)-y);s=t
    return s,c


class Tests(unittest.TestCase):
    def test_direction_counts_and_all_terms(self):
        h=sparse.csr_matrix(np.ones((12,12),dtype='f4'));q=np.ones(12,dtype='f4')
        for own in ('north','south'):
            part,counts,_=m.local_partials(h,q,own,width=2,band=6,row_band=4,chunk=2)
            np.testing.assert_array_equal(part,np.full((12,2),6,dtype='f4'))
            for row in range(12):
                cut=(row//4)*2+(0 if own=='north' else 2)
                np.testing.assert_array_equal(counts['north'][row],[6-cut]*2)
                np.testing.assert_array_equal(counts['south'][row],[cut]*2)
            self.assertEqual(int(counts['north'].sum()+counts['south'].sum()),144)
    def test_independent_scalar_directional_replay(self):
        values=np.array([2**25,1,-2**25,2,-3,4],dtype='f4');dense=np.tile(values,(6,1))
        h=sparse.csr_matrix(dense);q=np.array([1.25,1.125,1.25,1.5,1.75,1.125],dtype='f4')
        for own in ('north','south'):
            part,_,states=m.local_partials(h,q,own,width=1,band=6,row_band=2,chunk=2)
            terms=np.multiply(values,q,dtype=np.float32)
            for row in range(6):
                cut=(row//2)*2+(0 if own=='north' else 2)
                sn,cn=scalar_kahan(terms[cut:][::-1]);ss,cs=scalar_kahan(terms[:cut])
                for field,value in [('sN',sn),('cN',cn),('sS',ss),('cS',cs)]:
                    self.assertEqual(states[field][row,0].view('u4'),value.view('u4'))
                # With exactly two normal/zero words, compensated finish rounds their exact sum.
                expected=np.float32(np.float64(sn)+np.float64(ss))
                self.assertEqual(part[row,0].view('u4'),expected.view('u4'))
    def test_kahan_c_is_not_neumaier_low_component(self):
        dense=np.zeros((6,6),dtype='f4');dense[2,[0,4,5]]=[-2**25,1,2**25]
        partial,_,states=m.local_partials(sparse.csr_matrix(dense),np.ones(6,dtype='f4'),'north',width=1,band=6,row_band=2,chunk=2)
        self.assertEqual(states['sN'][2,0],np.float32(2**25));self.assertEqual(states['cN'][2,0],np.float32(-1))
        self.assertEqual(partial[2,0],np.float32(0))
        wrong=m.P.accumulate(np.array([states[k][2,0] for k in ('sN','cN','sS','cS')],dtype='f4'),'neumaier')
        self.assertEqual(wrong,np.float32(-1));self.assertNotEqual(wrong,partial[2,0])
    def test_standard_kahan_finish_uses_sum(self):
        self.assertEqual(m.P.finish(np.asarray(np.float32(2)),np.asarray(np.float32(1)),'kahan'),np.float32(2))
    def test_owner_neumaier_preserves_small_partial(self):
        partial=np.array([[2**25,1,-2**25]],dtype='f4')
        for reverse in (False,True):self.assertEqual(m.P.owner_merge(partial,'neumaier',reverse)[0],np.float32(1))
    def test_sparse_zero_blocks_and_directions(self):
        h=sparse.csr_matrix(np.diag(np.arange(1,13,dtype='f4')));q=np.ones(12,dtype='f4')
        for own,owner in m.VARIANTS:
            value,counts,_=m.modeled_spmv(h,q,own,owner,width=2,band=6,row_band=4,chunk=2)
            np.testing.assert_array_equal(value,np.arange(1,13,dtype='f4'))
            self.assertEqual(int(counts['north'].sum()+counts['south'].sum()),12)
    def test_zero_matrix(self):
        value,counts,_=m.modeled_spmv(sparse.csr_matrix((12,12),dtype='f4'),np.ones(12,dtype='f4'),'south','descending',width=2,band=6,row_band=4,chunk=2)
        self.assertFalse(value.any());self.assertFalse(counts['north'].any());self.assertFalse(counts['south'].any())
    def test_permutation_roundtrip(self):
        original=sparse.csr_matrix(np.diag(np.arange(1,13,dtype='f4')));q=np.arange(12,dtype='f4')
        p=np.array([11,2,1,0,9,8,7,3,4,6,5,10]);h=original[p,:][:,p].tocsr();h.sort_indices()
        value,_,_=m.modeled_spmv(h,q[p],'north','ascending',width=2,band=6,row_band=4,chunk=2)
        np.testing.assert_array_equal(value[np.argsort(p)],original@q)
    def test_wrong_geometry(self):
        with self.assertRaises(ValueError):m.local_partials(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f4'),'north',width=2,band=6,row_band=3,chunk=2)
    def test_invalid_orders(self):
        h=sparse.eye(12,dtype='f4',format='csr');q=np.ones(12,dtype='f4')
        with self.assertRaises(ValueError):m.local_partials(h,q,'random',width=2,band=6,row_band=4,chunk=2)
        with self.assertRaises(ValueError):m.modeled_spmv(h,q,'north','random',width=2,band=6,row_band=4,chunk=2)
    def test_fp64_inputs_rejected(self):
        with self.assertRaises(ValueError):m.local_partials(sparse.eye(12,dtype='f4',format='csr'),np.ones(12,dtype='f8'),'north',width=2,band=6,row_band=4,chunk=2)
    def test_fixed_cases_and_thresholds(self):
        self.assertEqual(m.VARIANTS,(('north','ascending'),('north','descending'),('south','ascending'),('south','descending')))
        screen=m.P.load_screen();self.assertEqual(tuple(screen.STEPS),(48,54,55))
        t=screen.thresholds();self.assertEqual(t['online_residual'],5e-7);self.assertEqual(t['projected_product_screen_budget'],5e-7)
        self.assertEqual(t['endpoint_residual'],1e-6);self.assertEqual(t['endpoint_charge_max_abs'],1e-6)
        self.assertEqual(t['endpoint_scaled_neutrality'],2**-24)


if __name__=='__main__':unittest.main(verbosity=2)
