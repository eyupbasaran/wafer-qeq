"""Tiny source/gate tests; no compilation, SDK, real product or matrix solve."""
import hashlib
import types
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import derive
import contract as c
import driver
import check_session
import compile_admission
import bounds
import finalize_capture as f

class Tests(unittest.TestCase):
    def test_exact_source_derivation(self):
        for name,raw in derive.outputs().items():self.assertEqual((derive.HERE/name).read_bytes(),raw,name)
        self.assertEqual((derive.HERE/'audit.py').read_bytes(),derive.parent('audit.py'))
    def test_only_seven_read_rectangles_omitted(self):
        parent=types.ModuleType('p');exec(derive.parent('contract.py'),parent.__dict__)
        removed=[r for r in parent.PLAN if r['symbol']=='global_q' and (r['x'],r['y'])!=(39,24)]
        self.assertEqual(len(removed),7)
        self.assertEqual(c.PLAN,[r for r in parent.PLAN if r not in removed])
        self.assertEqual(c.PLAN[7]['key'],'final_input_bits')
        self.assertEqual(c.SAMPLES,((39,24),))
        self.assertEqual(sum(r['width']*r['height']*r['extent']*4 for r in removed),84000)
        self.assertEqual(driver.SIMFAB_THREADS,5)
    def test_prospective_bounds(self):
        self.assertEqual(bounds.operation_bounds(1800)['transport_seconds'],2280)
        self.assertEqual(bounds.operation_bounds(2400)['overall_seconds'],3300)
        for bad in (None,True,0,2401,5400,1.5,'1200'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):bounds.operation_bounds(bad)
    def test_future_actual_compile_admission_binding(self):
        p=compile_admission.adapted()
        self.assertEqual(p.CANDIDATE_SHA,derive.NEW_SHA)
        self.assertEqual(p.STATUS,'PASS_COMPILED_ROW_OWNED1D_CHUNKED_PRODUCT_OPERATOR')
        self.assertEqual(p.BASE.name,'chunked_product_recovery_compile_v1')
        self.assertIn('recovery-compile-v1',p.JOB)
        for bad in (None,'', '0'*63):
            with self.assertRaises(ValueError):compile_admission.require_completed_compile(bad)
    def test_missing_actual_evidence_never_admitted(self):
        p=types.SimpleNamespace(require_completed_compile=lambda expected:(_ for _ in ()).throw(FileNotFoundError('No actual receipt')))
        with patch.object(compile_admission,'adapted',return_value=p),self.assertRaises(FileNotFoundError):
            compile_admission.require_completed_compile('0'*64)
    def test_bitwise_gate_is_local_fixed_all_words(self):
        a=np.zeros(3000,dtype='u4');r=f.bitwise_gate(a)
        self.assertFalse(r['all_3000_output_words_bitwise_equal']);self.assertEqual(r['output_words'],3000)
        self.assertEqual(r['baseline_runtime_receipt_sha256'],f.BASELINE_RECEIPT)
        a[-1]=1
        with self.assertRaises(ValueError):f.bitwise_gate(a)
    def test_conjunctive_screen_never_claims_native(self):
        r=f.bitwise_gate(np.zeros(3000,dtype='u4'))
        n=dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED',all_cases_pass_screen=True)
        self.assertEqual(f.classify(n,r),'COMPACT_CAPTURE_OUTPUT_BITS_DIFFER')
        r['all_3000_output_words_bitwise_equal']=True
        self.assertEqual(f.classify(n,r),'PASS_COMPACT_CAPTURE_SCREEN_CUSTODY_PENDING')
        n['all_cases_pass_screen']=False
        self.assertEqual(f.classify(n,r),'COMPACT_CAPTURE_NUMERICALLY_NOT_ACCEPTED')

if __name__=='__main__':unittest.main()
