"""Offline syntax, scope and bounded-tail checks for the one-shot observation."""
import ast
import hashlib
import importlib.util
import io
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_progress_test',HERE/'progress_once.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)


class FakePath:
    def __init__(self,data=None):self.data=data
    def exists(self):return self.data is not None
    def is_symlink(self):return False
    def lstat(self):return SimpleNamespace(st_mode=stat.S_IFREG|0o600,st_uid=1000,st_size=len(self.data),st_mtime_ns=1,st_ino=7)
    def open(self,mode):
        if mode!='rb':raise AssertionError('Remote writes forbidden')
        return io.BytesIO(self.data)


class ProgressTests(unittest.TestCase):
    def test_exact_scope_only_adaptation(self):
        original=(HERE.parent/'grid_runtime_v1/progress_once.py').read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
            'c6acec0633199ea11f7961cdab8005f21bfb5cc23d2418cfed0b0325e5dfd843')
        self.assertEqual((HERE/'progress_once.py').read_bytes(),original.replace(b'runtime-v1',b'runtime-v2'))
        self.assertIn("out=HERE/'progress-v1'",(HERE/'progress_once.py').read_text())

    def test_tail_is_bounded_and_missing_is_only_absence(self):
        tree=ast.parse(probe.REMOTE)
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
        namespace=dict(stat=stat,TAIL=16384)
        exec(compile(ast.Module(body=functions,type_ignores=[]),'offline-tail-functions','exec'),namespace)
        self.assertEqual(namespace['tail_record'](FakePath()),dict(exists=False))
        for size in (0,1,16384,90000):
            value=namespace['tail_record'](FakePath(b'x'*size))
            self.assertEqual(value['tail_bytes'],min(size,16384))
            self.assertEqual(value['tail_offset'],max(0,size-16384))
            self.assertTrue(value['observed_stable'])

    def test_remote_has_no_process_invocation_or_write_open(self):
        tree=ast.parse(probe.REMOTE);compile(tree,'offline-progress','exec')
        self.assertNotIn('subprocess',probe.REMOTE)
        self.assertNotIn('guard.py',probe.REMOTE)
        self.assertIn('signal.alarm(20)',probe.REMOTE)
        self.assertIn('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v2',probe.REMOTE)
        opens=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='open']
        self.assertEqual(len(opens),1)
        self.assertEqual(opens[0].args[0].value,'rb')

    def test_single_strict_ssh_thirty_seconds_and_fresh_capture(self):
        tree=ast.parse((HERE/'progress_once.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr=='run']
        self.assertEqual(len(calls),1)
        self.assertEqual(next(k.value.value for k in calls[0].keywords if k.arg=='timeout'),30)
        self.assertIn('ConnectionAttempts=1',probe.SSH)
        self.assertIn('StrictHostKeyChecking=yes',probe.SSH)
        self.assertEqual(probe.SSH[-2],'ubuntu@16.171.5.14')
        self.assertIn("out.mkdir(exist_ok=False)",(HERE/'progress_once.py').read_text())


if __name__=='__main__':unittest.main()
