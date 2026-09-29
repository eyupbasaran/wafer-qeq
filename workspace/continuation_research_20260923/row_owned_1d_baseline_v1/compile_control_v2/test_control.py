"""Inherited bounded compile/ELF tests plus exact real failed-compile custody."""
import importlib.util
import json
import unittest
from unittest.mock import patch
import control as c
import derive

spec=importlib.util.spec_from_file_location('csr_v1_compile_tests',derive.BASE/'test_control.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


class Controls(p.Controls):
    def test_one_compiler_bounds_and_new_parameters(self):
        old=c.PRIOR_JOB;job=c.r.JOB
        try:
            c.PRIOR_JOB='qeq-resident-compensated-probe-runtime-v1-20260923'
            c.r.JOB='qeq-row-owned1d-spmv-compile-v1-20260923'
            super().test_one_compiler_bounds_and_new_parameters()
        finally:c.PRIOR_JOB=old;c.r.JOB=job
        self.assertEqual(c.PRIOR_JOB,'qeq-resident-compensated-probe-compile-v1-20260923')
        self.assertEqual(c.r.JOB,'qeq-row-owned1d-spmv-compile-v2-20260923')
        self.assertEqual(c.r.NAMESPACE,'/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2')

    def test_actual_predecessor_can_be_success_or_preserved_failure(self):
        # This adapter pins one actual known outcome; it does not admit a fictitious runtime.
        result=c.prior(derive.RECEIPT)
        self.assertEqual(result['receipt_sha256'],derive.RECEIPT)
        self.assertEqual(result['operation_status'],'FAIL_COMPILE')
        self.assertEqual(result['compile_invocations'],1)
        self.assertEqual(result['runtime_sessions_requested'],0)
        self.assertEqual(result['operation_returncode'],2)
        self.assertEqual(result['files']['ack']['sha256'],'82278dc3625c34815b10fc5cd5227f426f2815b155a1d35888a3068b03379b0f')
        self.assertEqual(result['files']['result']['sha256'],'919f9797755963d6f5fc8518bc077d9126f5335caecb2a890ad409cbbac4100c')

    def test_predecessor_stage_counts_and_unresolved_runtime_fail_closed(self):
        read=c.t.regular_bytes
        path=c.PRIOR/'attempt-v1/retrieved/logs/compile.status.json'
        for field,value in [('known_terminated',False),('returncode',True),('returncode',0),
            ('timeout',True),('monitor_error','bad'),('termination',{'known_terminated':False}),
            ('descendants_after_leader_exit',[23]),('status','PASS_COMMAND')]:
            altered=json.loads(read(path));altered[field]=value
            def substitute(target):return json.dumps(altered).encode() if target==path else read(target)
            with patch.object(c.t,'regular_bytes',side_effect=substitute):
                with self.assertRaises(ValueError):c.prior(derive.RECEIPT)

    def test_exact_ack_and_shutdown_cancellation_required(self):
        read=c.t.regular_bytes;path=c.PRIOR/'acknowledgement-v1/result.json'
        for field,value in [('remote_completion_confirmed',False),('receipt_sha256','a'*64),('job','wrong'),
            ('shutdown_timer_cancelled',False),('final_deadline_uptime',30),('all_jobs_received',False),
            ('final_shutdown_requested',True),('acknowledged_operation_status','FAIL_RUNTIME'),
            ('acknowledged_runtime_sessions',1),('returncode',1),('ssh_known_terminated',False),
            ('live_compiler_linker_container_simulator',[23])]:
            altered=json.loads(read(path));altered[field]=value
            def substitute(target):return json.dumps(altered).encode() if target==path else read(target)
            with patch.object(c.t,'regular_bytes',side_effect=substitute):
                with self.assertRaises(ValueError):c.prior(derive.RECEIPT)


if __name__=='__main__':
    import test_initializers
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Controls),
                           unittest.defaultTestLoader.loadTestsFromModule(test_initializers)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
