"""Synthetic output-screen regressions; no frozen scientific case is evaluated."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import audit as a


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=a.helper()

    def problem(self):
        n=3000;p=np.roll(np.arange(n),17);inverse=np.argsort(p)
        q=np.zeros(n,dtype='f4');q[0]=1;q[1]=-1
        problem=dict(h64=sparse.eye(n,format='csr'),chi=-q.astype('f8'),reference=q.astype('f8'),
            p=p,inverse=inverse,q=np.stack([q[p]]*3),q_original=np.stack([q]*3))
        return problem,problem['q'][2].copy().view('u4')

    def test_exact_synthetic_output_passes_without_custody_claim(self):
        problem,q=self.problem();result=a.audit_arrays(problem,q.reshape(25,40,3),q,self.m)
        self.assertTrue(result['all_cases_pass_screen'])
        self.assertEqual(result['cases'][0]['projected_product_error_relative'],0)
        for key in ('native_custody_proven','full_solver_qualified','performance_claimed','complete_gather_verified',
            'actual_device_online_acceptance_proven','complete_runtime_matrix_persistence_verified'):
            self.assertFalse(result[key])
        self.assertTrue(result['external_protocol_receipt_and_ack_required'])

    def test_thresholds_and_metrics_are_unchanged(self):
        problem,q=self.problem();out=q.view('f4').copy();out[problem['inverse'][0]]+=np.float32(1e-4)
        got=a.audit_arrays(problem,out.view('u4'),q,self.m)
        original=self.m.audit_arrays(problem,np.asarray([55],dtype='i4'),out.reshape(1,3000))
        self.assertEqual(got['cases'],original['cases']);self.assertEqual(got['thresholds'],original['thresholds'])
        self.assertFalse(got['all_cases_pass_screen'])
        self.assertEqual(got['thresholds']['projected_product_screen_budget'],5e-7)
        self.assertEqual(got['thresholds']['endpoint_residual'],1e-6)

    def test_common_output_error_remains_visible(self):
        problem,q=self.problem();out=q.view('f4')+np.float32(0.25)
        got=a.audit_arrays(problem,out.view('u4'),q,self.m)
        self.assertEqual(got['cases'][0]['projected_product_error_relative'],0)
        self.assertEqual(got['cases'][0]['product_max_abs_error'],0.25)
        self.assertGreater(got['cases'][0]['product_error_norm'],0)

    def test_shapes_dtypes_and_input_mismatch(self):
        problem,q=self.problem()
        for bad in (q.view('f4'),q.reshape(1000,3),q[:-1],q.astype('u8')):
            with self.assertRaises(ValueError):a.audit_arrays(problem,bad,q,self.m)
        changed=q.copy();changed[0]^=np.uint32(1)
        with self.assertRaises(ValueError):a.audit_arrays(problem,q,changed,self.m)

    def test_nonfinite_subnormal_and_unfilled_poison_rejected(self):
        problem,q=self.problem()
        for word in (1,0x7f800000,0x7fc00000,0xff800000,0xdeadbeef):
            out=q.copy();out[20]=word
            with self.assertRaises(ValueError):a.audit_arrays(problem,out,q,self.m)

    def test_fixture_bits_only_no_reference_solve(self):
        fixture=a.NUMERICS.parent/'fixture-v1'
        expected=a.load_fixture(fixture,self.m)
        self.assertEqual(a.digest(expected.tobytes()),a.Q55_SHA)
        self.assertEqual(expected.shape,(3000,))

    def test_helper_pin_rejects_modified_source(self):
        with patch.object(a,'NUMERICS_SHA','0'*64):
            with self.assertRaises(ValueError):a.helper()


if __name__=='__main__':unittest.main(verbosity=2)
