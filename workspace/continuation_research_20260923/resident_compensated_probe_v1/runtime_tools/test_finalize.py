"""Synthetic finalizer boundaries only; no saved runtime audit or source case."""
import copy
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock
import numpy as np
import finalize as f
import prepare_runtime as p

class Tests(unittest.TestCase):
    def ack(self):return dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256='a'*64,job=p.JOB,
        returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        acknowledged_operation_status=p.RUNTIME_STATUS,acknowledged_operation_returncode=0,
        acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,scientific_success_required=False)
    def test_exact_ACK_required(self):
        a=self.ack();f.verify_ack(a,'a'*64)
        for n,v in [('receipt_sha256','b'*64),('acknowledged_runtime_sessions',2),('remote_completion_confirmed',False),
            ('final_shutdown_requested',True),('final_deadline_uptime',12),('scientific_success_required',True)]:
            bad=dict(a);bad[n]=v
            with self.subTest(n=n),self.assertRaises(ValueError):f.verify_ack(bad,'a'*64)
    def test_clean_runtime(self):
        s=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,timeout=False,trace_limit_exceeded=False,
            simlog_limit_exceeded=False,hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,
            descendants_after_leader_exit=[],termination=None)
        f.clean_runtime(s)
        for n,v in [('timeout',True),('known_terminated',False),('returncode',2),('descendants_after_leader_exit',[123])]:
            with self.assertRaises(ValueError):f.clean_runtime(dict(s,**{n:v}))
    def test_closed_output_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'raw').mkdir()
            for n in ('capture.npz','capture.json','result.json','raw/a.npz'):(root/n).write_bytes(b'synthetic')
            f.closed_output(root,{'a':None});(root/'extra').write_bytes(b'bad')
            with self.assertRaises(ValueError):f.closed_output(root,{'a':None})
    def accepted(self):
        s=np.asarray([1,0,101,2,2,1,1,0,25,1,0,1,1,1,1,0,16,1,25,16,3,0,1,4],dtype='u4')
        a=np.zeros(12,'f4');a[4]=np.float32(4e-7);a[7]=np.float32(1e-9)
        return dict(pilot_status=np.tile(s,(1000,1)),pilot_scalars=np.tile(a.view('u4'),(1000,1)))
    def test_reason1_never_invokes_restart_numeric(self):
        auditor=SimpleNamespace(load_problem=Mock(side_effect=AssertionError('No numerical load')),audit=Mock())
        protocol=SimpleNamespace(check_protocol=Mock(return_value={}))
        r=f.evaluate(self.accepted(),auditor,protocol)
        self.assertEqual(r['status'],'RESTART_NOT_EXERCISED');self.assertFalse(r['independent_solution_acceptance_proven'])
        auditor.load_problem.assert_not_called();auditor.audit.assert_not_called();protocol.check_protocol.assert_called_once()
    def test_reason1_false_online_gate_rejected(self):
        a=self.accepted();a['pilot_scalars'][:,4]=np.asarray([1e-3],'f4').view('u4')[0]
        with self.assertRaises(ValueError):f.not_exercised(a)
    def test_reason5_only_conditional_replay(self):
        a=self.accepted();a['pilot_status'][:,6]=5
        result=dict(status='PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY',full_solver_qualified=False)
        auditor=SimpleNamespace(load_problem=Mock(return_value=('H','chi','B')),audit=Mock(return_value=result))
        r=f.evaluate(a,auditor,SimpleNamespace());self.assertEqual(r['numerical'],result)
        auditor.audit.assert_called_once_with(a,'H','chi','B')
    def test_failure_not_promoted_to_success(self):
        a=self.accepted();a['pilot_status'][:,6]=3
        with self.assertRaises(ValueError):f.evaluate(a,SimpleNamespace(),SimpleNamespace())
        a['pilot_status'][:,6]=5
        auditor=SimpleNamespace(load_problem=lambda:('H','chi','B'),audit=Mock(side_effect=ValueError('numeric mismatch')))
        with self.assertRaisesRegex(ValueError,'numeric mismatch'):f.evaluate(a,auditor,SimpleNamespace())

if __name__=='__main__':unittest.main(verbosity=2)
