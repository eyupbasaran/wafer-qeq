"""Tiny synthetic metrics and custody-gate tests; no actual captured experiment."""
import copy
import json
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np
from scipy import sparse
import pilot_quality_diagnostics as diag


def binding_fixture():
    auditor=SimpleNamespace(PASS='PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY',
        KERNEL_SHA='1'*64,FRAGMENT_SHA='2'*64,NATIVE_SHA='3'*64,
        HELPER_PINS={'protocol':('unused','4'*64),'replay':('unused','5'*64),
                     'hp':('unused','6'*64),'reduce':('unused','7'*64)})
    captured={'bytes':1234,'sha256':'a'*64}; receipt_sha='b'*64
    receipt={'job':diag.RUNTIME_JOB,'returncode':0,'guard_phase':'awaiting_results',
             'shutdown_armed':False,'files':{diag.CAPTURE_NAME:captured}}
    audited={'status':auditor.PASS,'capture':captured,'supplied_receipt_sha256':receipt_sha,
        'geometry':dict(width=50,height=30,owners=1500,local_size=2,n=3000),
        'protocol_timing':{'status':'PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY','complete_capture':True},
        'math':{'hp_pass':True,'h_products':[{'epoch':1,'accepted':True},{'epoch':2,'accepted':True}],
                'replay':{'status':'PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY','local_contributions_checked':True,
                          'global_reduction_checked':True,'scalar_accuracy_certified':False}},
        'local_sources':{name:{'sha256':value} for name,value in
                         [('kernel',auditor.KERNEL_SHA),('fragment',auditor.FRAGMENT_SHA),('native',auditor.NATIVE_SHA)]},
        'audit_helpers':{name:{'sha256':pin[1]} for name,pin in auditor.HELPER_PINS.items()}}
    return captured,receipt,receipt_sha,audited,auditor


class QualityDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.H=sparse.eye(2,format='csr',dtype='f4')
        self.chi=np.asarray([-1,1],dtype='f4')

    def test_zero_half_exact_solution_metrics(self):
        for q,eta in (([0,0],1.0),([.5,-.5],.5),([1,-1],0.0)):
            out=diag.quality(self.H,self.chi,np.asarray(q,dtype='f4'))
            self.assertEqual(out['eta_true_host_fp64'],eta)
            self.assertEqual(out['charge_sum'],0.0)
            self.assertEqual(out['scaled_neutrality'],0.0)
            self.assertEqual(out['projected_chi_l2'],np.sqrt(2.0))
            self.assertNotIn('joint_pass',out)
            self.assertNotIn('accepted',out)

    def test_non_neutral_state_remains_descriptive(self):
        out=diag.quality(self.H,self.chi,np.asarray([1,1],dtype='f4'))
        self.assertEqual(out['eta_true_host_fp64'],1.0)
        self.assertEqual(out['charge_sum'],2.0)
        self.assertEqual(out['charge_l1'],2.0)
        self.assertEqual(out['scaled_neutrality'],1.0)

    def test_zero_projected_rhs_uses_prior_absolute_fallback(self):
        out=diag.quality(self.H,np.asarray([2,2],dtype='f4'),np.asarray([1,-1],dtype='f4'))
        self.assertEqual(out['projected_chi_l2'],0.0)
        self.assertEqual(out['eta_true_host_fp64'],np.sqrt(2.0))
        self.assertTrue(out['zero_denominator_absolute_fallback'])

    def test_represented_input_contract(self):
        for q in (np.zeros(2,dtype='f8'),np.zeros(3,dtype='f4'),np.asarray([np.nan,0],dtype='f4')):
            with self.assertRaises(ValueError):diag.quality(self.H,self.chi,q)
        with self.assertRaises(ValueError):diag.quality(self.H.astype('f8'),self.chi,np.zeros(2,dtype='f4'))

    def test_closed_successful_binding(self):
        out=diag.validate_binding(*binding_fixture())
        self.assertTrue(out['receipt_capture_entry_verified'])
        self.assertTrue(out['complete_audit_bound'])
        self.assertFalse(out['entire_receipt_inventory_reverified'])
        self.assertFalse(out['remote_process_custody_reverified'])

    def test_wrong_capture_or_receipt_blocked(self):
        for key in ('capture','receipt_sha','job','returncode'):
            captured,receipt,rsha,audited,auditor=copy.deepcopy(binding_fixture())
            if key=='capture':captured=dict(bytes=1234,sha256='f'*64)
            if key=='receipt_sha':rsha='f'*64
            if key=='job':receipt['job']='different-runtime'
            if key=='returncode':receipt['returncode']=2
            with self.subTest(key=key),self.assertRaises(ValueError):
                diag.validate_binding(captured,receipt,rsha,audited,auditor)

    def test_incomplete_or_failed_audit_blocked(self):
        for key in ('status','complete','geometry','hp','replay','helper','kernel'):
            captured,receipt,rsha,audited,auditor=copy.deepcopy(binding_fixture())
            if key=='status':audited['status']='FAIL_CAPTURED_HP_NUMERICS'
            if key=='complete':audited['protocol_timing']['complete_capture']=False
            if key=='geometry':audited['geometry']['owners']=1000
            if key=='hp':audited['math']['h_products'][1]['accepted']=False
            if key=='replay':audited['math']['replay']['global_reduction_checked']=False
            if key=='helper':audited['audit_helpers']['hp']['sha256']='f'*64
            if key=='kernel':audited['local_sources']['kernel']['sha256']='f'*64
            with self.subTest(key=key),self.assertRaises(ValueError):
                diag.validate_binding(captured,receipt,rsha,audited,auditor)

    def test_gate_failure_precedes_actual_matrix_loading(self):
        captured,receipt,rsha,audited,auditor=binding_fixture()
        auditor.load_matrix=mock.Mock(side_effect=AssertionError('Must not load actual H'))
        captured=diag.identity(b'x')
        receipt['files'][diag.CAPTURE_NAME]=captured
        audited['capture']=captured
        audited['status']='NOT_QUALIFIED'
        blobs={'receipt':json.dumps(receipt).encode(),'audit':json.dumps(audited).encode(),'capture':b'x'}
        with mock.patch.object(diag,'read_bound',side_effect=lambda path,*_:blobs[path]),\
             mock.patch.object(diag,'authenticated_auditor',return_value=(auditor,{})),\
             self.assertRaises(ValueError):
            diag.run_diagnostics('capture','a'*64,'receipt',rsha,'audit','c'*64)
        auditor.load_matrix.assert_not_called()

    def test_current_definition_and_auditor_sources_authenticated_without_science(self):
        auditor,pins=diag.authenticated_auditor()
        self.assertEqual(auditor.PASS,'PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY')
        self.assertEqual(set(pins),{'auditor','prior_quality_definition','prior_recurrence_core'})
        self.assertEqual(pins['auditor']['sha256'],diag.AUDITOR_SHA)


if __name__=='__main__':unittest.main()
