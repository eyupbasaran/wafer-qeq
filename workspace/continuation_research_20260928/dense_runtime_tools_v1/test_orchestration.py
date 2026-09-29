"""Temp-only orchestration tests with fake identities/proofs, never real science.

No actual trust/window/admission is produced. Fake documents deliberately cannot
pass production contract verification. Production functions are not modified.
"""
from contextlib import ExitStack
import base64
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import tarfile
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


a = load('synthetic_dense_outer', HERE/'adapter.py')
reader = load('synthetic_dense_reader', HERE.parent/'dense_payload_reader_v1/reader.py')


def encoded(value): return json.dumps(value, indent=2, allow_nan=False).encode()
def identity(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


class Orchestration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dense-fake-orchestration-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.actual_low = a.low_control()
        self.low = types.SimpleNamespace(**vars(self.actual_low))
        self.low.regular = lambda path: Path(path).read_bytes()
        self.low.run_once = lambda *args, **kwargs: self.fail('No transport in preparation')
        self.proof_calls = []
        self.out = self.root/'qeq-denseabi27-synthetic-only'
        self.window_raw = b'SYNTHETIC WINDOW TEST BYTES; NO AUTHORITY'
        self.trust_raw = b'SYNTHETIC TRUST TEST BYTES; NO ADMISSION'
        self.window_sha = identity(self.window_raw)['sha256']
        self.trust_sha = identity(self.trust_raw)['sha256']
        self.window = dict(job=self.out.name, namespace='/home/ubuntu/'+self.out.name,
            ip='192.0.2.1', boot_id='00000000-0000-0000-0000-000000000000',
            instance_id='synthetic-instance', deadline_epoch=200000,
            guard_sha256='f'*64, provenance_binding_sha256=self.trust_sha)
        self.bounds = dict(runtime_seconds=1, launch_transport_seconds=1)
        self.admitted = dict(compile_job='synthetic-historical-compile',
            compile_namespace='/synthetic/historical', compile_receipt_sha256='e'*64)
        self.admission_raw = encoded(self.admitted)
        self.expected = {}; self.scientific_pairs = []; self.producer_pairs = []
        self.policy = types.SimpleNamespace(ADMISSION_SHA=identity(self.admission_raw)['sha256'],
            validate=self.validate_window, closed_json=json.loads)
        self.contract = types.SimpleNamespace(verify_package=self.verify_fake_package,
            admission=lambda raw, trust: self.check_fake_admission(raw),
            trust_document=lambda raw, pin: self.check_fake_trust(raw, pin))
        self.provenance = types.SimpleNamespace(validate=self.verify_fake_outer)
        self.helpers = {name: b'# synthetic outer helper '+name.encode() for name in
            ('abi27_contract', 'window', 'reader', 'process_support', 'elf_gate')}
        self.helpers['provenance'] = b'# synthetic provenance helper'
        self.fake_pins = {name: (self.root/(name+'.py'), identity(raw)['sha256'])
                          for name, raw in self.helpers.items() if name != 'provenance'}
        self.fake_own = dict(a.OWN_PINS, provenance=identity(self.helpers['provenance'])['sha256'])
        self.remote = b'# synthetic supervisor; never executed\n'
        original_pinned = a.pinned
        def pinned(path, sha):
            for name, raw in self.helpers.items():
                candidate = HERE/'provenance.py' if name == 'provenance' else self.fake_pins[name][0]
                if Path(path) == candidate:
                    a.need(identity(raw)['sha256'] == sha, 'Synthetic helper pin')
                    return raw
            # Custody functions read only the pinned preserved source template.
            return original_pinned(path, sha)
        def module(name):
            return {'window': self.policy, 'abi27_contract': self.contract,
                    'reader': reader, 'provenance': self.provenance}[name]
        for item in (patch.object(a, 'WORKSPACE', self.root), patch.object(a, 'module', side_effect=module),
                     patch.object(a, 'reader_module', return_value=reader), patch.object(a, 'low_control', return_value=self.low),
                     patch.object(a, 'pinned', side_effect=pinned), patch.object(a, 'PINS', self.fake_pins),
                     patch.object(a, 'OWN_PINS', self.fake_own), patch.object(a, 'remote_source', return_value=self.remote),
                     patch.object(a, 'bootstrap_code', side_effect=self.fake_bootstrap), patch.object(a.time, 'time', return_value=100000)):
            self.stack.enter_context(item)

    def validate_window(self, raw, sha, now, launch):
        a.need(raw == self.window_raw and sha == self.window_sha, 'Synthetic window pin')
        a.need(type(launch) is bool, 'Typed synthetic launch mode')
        if launch: a.need(now == 100000, 'Synthetic window stale')
        return copy.deepcopy(self.window), copy.deepcopy(self.bounds)

    def check_fake_trust(self, raw, sha):
        a.need(raw == self.trust_raw and sha == self.trust_sha, 'Synthetic trust pin')
        return {'synthetic_test_only': True}

    def check_fake_admission(self, raw):
        a.need(raw == self.admission_raw, 'Synthetic admission bytes')
        return copy.deepcopy(self.admitted)

    def fake_bootstrap(self, manifest, packed):
        return b'# SYNTHETIC NONEXECUTABLE BOOTSTRAP\n' + identity(encoded(manifest)+packed)['sha256'].encode()

    def fixture(self):
        # Correct structural census, deliberately fake contents and producer pins.
        names = ['source/file-%04d.csl'%i for i in range(1004)]
        names += ['build/file-%04d.dat'%i for i in range(1018)]
        names += ['admission/evidence-%02d.json'%i for i in range(17)]
        names += ['admission/admission.json', 'candidate-manifest.json', 'portable/driver.py',
                  'portable/contract.py', 'portable/FREEZE.json', 'fixture/manifest.json',
                  'fixture/inputs.npz', 'fixture/initialization.npz']
        self.assertEqual(len(names), 2047)
        source = self.root/'synthetic-inputs'; source.mkdir()
        for index, name in enumerate(names):
            raw = self.admission_raw if name == 'admission/admission.json' else b'SYNTHETIC '+name.encode()
            relative = 'synthetic-inputs/file-%04d.dat'%index
            (self.root/relative).write_bytes(raw)
            self.expected[name] = raw; self.scientific_pairs.append((name, relative))
        for index in range(17):
            relative = 'synthetic-inputs/producer-%02d.dat'%index
            (self.root/relative).write_bytes(b'SYNTHETIC PRODUCER '+str(index).encode())
            self.producer_pairs.append(('producer_%02d'%index, relative))

    def verify_fake_package(self, names, read, trust, pin, producer_names, read_producer):
        self.check_fake_trust(trust, pin)
        a.need(set(names) == set(self.expected), 'Synthetic closed scientific census')
        a.need(len(producer_names) == 17, 'Synthetic producer census')
        for name in names:
            a.need(read(name) == self.expected[name] and read(name) == self.expected[name],
                   'Synthetic same cached bytes')
        for name in producer_names: a.need(read_producer(name).startswith(b'SYNTHETIC PRODUCER'), 'Synthetic producer')
        self.proof_calls.append('local-science')
        return dict(admission=identity(self.admission_raw), synthetic_test_only=True)

    def verify_fake_outer(self, root, manifest):
        # Behavioral check of archive/payload joins, not production proof logic.
        for name, pin in manifest['files'].items():
            a.need(identity((Path(root)/name).read_bytes()) == pin, 'Synthetic payload tamper')
        self.proof_calls.append('outer-payload')

    def prepare(self):
        return a.prepare(workspace_root=self.root, scientific_pairs=self.scientific_pairs,
            producer_pairs=self.producer_pairs, window_raw=self.window_raw,
            window_sha256=self.window_sha, trust_raw=self.trust_raw, trust_sha256=self.trust_sha,
            output=self.out)

    def test_prepare_prepared_same_synthetic_bytes(self):
        self.fixture()
        result = self.prepare()
        self.assertEqual((result['scientific_files'], result['files']), (2047, 2056))
        value = a.prepared(self.out, self.window_sha)
        self.assertEqual(len(value['manifest']['files']), 2056)
        self.assertEqual(self.proof_calls, ['local-science', 'outer-payload'])
        with tarfile.open(self.out/'package.tar.gz', 'r:gz') as archive:
            self.assertEqual(len(archive.getmembers()), 2057)
            for name, raw in self.expected.items():
                self.assertEqual(archive.extractfile('scientific/'+name).read(), raw)
        self.assertEqual(value['network_connections'], 0)

    def test_stale_authority_before_first_write(self):
        with patch.object(a.time, 'time', return_value=300000), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('Write before fresh authority')):
            with self.assertRaisesRegex(ValueError, 'stale'): self.prepare()
        self.assertFalse(self.out.exists())

    def test_scientific_or_producer_change_refused_before_output(self):
        self.fixture()
        (self.root/self.scientific_pairs[0][1]).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'cached bytes'): self.prepare()
        self.assertFalse(self.out.exists())

    def test_archive_payload_bootstrap_tamper(self):
        self.fixture(); self.prepare()
        targets = [('package.tar.gz', 'preserved preparation'),
                   ('bootstrap.py', 'preserved preparation'),
                   ('payload/scientific/source/file-0000.csl', 'payload tamper')]
        for relative, error in targets:
            path = self.out/relative; original = path.read_bytes()
            with self.subTest(relative=relative):
                path.write_bytes(original+b'corruption')
                with self.assertRaisesRegex(ValueError, error): a.prepared(self.out, self.window_sha)
                path.write_bytes(original)

    def launch_fixture(self):
        self.out.mkdir(); (self.out/'payload').mkdir()
        (self.out/'payload/authorization.json').write_bytes(self.window_raw)
        source = b'# SYNTHETIC VERIFIED BOOTSTRAP; NEVER EXECUTED\n'
        (self.out/'bootstrap.py').write_bytes(source)
        return dict(command=['SYNTHETIC-NOT-AN-EXECUTABLE'], bootstrap=identity(source)), source

    def test_final_consumed_bootstrap_join_blocks_transport(self):
        value, source = self.launch_fixture()
        def checked(*args):
            (self.out/'bootstrap.py').write_bytes(source+b'changed after verification')
            return value
        with patch.object(a, 'prepared', side_effect=checked):
            with self.assertRaisesRegex(ValueError, 'Final consumed exact bootstrap'):
                a.launch(self.out, self.window_sha)

    def test_uncertain_transport_no_retry_and_capture_preserved(self):
        value, source = self.launch_fixture(); calls = []
        def run_once(output, name, command, code, timeout):
            calls.append((name, code))
            capture = output/name; capture.mkdir()
            (capture/'intent.json').write_bytes(b'SYNTHETIC uncertain transport intent')
            (capture/'stdout.txt').write_bytes(b'partial evidence')
            raise TimeoutError('Synthetic uncertain launch')
        self.low.run_once = run_once
        with patch.object(a, 'prepared', return_value=value):
            with self.assertRaisesRegex(TimeoutError, 'uncertain'): a.launch(self.out, self.window_sha)
        self.assertEqual(calls, [('launch-v1', source.decode())])
        self.assertEqual((self.out/'launch-v1/stdout.txt').read_bytes(), b'partial evidence')

    def test_bad_acknowledgement_not_retried(self):
        value, source = self.launch_fixture(); calls = []
        def run_once(output, name, *args):
            calls.append(name); capture = output/name; capture.mkdir()
            raw = b'not a detached acknowledgement\n'
            (capture/'stdout.txt').write_bytes(raw)
            return capture, raw
        self.low.run_once = run_once
        with patch.object(a, 'prepared', return_value=value):
            with self.assertRaisesRegex(ValueError, 'One detached acknowledgement'):
                a.launch(self.out, self.window_sha)
        self.assertEqual(calls, ['launch-v1'])
        self.assertTrue((self.out/'launch-v1/stdout.txt').is_file())

    def test_failed_retrieval_preserves_received_archive(self):
        self.out.mkdir(); calls = []
        manifest = dict(job=self.window['job'], namespace=self.window['namespace'],
            boot_id=self.window['boot_id'], files={})
        # Valid transport frame wrapping malformed receipt inventory. The exact
        # received archive must persist before receipt validation rejects it.
        packed = self.actual_low.package({'unexpected.dat': b'SYNTHETIC RECEIVED EVIDENCE'})
        frame = dict(base64=base64.b64encode(packed).decode(), **identity(packed))
        collector = types.SimpleNamespace(query=lambda *args: '# synthetic read-only query\n',
            parse=lambda raw: (frame, dict(job=manifest['job'], returncode=2)))
        self.low.collector = lambda: collector
        def run_once(output, name, *args):
            calls.append(name); capture = output/name; capture.mkdir()
            (capture/'stdout.txt').write_bytes(b'SYNTHETIC preserved wire frame')
            return capture, b'SYNTHETIC preserved wire frame'
        self.low.run_once = run_once
        with patch.object(a, 'prepared', return_value=dict(manifest=manifest, command=['SYNTHETIC'])):
            # Functions use authenticated old source with explicit new bindings;
            # only the prepared state, collector and transport are test doubles.
            with self.assertRaisesRegex(ValueError, 'Returned receipt'):
                a.collect(self.out, self.window_sha)
        self.assertEqual(calls, ['retrieval-v1'])
        self.assertEqual((self.out/'retrieval-v1/evidence.tar.gz').read_bytes(), packed)
        self.assertEqual((self.out/'retrieval-v1/stdout.txt').read_bytes(), b'SYNTHETIC preserved wire frame')
        self.assertFalse((self.out/'retrieval-v1/retrieved').exists())


if __name__ == '__main__':
    with (patch.object(socket, 'socket', side_effect=AssertionError('No network')),
          patch.object(subprocess, 'Popen', side_effect=AssertionError('No child process')),
          patch.object(os, 'system', side_effect=AssertionError('No shell'))):
        unittest.main(verbosity=2)
