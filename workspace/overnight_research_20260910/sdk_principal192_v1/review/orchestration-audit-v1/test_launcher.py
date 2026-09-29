"""New launcher control paths only: file-backed stdin and fake SSH, no processes."""
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import unittest
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
spec = importlib.util.spec_from_file_location('principal192_launcher_review', CASE/'launch_tiny.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)


def archive_payload(*, wrong_hash=False, unsafe=False, duplicate=False):
    data = b'{"status":"LOCAL_FAKE_ONLY"}'
    name = '../escape.json' if unsafe else 'operation.json'
    manifest = {name:dict(bytes=len(data),sha256='0'*64 if wrong_hash else hashlib.sha256(data).hexdigest())}
    items = [(name,data),('retrieval_manifest.json',json.dumps(manifest).encode())]
    if duplicate: items.append((name,data))
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w:gz') as t:
        for label, raw in items:
            member=tarfile.TarInfo(label);member.size=len(raw)
            t.addfile(member,io.BytesIO(raw))
    return stream.getvalue()


class Review(unittest.TestCase):
    def setUp(self):
        self.root = HERE/('case-'+self._testMethodName+'-'+uuid.uuid4().hex[:8])
        package=self.root/'package-v1';package.mkdir(parents=True)
        self.package=b'fake exact package; never sent to a process'
        (package/'package.tar.gz').write_bytes(self.package)
        (package/'identity.json').write_text(json.dumps(dict(bytes=len(self.package),sha256=hashlib.sha256(self.package).hexdigest())))
        self.seen=[]

    def execute(self, *, timeout=False, exit_code=0, payload=None):
        parent=self
        class Fake:
            def __init__(self,args,**kwargs):
                parent.seen.append((args,kwargs))
                self.returncode=None;self.waits=[];self.kills=0
                self.stdin_data=kwargs['stdin'].read()
                if payload is not None:kwargs['stdout'].write(payload)
                kwargs['stderr'].write(b'fake stderr preserved')
                parent.fake=self
            def wait(self,timeout=None):
                self.waits.append(timeout)
                if timeout is not None and timeout == 850 and timeout_flag:
                    raise subprocess.TimeoutExpired('fake ssh',timeout)
                self.returncode=-9 if self.kills else exit_code
                return self.returncode
            def kill(self):self.kills+=1
        timeout_flag=timeout
        with patch.object(launch,'HERE',self.root),patch.object(launch.time,'time',return_value=0),\
             patch.object(launch.subprocess,'Popen',Fake):
            launch.launch()

    def test_success_stream_file_stdin_and_verified_members(self):
        self.execute(payload=archive_payload())
        self.assertEqual(len(self.seen),1)
        args,kwargs=self.seen[0]
        self.assertEqual(args[0],'ssh')
        self.assertIn('ConnectionAttempts=1',args)
        self.assertIn('ServerAliveInterval=10',args)
        self.assertIn('ServerAliveCountMax=2',args)
        self.assertEqual(self.fake.stdin_data,self.package)
        self.assertEqual(self.fake.waits,[850])
        self.assertEqual(self.fake.kills,0)
        self.assertEqual(json.loads((self.root/'device-evidence-v1/operation.json').read_text())['status'],'LOCAL_FAKE_ONLY')
        self.assertEqual(json.loads((self.root/'launch-v1/status.json').read_text())['timeout'],False)

    def test_timeout_kills_once_waits_and_saves_partial_capture(self):
        with self.assertRaisesRegex(AssertionError,'SSH/bootstrap failed'):
            self.execute(timeout=True,payload=b'partial archive')
        self.assertEqual(len(self.seen),1)
        self.assertEqual(self.fake.kills,1)
        self.assertEqual(self.fake.waits,[850,None])
        status=json.loads((self.root/'launch-v1/status.json').read_text())
        self.assertTrue(status['timeout']);self.assertEqual(status['returncode'],-9)
        self.assertEqual((self.root/'launch-v1/returned.tar.gz').read_bytes(),b'partial archive')
        self.assertEqual((self.root/'launch-v1/stderr.txt').read_bytes(),b'fake stderr preserved')
        self.assertFalse((self.root/'device-evidence-v1').exists())

    def test_nonzero_exit_preserves_status_no_extract(self):
        with self.assertRaisesRegex(AssertionError,'SSH/bootstrap failed'):
            self.execute(exit_code=2,payload=b'partial')
        self.assertEqual(json.loads((self.root/'launch-v1/status.json').read_text())['returncode'],2)
        self.assertFalse((self.root/'device-evidence-v1').exists())
        self.assertEqual(len(self.seen),1)

    def test_wrong_payload_digest_rejected(self):
        with self.assertRaises(AssertionError):self.execute(payload=archive_payload(wrong_hash=True))
        self.assertFalse((self.root/'device-evidence-v1/operation.json').exists())

    def test_parent_path_rejected_before_extract(self):
        with self.assertRaises(AssertionError):self.execute(payload=archive_payload(unsafe=True))
        self.assertFalse((self.root/'escape.json').exists())

    def test_duplicate_member_rejected_before_extract(self):
        with self.assertRaises(AssertionError):self.execute(payload=archive_payload(duplicate=True))
        self.assertFalse((self.root/'device-evidence-v1/operation.json').exists())

    def test_bootstrap_ast_bounded_regular_stream_and_one_child(self):
        self.execute(payload=archive_payload())
        code=shlex.split(self.seen[0][0][-1])[-1]
        tree=ast.parse(code)
        children=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and
                  isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(children),1);self.assertEqual(children[0].func.attr,'run')
        self.assertEqual(next(k.value.value for k in children[0].keywords if k.arg=='timeout'),750)
        self.assertLess(code.index('signal.alarm(90)'),code.index('def sha_file'))
        self.assertLess(code.index('sys.stdout.buffer.flush()'),code.index('signal.alarm(0)'))
        self.assertIn('stat.S_ISREG(path.lstat().st_mode)',code)
        self.assertIn('not path.is_symlink()',code)
        self.assertIn('archive.addfile(m,handle)',code)
        self.assertNotIn('archive.add(',code)
        self.assertLess(code.index('retrieval_manifest.json'),code.index("mode='w|gz'"))
        self.assertIn("assert result.returncode==0",code)
        self.assertIn("p.open('xb')",code)
        self.assertIn("not root.exists()",code)
        self.assertNotIn('os.remove',code);self.assertNotIn('rmtree',code)


if __name__=='__main__':
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Review))
    (HERE/'tests.txt').open('x').write(stream.getvalue())
    with (HERE/'result.json').open('x') as f:
        json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests_run=result.testsRun,
                       failures=len(result.failures),errors=len(result.errors),
                       launcher_sha256=hashlib.sha256((CASE/'launch_tiny.py').read_bytes()).hexdigest(),
                       scope='Fake local Popen only; no network, subprocess or remote script execution.'),f,indent=2)
    print(stream.getvalue())
    raise SystemExit(0 if result.wasSuccessful() else 2)
