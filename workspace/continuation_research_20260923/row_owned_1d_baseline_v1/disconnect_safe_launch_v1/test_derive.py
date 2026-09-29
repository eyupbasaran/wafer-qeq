"""Small pure-source/synthetic tests. No fork, subprocess, SSH or science run."""
import ast
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import types
import unittest

import derive as d

BASE = Path(__file__).resolve().parent.parent
ROOT = BASE.parents[1]
TRANSPORT = ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'


def original_bootstrap():
    raw = TRANSPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != 'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335':
        raise ValueError('Pinned original transport')
    tree = ast.parse(raw)
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'BOOTSTRAP' for t in n.targets))
    return ast.literal_eval(node.value)


def functions(text):
    lines=text.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}


class DerivationTests(unittest.TestCase):
    def setUp(self):
        self.parent=original_bootstrap()
        self.source,self.contract=d.derive_bootstrap(self.parent,'runtime',1440)

    def test_fixed_deadline(self):
        self.assertEqual(int(datetime.datetime.fromisoformat(d.DEADLINE_ISO).timestamp()),d.DEADLINE_EPOCH)
        self.assertEqual(datetime.datetime.fromtimestamp(d.DEADLINE_EPOCH,datetime.timezone.utc).isoformat(),d.DEADLINE_UTC)
        self.assertLess(self.source.index('Entire bounded operation fits before 10AM Istanbul'),
                        self.source.index("guard+['begin',job]"))

    def test_detaches_after_begin_and_exact_unpack(self):
        self.assertLess(self.source.index("guard+['begin',job]"),self.source.index('transport_dir.mkdir'))
        self.assertLess(self.source.index('p.chmod(0o400)'),self.source.index('pid=os.fork()'))
        self.assertEqual(self.source.count('pid=os.fork()'),1)
        self.assertEqual(self.source.count('child=subprocess.Popen('),1)
        self.assertLess(self.source.index('os.setsid()'),self.source.index('child=subprocess.Popen('))

    def test_all_standard_descriptors_severed_before_child(self):
        marker=self.source.index('child=subprocess.Popen(')
        self.assertLess(self.source.index('os.dup2(devnull,0)'),marker)
        self.assertLess(self.source.index("for fd,name in ((1,'bootstrap.stdout'),(2,'bootstrap.stderr'))"),marker)
        self.assertLess(self.source.index("signal.signal(signal.SIGHUP,signal.SIG_IGN)"),self.source.index('pid=os.fork()'))
        self.assertIn("os.O_WRONLY|os.O_CREAT|os.O_EXCL",self.source)

    def test_custody_before_log_seal_before_receipt(self):
        custody=self.source.index("'Runtime custody unresolved; guard remains active'")
        finish=self.source.index("subprocess.run(guard+['finish'")
        seal=self.source.index('sys.stdout.flush();sys.stderr.flush()')
        receipt=self.source.index("with (root/'retrieval-manifest.json').open('x')")
        self.assertLess(custody,finish);self.assertLess(finish,seal);self.assertLess(seal,receipt)
        self.assertIn('child.wait(timeout=1440)',self.source)
        self.assertNotIn("print('EVIDENCE '",self.source)
        self.assertNotIn("print('COMPLETE '",self.source)

    def test_supervisor_body_preserved_before_guard_finish(self):
        old=self.parent.split("print('REGISTERED '+job,flush=True)")[1]
        old=old[:old.index('files={};excluded={}')]
        indented=''.join('    '+line if line.strip() else line for line in old.splitlines(True))
        self.assertIn(indented,self.source)

    def test_create_only_ack_is_not_a_receipt(self):
        self.assertIn('PASS_DETACHED_PROCESS_CREATED_ONLY',self.source)
        self.assertIn('operation_complete=False,evidence_retrieved=False',self.source)
        self.assertNotIn("guard+['received'",self.source)
        self.assertNotIn("guard+['arm'",self.source)
        self.assertEqual(self.contract['automatic_retry'],False)

    def test_child_setup_is_inside_failure_handler(self):
        tree=ast.parse(self.source)
        block=next(n for n in tree.body if isinstance(n,ast.Try))
        body=ast.get_source_segment(self.source,block)
        self.assertIn('os.setsid()',body)
        self.assertIn('os.dup2(devnull,0)',body)
        self.assertIn("transport_dir/'bootstrap-owner.json'",body)
        self.assertIn("transport_dir/'bootstrap-failure.json'",body)
        self.assertLess(self.source.index('pid=os.fork()'),self.source.index('try:\n    os.setsid()'))

    def test_publication_has_absolute_alarm_after_terminated_custody(self):
        alarm=self.source.index('signal.setitimer(signal.ITIMER_REAL,remaining)')
        self.assertLess(self.source.index("subprocess.run(guard+['finish'"),alarm)
        self.assertLess(alarm,self.source.index('sys.stdout.flush();sys.stderr.flush()'))
        self.assertLess(alarm,self.source.index('files={};excluded={}'))
        self.assertIn('signal.setitimer(signal.ITIMER_REAL,0)',self.source)
        self.assertTrue(self.contract['publication_absolute_alarm'])

    def test_publication_alarm_predicate_and_handler_without_real_timer(self):
        source=d.SEAL[:d.SEAL.index('sys.stdout.flush();sys.stderr.flush()')]
        events=[]
        clock=types.SimpleNamespace(time=lambda:d.DEADLINE_EPOCH-17)
        signal=types.SimpleNamespace(SIGALRM=14,ITIMER_REAL=0,
            signal=lambda *args:events.append(('signal',args)),
            setitimer=lambda *args:events.append(('timer',args)))
        scope=dict(need=d.need,deadline_epoch=d.DEADLINE_EPOCH,time=clock,signal=signal)
        exec(source,scope)
        self.assertEqual(events[-1],('timer',(0,17)))
        with self.assertRaises(TimeoutError):scope['publication_deadline'](14,None)
        clock.time=lambda:d.DEADLINE_EPOCH
        with self.assertRaises(ValueError):exec(source,scope)

    def test_fail_closed_on_wrong_wait_or_anchor(self):
        for source,seconds in ((self.parent,1441),(self.parent.replace("print('REGISTERED '+job,flush=True)",'pass'),1440)):
            with self.assertRaises(ValueError):d.derive_bootstrap(source,'runtime',seconds)
        with self.assertRaises(ValueError):d.contract(self.parent,'both',1440)

    def test_runtime_inventory_adapter_preserves_other_functions(self):
        parent=(BASE/'selective_exact_full_runtime_control_v1/remote_once.py').read_text()
        source=d.derive_remote(parent,self.contract)
        before,after=functions(parent),functions(source)
        for name,body in before.items():
            if name!='main':self.assertEqual(body,after[name])
        self.assertEqual(source.count('detached_initial_transport(ROOT,manifest)'),1)
        self.assertIn("set(paths) == set(manifest['files']) | {'package-manifest.json'} | transport_files",source)
        self.assertIn("set(paths)==set(c['initial_transport_files'])",source)

    def test_compile_inventory_adapter_preserves_other_functions(self):
        parent=(BASE/'exact_gather_compile_v1/remote.py').read_text()
        source=d.derive_remote(parent,d.contract(self.parent,'compile',1440))
        before,after=functions(parent),functions(source)
        for name,body in before.items():
            if name!='main':self.assertEqual(body,after[name])
        self.assertIn("set(actual)==set(manifest['files'])|{'package-manifest.json'}|transport_files",source)

    def test_local_deadline_admission_logic(self):
        # Exercise the exact injected clock predicates in isolation, never the
        # filesystem, detachment or child-execution portions of the bootstrap.
        lines=[line for line in self.source.splitlines() if line.startswith('need(deadline_epoch==')
               or line.startswith('need(time.time()+DETACHED_CONTRACT')]
        code='\n'.join(lines)
        class Clock:
            value=d.DEADLINE_EPOCH-2000
            @classmethod
            def time(cls):return cls.value
        scope=dict(need=d.need,deadline_epoch=d.DEADLINE_EPOCH,DETACHED_CONTRACT=self.contract,time=Clock)
        exec(code,scope)
        Clock.value=d.DEADLINE_EPOCH-1600
        with self.assertRaises(ValueError):exec(code,scope)
        Clock.value=d.DEADLINE_EPOCH-2000;scope['deadline_epoch']+=86400
        with self.assertRaises(ValueError):exec(code,scope)


class FakePath:
    entries={}
    def __init__(self,value):self.value=str(value)
    def __str__(self):return self.value
    def __truediv__(self,name):return FakePath(self.value.rstrip('/')+'/'+str(name))
    def relative_to(self,parent):return PurePosixPath(self.value[len(str(parent).rstrip('/'))+1:])
    def as_posix(self):return self.value
    def is_file(self):return self.entries.get(self.value,{}).get('kind')=='file'
    def is_dir(self):return self.entries.get(self.value,{}).get('kind')=='dir'
    def is_symlink(self):return self.entries.get(self.value,{}).get('link',False)
    def rglob(self,pattern):return [FakePath(k) for k in self.entries if k.startswith(self.value+'/')]
    def read_bytes(self):return self.entries[self.value]['raw']
    def read_text(self):return self.read_bytes().decode()
    def stat(self):
        e=self.entries[self.value]
        return types.SimpleNamespace(st_uid=e.get('uid',1000),st_mode=e['mode'],st_size=len(e.get('raw',b'')))


class InventoryAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.c=d.contract(original_bootstrap(),'runtime',1440)
        self.root=FakePath('/home/ubuntu/synthetic-only')
        self.manifest=dict(deadline_epoch=d.DEADLINE_EPOCH,transport_contract=self.c)
        manifest_raw=json.dumps(self.manifest).encode()
        intent=dict(schema='detached-launch-intent-v1',job='synthetic-job',namespace=str(self.root),
            contract=self.c,package_manifest_sha256=hashlib.sha256(manifest_raw).hexdigest(),
            automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)
        owner=dict(role='detached-bootstrap',pid=42,pgid=42,sid=42,start_ticks=99)
        self.entries={str(self.root/'.transport'):dict(kind='dir',mode=stat.S_IFDIR|0o700)}
        def put(name,raw,mode=0o400):self.entries[str(self.root/name)]=dict(kind='file',mode=stat.S_IFREG|mode,raw=raw)
        put('package-manifest.json',manifest_raw)
        put('.transport/launch-intent.json',json.dumps(intent).encode())
        put('.transport/bootstrap-owner.json',json.dumps(owner).encode())
        put('.transport/bootstrap.stdout',b'',0o600);put('.transport/bootstrap.stderr',b'',0o600)
        self.entries['/proc/42/stat']=dict(kind='file',mode=stat.S_IFREG|0o400,
            raw=('42 (python3) '+' '.join(['S']+['0']*18+['99'])).encode())
        FakePath.entries=self.entries
        scope=dict(need=d.need,DETACHED_CONTRACT=self.c,JOB='synthetic-job',hashlib=hashlib,json=json,
            os=types.SimpleNamespace(getuid=lambda:1000,getppid=lambda:42,getsid=lambda pid:42))
        exec(d.REMOTE_HELPER,scope)
        self.check=scope['detached_initial_transport']

    def test_exact_four_files_pass(self):
        self.assertEqual(self.check(self.root,self.manifest),set(d.TRANSPORT_FILES))

    def test_extra_transport_file_fails(self):
        self.entries[str(self.root/'.transport/unexpected')]=dict(kind='file',mode=stat.S_IFREG|0o400,raw=b'')
        with self.assertRaises(ValueError):self.check(self.root,self.manifest)

    def test_missing_transport_file_fails(self):
        del self.entries[str(self.root/'.transport/bootstrap-owner.json')]
        with self.assertRaises(ValueError):self.check(self.root,self.manifest)

    def test_wrong_manifest_identity_fails(self):
        self.entries[str(self.root/'package-manifest.json')]['raw']+=b' '
        with self.assertRaises(ValueError):self.check(self.root,self.manifest)

    def test_wrong_live_start_ticks_fails(self):
        self.entries['/proc/42/stat']['raw']=self.entries['/proc/42/stat']['raw'].replace(b'99',b'100')
        with self.assertRaises(ValueError):self.check(self.root,self.manifest)

    def test_wrong_mode_fails(self):
        self.entries[str(self.root/'.transport/bootstrap.stderr')]['mode']=stat.S_IFREG|0o666
        with self.assertRaises(ValueError):self.check(self.root,self.manifest)


if __name__=='__main__':unittest.main(verbosity=2)
