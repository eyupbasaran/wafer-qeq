"""Synthetic text/custody tests only; no actual data or process execution."""
import argparse
import base64
import copy
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch

import audit_pilot as a


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':')).encode()


def entry(data):
    return dict(size=len(data),sha256=a.sha(data),base64=base64.b64encode(data).decode())


def fixture():
    payload = b'synthetic payload only'
    source = {name:('synthetic '+name).encode() for name in a.INPUTS}
    intent = dict(scope=a.SCOPE,namespace=a.WORK,hostname='ip-172-31-47-234',uid=1000,
        limits=a.LIMITS,binary_path=a.BINARY,binary_sha256=a.BINARY_SHA,payload_sha256=a.sha(payload),
        command=[a.BINARY,'-in','in.pilot','-log','log.lammps'],environment=a.ENV,
        input_identities={name:dict(size=len(data),sha256=a.sha(data)) for name,data in source.items()},
        utc_started='2026-09-10T10:00:00+00:00')
    record = dict(intent,source_process_count=1,known_terminated=True,returncode=0,
        guard_failure=None,cleanup_errors=[],process_passed=True,cpu_user_seconds=0.2,
        cpu_system_seconds=0.1,elapsed_seconds=0.5,peak_output_bytes=10000,min_free_bytes=1024**3)
    capture = dict(ssh_process_count=1,known_terminated=True,failure=None,stream_errors=[],
        transport_limit_seconds=190,active_wait_seconds=182,cleanup_reserve_seconds=8,elapsed_seconds=1.0,
        remote_termination_not_inferred_from_transport_failure=True,process_passed=True,returncode=0)
    files = dict(source,**{'protocol.json':b'{}','intent.json':encode(intent),'result.json':encode(record),
        'stdout.txt':b'fake stdout','stderr.txt':b'','log.lammps':b'fake log','state.dump':b'fake dump'})
    manifest = {name:dict(size=len(data),sha256=a.sha(data)) for name,data in files.items()}
    files['evidence-manifest.json'] = encode(manifest)
    envelope = dict(schema='qeq-stock-md-pilot-v1',result=record,manifest=manifest,
        manifest_sha256=a.sha(files['evidence-manifest.json']),files={name:entry(data) for name,data in files.items()})
    return payload,source,intent,record,capture,envelope


class Custody(unittest.TestCase):
    def test_envelope_pass(self):
        *_,envelope = fixture()
        got,decoded = a.envelope_files(encode(envelope))
        self.assertEqual(set(decoded),a.COMPLETE)
        self.assertEqual(got['result']['source_process_count'],1)

    def test_inventory_hash_and_schema_rejection(self):
        *_,env = fixture()
        mutations = [
            lambda e:e['files'].pop('data.water'),
            lambda e:e['files'].update({'../escape':entry(b'x')}),
            lambda e:e['files'].update({'unknown':entry(b'x')}),
            lambda e:e['manifest'].update({'evidence-manifest.json':dict(size=0,sha256='0'*64)}),
            lambda e:e['files']['data.water'].update(sha256='0'*64),
            lambda e:e['files']['data.water'].update(size=True),
            lambda e:e['files']['data.water'].update(size=a.FILE_CAP+1),
            lambda e:e['files']['data.water'].update(base64='!'),
            lambda e:e.update(manifest_sha256='0'*64),
            lambda e:e['result'].update(returncode=1),
        ]
        for mutate in mutations:
            e=copy.deepcopy(env); mutate(e)
            with self.subTest(mutation=mutate), self.assertRaises((ValueError,TypeError)):
                a.envelope_files(encode(e))
        with self.assertRaises(ValueError): a.load_json('{"a":1,"a":2}')
        with self.assertRaises(ValueError): a.load_json('{"a":NaN}')

    def test_clean_and_failed_source_dispositions(self):
        payload,source,intent,record,capture,_ = fixture()
        result = a.process_receipts(record,intent,capture,payload,source)
        self.assertTrue(result['process_passed'])
        record.update(returncode=-9,guard_failure='synthetic timeout',process_passed=False,
                      elapsed_seconds=155)
        capture.update(returncode=2,process_passed=False)
        self.assertFalse(a.process_receipts(record,intent,capture,payload,source)['process_passed'])

    def test_receipt_mutations(self):
        mutations = [
            ('record','source_process_count',2),('record','source_process_count',True),
            ('record','binary_sha256','0'*64),('record','known_terminated',False),
            ('record','returncode',1),('record','guard_failure','error'),
            ('record','cleanup_errors',['unknown state']),('record','cpu_user_seconds',121),
            ('record','cpu_system_seconds',float('nan')),('record','elapsed_seconds',151),
            ('record','peak_output_bytes',a.TOTAL_CAP),('record','min_free_bytes',0),
            ('capture','ssh_process_count',2),('capture','known_terminated',False),
            ('capture','stream_errors',['short read']),('capture','failure','timeout'),
            ('capture','retrieval_failure','missing'),('capture','returncode',2),
            ('capture','elapsed_seconds',200),('capture','transport_limit_seconds',300),
            ('capture','active_wait_seconds',190),('capture','cleanup_reserve_seconds',0),
        ]
        for target,key,value in mutations:
            payload,source,intent,record,capture,_ = fixture()
            {'record':record,'capture':capture}[target][key]=value
            with self.subTest(target=target,key=key),self.assertRaises(ValueError):
                a.process_receipts(record,intent,capture,payload,source)

    def test_independent_input_derivation(self):
        original=b'thermo_style custom step temp press density vol\r\nrun 20\r\n'
        derived=a.derived_input(original)
        self.assertIn(b'thermo_modify format float %.17g',derived)
        self.assertIn(b'dump capture all custom 100 state.dump id type x y z q vx vy vz',derived)
        self.assertTrue(derived.endswith(b'run 100\n'))
        self.assertNotIn(b'\r',derived)
        self.assertEqual(a.derived_input(original.replace(b'thermo_style custom',
            b'thermo_style    custom')),derived)
        self.assertEqual(a.derived_input(original.replace(b'thermo_style custom',
            b'\tthermo_style\tcustom')),derived)
        with self.assertRaises(ValueError): a.derived_input(original+original)


def main():
    start=time.perf_counter()
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    out=ap.parse_args().output;out.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Custody))
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),actual_source_runs=0,
        actual_source_file_reads=0,actual_transport_runs=0,
        active_wall_seconds=time.perf_counter()-start,process_cpu_seconds_before_terminal_write=time.process_time())
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps(record))
    return 0 if result.wasSuccessful() else 2


if __name__ == '__main__':
    raise SystemExit(main())
