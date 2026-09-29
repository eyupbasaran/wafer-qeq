"""Synthetic small matrices only; no production input/model/solver is run."""
import unittest
import numpy as np
from scipy import sparse
import screen as s


def matrix():
    # Empty row4; row0 has an order-sensitive cancellation; explicit signed zero row5.
    return sparse.csr_matrix((np.asarray([2**25,1,-2**25,2,-3,4,0.,-0.],dtype='f4'),
        np.asarray([0,1,2,1,0,3,4,5],dtype='i4'),np.asarray([0,3,4,5,6,6,8],dtype='i4')),shape=(6,6))


def tables(h):
    demand=np.zeros((2,6),dtype=bool)
    for owner in range(2):demand[owner,h.indices[h.indptr[3*owner]:h.indptr[3*owner+3]]]=True
    local=np.zeros((2,2,1),dtype='<u4');prefix=np.zeros((2,3),dtype='<u2')
    for owner in range(2):
        for sy in range(2):
            for col in range(3):
                if demand[owner,sy*3+col]:local[owner,sy,0]|=np.uint32(1<<col)
            prefix[owner,sy+1]=prefix[owner,sy]+int(demand[owner,sy*3:(sy+1)*3].sum())
    return dict(local_masks=local,local_rank_prefix=prefix,demand_bits_little=np.packbits(demand,axis=1,bitorder='little'))


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.P=s.primitives()

    def test_address_only_remapping_preserves_all_bits(self):
        h=matrix();q=np.asarray([1,1,1,-2,0,-0.],dtype='f4')
        for arm in s.ARMS:
            expected=s.row_product(h,q,arm,self.P)
            for p in (np.arange(6,dtype='i8'),np.asarray([0,2,1,5,3,4],dtype='i8'),np.arange(5,-1,-1,dtype='i8')):
                m,inv=s.remap_terms(h,p,False);got=s.row_product(m,q[p],arm,self.P)[inv]
                np.testing.assert_array_equal(got.view('u4'),expected.view('u4'))

    def test_sorted_address_order_can_change_naive_arithmetic(self):
        h=matrix();q=np.ones(6,dtype='f4');p=np.asarray([0,2,1,3,4,5],dtype='i8')
        a,inv=s.remap_terms(h,p,False);b,_=s.remap_terms(h,p,True)
        self.assertFalse(a.has_sorted_indices);self.assertTrue(b.has_sorted_indices)
        self.assertEqual(float(s.row_product(a,q[p],'naive',self.P)[inv][0]),0.)
        self.assertEqual(float(s.row_product(b,q[p],'naive',self.P)[inv][0]),1.)
        self.assertEqual(float(s.row_product(a,q[p],'neumaier',self.P)[inv][0]),1.)

    def test_vectorized_recurrence_matches_independent_scalar_terms(self):
        h=matrix();q=np.asarray([1,1,1,-2,0,-0.],dtype='f4')
        for arm in s.ARMS:
            got=s.row_product(h,q,arm,self.P);expected=[]
            for row in range(6):
                terms=[]
                for at in range(h.indptr[row],h.indptr[row+1]):terms.append(self.P.mul(h.data[at],q[h.indices[at]]))
                expected.append(self.P.accumulate(np.asarray(terms,dtype='f4'),arm))
            np.testing.assert_array_equal(got.view('u4'),np.asarray(expected,dtype='f4').view('u4'))
            self.assertEqual(got[4].view('u4'),0) # Empty-row positive zero.

    def test_compact_addresses_demand_and_capacity_independent_of_order(self):
        h=matrix();p=np.asarray([0,2,1,5,3,4],dtype='i8')
        a,_=s.remap_terms(h,p,False);b,_=s.remap_terms(h,p,True);t=tables(b)
        cap=int(np.diff(b.indptr[::3]).max())
        ra,pa=s.compact_proof(a,t,cap);rb,pb=s.compact_proof(b,t,cap)
        self.assertEqual(pa,pb);self.assertEqual(pa['terms_checked'],8)
        self.assertEqual([r['csr_rowptr'] for r in ra],[r['csr_rowptr'] for r in rb])
        self.assertNotEqual(ra[0]['csr_columns'],rb[0]['csr_columns'])
        bad={k:v.copy() for k,v in t.items()};bad['local_rank_prefix'][0,1]+=1
        with self.assertRaises(ValueError):s.compact_proof(a,bad,cap)
        bad={k:v.copy() for k,v in t.items()};bad['local_masks'][0,0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):s.compact_proof(a,bad,cap)
        with self.assertRaises(ValueError):s.compact_proof(a,t,cap-1)

    def test_fixed_original_fp64_evaluator_and_projection(self):
        h=matrix();q=np.ones(6,dtype='f4');exact=s.reference_product(h,q)
        self.assertEqual(exact[0],1.);self.assertEqual(exact[4],0.)
        np.testing.assert_array_equal(s.project(np.asarray([1.,2.,3.])),[-1.,0.,1.])
        chi=np.arange(6,dtype='f8');y=exact.astype('f4');report=s.metrics(exact,y,chi,q)
        self.assertEqual(report['product_error_norm'],0.)
        self.assertEqual(report['projected_product_error_relative'],0.)
        self.assertFalse(report['actual_device_stop_qualified'])

    def test_failclosed_bad_permutation_and_invalid_fp32(self):
        with self.assertRaises(ValueError):s.inverse(np.asarray([0,0],dtype='i8'))
        with self.assertRaises(ValueError):s.inverse(np.asarray([0,1],dtype='i4'))
        h=matrix();q=np.ones(6,dtype='f4');q[0]=np.inf
        with self.assertRaises(ValueError):s.row_product(h,q,'naive',self.P)
        q[0]=np.nextafter(np.float32(0),np.float32(1))
        with self.assertRaises(ValueError):s.row_product(h,q,'neumaier',self.P)

    def test_scope_fixed_and_no_sorted_only_model_call(self):
        raw=(s.HERE/'screen.py').read_text()
        self.assertEqual(s.NAMES,('current_random','original','rcm','geometric_rcb'))
        self.assertEqual(s.STEPS,(16,32,48,51,52))
        self.assertEqual(len(s.NAMES)*len(s.ORDERS)*len(s.ARMS)*len(s.STEPS),80)
        self.assertNotIn('P.local_partials(',raw);self.assertNotIn('P.modeled_spmv(',raw)
        self.assertNotIn('iterate(',raw)


if __name__=='__main__':unittest.main(verbosity=2)
