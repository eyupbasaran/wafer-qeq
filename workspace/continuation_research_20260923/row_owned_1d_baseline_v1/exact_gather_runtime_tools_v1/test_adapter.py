"""Synthetic exact-gather adapter checks; no compile, SDK or operational preparation."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import numpy as np
import derive
import driver
import contract as c
import compile_admission as admission
import prepare_runtime as p
import finalize as f


class ReceiptReached(Exception):pass


class Tests(unittest.TestCase):
    def sources(self):
        receipt='a'*64
        pins=dict(checkpoint_update=55,geometry=[40,25],compile_records=p.RECORDS,nonbuild_files={},
            driver_cli=p.driver_cli(receipt),driver_contract=p.driver_contract())
        outputs=p.sources(receipt,35952,pins)
        scope=dict(__name__='offline_source_test',__file__='remote_once.py')
        exec(compile(outputs['remote_once.py'],'remote_once.py','exec'),scope)
        return outputs,scope

    def test_sources_are_exact_local_derivatives(self):
        for n,raw in derive.outputs().items():self.assertEqual((derive.HERE/n).read_bytes(),raw,n)

    def test_real_manifest_above_old_limit_admitted_to_receipt_check(self):
        candidate=derive.CANDIDATE/'manifest.json'
        self.assertGreater(candidate.stat().st_size,200000)
        self.assertLess(candidate.stat().st_size,512*1024)
        original=c.read;calls=[];fake_receipt=Path('synthetic-receipt-not-a-real-proof.json')
        def read(path,limit):
            calls.append((Path(path),limit))
            if Path(path)==fake_receipt:raise ReceiptReached()
            return original(path,limit)
        with mock.patch.object(c,'read',side_effect=read):
            with self.assertRaises(ReceiptReached):driver.preflight('unused',candidate,fake_receipt,'a'*64)
        self.assertEqual(calls,[(candidate,512*1024),(fake_receipt,4*1024**2)])

    def test_oversize_manifest_is_rejected_before_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            candidate=Path(t)/'oversize.json'
            candidate.write_bytes(b' '*(512*1024+1))
            with self.assertRaisesRegex(ValueError,'Bounded regular file'):
                driver.preflight('unused',candidate,Path(t)/'missing-receipt.json','a'*64)

    def test_admission_without_actual_compile_cannot_generate_controls(self):
        self.assertFalse(p.OUT.exists())
        with mock.patch.object(p,'compile_gate',return_value=mock.Mock(
            require_completed_compile=mock.Mock(side_effect=ValueError('Missing actual compile and ACK')))):
            with self.assertRaisesRegex(ValueError,'Missing actual compile'):p.prepare('a'*64)
        self.assertFalse(p.OUT.exists())
        for value in (None,'',True,'A'*64,'a'*63):
            with self.assertRaises(ValueError):admission.require_completed_compile(value)

    def test_remote_source_scope_fixed_bounds_and_threads(self):
        out,s=self.sources()
        self.assertEqual(s['PARAMS'],driver.PARAMS);self.assertEqual(s['BOUNDS'],p.BOUNDS)
        self.assertEqual(s['JOB'],p.JOB);self.assertEqual(s['COMPILE_RECEIPT_SHA'],'a'*64)
        self.assertEqual(driver.SIMFAB_THREADS,5)
        for n,raw in out.items():compile(raw,n,'exec');self.assertNotIn(f.EXPECTED_OUTPUT_SHA.encode(),raw)
        self.assertIn(b'exact_gather_compile_v1',out['launch_once.py'])
        self.assertIn(b'row-owned1d-exact-gather-checkpoint55-runtime-v1',out['remote_once.py'])
        self.assertIn(b'PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR',out['remote_once.py'])
        self.assertEqual(len(c.PLAN),26);self.assertEqual(len(c.SAMPLES),8)

    def test_remote_driver_contract_no_retry(self):
        _,s=self.sources()
        r=dict(p.driver_contract(),primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,
                h2d_calls=3,start_launch_calls=1,d2h_calls=26,stop_calls=1))
        s['verify_driver_result'](r)
        r['counters']['start_launch_calls']=2
        with self.assertRaises(ValueError):s['verify_driver_result'](r)

    def test_source_only_synthetic_binding_is_not_compile_admission(self):
        for receipt,memory in [('a'*63,35000),('a'*64,48129),('a'*64,0),('a'*64,True)]:
            with self.assertRaises(ValueError):p.sources(receipt,memory,{})
        self.assertFalse(p.OUT.exists())

    def test_local_allword_gate_real_mismatch_and_invalid_output(self):
        words=np.zeros(3000,dtype='u4');result=f.bitwise_gate(words)
        self.assertFalse(result['all_3000_output_words_bitwise_equal'])
        self.assertEqual(result['output_words'],3000)
        self.assertEqual(result['observed_output_bits_sha256'],c.identity(words.tobytes())['sha256'])
        for bad in (np.zeros(2999,dtype='u4'),np.zeros(3000,dtype='u8'),np.full(3000,0xdeadbeef,dtype='u4')):
            with self.assertRaises(ValueError):f.bitwise_gate(bad)

    def test_prospective_bitwise_and_numeric_decisions_are_conjunctive(self):
        numeric=dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED',all_cases_pass_screen=True)
        mismatch=f.bitwise_gate(np.zeros(3000,dtype='u4'))
        self.assertEqual(f.classify(numeric,mismatch),'NATIVE_EXACT_GATHER_Q55_OUTPUT_BITS_DIFFER')
        with mock.patch.object(f.audit,'digest',return_value=f.EXPECTED_OUTPUT_SHA):
            equal=f.bitwise_gate(np.zeros(3000,dtype='u4'))
        self.assertEqual(f.classify(numeric,equal),'PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN')
        numeric['all_cases_pass_screen']=False
        self.assertEqual(f.classify(numeric,equal),'NATIVE_EXACT_GATHER_Q55_NUMERICALLY_NOT_ACCEPTED')
        numeric['all_cases_pass_screen']=1
        with self.assertRaises(ValueError):f.classify(numeric,equal)

    def test_expected_hash_is_prospectively_bound_to_saved_baseline(self):
        result=c.closed_json(c.read(p.BASE/'final-audit-v1/result.json',8*1024**2))
        self.assertEqual(result['status'],'PASS_NATIVE_ROW_OWNED_Q55_SCREEN')
        self.assertTrue(result['all_results_acknowledged'])
        self.assertEqual(result['runtime_receipt_sha256'],'e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc')
        self.assertEqual(result['numerical']['output_bits_sha256'],f.EXPECTED_OUTPUT_SHA)

    def test_ack_rejects_wrong_job_receipt_status_or_shutdown(self):
        receipt='a'*64
        ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt,job=p.JOB,
            returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
            acknowledged_operation_status=p.RUNTIME_STATUS,acknowledged_operation_returncode=0,
            acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,
            shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
            scientific_success_required=False)
        f.verify_ack(ack,receipt)
        for key,value in [('job','old'),('receipt_sha256','b'*64),('acknowledged_operation_status','old'),
                          ('final_shutdown_requested',True),('acknowledged_runtime_sessions',2)]:
            with self.subTest(key=key):
                bad=dict(ack);bad[key]=value
                with self.assertRaises(ValueError):f.verify_ack(bad,receipt)

    def test_local_prefix_bytes_and_quiet_compile_scope(self):
        self.assertEqual(c.identity(c.read(p.PREFIX_BASE/'matrix-prefixes.npz',300000))['sha256'],p.PREFIX_SHA)
        text=(derive.HERE/'prepare_runtime.py').read_text()
        self.assertLess(text.index('require_completed_compile(receipt)'),text.index('OUT.mkdir()'))
        self.assertIn('elf.inspect_build',text);self.assertIn('ini.inspect_build',text)
        self.assertNotIn('--max-iterations',p.driver_cli('a'*64))


if __name__=='__main__':unittest.main(verbosity=2)
