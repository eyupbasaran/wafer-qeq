"""No-network AST/import/mutation tests; all prepare outputs stay in RAM."""
import ast
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import tarfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE.parent / 'cho105_resident_v1/candidate-v1'


class RamDirectory:
    """The prepare API's output path without any filesystem creation."""
    def __init__(self):
        self.path = HERE / 'NOT_CREATED_RAM_TEST'
        self.created = False
    def mkdir(self, *, parents, exist_ok):
        assert parents is True and exist_ok is False and not self.created
        assert not self.path.exists()
        self.created = True
    def __truediv__(self, name):
        return self.path / name


class CompileAdapterTests(unittest.TestCase):
    def setUp(self):
        self.blocked = [patch('subprocess.Popen', side_effect=AssertionError('PROCESS BLOCKED')),
                        patch('subprocess.run', side_effect=AssertionError('PROCESS BLOCKED')),
                        patch('subprocess.check_output', side_effect=AssertionError('PROCESS BLOCKED')),
                        patch('socket.socket', side_effect=AssertionError('NETWORK BLOCKED'))]
        for block in self.blocked:
            block.start(); self.addCleanup(block.stop)
        spec = importlib.util.spec_from_file_location('cho105_local_adapter_test', HERE / 'adapter.py')
        self.m = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.m)
        self.c, self.a = self.m.dependencies()

    def test_01_pinned_sources_import_and_AST(self):
        self.assertEqual(self.c.DEADLINE, 1790629200)
        self.assertEqual(Path(self.c.__file__).resolve(), HERE / 'control.py')
        self.assertEqual(self.c.WORKSPACE, HERE.parents[1])
        ast.parse(self.m.adapted_source())
        remote = self.m.remote_source(self.c)
        ast.parse(remote)
        self.assertEqual(self.c.ident(remote), dict(bytes=7456, sha256='b2c16d35baa87e58208d0c3a9908c103384a4e1251230cc407dad1d0726c38ed'))

    def test_02_scope_and_no_runtime_fixture(self):
        cm, raw, files = self.m.validate_candidate(self.c, CANDIDATE)
        self.assertEqual(self.c.ident(raw)['sha256'], self.m.CANDIDATE_SHA)
        self.assertEqual(len(files), 46)
        self.assertEqual(cm['compiler_params'], self.m.PARAMS)
        self.assertEqual(sum(name.startswith('source/matrix/') for name in files), 35)
        self.assertEqual(set(files) - {'candidate-manifest.json','remote_compile.py'}, {'source/'+name for name in cm['sources']})
        self.assertFalse(any(name.endswith('.npz') for name in files))
        self.assertNotIn(b'SdkRuntime', files['remote_compile.py'])
        self.assertNotIn(b'fabric.Simulator', files['remote_compile.py'])

    def test_03_compiler_bounds_geometry_and_exact35(self):
        remote = self.m.remote_source(self.c).decode()
        for expected in ["m['schema']=='cho105-resident-compile-v1'", "candidate['abi']==29",
                         "'--fabric-dims=12,9'", "'--fabric-offsets=4,1'",
                         'fabric_width=12,offset_x=4,offset_y=1',
                         "memory['stored_compute_images']==35", 'max_low_memory_end',
                         "m['compile_seconds']==1200", "support.command('compile',args,1200",
                         "runtime_sessions_requested=0", "compile_invocations=1"]:
            self.assertIn(expected, remote)
        self.assertNotIn('1<=memory', remote)
        self.assertNotIn('--fabric-dims=47,27', remote)
        self.assertNotIn('candidate[\'arm\']', remote)
        calls = [n for n in ast.walk(ast.parse(remote)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[0].value, 'compile')

    def test_04_in_memory_prepare_custody_and_prepared_roundtrip(self):
        sink, out = {}, RamDirectory()
        real_regular = self.c.regular
        def read(path):
            return sink[path] if path in sink else real_regular(path)
        with patch.object(self.c, 'save_bytes', side_effect=lambda p,v: sink.__setitem__(p,v)), \
             patch.object(self.c, 'save', side_effect=lambda p,v: sink.__setitem__(p,json.dumps(v,indent=2,allow_nan=False).encode())), \
             patch.object(self.c, 'regular', side_effect=read):
            result = self.m.prepare(self.c, CANDIDATE, out, 'v1')
            self.assertEqual(result['remote_writes'], 0)
            self.assertTrue(out.created)
            self.assertFalse(out.path.exists())
            prepared = self.m.prepared(self.c, out)
            manifest = prepared['manifest']
            self.assertEqual(manifest['namespace'], '/home/ubuntu/qeq-cho105resident-20260928-compile-v1')
            self.assertEqual(manifest['job'], 'qeq-cho105resident-compile-v1-20260928')
            self.assertEqual(manifest['schema'], 'cho105-resident-compile-v1')
            self.assertEqual(manifest['candidate_manifest_sha256'], self.m.CANDIDATE_SHA)
            self.assertFalse(manifest['runtime_inputs_packaged'])
            self.assertFalse(manifest['automatic_retry'])
            self.assertNotIn('fixture_input_sha256', manifest)
            self.assertEqual(manifest['params'], self.m.PARAMS)
            self.assertEqual(prepared['controller'], self.c.ident(real_regular(HERE/'control.py')))
            self.assertEqual(prepared['adapter'], self.c.ident(real_regular(HERE/'adapter.py')))
            self.assertEqual(prepared['command'], self.c.ssh('13.49.240.46'))
            with tarfile.open(fileobj=io.BytesIO(sink[out/'package.tar.gz']), mode='r:gz') as package:
                members = package.getmembers()
                self.assertEqual(len(members), 49)
                self.assertTrue(all(m.mode == 0o400 and m.isfile() for m in members))
                self.assertEqual(set(m.name for m in members), set(manifest['files']) | {'package-manifest.json'})
                self.assertEqual(json.loads(package.extractfile('package-manifest.json').read()), manifest)
                self.assertFalse(any(m.name.endswith('.npz') for m in members))
            # Mutation must be rejected by the prepared-adapter boundary.
            bad = copy.deepcopy(prepared); bad['manifest']['params']['nrows'] = 106
            sink[out/'preparation.json'] = json.dumps(bad).encode()
            with self.assertRaisesRegex(ValueError, 'SDK manifest scope'):
                self.m.prepared(self.c, out)
            bad = copy.deepcopy(prepared); bad['manifest']['namespace'] = '/home/ubuntu/qeq-sdkresident3000-20260928-compile-v1'
            sink[out/'preparation.json'] = json.dumps(bad).encode()
            with self.assertRaisesRegex(ValueError, 'Separate SDK namespace'):
                self.m.prepared(self.c, out)

    def test_05_manifest_bitflip_rejected_before_packaging(self):
        regular = self.c.regular
        def read(path):
            raw = regular(path)
            return raw + b' ' if path == CANDIDATE/'manifest.json' else raw
        with patch.object(self.c, 'regular', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'Exact reviewed ABI29'):
                self.m.validate_candidate(self.c, CANDIDATE)

    def test_06_source_bitflip_rejected(self):
        regular = self.c.regular
        def read(path):
            raw = regular(path)
            return raw + b' ' if path == CANDIDATE/'source/matrix/pe_0003.csl' else raw
        with patch.object(self.c, 'regular', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'Exact CHO105 source'):
                self.m.validate_candidate(self.c, CANDIDATE)

    def test_07_bad_version_rejected_without_output(self):
        out = RamDirectory()
        with self.assertRaisesRegex(ValueError, 'Fresh named version'):
            self.m.prepare(self.c, CANDIDATE, out, '../v1')
        self.assertFalse(out.created)

    def test_08_dependencies_and_transport_no_retry_unchanged(self):
        for name, sha in self.m.PINS.items():
            self.assertEqual(hashlib.sha256((self.m.BASE/name).read_bytes()).hexdigest(), sha)
        self.assertEqual(Path(self.a.__file__).resolve(), self.m.BASE/'acknowledge.py')
        self.assertIn("guard+['cancel']", self.a.REMOTE)
        self.assertIn("operation['runtime_sessions_requested']==0", self.a.REMOTE)
        source = self.m.adapted_source()
        self.assertIn("time.time()+1680<c.DEADLINE", source)
        self.assertNotIn('1680+4020', source)
        self.assertIn("'ConnectionAttempts=1'", self.c._code)


if __name__ == '__main__':
    unittest.main(verbosity=2)
