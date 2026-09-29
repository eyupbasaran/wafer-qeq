"""Pure-source and synthetic protocol tests; never fork, connect or launch a toy."""
import ast
import datetime
import base64
import inspect
import json
from pathlib import Path
import unittest
import adapter as a
import control as c
import remote as r

def raw(v):return json.dumps(v,indent=2,allow_nan=False).encode()

def fixture():
    _,contract=a.toy_detach()
    plan=dict(nonce='0'*32,remote_namespace=r.NAMESPACE,deadline_epoch=a.DEADLINE_EPOCH,transport_contract=contract)
    owner=dict(pid=120,pgid=120,sid=120,start_ticks=99,role='detached-bootstrap')
    parent=dict(pid=119,start_ticks=98,state='S');package_sha=c.item(raw(plan))['sha256']
    ready=dict(nonce=plan['nonce'],bootstrap=owner,parent=parent,package_manifest_sha256=package_sha,detached_stdio=True)
    gone=dict(parent=parent,observed=None,monotonic=10.,parent_not_live=True,nonce=plan['nonce'])
    stdout=b''.join(('TOY_TICK '+json.dumps(dict(index=i,pid=121,monotonic=12.+i))+'\n').encode() for i in range(5))+b'TOY_SUPERVISOR_COMPLETE\n'
    guard=dict(requested=False,deadline_uptime=None)
    result=dict(status='PASS_DETACHED_TOY_AFTER_TRANSPORT_PARENT_EXIT',nonce=plan['nonce'],bootstrap=owner,parent_exit=gone,
        worker_pid=121,worker_started_monotonic=11.,worker_returncode=0,worker_known_terminated=True,worker_calls=1,
        logs={'bootstrap.stdout':c.item(stdout),'bootstrap.stderr':c.item(b'')},guard_before=guard,guard_after=guard,
        deadline_epoch=plan['deadline_epoch'],sdk_calls=0,compiler_calls=0,scientific_calls=0,canonical_native_receipt=False,
        automatic_retry=False,shutdown_armed=False,remote_namespace=r.NAMESPACE)
    intent=dict(schema='detached-launch-intent-v1',job='disconnect-qualification-toy-v1',namespace=r.NAMESPACE,
        package_sha256=package_sha,package_manifest_sha256=package_sha,contract=contract,
        automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)
    files={'package-manifest.json':raw(plan),'.transport/launch-intent.json':raw(intent),'.transport/bootstrap-owner.json':raw(owner),
        '.transport/bootstrap.stdout':stdout,'.transport/bootstrap.stderr':b'','ready.json':raw(ready),
        'parent-exit.json':raw(gone),'qualification-result.json':raw(result)}
    return plan,ready,files

def delivery(files):return dict(status='PASS_READ_ONLY_TOY_DELIVERY',remote_writes=0,
    files={k:dict(**c.item(v),base64=base64.b64encode(v).decode()) for k,v in files.items()})

class Tests(unittest.TestCase):
    def test_deadline_only_additive_change(self):
        text=a.source();original=a.PARENT.read_text()
        for old,new in reversed(a.REPLACEMENTS):text=text.replace(new,old)
        self.assertEqual(text,original)
        self.assertEqual(int(datetime.datetime.fromisoformat('2026-09-23T19:00:00+00:00').timestamp()),a.DEADLINE_EPOCH)
        self.assertNotIn('1790146800',a.source())
    def test_exact_child_descriptor_fragment(self):
        original=a.module().DETACH;toy,contract=a.toy_detach()
        self.assertEqual(original.split('os.setsid()',1)[1],toy.split('os.setsid()',1)[1])
        self.assertEqual(toy.count('pid=os.fork()'),1)
        self.assertLess(toy.index('signal.signal(signal.SIGHUP,signal.SIG_IGN)'),toy.index('pid=os.fork()'))
        self.assertIn('os.dup2(devnull,0)',toy);self.assertEqual(contract['deadline_epoch'],1790190000)
    def test_queries_parse_without_execution(self):
        plan,_,_=fixture()
        for mode in ('launch','collect'):ast.parse(c.query(mode,plan))
        with self.assertRaises(ValueError):c.query('retry',plan)
    def test_two_explicit_connections_only(self):
        source=inspect.getsource(c.run)
        self.assertEqual(source.count('subprocess.Popen('),1);self.assertEqual(source.count('subprocess.run('),1)
        self.assertLess(source.index('child.kill();child.wait(timeout=5)'),source.index("query('collect'"))
        self.assertIn('ConnectionAttempts=1',c.COMMAND);self.assertIn('StrictHostKeyChecking=yes',c.COMMAND)
    def test_ready_package_binding(self):
        p,ready,_=fixture();v=dict(nonce=p['nonce'],ready=ready,ready_sha256=c.item(raw(ready))['sha256'])
        self.assertEqual(c.check_ready(v,p),ready);v['nonce']='f'*32
        with self.assertRaises(ValueError):c.check_ready(v,p)
    def test_complete_delivery(self):
        p,ready,f=fixture();got,result=c.verify_delivery(delivery(f),p,ready)
        self.assertEqual(got,f);self.assertEqual(result['worker_calls'],1)
    def test_closed_inventory_and_hash(self):
        p,ready,f=fixture();f['extra']=b''
        with self.assertRaises(ValueError):c.verify_delivery(delivery(f),p,ready)
        del f['extra'];v=delivery(f);v['files']['ready.json']['sha256']='0'*64
        with self.assertRaises(ValueError):c.verify_delivery(v,p,ready)
    def test_premature_progress_rejected(self):
        p,ready,f=fixture();v=json.loads(f['qualification-result.json']);v['worker_started_monotonic']=9.
        f['qualification-result.json']=raw(v)
        with self.assertRaises(ValueError):c.verify_delivery(delivery(f),p,ready)
    def test_live_parent_rejected(self):
        p,ready,f=fixture();gone=json.loads(f['parent-exit.json']);gone['observed']=gone['parent']
        f['parent-exit.json']=raw(gone);v=json.loads(f['qualification-result.json']);v['parent_exit']=gone;f['qualification-result.json']=raw(v)
        with self.assertRaises(ValueError):c.verify_delivery(delivery(f),p,ready)
    def test_error_or_wrong_bootstrap_rejected(self):
        for mutate in ('error','owner'):
            p,ready,f=fixture()
            if mutate=='error':f['.transport/bootstrap.stderr']=b'error'
            else:f['.transport/bootstrap-owner.json']=b'{}'
            with self.assertRaises(ValueError):c.verify_delivery(delivery(f),p,ready)
    def test_remote_no_guard_mutations_or_native_calls(self):
        source=Path(r.__file__).read_text();self.assertIn("'--dry-run','status'",source)
        for text in ("'cancel'", "'finish'", "'begin'",'SdkRuntime','cslc','cs_python'):self.assertNotIn(text,source)
        self.assertLess(source.index('while live(original_parent)'),source.index('child=subprocess.Popen('))
        self.assertLess(source.index('os.dup2(null,1)'),source.index("save(root/'qualification-result.json'"))
    def test_actual_closure_and_prospective_bindings_read_only(self):
        plan=c.prospective('1'*32)
        self.assertEqual(plan['closure']['sha256'],c.CLOSURE_SHA)
        self.assertEqual(plan['ssh_processes_max'],2);self.assertFalse(plan['shutdown_armed'])

if __name__=='__main__':unittest.main(verbosity=2)
