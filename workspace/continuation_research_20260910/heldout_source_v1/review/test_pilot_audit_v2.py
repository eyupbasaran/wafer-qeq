"""Synthetic v2 regression; preserves prior custody/state tests and receipts."""
import argparse
import json
from pathlib import Path
import time
import unittest

import audit_pilot_v2 as a
import test_pilot_custody as prior

# Exercise the unchanged custody tests against v2, not the preserved v1 module.
prior.a = a


class LocalIntent(unittest.TestCase):
    def test_exact_local_serializations(self):
        seal={'synthetic':'fixed'}
        launch=dict(utc='2026-09-10T10:00:00Z',host='ubuntu@13.48.56.68',
            namespace=a.LOCAL_WINDOWS_WORK,one_ssh_process=True,retry=False,
            transport_seconds=190,seal=seal)
        self.assertEqual(a.local_launch_intent(launch,seal),'windows_path_string')
        launch['namespace']=a.WORK
        self.assertEqual(a.local_launch_intent(launch,seal),'posix_path_string')

    def test_no_path_normalization_or_scope_expansion(self):
        seal={'synthetic':'fixed'}
        launch=dict(utc='2026-09-10T10:00:00Z',host='ubuntu@13.48.56.68',
            namespace=a.LOCAL_WINDOWS_WORK,one_ssh_process=True,retry=False,
            transport_seconds=190,seal=seal)
        bad=[a.WORK+'/../pilot-r1-100',a.WORK+'/',a.WORK.replace('v1','v2'),
             a.LOCAL_WINDOWS_WORK+'\\..\\pilot-r1-100','C:'+a.LOCAL_WINDOWS_WORK,
             '\\'+a.LOCAL_WINDOWS_WORK,a.LOCAL_WINDOWS_WORK.replace('home','HOME'),
             a.LOCAL_WINDOWS_WORK.replace('\\ubuntu\\','/ubuntu/'),
             a.LOCAL_WINDOWS_WORK.replace('pilot-r1-100','pilot-r2-100')]
        for namespace in bad:
            with self.subTest(namespace=namespace),self.assertRaises(ValueError):
                a.local_launch_intent(dict(launch,namespace=namespace),seal)
        for key,value in [('retry',True),('one_ssh_process',False),('host','ubuntu@other'),
                          ('transport_seconds',191),('seal',{'different':'seal'})]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                a.local_launch_intent(dict(launch,**{key:value}),seal)

    def test_remote_namespace_remains_posix_only(self):
        payload,source,intent,record,capture,_=prior.fixture()
        record['namespace']=a.LOCAL_WINDOWS_WORK
        intent['namespace']=a.LOCAL_WINDOWS_WORK
        with self.assertRaises(ValueError):
            a.process_receipts(record,intent,capture,payload,source)


def main():
    start=time.perf_counter()
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(prior.Custody),
                             unittest.defaultTestLoader.loadTestsFromTestCase(LocalIntent)])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        errors=len(result.errors),failures=len(result.failures),actual_source_runs=0,
        actual_source_file_reads=0,actual_saved_audits=0,
        active_wall_seconds=time.perf_counter()-start,process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps(record));return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
