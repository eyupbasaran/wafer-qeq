"""Tiny arithmetic and complete-frame loading checks; no reference factorization."""
import unittest
import numpy as np
import data
import prepare


class Tests(unittest.TestCase):
    def test_periodic_edges_not_deduplicated_and_self_twice(self):
        h=data.reconstruct(np.array([7,3]),np.array([2.,4.]),[7,7,3],[3,3,3],[.25,.5,.125])
        np.testing.assert_array_equal(h,np.array([[2.,.75],[.75,4.25]]))

    def test_representation_and_inverse(self):
        h=np.array([[3.,.3],[.3,7.]],dtype='f8');chi=np.array([1.1,2.3],dtype='f8')
        a,c,b,w=data.represent(h,chi)
        np.testing.assert_array_equal(a.toarray().view('u4'),h.astype('f4').view('u4'))
        np.testing.assert_array_equal(b.view('u4'),(1./a.diagonal().astype('f8')).astype('f4').view('u4'))
        np.testing.assert_array_equal(b,w)

    def test_invalid_pattern_and_symmetry_rejected(self):
        h=np.array([[2.,1e-100],[1e-100,3.]],dtype='f8')
        with self.assertRaises(ValueError):data.represent(h,np.ones(2,dtype='f8'))
        h[0,1]=1.;h[1,0]=0.
        with self.assertRaises(ValueError):data.represent(h,np.ones(2,dtype='f8'))

    def test_complete_actual_source_no_reference_read(self):
        f=data.load_frame();p=f['provenance']
        self.assertEqual(f['h32'].shape,(105,105));self.assertEqual(f['h32'].nnz,4239)
        self.assertEqual(f['capacity'],196);self.assertEqual(sum(p['owner_nnz']),4239)
        self.assertFalse(p['source_charges_read']);self.assertFalse(p['principal_submatrix'])
        self.assertEqual(p['license']['generated_dataset_redistribution_status'],'local-only-pending-review')

    def test_prospective_reference_bound_and_unchanged_gates(self):
        p=prepare.prospective()
        self.assertEqual(p['reference_factorizations'],4);self.assertEqual(p['SPD_Cholesky_checks'],2)
        self.assertEqual(p['solver_trajectories'],0);self.assertEqual(p['downstream']['online_eta'],5e-7)
        self.assertEqual(p['downstream']['offline_charge_max'],1e-6)


if __name__=='__main__':unittest.main(verbosity=2)
