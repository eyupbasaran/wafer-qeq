"""Offline tests. Never dispatch SSH or compile CSL."""
import ast
import datetime
import io
import tarfile
import unittest
import hashlib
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

    def test_only_prospective_bounds_changed(self):
        changes={
            'control.py':(('compile_seconds=600,','compile_seconds=1200,'),('time.time()+1080<DEADLINE','time.time()+1680<DEADLINE')),
            'bootstrap.py':(("time.time()+1080<manifest['deadline_epoch']","time.time()+1680<manifest['deadline_epoch']"),('child.wait(timeout=840)','child.wait(timeout=1440)')),
            'remote_compile.py':(('signal.alarm(780)','signal.alarm(1380)'),("m['compile_seconds']==600","m['compile_seconds']==1200"),("support.command('compile',args,600,","support.command('compile',args,1200,")),
            'acknowledge.py':()}
        pins={'control.py':'01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa',
              'bootstrap.py':'2918037c9204842ce9c7b477ed5bd82117498caf3a268f0c40c75e5968264de5',
              'remote_compile.py':'70ca6676fad11a4c946bfef3b11dff1f9cf7cf3af1538d3813b197ab7f7da59a',
              'acknowledge.py':'2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'}
        for name,replacements in changes.items():
            old=control.HERE.parent/'experiment_control_v1'/name
            self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),pins[name])
            expected=old.read_text()
            for before,after in replacements:
                self.assertEqual(expected.count(before),1)
                expected=expected.replace(before,after,1)
            self.assertEqual((control.HERE/name).read_text(),expected)

if __name__=='__main__':unittest.main()
