"""Local mock guard transitions only; no SSH, guard invocation or native run."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import close_failure as d


def scope():
    collector=d.load_collector()
    raw=d.read(d.COLLECTOR/'capture-v1/retrieved/diagnostic-manifest.json')
    text=d.query(raw,d.BUNDLE_SHA)
    value=types.ModuleType('synthetic_explicit_failure_closure')
    exec(compile(text,'synthetic-closure-source','exec'),value.__dict__)
    return value,collector.remote().loads(raw)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r,cls.report=scope()

    def invoke(self,responses):
        r=self.r
        result=dict(errors=[],received_attempted=False,received_reply_validated=False,
            cancel_attempted=False,cancellation_confirmed=False,exact_failed_job_received=False)
        with mock.patch.object(r.signal,'SIGHUP',1,create=True),mock.patch.object(r.signal,'SIGALRM',14,create=True),\
             mock.patch.object(r.signal,'SIG_BLOCK',0,create=True),mock.patch.object(r.signal,'SIG_SETMASK',2,create=True),\
             mock.patch.object(r.signal,'pthread_sigmask',return_value=set(),create=True) as mask,\
             mock.patch.object(r,'call_guard',side_effect=responses) as guard,mock.patch('builtins.print') as output:
            r.received_then_cancel(copy.deepcopy(self.report['guard_before']),d.BUNDLE_SHA,result)
        output.assert_not_called()
        self.assertEqual(mask.call_count,2)
        self.assertEqual(guard.call_args_list,[mock.call(['received',r.JOB,'--receipt',d.BUNDLE_SHA]),mock.call(['cancel'])])
        return result

    def replies(self):
        before=copy.deepcopy(self.report['guard_before'])
        expected=copy.deepcopy(before)
        expected['jobs'][self.r.JOB].update(phase='received',receipt_sha256=d.BUNDLE_SHA)
        expected.update(requested=True,deadline_uptime=None,phase='blocked')
        ack=dict(state=expected,dry_run=False,would_request_poweroff=False)
        cancelled=copy.deepcopy(ack);cancelled['state'].update(requested=False,deadline_uptime=None,phase='idle')
        return ack,cancelled

    def test_actual_successful_bundle_fully_read_only_reverified(self):
        command,raw,proof=d.admit(d.BUNDLE_SHA)
        self.assertEqual(proof['proof']['preserved_files'],1058)
        self.assertEqual(proof['proof']['preserved_bytes'],122755312)
        self.assertEqual(d.item(raw)['sha256'],d.BUNDLE_SHA)
        self.assertIn('ConnectionAttempts=1',command)
        self.assertEqual(proof['proof']['original_guard_exit_code'],120)

    def test_wrong_digest_or_collector_pin_refuses_before_operation(self):
        with self.assertRaises(ValueError):d.admit('a'*64)
        with mock.patch.object(d,'CAPTURE_SHA','b'*64),self.assertRaises(ValueError):d.admit(d.BUNDLE_SHA)

    def test_normal_received_then_cancel_preserves_exit_and_other_jobs(self):
        result=self.invoke(self.replies())
        self.assertEqual(result['errors'],[])
        self.assertTrue(result['cancellation_confirmed'])
        self.assertTrue(result['exact_failed_job_received'])
        self.assertEqual(result['expected_jobs'][self.r.JOB]['exit_code'],120)
        self.assertEqual({k:v for k,v in result['expected_jobs'].items() if k!=self.r.JOB},
            {k:v for k,v in self.report['guard_before']['jobs'].items() if k!=self.r.JOB})

    def test_received_exception_still_cancels_and_never_retries(self):
        _,cancelled=self.replies()
        for exc in (ValueError('Malformed ACK JSON'),RuntimeError('Reply validation failure'),
                    BrokenPipeError(32,'Broken pipe'),TimeoutError('Guard timed out')):
            result=self.invoke([exc,cancelled])
            self.assertTrue(result['cancel_attempted'])
            self.assertTrue(result['cancellation_confirmed'])
            self.assertTrue(result['errors'])
            self.assertFalse(result['received_reply_validated'])

    def test_invalid_ack_reply_still_cancels(self):
        ack,cancelled=self.replies();ack['state']['requested']=False
        result=self.invoke([ack,cancelled])
        self.assertTrue(result['cancellation_confirmed'])
        self.assertTrue(result['errors'])

    def test_uncommitted_receive_still_cancels_without_claiming_ack(self):
        _,cancelled=self.replies();cancelled['state']['jobs']=copy.deepcopy(self.report['guard_before']['jobs'])
        result=self.invoke([ValueError('Receive did not commit'),cancelled])
        self.assertTrue(result['cancellation_confirmed'])
        self.assertFalse(result['exact_failed_job_received'])

    def test_cancel_failure_remains_unqualified_no_repeat(self):
        ack,_=self.replies();result=self.invoke([ack,ValueError('Cancellation unknown')])
        self.assertFalse(result['cancellation_confirmed'])
        self.assertTrue(result['errors'])

    def test_local_reply_gate_binds_actual_original_job_ledger(self):
        result=self.invoke(self.replies())
        result.update(status='PASS_EXPLICIT_FAILURE_DELIVERY_CLOSED',job=self.r.JOB,
            diagnostic_manifest_sha256=d.BUNDLE_SHA,original_transport_status='FAIL_TRANSPORT',
            original_operation_status='FAIL_RUNTIME',original_runtime_returncode=-9,original_guard_exit_code=120,
            canonical_receipt_created=False,numerical_acceptance_claimed=False,compiler_invocations=0,
            runtime_sessions=0,original_namespace_writes=0,automatic_retry=False,other_jobs_unchanged=True,
            original_files_unchanged=True,final_shutdown_requested=False,final_deadline_uptime=None,
            guard_exit_code_preserved=120,live_compute_after=[])
        d.verify_answer(result,d.BUNDLE_SHA)
        for mutate in (lambda x:x.update(numerical_acceptance_claimed=True),
            lambda x:x.update(cancellation_confirmed=False),
            lambda x:x['expected_jobs'][self.r.JOB].update(exit_code=2),
            lambda x:x['expected_jobs'].update(foreign=dict(phase='received'))):
            bad=copy.deepcopy(result);mutate(bad)
            with self.assertRaises(ValueError):d.verify_answer(bad,d.BUNDLE_SHA)

    def test_remote_only_bounded_guard_calls_and_no_evidence_writes(self):
        text=d.read(d.HERE/'remote.py').decode();tree=ast.parse(text)
        subprocess_calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(subprocess_calls),1)
        self.assertIn('capture_output=True, timeout=20',ast.get_source_segment(text,subprocess_calls[0]))
        for banned in ('write_bytes','write_text','mkdir','unlink','rename','replace','chmod','killpg','Popen','open'):
            self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr==banned for n in ast.walk(tree)),banned)
        node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='received_then_cancel')
        body=ast.get_source_segment(text,node)
        self.assertNotIn('print(',body)
        self.assertIn("finally:\n            #",body)
        self.assertIn("call_guard(['cancel'])",body)
        self.assertIn('signal.pthread_sigmask(signal.SIG_BLOCK, deferred)',body)
        self.assertIn('signal.alarm(120)',text)

    def test_read_only_admission_precedes_new_local_attempt(self):
        with mock.patch.object(d,'admit',side_effect=ValueError('Unqualified diagnostic')),mock.patch.object(d.subprocess,'run') as ssh:
            with self.assertRaises(ValueError):d.close(d.BUNDLE_SHA)
            ssh.assert_not_called()
        self.assertFalse((d.HERE/'capture-v1').exists())
        text=d.read(d.HERE/'close_failure.py').decode()
        self.assertEqual(text.count('subprocess.run('),1)
        self.assertIn('timeout=SECONDS',text);self.assertEqual(d.SECONDS,180)


if __name__=='__main__':unittest.main(verbosity=2)
