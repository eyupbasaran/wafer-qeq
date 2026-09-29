"""Fake-SDK protocol tests only. No SDK import or device computation."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('resident_pilot_driver_under_test', HERE / 'pilot_driver_t2.py')
driver = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(driver)
INPUT = driver.load_input(HERE.parent / 'clock_fix_v1/candidate-full-v1/input/arrays.npz')


class Types:
    MEMCPY_16BIT = '16bit'
    MEMCPY_32BIT = '32bit'


class Order:
    COL_MAJOR = 'column-major'


class Fake:
    def __init__(self, failure=None, reason=3):
        self.failure, self.reason, self.calls = failure, reason, []
        self.outputs = {}
        for name, (extent, kind) in driver.SPEC.items():
            a = np.arange(1500 * extent, dtype='u4').reshape(1500, extent)
            self.outputs[name] = (a % 65536).astype('u2') if kind == 'u2' else a
        self.outputs['pilot_input_bits'] = INPUT.reshape(1500, 4).copy()
        self.outputs['pilot_status'][:, 6] = reason

    def hit(self, op, name=None):
        self.calls.append((op, name))
        if self.failure == (op, name):
            raise RuntimeError('Injected ' + op + '/' + str(name))

    def constructor(self, build, **kwargs):
        self.hit('constructor')
        assert kwargs == {'suppress_simfab_trace': True, 'simfab_numthreads': 2}
        return self

    def loader(self):
        return self.constructor, Types, Order

    def load(self): self.hit('load')
    def run(self): self.hit('run')
    def stop(self): self.hit('stop')
    def get_id(self, name): return name

    def launch(self, symbol, **kwargs):
        self.hit('launch', symbol)
        assert kwargs == {'nonblock': False}

    def memcpy_h2d(self, name, wire, x, y, width, height, extent, **kwargs):
        self.hit('h2d', name)
        assert name == 'pilot_input_bits' and (x, y, width, height, extent) == (0, 0, 50, 30, 4)
        assert kwargs == dict(streaming=False, data_type=Types.MEMCPY_32BIT, order=Order.COL_MAJOR, nonblock=False)
        np.testing.assert_array_equal(wire, INPUT.ravel(order='F'))

    def memcpy_d2h(self, wire, name, x, y, width, height, extent, **kwargs):
        expect_extent, kind = driver.SPEC[name]
        assert (x, y, width, height, extent) == (0, 0, 50, 30, expect_extent)
        assert kwargs == dict(streaming=False, data_type=Types.MEMCPY_16BIT if kind == 'u2' else Types.MEMCPY_32BIT,
                              order=Order.COL_MAJOR, nonblock=False)
        intended = self.outputs[name].reshape(30, 50, extent).astype('u4').ravel(order='F')
        if kind == 'u2': intended |= np.uint32(0xface0000)
        wire[:3] = intended[:3]
        self.hit('d2h', name)
        wire[:] = intended


class DriverTests(unittest.TestCase):
    def run_fake(self, fake, output):
        with contextlib.redirect_stderr(io.StringIO()):
            return driver.run_session(Path('fake-never-compiled-build'), INPUT, output, fake.loader)

    def test_all_owners_wire_roundtrip(self):
        a = np.arange(6000, dtype='u4').reshape(30, 50, 4)
        actual = driver.from_wire(driver.to_wire(a), 4, 'u4')
        np.testing.assert_array_equal(actual, a.reshape(1500, 4))

    def test_frozen_input_only(self):
        self.assertEqual(INPUT.shape, (30, 50, 4))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'bad.npz'
            path.write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError, 'frozen'):
                driver.load_input(path)

    def test_one_launch_and_terminal_only_seven_readbacks_even_error_reason(self):
        fake = Fake(reason=3)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = self.run_fake(fake, root)
            self.assertEqual(result['status'], 'PASS_TERMINAL_READBACK_ONLY')
            self.assertEqual(result['terminal_reason_values'], [3])
            self.assertFalse(result['numerical_correctness_proven'])
            self.assertFalse(result['full_solver_qualified'])
            self.assertEqual(fake.calls[:5], [('constructor', None), ('load', None), ('run', None),
                                             ('h2d', 'pilot_input_bits'), ('launch', 'start')])
            self.assertEqual(fake.calls[5:-1], [('d2h', name) for name in driver.SPEC])
            self.assertEqual(fake.calls[-1], ('stop', None))
            self.assertEqual(result['counters'], dict(runtime_constructors_requested=1, load_calls=1,
                run_calls=1, h2d_calls=1, start_launch_calls=1, d2h_calls=7, stop_calls=1))
            with np.load(root / 'capture.npz', allow_pickle=False) as archive:
                self.assertEqual(archive.files, list(driver.SPEC))
                for name in archive.files:
                    np.testing.assert_array_equal(archive[name], fake.outputs[name])

    def test_u16_low_word_decode_and_full_wire_preserved(self):
        fake = Fake()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.run_fake(fake, root)
            with np.load(root / 'raw/pilot_time.npz', allow_pickle=False) as archive:
                self.assertEqual(archive['values'].dtype, np.dtype('u2'))
                self.assertTrue(np.all((archive['wire_u32'] >> 16) == 0xface))
                np.testing.assert_array_equal(archive['values'], fake.outputs['pilot_time'])

    def test_failed_transfer_retains_partial_wire_and_does_not_retry(self):
        fake = Fake(failure=('d2h', 'pilot_sums'))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = self.run_fake(fake, root)
            self.assertEqual(result['status'], 'FAIL_RESIDENT_PILOT_SESSION')
            self.assertFalse(result['readback_complete'])
            self.assertEqual(fake.calls.count(('d2h', 'pilot_sums')), 1)
            self.assertEqual(fake.calls[-1], ('stop', None))
            meta = json.loads((root / 'capture.json').read_text())
            self.assertFalse(meta['records'][-1]['complete'])
            with np.load(root / 'raw/pilot_sums.npz', allow_pickle=False) as archive:
                self.assertTrue(np.all(archive['wire_u32'][3:] == driver.WIRE_POISON))

    def test_launch_failure_stops_and_captures_no_guessed_terminal(self):
        fake = Fake(failure=('launch', 'start'))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = self.run_fake(fake, root)
            self.assertEqual(result['counters']['d2h_calls'], 0)
            self.assertEqual(result['counters']['stop_calls'], 1)
            with np.load(root / 'capture.npz', allow_pickle=False) as archive:
                self.assertEqual(archive.files, [])

    def test_stop_failure_preserves_full_capture_and_fails_session(self):
        fake = Fake(failure=('stop', None))
        with tempfile.TemporaryDirectory() as d:
            result = self.run_fake(fake, Path(d))
            self.assertTrue(result['readback_complete'])
            self.assertFalse(result['sdk_stop_returned'])
            self.assertEqual(result['status'], 'FAIL_RESIDENT_PILOT_SESSION')
            self.assertEqual(fake.calls.count(('stop', None)), 1)

    def test_constructor_failure_never_runs_or_stops_missing_session(self):
        fake = Fake(failure=('constructor', None))
        with tempfile.TemporaryDirectory() as d:
            result = self.run_fake(fake, Path(d))
            self.assertEqual(fake.calls, [('constructor', None)])
            self.assertEqual(result['counters']['stop_calls'], 0)

    def test_input_echo_failure_after_all_seven_reads_preserves_evidence(self):
        fake = Fake()
        fake.outputs['pilot_input_bits'][0, 0] ^= 1
        with tempfile.TemporaryDirectory() as d:
            result = self.run_fake(fake, Path(d))
            self.assertEqual(result['counters']['d2h_calls'], 7)
            self.assertFalse(result['input_terminal_echo_exact'])
            self.assertEqual(result['status'], 'FAIL_RESIDENT_PILOT_SESSION')

    def test_nonempty_output_rejected_before_any_sdk_call(self):
        fake = Fake()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'preserved.txt').write_text('preserve')
            with self.assertRaisesRegex(ValueError, 'fresh'):
                self.run_fake(fake, root)
            self.assertEqual(fake.calls, [])
            self.assertEqual((root / 'preserved.txt').read_text(), 'preserve')


if __name__ == '__main__':
    unittest.main(verbosity=2)
