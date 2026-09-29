"""Tiny blocks only; no production source load, 3000 factorization or solve."""
import tempfile,unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import diagnose as d

class Tests(unittest.TestCase):
    def test_parent_SPD_does_not_imply_lift_SPD(self):
        a=1.5*np.eye(3);b=np.ones((3,3))-np.eye(3)
        self.assertTrue(np.all(np.linalg.eigvalsh(a+b)>0));self.assertLess(np.linalg.eigvalsh(a-b).min(),0)
        plus=d.factor_block(sparse.csr_matrix(a+b));minus=d.factor_block(sparse.csr_matrix(a-b))
        self.assertTrue(plus['numerical_SPD_evidence']);self.assertFalse(minus['numerical_SPD_evidence'])
        self.assertGreater(minus['failed_leading_minor'],0)
        q=np.block([[np.eye(3),np.eye(3)],[np.eye(3),-np.eye(3)]])/np.sqrt(2)
        np.testing.assert_allclose(q.T@np.block([[a,b],[b,a]])@q,sparse.block_diag((a+b,a-b)).toarray(),atol=2e-15)
    def test_factor_reconstruction_condition_and_saved_identity(self):
        h=np.array([[4.,1.],[1.,3.]])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'factor.npy';got=d.factor_block(sparse.csr_matrix(h),save_factor=path)
            self.assertEqual(got['status'],'NUMERICAL_SPD_EVIDENCE');self.assertLess(got['reconstruction']['relative_inf'],1e-14)
            self.assertAlmostEqual(got['reciprocal_one_norm_condition_estimate'],1/np.linalg.cond(h,1),places=13)
            factor=np.load(path,allow_pickle=False);np.testing.assert_allclose(factor@factor.T,h,atol=1e-14)
            self.assertEqual(got['saved_factor'],d.file_identity(path))
    def test_singular_and_asymmetric_rejected(self):
        singular=d.factor_block(sparse.csr_matrix(np.ones((2,2))))
        self.assertFalse(singular['numerical_SPD_evidence'])
        with self.assertRaises(ValueError):d.factor_block(sparse.csr_matrix([[2.,1.],[0.,2.]]))
    def test_mapping_inverse_and_exact_blockswap(self):
        a=sparse.csr_matrix(np.diag(np.array([4.,5.,6.],dtype='f4')))
        b=sparse.csr_matrix(np.array([[0.,.25,.5],[.25,0.,.75],[.5,.75,0.]],dtype='f4'))
        t=sparse.bmat([[a,b],[b,a]],format='csr');p=np.array([2,5,0,4,1,3],dtype='i8');inv=np.argsort(p)
        mapped=t[p,:][:,p].tocsr();mapped.sort_indices();unmapped=d.undo_mapping(mapped,p,inv)
        aa,bb=d.extract_blocks(unmapped);d.same(aa,a,'same A0');d.same(bb,b,'same A1')
        with self.assertRaises(ValueError):d.undo_mapping(mapped,p,np.roll(inv,1))
        wrong=t.copy();wrong.data[wrong.indptr[3]]+=np.float32(.125)
        with self.assertRaises(ValueError):d.extract_blocks(wrong)
    def test_source_partition_cast_and_promoted_minus(self):
        h=np.array([[4.,.2,.3],[.2,5.,.4],[.3,.4,6.]],dtype='f8')
        xyz=np.array([[1.,1.,1.],[9.,1.,1.],[5.,1.,1.]],dtype='f8');length=np.array([10.,10.,10.])
        s0,s1=d.source_blocks(sparse.csr_matrix(h),xyz,length)
        self.assertEqual(s1.nnz,2);self.assertEqual(s1[0,1],h[0,1]);self.assertEqual(s0[0,1],0)
        plus,minus=d.represented_modes(s0.astype('f4'),s1.astype('f4'),sparse.csr_matrix(h.astype('f4')))
        np.testing.assert_array_equal(plus.toarray(),h.astype('f4').astype('f8'))
        expected=h.astype('f4').astype('f8');expected[0,1]*=-1;expected[1,0]*=-1
        np.testing.assert_array_equal(minus.toarray(),expected)
        self.assertNotEqual(plus[0,1],h[0,1]) # Exact represented promotion, not accidental H64 use.
    def test_nonfinite_and_overlap_rejected(self):
        with self.assertRaises(ValueError):d.factor_block(sparse.csr_matrix([[float('nan')]]))
        a=sparse.csr_matrix(np.eye(2,dtype='f4'))
        with self.assertRaises(ValueError):d.represented_modes(a,a,a+a)
    def test_guard_and_no_dense6000_policy(self):
        def fail():raise TimeoutError('synthetic bound')
        with self.assertRaises(TimeoutError):d.factor_block(sparse.csr_matrix(np.eye(2)),fail)
        self.assertEqual(d.array_memory_note()['maximum_dense_block_dimension'],3000)
        self.assertTrue(d.array_memory_note()['no_dense6000'])

if __name__=='__main__':unittest.main()
