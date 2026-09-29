"""Fake-backend tests exercise orchestration, not SDK or simulator correctness."""
import copy
import unittest

import numpy as np

from inputs import N, MATRIX_NAMES, encode_output, load_inputs
from native_harness import CALLS, run_protocol


class FakeBackend:
    """Explicit test double: historical products stand in for device results."""
    def __init__(self, bundle, failure=None):
        self.bundle, self.failure = bundle, failure
        self.mem, self.events = {}, []
        self.count = 0

    def upload(self, name, wire):
        self.events.append(('upload', name))
        self.mem[name] = wire.copy()

    def download(self, name, template):
        self.events.append(('download', name))
        result = self.mem[name].copy()
        if self.failure == 'input_echo' and name == 'x_tx_buf' and self.count == 0:
            result.view(np.uint32)[0] ^= 1
        if self.failure == 'matrix_echo' and name == 'mat_vals_buf' and self.count == 1:
            result.view(np.uint32)[0] ^= 1
        if result.dtype == np.uint32:
            result |= np.uint32(0xBEEF0000)  # Undefined upper word must not affect 16bit echo.
        return result

    def launch(self, name):
        self.events.append(('launch', name))
        if name == 'f_enable_tsc': return
        if self.failure == 'launch': raise RuntimeError('test-double launch failed')
        label, rhs = CALLS[self.count]
        self.mem['y_local_buf'] = encode_output(self.bundle['historical_arrays'][label + '_parent_ap'][:, rhs])
        self.count += 1
        if self.failure == 'nan': self.mem['y_local_buf'][0] = np.nan


class HarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bundle = load_inputs()

    def setup_run(self, failure=None):
        backend = FakeBackend(self.bundle, failure)
        captured, validations = {}, []
        def capture(name, arrays):
            self.assertNotIn(name, captured)
            captured[name] = copy.deepcopy(arrays)
        def validate(label, output):
            expected = self.bundle['historical_arrays'][label + '_parent_ap']
            self.assertEqual(output.tobytes(), expected.tobytes())
            validations.append(label)
            return {'accepted': True, 'scope': 'test-double historical exact comparison only'}
        return backend, captured, validations, capture, validate

    def test_eight_calls_four_pairs_one_clear_no_timing_reads(self):
        b, raw, validations, save, validate = self.setup_run()
        result = run_protocol(b, self.bundle, validate, save)
        self.assertEqual(b.count, 8)
        self.assertEqual(len(raw), 17)
        self.assertEqual(validations, ['event_001', 'event_023', 'event_046', 'event_001'])
        self.assertEqual(result['first_pair_repeat_bitwise_equal_by_rhs'], [True, True])
        self.assertIsNone(result['performance_result'])
        self.assertEqual([n for op,n in b.events if op == 'launch'], ['f_enable_tsc'] + ['f_spmv'] * 8)
        self.assertEqual(sum(op == 'upload' and n == 'y_local_buf' for op,n in b.events), 1)
        for name in MATRIX_NAMES:
            self.assertEqual(sum(op == 'upload' and n == name for op,n in b.events), 1)

    def test_input_failure_saved_before_reject_no_launch(self):
        b, raw, _, save, validate = self.setup_run('input_echo')
        with self.assertRaisesRegex(ValueError, 'Echo value'): run_protocol(b, self.bundle, validate, save)
        self.assertIn('call-00-input', raw)
        self.assertEqual(b.count, 0)

    def test_postcall_mutation_saved_then_stops(self):
        b, raw, _, save, validate = self.setup_run('matrix_echo')
        with self.assertRaisesRegex(ValueError, 'Echo value'): run_protocol(b, self.bundle, validate, save)
        self.assertIn('call-00-output', raw)
        self.assertEqual(b.count, 1)

    def test_nonfinite_output_saved_then_stops(self):
        b, raw, _, save, validate = self.setup_run('nan')
        with self.assertRaisesRegex(ValueError, 'Nonfinite native'): run_protocol(b, self.bundle, validate, save)
        self.assertTrue(np.isnan(raw['call-00-output']['y_wire'][0]))
        self.assertEqual(b.count, 1)

    def test_launch_exception_has_no_retry(self):
        b, raw, _, save, validate = self.setup_run('launch')
        with self.assertRaisesRegex(RuntimeError, 'launch failed'): run_protocol(b, self.bundle, validate, save)
        self.assertEqual(sum(event == ('launch', 'f_spmv') for event in b.events), 1)
        self.assertNotIn('call-00-output', raw)

    def test_bad_numerical_pair_stops(self):
        b, raw, _, save, _ = self.setup_run()
        with self.assertRaisesRegex(ValueError, 'Numerical validator'):
            run_protocol(b, self.bundle, lambda label,y: {'accepted': False}, save)
        self.assertEqual(b.count, 2)
        self.assertIn('call-01-output', raw)

    def test_capture_failure_propagates_before_spmv(self):
        b, _, _, _, validate = self.setup_run()
        def reject(name, arrays): raise OSError('test-double disk failure')
        with self.assertRaisesRegex(OSError, 'disk failure'):
            run_protocol(b, self.bundle, validate, reject)
        self.assertEqual(b.count, 0)

    def test_validator_exception_not_swallowed(self):
        b, raw, _, save, _ = self.setup_run()
        def reject(label, y): raise ValueError('numerical fail')
        with self.assertRaisesRegex(ValueError, 'numerical fail'):
            run_protocol(b, self.bundle, reject, save)
        self.assertEqual(b.count, 2)

    def test_download_destination_cannot_mutate_expected_matrix(self):
        bundle = copy.deepcopy(self.bundle)
        b = FakeBackend(bundle)
        download = b.download
        def corrupt(name, template):
            result = download(name, template)
            if name == 'mat_vals_buf': result.view(np.uint32)[0] ^= 1
            template[:] = result
            return template
        b.download = corrupt
        with self.assertRaisesRegex(ValueError, 'Echo value'):
            run_protocol(b, bundle, lambda label,y: {'accepted': True}, lambda name,raw: None)
        self.assertEqual(bundle['matrix']['mat_vals_buf'].tobytes(),
                         self.bundle['matrix']['mat_vals_buf'].tobytes())
        self.assertEqual(b.count, 0)

    def test_sink_mutation_cannot_repair_bad_raw(self):
        b, _, _, _, validate = self.setup_run('input_echo')
        def mutate(name, arrays):
            if name == 'call-00-input': arrays['x_wire'].view(np.uint32)[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'Echo value'):
            run_protocol(b, self.bundle, validate, mutate)
        self.assertEqual(b.count, 0)


if __name__ == '__main__': unittest.main()
