"""Offline tests for the final local acknowledgement and claim boundary."""
import copy
from pathlib import Path
import unittest

import finalize


class FinalTests(unittest.TestCase):
    def setUp(self):
        self.receipt='a'*64
        self.op={'status':'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'}
        self.ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',returncode=0,
            remote_completion_confirmed=True,ssh_known_terminated=True,
            receipt_sha256=self.receipt,job='qeq-parallel-checkpoint55-runtime-v1-20260923',
            acknowledged_operation_returncode=0,acknowledged_operation_status=self.op['status'],
            acknowledged_runtime_sessions=1,all_jobs_received=True,shutdown_timer_cancelled=True,
            final_shutdown_requested=False,final_deadline_uptime=None)

    def test_complete_acknowledgement(self):
        finalize.verify_acknowledgement(self.ack,self.receipt,self.op)

    def test_unconfirmed_transport_refused(self):
        for field in ('remote_completion_confirmed','ssh_known_terminated','all_jobs_received'):
            value=dict(self.ack);value[field]=False
            with self.assertRaises(ValueError):
                finalize.verify_acknowledgement(value,self.receipt,self.op)

    def test_wrong_receipt_or_job_refused(self):
        for field,value in [('receipt_sha256','b'*64),('job','another-job')]:
            ack=dict(self.ack);ack[field]=value
            with self.assertRaises(ValueError):
                finalize.verify_acknowledgement(ack,self.receipt,self.op)

    def test_timeout_or_wrong_call_count_refused(self):
        for field,value in [('acknowledged_operation_returncode',2),
                            ('acknowledged_operation_status','FAIL_RUNTIME'),
                            ('acknowledged_runtime_sessions',2)]:
            ack=dict(self.ack);ack[field]=value
            with self.assertRaises(ValueError):
                finalize.verify_acknowledgement(ack,self.receipt,self.op)

    def test_shutdown_countdown_not_silently_accepted(self):
        for field,value in [('shutdown_timer_cancelled',False),('final_shutdown_requested',True),
                            ('final_deadline_uptime',12345)]:
            ack=dict(self.ack);ack[field]=value
            with self.assertRaises(ValueError):
                finalize.verify_acknowledgement(ack,self.receipt,self.op)

    def test_current_audit_sources_match_pins(self):
        for name,expected in finalize.PINS.items():
            self.assertEqual(finalize.sha(finalize.HERE/name),expected)

    def test_claim_limits_remain_explicit(self):
        source=(finalize.HERE/'finalize.py').read_text()
        for fragment in ('full_solver_qualified=False','new_device_solution_generated=False',
                         'actual_device_online_acceptance_proven=False','current_50x30_qualified=False',
                         'general_spmv_correctness_qualified=False','performance_claimed=False'):
            self.assertIn(fragment,source)
        self.assertNotIn('subprocess',source)


if __name__=='__main__':
    unittest.main(verbosity=2)
