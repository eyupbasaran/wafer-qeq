"""Synthetic publication/custody and source tests; never an SSH connection."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import recover as r


def remote():
    scope=dict(__name__='synthetic_read_only_recovery',publication_deadline_epoch=150)
    exec(compile(r.REMOTE,'synthetic-remote-definitions','exec'),scope)
    return scope


def manifest():
    return dict(job=r.JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False,
        files={'operation.json':dict(bytes=1,sha256='a'*64),'package-manifest.json':dict(bytes=2,sha256='b'*64)},
        excluded_temporary_files={})


class Clock:
    def __init__(self):self.value=100
    def time(self):return self.value
    def monotonic(self):return self.value
    def sleep(self,seconds):self.value+=seconds


class Recovery(unittest.TestCase):
    def test_original_failed_capture_and_actual_intent_join(self):
        intent,identity=r.bindings()
        self.assertEqual(identity['original_failure']['sha256'],r.FAILURE_SHA)
        self.assertEqual(identity['original_intent']['sha256'],r.INTENT_SHA)
        self.assertEqual(intent['manifest']['remote_namespace'],r.NAMESPACE)
        self.assertEqual(identity['package_manifest']['sha256'],r.PACKAGE_SHA)

    def test_remote_source_is_read_only_and_no_packaged_invocations(self):
        tree=ast.parse(r.REMOTE)
        imports={a.name.split('.')[0] for node in ast.walk(tree) if isinstance(node,ast.Import) for a in node.names}
        self.assertNotIn('subprocess',imports)
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                self.assertNotIn(node.func.attr,('write_text','write_bytes','mkdir','unlink','rename','replace','chmod','Popen','run','system','execv','kill'))
                if node.func.attr=='open':
                    self.assertEqual(ast.unparse(node.func.value),'tarfile')
                    self.assertTrue(any(k.arg=='fileobj' for k in node.keywords))
        self.assertNotIn('/opt/waferqeq-vm-guard',r.REMOTE)
        self.assertIn("'Post-archive unchanged existing bytes '+name",r.REMOTE)
        self.assertIn('previous==raw',r.REMOTE)

    def test_source_requires_fixed_absolute_deadline_and_bounded_wait(self):
        text=r.source(300,dict(bytes=151922,sha256=r.PACKAGE_SHA),1790143500)
        compile(text,'review-only-source','exec')
        self.assertIn('publication_deadline_epoch=1790143500',text)
        for wait in (-1,7201,True,None):
            with self.assertRaises(ValueError):r.source(wait,{},1790143500)
        for deadline in (float('inf'),float('nan'),True,0):
            with self.assertRaises(ValueError):r.source(300,{},deadline)

    def test_partial_and_changing_receipt_waits_for_two_stable_observations(self):
        scope=remote();clock=Clock();scope['time']=clock
        observations=[b'{',b'{"v":1}',b'{"v":2}',b'{"v":2}'];calls=[]
        def read(*args):
            calls.append(1);return observations.pop(0)
        scope['regular']=read
        with mock.patch.object(Path,'exists',return_value=True),contextlib.redirect_stdout(io.StringIO()):
            raw,record=scope['wait_receipt'](Path('/synthetic'),30)
        self.assertEqual(raw,b'{"v":2}');self.assertEqual(record,{'v':2});self.assertEqual(len(calls),4)
        self.assertEqual(clock.value,107)

    def test_missing_receipt_stops_at_original_deadline_without_creating_one(self):
        scope=remote();clock=Clock();scope['time']=clock;scope['publication_deadline_epoch']=112
        with mock.patch.object(Path,'exists',return_value=False),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(TimeoutError):scope['wait_receipt'](Path('/synthetic'),7200)
        self.assertEqual(clock.value,112)

    def test_manifest_paths_limits_and_outcome_binding(self):
        scope=remote();good=manifest();self.assertEqual(scope['validate_manifest'](good,r.JOB),good['files'])
        for path in ('../escape','a/../escape','/absolute','a\\b','a:b','a//b'):
            with self.subTest(path=path),self.assertRaises(ValueError):scope['safe_name'](path)
        for key,value in [('job','wrong'),('returncode',True),('guard_phase','active'),('shutdown_armed',True)]:
            bad=copy.deepcopy(good);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):scope['validate_manifest'](bad,r.JOB)
        bad=copy.deepcopy(good);bad['files']['big']=dict(bytes=513*1024**2,sha256='c'*64)
        with self.assertRaises(ValueError):scope['validate_manifest'](bad,r.JOB)
        bad=copy.deepcopy(good);bad['excluded_temporary_files']={'output/result.json':dict(bytes=1,sha256='c'*64)}
        with self.assertRaises(ValueError):scope['validate_manifest'](bad,r.JOB)

    def test_receipt_verifier_is_unchanged_and_failure_is_not_science_success(self):
        self.assertEqual(r.item(r.read(r.TRANSPORT))['sha256'],r.TRANSPORT_SHA)
        for status in (r.PASS_STATUS,'FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY','FAIL_PREFLIGHT'):
            sessions=0 if status=='FAIL_PREFLIGHT' else 1
            op=dict(status=status,compile_invocations=0,runtime_sessions_requested=sessions,automatic_retry=False,cleanup=False)
            result=dict(receipt_sha256='a'*64,operation=op,operation_returncode=0 if status==r.PASS_STATUS else 2)
            t=types.SimpleNamespace(verify_return=mock.Mock(return_value=result),
                regular_bytes=lambda path:json.dumps(dict(known_terminated=True,returncode=2,termination=None)).encode())
            done=dict(remote_writes=0,new_runtime_sessions=0,acknowledged=False,receipt_sha256='a'*64)
            with mock.patch.object(Path,'exists',return_value=bool(sessions)):
                got=r.verify_recovery(t,Path('/synthetic'),{'intended':1},done)
            self.assertEqual(got['operation']['status'],status)
            t.verify_return.assert_called_once_with(Path('/synthetic'),{'intended':1},r.JOB,done)

    def test_recovery_cannot_claim_ack_new_runtime_or_unresolved_custody(self):
        op=dict(status='FAIL_RUNTIME',compile_invocations=0,runtime_sessions_requested=1,automatic_retry=False,cleanup=False)
        proof=dict(receipt_sha256='a'*64,operation=op,operation_returncode=2)
        t=types.SimpleNamespace(verify_return=lambda *args:proof,
            regular_bytes=lambda path:json.dumps(dict(known_terminated=False,returncode=2,termination=None)).encode())
        done=dict(remote_writes=0,new_runtime_sessions=0,acknowledged=False,receipt_sha256='a'*64)
        with self.assertRaises(ValueError):r.verify_recovery(t,Path('/synthetic'),{},done)
        for key,value in [('remote_writes',1),('new_runtime_sessions',1),('acknowledged',True)]:
            bad=dict(done);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):r.verify_recovery(t,Path('/synthetic'),{},bad)

    def test_only_one_connection_site_and_exclusive_local_capture(self):
        text=r.read(Path(r.__file__)).decode();tree=ast.parse(text)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual([n.func.attr for n in calls],['run'])
        self.assertIn("out=HERE/'recovery-v1';need(not out.exists()",text)
        self.assertFalse((r.HERE/'recovery-v1').exists())
        self.assertNotIn('acknowledge_once.py',r.REMOTE)


if __name__=='__main__':unittest.main(verbosity=2)
