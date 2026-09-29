"""Offline adversarial arithmetic and mapping checks; no native execution."""
import hashlib
import unittest
import numpy as np
from scipy import sparse
import model as m


class AccumulatorTests(unittest.TestCase):
    def test_cancellation_recovers_small_term(self):
        v=np.array([2**25,1,-2**25],dtype='f4')
        self.assertEqual(float(m.accumulate(v,'naive')),0)
        self.assertEqual(float(m.accumulate(v,'kahan')),0)
        self.assertEqual(float(m.accumulate(v,'neumaier')),1)
    def test_negative_cancellation(self):
        self.assertEqual(float(m.accumulate(np.array([-2**24,-1,2**24],dtype='f4'),'neumaier')),-1)
    def test_reversed_cancellation(self):
        self.assertEqual(float(m.accumulate(np.array([-2**24,1,2**24],dtype='f4'),'neumaier')),1)
    def test_exact_signs_and_zeros(self):
        values=np.array([-4,0,2,1,-1,0,3],dtype='f4')
        for arm in m.ARMS:self.assertEqual(float(m.accumulate(values,arm)),1)
    def test_empty_sequence(self):
        for arm in m.ARMS:self.assertEqual(float(m.accumulate(np.array([],dtype='f4'),arm)),0)
    def test_kahan_sign_convention(self):
        s,c=m.update(np.array(2**24,dtype='f4'),np.array(0,dtype='f4'),np.array(1,dtype='f4'),'kahan')
        self.assertEqual(float(c),-1);self.assertEqual(float(m.finish(s,c,'kahan')),2**24)
    def test_neumaier_final_round(self):
        s,c=m.update(np.array(2**24,dtype='f4'),np.array(0,dtype='f4'),np.array(1,dtype='f4'),'neumaier')
        self.assertEqual(float(c),1);self.assertEqual(m.finish(s,c,'neumaier').dtype,np.dtype('f4'))
    def test_fp64_input_rejected(self):
        with self.assertRaises(ValueError):m.accumulate(np.array([1.],dtype='f8'),'neumaier')
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):m.accumulate(np.array([np.inf],dtype='f4'),'neumaier')
    def test_subnormal_rejected(self):
        with self.assertRaises(ValueError):m.accumulate(np.array([2**-149],dtype='f4'),'neumaier')
    def test_unknown_arm_rejected(self):
        with self.assertRaises(ValueError):m.accumulate(np.array([1],dtype='f4'),'other')


class MappingTests(unittest.TestCase):
    def setUp(self):
        dense=np.array([[1,0,2,0,0,3],[0,-4,0,0,5,0],[0,0,0,0,0,0],
            [2,1,0,-1,0,0],[0,0,2,0,0,0],[0,1,0,0,2,0]],dtype='f4')
        self.h=sparse.csr_matrix(dense);self.q=np.array([1,2,4,8,16,32],dtype='f4')
    def test_no_lost_terms_and_zero_blocks(self):
        for arm in m.ARMS:
            for reverse in (False,True):
                part,count=m.local_partials(self.h,self.q,arm,reverse,width=3,band=2)
                self.assertEqual(int(count.sum()),self.h.nnz);self.assertTrue(np.all(part[count==0]==0))
                np.testing.assert_array_equal(part,np.array([[1,8,96],[-8,0,80],[0,0,0],[4,-8,0],[0,8,0],[2,0,32]],dtype='f4'))
    def test_all_associations_exact_dyadic(self):
        expected=np.asarray(self.h.astype('f8')@self.q.astype('f8'),dtype='f4')
        for arm in m.ARMS:
            for local in (False,True):
                for merge in (False,True):
                    value,_=m.modeled_spmv(self.h,self.q,arm,local,merge,width=3,band=2)
                    np.testing.assert_array_equal(value,expected)
    def test_coordinate_roundtrip(self):
        p=np.array([5,2,0,4,1,3]);inverse=np.argsort(p)
        perm=self.h[p,:][:,p].tocsr();perm.sort_indices()
        expected=np.asarray(self.h.astype('f8')@self.q.astype('f8'),dtype='f4')
        value,_=m.modeled_spmv(perm,self.q[p],'neumaier',width=3,band=2)
        np.testing.assert_array_equal(value[inverse],expected)
    def test_zero_matrix(self):
        h=sparse.csr_matrix((6,6),dtype='f4')
        value,count=m.modeled_spmv(h,self.q,'neumaier',width=3,band=2)
        self.assertFalse(np.any(value));self.assertFalse(np.any(count))
    def test_owner_stage_cancellation(self):
        partial=np.array([[2**24,1,-2**24],[0,0,0],[-2**24,-1,2**24]],dtype='f4')
        np.testing.assert_array_equal(m.owner_merge(partial,'neumaier'),np.array([1,0,-1],dtype='f4'))
    def test_two_stage_candidate(self):
        h=sparse.csr_matrix(np.array([[2**24,1,-2**24,2,0,0],[0,0,0,0,0,0],
            [0,0,0,0,0,0],[0,0,0,0,0,0],[0,0,0,0,0,0],[0,0,0,0,0,0]],dtype='f4'))
        value,_=m.modeled_spmv(h,np.ones(6,dtype='f4'),'neumaier',width=2,band=3)
        self.assertEqual(float(value[0]),3)
    def test_wrong_partition_rejected(self):
        with self.assertRaises(ValueError):m.modeled_spmv(self.h,self.q,'neumaier',width=2,band=2)
    def test_wrong_input_shape_rejected(self):
        with self.assertRaises(ValueError):m.modeled_spmv(self.h,self.q[:-1],'neumaier',width=3,band=2)


class ProtocolTests(unittest.TestCase):
    def test_protocol_pin(self):
        self.assertEqual(hashlib.sha256((m.HERE/'PROTOCOL.md').read_bytes()).hexdigest(),m.PROTOCOL_SHA)
    def test_auditor_pin_and_thresholds(self):
        screen=m.load_screen();thresholds=screen.thresholds()
        self.assertEqual(thresholds['projected_product_screen_budget'],5e-7)
        self.assertEqual(thresholds['endpoint_residual'],1e-6)
        self.assertEqual(thresholds['endpoint_charge_max_abs'],1e-6)
        self.assertEqual(thresholds['endpoint_scaled_neutrality'],2**-24)
    def test_frozen_candidate_count(self):
        self.assertEqual(m.ARMS,('naive','kahan','neumaier'));self.assertEqual(len(m.ORDERS),4)


if __name__=='__main__':unittest.main(verbosity=2)
