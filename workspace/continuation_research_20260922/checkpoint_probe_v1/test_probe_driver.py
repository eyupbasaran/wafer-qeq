"""Local fake-SDK tests only; never import or execute the Cerebras SDK."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('full_solver_driver', HERE / 'probe_driver.py')
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class FakeDataType:
    MEMCPY_16BIT = '16'
    MEMCPY_32BIT = '32'


class FakeOrder:
    COL_MAJOR = 'column'


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.input = d.load_input(HERE / 'candidate-full-v1/input/arrays.npz')
        cls.manifest = json.loads((HERE / 'candidate-full-v1/manifest.json').read_text())

    def fake_session(self, output, fail_read=None, fail_stop=False, fail_constructor=False):
        calls = []
        input_bits = self.input
        arrays = {}
        for name, (extent, kind) in d.SPEC.items():
            arrays[name] = np.arange(d.OWNERS * extent, dtype='u4').reshape(d.HEIGHT, d.WIDTH, extent)
        arrays['pilot_input_bits'] = input_bits.copy()
        arrays['pilot_status'][:, :, 6] = 2  # Readback completion must NOT imply acceptance.
        arrays['pilot_time'] |= np.uint32(0xcafe0000)

        class Runtime:
            def __init__(self, build, **kw):
                calls.append(('constructor', build, kw))
                if fail_constructor:
                    raise RuntimeError('injected constructor failure')
            def get_id(self, name):
                return name
            def load(self):
                calls.append(('load',))
            def run(self):
                calls.append(('run',))
            def memcpy_h2d(self, name, wire, *geo, **kw):
                calls.append(('h2d', name, geo, kw))
                assert name == 'pilot_input_bits' and geo == (0, 0, 50, 30, 4)
                assert kw == dict(streaming=False, data_type='32', order='column', nonblock=False)
                assert np.array_equal(wire, input_bits.ravel(order='F'))
            def launch(self, name, **kw):
                calls.append(('launch', name, kw))
                assert name == 'start' and kw == dict(nonblock=False)
            def memcpy_d2h(self, wire, name, *geo, **kw):
                calls.append(('d2h', name, geo, kw))
                extent, kind = d.SPEC[name]
                assert geo == (0, 0, 50, 30, extent)
                assert kw == dict(streaming=False, data_type='16' if kind == 'u2' else '32',
                                  order='column', nonblock=False)
                wire[:] = arrays[name].ravel(order='F')
                if name == fail_read:
                    raise RuntimeError('injected read failure')
            def stop(self):
                calls.append(('stop',))
                if fail_stop:
                    raise RuntimeError('injected stop failure')

        output.mkdir()
        with contextlib.redirect_stderr(io.StringIO()):
            result = d.run_session(Path('synthetic-build-not-native'), input_bits, output,
                                   dict(test_only=True), lambda: (Runtime, FakeDataType, FakeOrder))
        return result, calls, arrays

    def test_exact_session_wire_and_checker_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'
            result, calls, arrays = self.fake_session(output)
            self.assertEqual(result['status'], 'PASS_TERMINAL_READBACK_ONLY')
            self.assertFalse(result['full_solver_qualified'])
            self.assertFalse(result['device_timing_qualified'])
            self.assertEqual(result['terminal_reason_values'], [2])
            self.assertEqual([c[0] for c in calls], ['constructor', 'load', 'run', 'h2d', 'launch'] + ['d2h']*5 + ['stop'])
            self.assertEqual(calls[0][2], dict(suppress_simfab_trace=True, simfab_numthreads=5))
            self.assertEqual(result['counters'], dict(runtime_constructors_requested=1, load_calls=1,
                             run_calls=1, h2d_calls=1, start_launch_calls=1, d2h_calls=5, stop_calls=1))
            with np.load(output / 'capture.npz', allow_pickle=False) as capture:
                self.assertEqual(set(capture.files), set(d.SPEC))
                for name, (extent, kind) in d.SPEC.items():
                    expected = arrays[name].reshape(d.OWNERS, extent)
                    if kind == 'u2':
                        expected = (expected & 65535).astype('u2')
                    self.assertTrue(np.array_equal(capture[name], expected))
                    self.assertEqual(capture[name].dtype, np.dtype(kind))
            with np.load(output / 'raw/pilot_time.npz', allow_pickle=False) as raw:
                self.assertTrue(np.array_equal(raw['wire_u32'], arrays['pilot_time'].ravel(order='F')))
                self.assertTrue(np.all(raw['wire_u32'] >= 0xcafe0000))
            validator_spec = importlib.util.spec_from_file_location('validator', 'C:\\Users\\eyupa\\Documents\\ChatGPT\\SC Asia\\experiments\\resident_solver_v1\\validate_capture.py')
            validator = importlib.util.module_from_spec(validator_spec)
            validator_spec.loader.exec_module(validator)
            checked = validator.check_session(output / 'capture.json', d.identity((output / 'capture.npz').read_bytes()))
            self.assertTrue(checked['local_receipt_checks_passed'])

    def test_failed_transfer_is_preserved_and_stop_is_called(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'
            result, calls, _ = self.fake_session(output, fail_read='pilot_status')
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_PROBE_SESSION')
            self.assertFalse(result['readback_complete'])
            self.assertTrue(result['sdk_stop_returned'])
            self.assertEqual(result['counters']['d2h_calls'], 2)
            self.assertEqual(result['counters']['stop_calls'], 1)
            receipt = json.loads((output / 'capture.json').read_text())
            self.assertEqual([r['complete'] for r in receipt['records']], [True, False])
            self.assertTrue((output / 'raw/pilot_status.npz').is_file())

    def test_stop_failure_rejects(self):
        with tempfile.TemporaryDirectory() as folder:
            result, _, _ = self.fake_session(Path(folder) / 'output', fail_stop=True)
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_PROBE_SESSION')
            self.assertFalse(result['sdk_stop_returned'])
            self.assertEqual(result['counters']['stop_calls'], 1)

    def test_constructor_failure_does_not_claim_stop(self):
        with tempfile.TemporaryDirectory() as folder:
            result, _, _ = self.fake_session(Path(folder) / 'output', fail_constructor=True)
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_PROBE_SESSION')
            self.assertEqual(result['counters']['runtime_constructors_requested'], 1)
            self.assertEqual(result['counters']['stop_calls'], 0)
            self.assertFalse(result['readback_complete'])

    def test_loader_failure_is_serialized(self):
        with tempfile.TemporaryDirectory() as folder:
            def missing_sdk():
                raise ImportError('injected missing SDK')
            result = d.run_session(Path('unused'), self.input, Path(folder), dict(test_only=True), missing_sdk)
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_PROBE_SESSION')
            self.assertEqual(result['counters']['runtime_constructors_requested'], 0)
            self.assertTrue((Path(folder) / 'capture.json').is_file())

    def test_candidate_and_stub_rejection(self):
        d.check_candidate(self.manifest)
        selected = json.loads((HERE / 'candidate-selected-v1/manifest.json').read_text())
        with self.assertRaisesRegex(ValueError, 'stub candidate'):
            d.check_candidate(selected)
        for key, value in [('selected_owners', []), ('real_owner_count', 1499),
                           ('stub_count', 1), ('stub_grid_must_never_run', True)]:
            altered = dict(self.manifest, **{key: value})
            with self.assertRaises(ValueError):
                d.check_candidate(altered)
        path = HERE / 'candidate-selected-v1/manifest.json'
        with self.assertRaisesRegex(ValueError, 'stub candidate'):
            d.preflight(Path('missing'), path, d.file_identity(path)['sha256'], Path('missing'), '0'*64)

    def test_exact_build_receipt_binding_and_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            build = root / 'build'
            (build / 'bin').mkdir(parents=True)
            (build / 'out.json').write_text(json.dumps(dict(params={k:str(v) for k,v in d.PARAMS.items()})))
            for owner in range(d.OWNERS):
                (build / ('bin/out_%d_0.elf' % owner)).write_bytes(('SYNTHETIC_TEST_ONLY_%d' % owner).encode())
            manifest_path = HERE / 'candidate-full-v1/manifest.json'
            candidate_sha = d.file_identity(manifest_path)['sha256']
            files = {'build/' + p.relative_to(build).as_posix(): d.file_identity(p)
                     for p in build.rglob('*') if p.is_file()}
            receipt_path = root / 'receipt.json'
            receipt_path.write_text(json.dumps(dict(candidate_manifest_sha256=candidate_sha, files=files)))
            receipt_sha = d.file_identity(receipt_path)['sha256']
            result = d.preflight(build, manifest_path, candidate_sha, receipt_path, receipt_sha)
            self.assertTrue(result['compiled_build']['exact_inventory_verified'])
            self.assertTrue(result['compiled_build']['independent_elf_qualification_required'])
            with self.assertRaises(ValueError):
                d.preflight(build, manifest_path, candidate_sha, receipt_path, '0'*64)
            extra = build / 'extra'
            extra.write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError, 'inventory'):
                d.verify_build(build, dict(files=files))
            extra.unlink()
            (build / 'bin/out_0_0.elf').write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'hash/size'):
                d.verify_build(build, dict(files=files))
            with self.assertRaises(ValueError):
                d.safe_relative('build/../outside')

    def test_input_and_transport_reject_wrong_shapes(self):
        bad = self.input.copy()
        bad[0, 0, 2] = 0
        with self.assertRaises(ValueError):
            d.validate_input(bad)
        with self.assertRaises(ValueError):
            d.to_wire(self.input.reshape(1500, 4))
        with self.assertRaises(ValueError):
            d.from_wire(np.zeros(10, dtype='u4'), 6, 'u2')


if __name__ == '__main__':
    unittest.main(verbosity=2)
