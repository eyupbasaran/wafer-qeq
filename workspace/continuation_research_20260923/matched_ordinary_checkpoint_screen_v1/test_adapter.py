"""Synthetic admission and source-adapter checks; no native operations."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch
import adapt
import compile_evidence as c
import derive as d
import prepare_runtime as p

def evidence():
    source={f'f-{i}.csl':dict(bytes=1,sha256='b'*64) for i in range(1009)}
    receipt=dict(job=c.JOB,returncode=0,files={'source/'+n:v for n,v in source.items()})
    operation=dict(status=c.STATUS,compile_invocations=1,runtime_sessions_requested=0,candidate_manifest_sha256=c.CANDIDATE_SHA,stored_compute_images=1000,static_memory_end=40000)
    status=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,
        hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],termination=None)
    memory=dict(stored_compute_images=1000,max_low_memory_end=40000)
    initialized=dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',compute_images=1000,logical_elements_checked=3108000,matrix_bytes_checked=8976000)
    package=dict(remote_namespace=c.NAMESPACE,candidate_manifest_sha256=c.CANDIDATE_SHA)
    result=dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256='a'*64,operation_returncode=0)
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256='a'*64,job=c.JOB,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,acknowledged_operation_status=c.STATUS,acknowledged_operation_returncode=0,
        all_jobs_received=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
    return [receipt,operation,status,memory,initialized,package,dict(sources=source),result,ack]

class Tests(unittest.TestCase):
    def test_adapter_exact_and_reversible(self):
        outputs,meta=adapt.adapt()
        for name,raw in outputs.items():
            self.assertEqual(raw,(adapt.HERE/name).read_bytes())
            for edit in reversed(meta['edits'][name]):
                self.assertEqual(raw.count(edit['after'].encode()),edit['count'])
                raw=raw.replace(edit['after'].encode(),edit['before'].encode())
            self.assertEqual(adapt.ident(raw)['sha256'],adapt.PINS[name])
    def test_synthetic_success_is_exact_matched_control(self):
        result=c.validate('a'*64,*evidence())
        self.assertEqual(result['status'],'PASS_EXACT_MATCHED_COMPILE_AND_ACK')
        self.assertEqual(result['candidate_manifest_sha256'],c.CANDIDATE_SHA)
    def test_failed_or_wrong_ack_never_admitted(self):
        for key,value in [('status','FAIL_ACK'),('receipt_sha256','c'*64),('job','other'),('returncode',2),
            ('remote_completion_confirmed',False),('all_jobs_received',False),('shutdown_timer_cancelled',False),
            ('final_shutdown_requested',True),('final_deadline_uptime',123)]:
            values=evidence();values[-1][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate('a'*64,*values)
    def test_compile_failures_or_scoped_mismatch_rejected(self):
        for index,key,value in [(0,'job','other'),(0,'returncode',2),(1,'runtime_sessions_requested',1),
            (1,'compile_invocations',2),(1,'candidate_manifest_sha256','c'*64),(1,'status','PASS_OTHER'),
            (2,'known_terminated',False),(2,'timeout',True),(3,'max_low_memory_end',49000),
            (4,'compute_images',999),(5,'remote_namespace','/wrong')]:
            values=evidence();values[index][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate('a'*64,*values)
    def test_source_inventory_mismatch_rejected(self):
        values=evidence();del values[6]['sources']['f-0.csl']
        with self.assertRaises(ValueError):c.validate('a'*64,*values)
    def test_explicit_receipt_and_ack_gate_runs_before_preparation(self):
        with patch.object(d,'require_completed_compile',side_effect=ValueError('not acknowledged')) as gate:
            with self.assertRaises(ValueError):p.prepare('a'*64)
            gate.assert_called_once_with('a'*64)
        self.assertFalse(p.OUT.exists())
    def test_fresh_runtime_identity_and_unchanged_bounds(self):
        self.assertEqual(d.JOB,'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923')
        self.assertEqual(d.NAMESPACE,'/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1')
        outputs=p.sources('a'*64,c.JOB,c.NAMESPACE,c.STATUS,40000,dict())
        text=outputs['remote_once.py'].decode();launch=outputs['launch_once.py'].decode();ack=outputs['acknowledge_once.py'].decode()
        self.assertIn('runtime_seconds=5400',text);self.assertIn('transport_seconds=5880',text)
        self.assertIn('child.wait(timeout=5640)',launch);self.assertIn('deadline_epoch=time.time()+6300',launch)
        self.assertIn('matched_ordinary_compile_v1',launch);self.assertNotIn('compensated_spmv_compile_v1',launch)
        self.assertIn(d.JOB,ack);self.assertIn(d.NAMESPACE,ack);self.assertIn('shutdown_timer_cancelled=True',ack)

if __name__=='__main__':unittest.main(verbosity=2)
