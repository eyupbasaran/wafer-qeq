"""Bounded offline synthetic protocol/control tests. No SDK import or H product."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np

import derive
import driver as d


HERE = Path(__file__).resolve().parent


class Kind:
    MEMCPY_16BIT = '16'
    MEMCPY_32BIT = '32'


class Order:
    COL_MAJOR = 'COL_MAJOR'


class FakeRuntime:
    arrays = None
    operator = None
    fault = None
    instances = []

    def __init__(self, build, suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.mem = {name: self.arrays['input_' + name].astype('u4' if kind == 'u2' else kind).copy()
                    for name, (_, kind) in self.operator.MATRIX.items()}
        self.launches = []
        self.transfers = []
        self.stopped = False
        self.after_launch = False
        self.instances.append(self)

    def load(self):
        pass

    def run(self):
        pass

    def stop(self):
        self.stopped = True
        if self.fault == 'stop':
            raise RuntimeError('synthetic stop failure')

    def get_id(self, name):
        return name

    def memcpy_h2d(self, name, wire, x, y, w, h, n, **kw):
        assert name not in self.operator.MATRIX
        assert (x, y, w, h) == (0, 0, 40, 25)
        assert kw['order'] == Order.COL_MAJOR and not kw['nonblock'] and not kw['streaming']
        self.mem[name] = self.operator.from_wire(wire, n)
        self.transfers.append(('h2d', name, n))

    def memcpy_d2h(self, wire, name, x, y, w, h, n, **kw):
        assert (x, y, w, h) == (0, 0, 40, 25)
        if self.fault == 'readback' and self.after_launch and name == 'y_local_buf':
            raise RuntimeError('synthetic incomplete D2H')
        wire[:] = self.mem[name][..., :n].ravel(order='F')
        self.transfers.append(('d2h', name, n))

    def launch(self, name, nonblock):
        assert name == 'start' and nonblock is False
        assert not self.launches
        self.launches.append(self.mem['run_config'][0, 0].tolist())
        p = self.operator._protocol
        snapshot = {key: np.zeros((25, 40, extent), dtype=kind) for key, (extent, kind) in p.SPEC.items()}
        snapshot.update(p.expected_fields(self.arrays['global_rhs_bits'], self.arrays['input_local_nnz'], 1))
        # Synthetic zeros test only the data plumbing; no H product or oracle.
        snapshot['output_bits'] = np.zeros((25, 40, 3), dtype='u4')
        snapshot['y_local_buf'] = snapshot['output_bits'].copy().view('f4')
        snapshot['time_words'][24, 39] = [10, 0, 0, 20, 0, 0]
        if self.fault == 'protocol':
            snapshot['native_status'][0, 0, 0] = 99
        self.mem.update(snapshot)
        self.after_launch = True


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.op = d.load_operator()
        cls.matrix = {'input_' + name: np.zeros((25, 40, extent), dtype=kind)
                      for name, (extent, kind) in cls.op.MATRIX.items()}
        cls.q = np.linspace(-0.25, 0.25, 3000, dtype='f4').view('u4')

    def setUp(self):
        FakeRuntime.instances = []
        FakeRuntime.fault = None
        FakeRuntime.operator = self.op

    def temp(self):
        return tempfile.TemporaryDirectory(prefix='offline-test-', dir=HERE)

    def fixture(self, root):
        root.mkdir()
        arrays = {'q' + str(step): (self.q.copy() if step == 55 else np.full(3000, np.float32(step)).view('u4'))
                  for step in d.UPDATES}
        with (root / 'native-inputs.npz').open('xb') as stream:
            np.savez_compressed(stream, **arrays)
        meta = {'schema': 'qeq-parallel-checkpoint-screen-native-input-v1',
                'status': 'PASS_PINNED_CHECKPOINT_INPUTS_ONLY', 'coordinate_order': 'permuted',
                'checkpoints': [48, 54, 55], 'geometry': {'width': 40, 'height': 25, 'n': 3000},
                'numerical_outputs_in_archive': False, 'source_h32_sha256': d.H32_SHA,
                'permutation_sha256': d.PERMUTATION_SHA, 'source_cpu_vectors_sha256': d.CPU_VECTORS_SHA,
                'compiled_matrix_archive_sha256': d.MATRIX_ARCHIVE_SHA,
                'input_archive': {'path': 'native-inputs.npz', 'bytes': (root / 'native-inputs.npz').stat().st_size,
                                  'sha256': d.sha(root / 'native-inputs.npz')},
                'vector_bits_sha256': {key: hashlib.sha256(value.tobytes()).hexdigest() for key, value in arrays.items()}}
        d.write(root / 'native-manifest.json', meta)
        return meta, d.sha(root / 'native-manifest.json')

    def session(self, root, fault=None, update=55):
        FakeRuntime.fault = fault
        fixture = root / 'fixture'
        _, fixture_sha = self.fixture(fixture)
        arrays = {**self.matrix, 'global_rhs_bits': self.q.copy()}
        FakeRuntime.arrays = arrays
        binding = {'receipt_sha256': d.COMPILE_RECEIPT_SHA, 'authenticated_original_files': 1}
        with mock.patch.object(d, 'load_operator', return_value=self.op), \
             mock.patch.object(self.op, 'load_fixture', return_value=dict(arrays)), \
             mock.patch.object(d, 'verify_build', return_value=binding), \
             contextlib.redirect_stderr(io.StringIO()):
            result = d.run_case(root / 'build', root / 'matrix', fixture, fixture_sha,
                                root / 'receipt.json', update, root / 'output',
                                lambda: (FakeRuntime, Kind, Order))
        return result, root / 'output'

    def test_exact_reversible_derivation(self):
        outputs, meta = derive.derive()
        for name, raw in outputs.items():
            self.assertEqual(raw, (HERE / name).read_bytes())
            for before, after in reversed(meta['edits'][name]):
                self.assertEqual(raw.count(after.encode()), 1)
                raw = raw.replace(after.encode(), before.encode())
            original = 'driver.py' if name == 'operator_driver.py' else name
            self.assertEqual(hashlib.sha256(raw).hexdigest(), derive.PINS[original])

    def test_unmatched_derivation_anchor_rejected(self):
        with self.assertRaises(ValueError):
            derive.replace_exact(b'aa', [(b'a', b'b')])

    def test_one_session_one_ordinary_start_no_matrix_upload(self):
        with self.temp() as temp:
            result, output = self.session(Path(temp))
            self.assertEqual(result['status'], d.STATUS)
            self.assertEqual(len(FakeRuntime.instances), 1)
            runner = FakeRuntime.instances[0]
            self.assertEqual(runner.launches, [[1, 0]])
            self.assertTrue(runner.stopped)
            self.assertTrue(all(name not in self.op.MATRIX for kind, name, _ in runner.transfers if kind == 'h2d'))
            self.assertEqual(runner.mem['row_input_bits'].reshape(-1).tobytes(), self.q.tobytes())
            cap = json.loads((output / 'capture.json').read_text())
            self.assertEqual(len(cap['records']), 3)
            self.assertEqual(cap['matrix_h2d_operations'], 0)
            self.assertEqual(cap['kahan_entrypoint_calls'], 0)

    def test_accuracy_only_output_subset_contract(self):
        with self.temp() as temp:
            result, output = self.session(Path(temp))
            with np.load(output / 'outputs.npz', allow_pickle=False) as arrays:
                self.assertEqual(set(arrays.files), {'checkpoint_updates', 'hq_permuted'})
                self.assertEqual(arrays['checkpoint_updates'].tolist(), [55])
                self.assertEqual(arrays['checkpoint_updates'].dtype, np.dtype('<i4'))
                self.assertEqual(arrays['hq_permuted'].shape, (1, 3000))
                self.assertEqual(arrays['hq_permuted'].dtype, np.dtype('<f4'))
            execution = json.loads((output / 'execution-manifest.json').read_text())
            self.assertEqual(execution['coordinate_order'], 'permuted')
            self.assertFalse(execution['native_execution_proven'])
            self.assertFalse(execution['performance_claim'])
            self.assertFalse(execution['current_50x30_qualified'])
            self.assertTrue(execution['numerical_audit_required'])
            self.assertEqual(execution['output_npz_sha256'], d.sha(output / 'outputs.npz'))

    def test_protocol_failure_never_retries_or_exports_numeric_candidate(self):
        with self.temp() as temp:
            result, output = self.session(Path(temp), fault='protocol')
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_SCREEN_SESSION')
            self.assertEqual(FakeRuntime.instances[0].launches, [[1, 0]])
            self.assertTrue(FakeRuntime.instances[0].stopped)
            self.assertFalse((output / 'outputs.npz').exists())
            self.assertTrue((output / 'raw/call-1.npz').exists())

    def test_partial_readback_preserved_without_retry(self):
        with self.temp() as temp:
            result, output = self.session(Path(temp), fault='readback')
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_SCREEN_SESSION')
            cap = json.loads((output / 'capture.json').read_text())
            self.assertTrue(any(not record['complete'] for record in cap['records']))
            self.assertTrue(FakeRuntime.instances[0].stopped)
            self.assertFalse((output / 'outputs.npz').exists())
            self.assertEqual(FakeRuntime.instances[0].launches, [[1, 0]])

    def test_stop_failure_preserved_without_success_export(self):
        with self.temp() as temp:
            result, output = self.session(Path(temp), fault='stop')
            self.assertEqual(result['status'], 'FAIL_CHECKPOINT_SCREEN_SESSION')
            self.assertFalse((output / 'execution-manifest.json').exists())
            self.assertFalse((output / 'outputs.npz').exists())
            self.assertEqual(len(FakeRuntime.instances), 1)

    def test_fixture_exact_and_arbitrary_non_chi_words(self):
        with self.temp() as temp:
            root = Path(temp) / 'fixture'
            _, pin = self.fixture(root)
            actual, _ = d.load_checkpoint(root, pin, 55)
            self.assertEqual(actual.tobytes(), self.q.tobytes())

    def test_actual_frozen_checkpoint_fixture_matches_selected_q55(self):
        root = HERE.parent / 'numerics/fixture-v1'
        pin = '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'
        words, meta = d.load_checkpoint(root, pin, 55)
        self.assertEqual(hashlib.sha256(words.tobytes()).hexdigest(),
                         '91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa')
        self.assertFalse(meta['numerical_outputs_in_archive'])

    def test_actual_reusable_build_receipt_and_matrix_fixture(self):
        base = derive.PARENT.parent
        result = d.verify_build(base / 'permutation-compile-v1/retrieved/build',
                                base / 'permutation-compile-v1/retrieved/retrieval-manifest.json')
        self.assertEqual(result['receipt_sha256'], d.COMPILE_RECEIPT_SHA)
        self.assertGreater(result['authenticated_original_files'], 1000)
        arrays = self.op.load_fixture(base / 'partition_candidate_v1/input-v1')
        self.assertEqual(arrays['global_rhs_bits'].shape, (3000, 2))

    def test_fixture_changed_manifest_fails_before_sdk(self):
        with self.temp() as temp:
            root = Path(temp) / 'fixture'
            _, pin = self.fixture(root)
            with self.assertRaises(ValueError):
                d.load_checkpoint(root, '0' * 64, 55)
            self.assertEqual(FakeRuntime.instances, [])

    def test_unsupported_checkpoint_rejected(self):
        with self.assertRaises(ValueError):
            d.load_checkpoint(Path('absent'), '0' * 64, 56)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"x":1,"x":2}', object_pairs_hook=d.closed_pairs)

    def test_source_disallows_repeated_start_and_full_solver(self):
        self.assertEqual(self.op.SEQUENCE, ((0, 'checkpoint_q'),))
        with self.assertRaises(ValueError):
            self.op._protocol.expected_fields(self.q, self.matrix['input_local_nnz'], 2)

    def test_compiled_receipt_members_exact_and_originals_preserved(self):
        with self.temp() as temp:
            root = Path(temp)
            build = root / 'build'
            build.mkdir()
            (build / 'test.elf').write_bytes(b'fake compiled bytes')
            record = {'files': {'build/test.elf': {'bytes': 19, 'sha256': d.sha(build / 'test.elf')}}}
            receipt = root / 'receipt.json'
            d.write(receipt, record)
            with mock.patch.object(d, 'COMPILE_RECEIPT_SHA', d.sha(receipt)):
                self.assertEqual(d.verify_build(build, receipt)['authenticated_original_files'], 1)
                (build / 'added.dat').write_bytes(b'new auxiliary')
                with self.assertRaises(ValueError):
                    d.verify_build(build, receipt)
                d.verify_build(build, receipt, closed=False)
                (build / 'test.elf').write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    d.verify_build(build, receipt, closed=False)

    def test_unsafe_compile_receipt_path_rejected(self):
        with self.temp() as temp:
            root = Path(temp)
            build = root / 'build'
            build.mkdir()
            receipt = root / 'receipt.json'
            d.write(receipt, {'files': {'build/../outside': {'bytes': 1, 'sha256': '0' * 64}}})
            with mock.patch.object(d, 'COMPILE_RECEIPT_SHA', d.sha(receipt)):
                with self.assertRaises(ValueError):
                    d.verify_build(build, receipt)

    def test_all_python_sources_syntax_only(self):
        for name in ('derive.py', 'driver.py', 'operator_driver.py', 'protocol_validation.py'):
            compile((HERE / name).read_bytes(), name, 'exec')


if __name__ == '__main__':
    unittest.main()
