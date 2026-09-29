"""Offline tests. Never dispatch SSH or compile CSL."""
import ast
import datetime
import io
import tarfile
import unittest
import control

class LocalControls(unittest.TestCase):
    def test_deadline(self):
        self.assertEqual(datetime.datetime.fromtimestamp(control.DEADLINE,datetime.timezone.utc).isoformat(),'2026-09-26T19:00:00+00:00')
    def test_paths(self):
        for name in ('../x','/x','x/../y','x//y','./x','x\\y','C:x','.'):
            with self.subTest(name=name),self.assertRaises(ValueError):control.safe(name)
        self.assertEqual(control.safe('source/matrix/pe_0000.csl'),'source/matrix/pe_0000.csl')
    def test_exact_package(self):
        expected={'a':b'abc','source/b':bytes(range(256))}
        raw=control.package(expected)
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
            self.assertEqual({m.name:t.extractfile(m).read() for m in t.getmembers()},expected)
            self.assertTrue(all(m.isfile() and m.mode==0o400 for m in t.getmembers()))
    def test_ssh_scope(self):
        c=control.ssh('13.49.240.46')
        self.assertIn('ConnectionAttempts=1',c);self.assertIn('StrictHostKeyChecking=yes',c)
        self.assertEqual(c[-2:],[ 'ubuntu@13.49.240.46','/usr/bin/python3 -B -'])
        with self.assertRaises(ValueError):control.ssh('example.com')
    def test_reused_helpers(self):
        for name,(path,pin) in control.HELPERS.items():self.assertEqual(control.ident(control.regular(path))['sha256'],pin,name)
        self.assertEqual(control.ident(control.regular(control.COLLECTOR))['sha256'],control.COLLECTOR_SHA)
    def test_sources_parse(self):
        for name in ('control.py','bootstrap.py','remote_compile.py'):ast.parse((control.HERE/name).read_bytes(),filename=name)
    def test_no_runtime_in_compiler(self):
        source=(control.HERE/'remote_compile.py').read_text()
        self.assertNotIn('SdkRuntime',source)
        self.assertIn('runtime_sessions_requested=0',source)
        self.assertIn('max_low_load_end',source)
        self.assertIn('initializer_replay_pending=True',source)

if __name__=='__main__':unittest.main()
