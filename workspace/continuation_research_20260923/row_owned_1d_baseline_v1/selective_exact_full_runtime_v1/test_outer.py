"""Synthetic in-memory outer adapter tests; no controls generated or remote calls."""
import ast
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import prepare_outer as p
import finalize_outer as f


class Tests(unittest.TestCase):
    def sources(self,seconds=600):
        pins=dict(cold_start=True,pilot_abi=5,geometry=[40,25],compile_records=p.RECORDS,nonbuild_files={},
            driver_cli=p.driver_cli('a'*64,'b'*64),driver_contract=p.driver_contract())
        out=p.sources('a'*64,40000,pins,seconds)
        scope=dict(__name__='synthetic_outer',__file__='remote_once.py');exec(out['remote_once.py'],scope)
        return out,scope

    def test_explicit_bounds_required_and_uniform(self):
        for x in (None,True,0,59,86401,600.0):
            with self.assertRaises(ValueError):p.bounds(x)
        for x in (600,1800):
            out,s=self.sources(x);self.assertEqual(s['BOUNDS'],p.bounds(x))
            self.assertIn(('child.wait(timeout='+str(x+240)+')').encode(),out['launch_once.py'])
            self.assertIn(('deadline_epoch=time.time()+'+str(x+900)).encode(),out['launch_once.py'])

    def test_source_scope_no_q55_and_exact_names(self):
        out,s=self.sources();self.assertEqual(s['JOB'],p.JOB);self.assertEqual(s['COMPILE_JOB'],p.COMPILE_JOB)
        self.assertEqual(s['COMPILE_RECEIPT_SHA'],'a'*64)
        self.assertIn(p.c.CANDIDATE_SHA.encode(),out['remote_once.py'])
        self.assertIn(b'H_applications_max=400',out['remote_once.py'])
        self.assertIn(b"manifest['H_applications_max'] == 400",out['remote_once.py'])
        self.assertIn(b'selective_exact_full_compile_v1',out['launch_once.py'])
        self.assertNotIn(b'checkpoint/native-inputs',out['remote_once.py'])
        self.assertNotIn(b'checkpoint_update=55',out['remote_once.py'])
        self.assertIn(p.RUNTIME_STATUS.encode(),out['acknowledge_once.py'])

    def test_one_driver_session_not_scientific_success(self):
        _,s=self.sources()
        value=dict(p.driver_contract(),primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1))
        s['verify_driver_result'](value)
        value['counters']['start_launch_calls']=2
        with self.assertRaises(ValueError):s['verify_driver_result'](value)

    def test_bad_receipt_and_memory_reject_before_source_generation(self):
        for receipt,end in [('',40000),('a'*64,48129),('a'*64,0)]:
            with self.assertRaises(ValueError):p.sources(receipt,end,{},600)

    def test_actual_compile_and_ack_required_before_writes(self):
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('Synthetic absent actual ACK')):
            with self.assertRaisesRegex(ValueError,'actual ACK'):p.prepare('a'*64,600,'b'*64)
        self.assertFalse(p.OUT.exists())

    def test_compile_gate_adaptation_has_correct_full_scope(self):
        with mock.patch.object(p.Path,'read_bytes',autospec=True) as read:
            # Absence must fail before any SDK call or substitute compile receipt can be used.
            read.side_effect=FileNotFoundError('Synthetic unavailable full compile')
            with self.assertRaises(FileNotFoundError):p.compile_gate('a'*64)

    def test_host_event_tail_is_bounded_complete_diagnostic_only(self):
        out,_=self.sources();scope=dict(__name__='synthetic_support',__file__='process_support.py');exec(out['process_support.py'],scope)
        tail=scope['last_host_event']
        good=b'{"stage":"begin","operation":"launch","key":null,"symbol":"start","elapsed_seconds":12.5}\n'
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'stderr';path.write_bytes(b'X'*20000+b'\n'+good+b'{"stage":"end"')
            self.assertEqual(tail(path)['operation'],'launch');self.assertEqual(tail(path)['stage'],'begin')
            path.write_bytes(good[:-1]);self.assertIsNone(tail(path))
            path.write_bytes(b'{"stage":"begin","operation":"unknown","elapsed_seconds":2}\n');self.assertIsNone(tail(path))
            path.write_bytes(b'X'*20000);self.assertIsNone(tail(path))

    def test_full_acceptance_and_cap_error_classification(self):
        cases={'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT':True,'FAIL_INDEPENDENT_ENDPOINT_GATES':False,
            'AUDITED_ITERATION_CAP_OUTCOME':False,'AUDITED_REPORTED_ERROR_OUTCOME':False,'AUDITED_ZERO_RHS_CHECKPOINT_FAILURE':False}
        for verdict,accepted in cases.items():
            local=dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',native_execution_proven=False,
                exact_compile_and_runtime_custody_join_pending=True,terminal_outcome=verdict,
                native_endpoint_candidate_pending_custody=accepted,
                numerical=dict(online_and_independent_endpoint_pass=accepted,endpoint=dict(endpoint_joint_pass=True)))
            status,actual=f.classify(local);self.assertEqual(actual,accepted)
            if not accepted:self.assertNotEqual(status,'PASS_NATIVE_ROW_OWNED_SELECTIVE_EXACT_FULL_P2_SOLVE')

    def test_ack_cannot_require_scientific_pass_or_arm_shutdown(self):
        ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256='a'*64,job=p.JOB,returncode=0,
            ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.RUNTIME_STATUS,
            acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
            exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
            final_deadline_uptime=None,scientific_success_required=False)
        f.verify_ack(ack,'a'*64)
        for key,value in [('scientific_success_required',True),('final_shutdown_requested',True),('receipt_sha256','b'*64)]:
            with self.assertRaises(ValueError):f.verify_ack(dict(ack,**{key:value}),'a'*64)


if __name__=='__main__':unittest.main(verbosity=2)
