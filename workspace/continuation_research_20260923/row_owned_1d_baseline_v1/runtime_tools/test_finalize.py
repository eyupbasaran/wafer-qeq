import unittest
import finalize as f
import prepare_runtime as p
import audit
import numpy as np
from scipy import sparse

class Tests(unittest.TestCase):
    def test_ack_exact_and_mismatch(self):
        a=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256='a'*64,job=p.JOB,returncode=0,
            ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=p.RUNTIME_STATUS,
            acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,all_jobs_received=True,
            exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
            final_deadline_uptime=None,scientific_success_required=False)
        f.verify_ack(a,'a'*64)
        for k,v in [('receipt_sha256','b'*64),('final_shutdown_requested',True),('acknowledged_runtime_sessions',2),('returncode',False)]:
            with self.subTest(k=k),self.assertRaises(ValueError):f.verify_ack(dict(a,**{k:v}),'a'*64)
    def test_clean_runtime(self):
        a=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,timeout=False,
            trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,spawn_error=None,descendants_after_leader_exit=False)
        f.clean_runtime(a)
        for k in ('timeout','trace_limit_exceeded','monitor_error','descendants_after_leader_exit'):
            with self.subTest(k=k),self.assertRaises(ValueError):f.clean_runtime(dict(a,**{k:True}))
    def test_rejection_retained_not_pass(self):
        base=dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED')
        self.assertEqual(f.classify(dict(base,all_cases_pass_screen=False)),'NATIVE_ROW_OWNED_Q55_SCREEN_NOT_ACCEPTED')
        self.assertEqual(f.classify(dict(base,all_cases_pass_screen=True)),'PASS_NATIVE_ROW_OWNED_Q55_SCREEN')
        with self.assertRaises(ValueError):f.classify(dict(base,all_cases_pass_screen=1))
    def test_real_helper_synthetic_result_contract(self):
        n=3000;q=np.zeros(n,dtype='f4');q[0]=1;q[1]=-1
        problem=dict(h64=sparse.eye(n,format='csr'),chi=-q.astype('f8'),reference=q.astype('f8'),
            p=np.arange(n),inverse=np.arange(n),q=np.stack([q]*3),q_original=np.stack([q]*3))
        result=audit.audit_arrays(problem,q.view('u4'),q.view('u4'),audit.helper())
        self.assertEqual(f.classify(result),'PASS_NATIVE_ROW_OWNED_Q55_SCREEN')

if __name__=='__main__':unittest.main()
