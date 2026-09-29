"""Injected SDK tests only: no compiler, SDK import, simulator or device run."""
import ast
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np

import sdk_adapter as a


class DataType:
    MEMCPY_32BIT = 'test-only-32bit'
    MEMCPY_16BIT = 'test-only-16bit'


class Order:
    COL_MAJOR = 'test-only-col-major'


class FakeRuntime:
    def __init__(self, events, failure=None):
        self.events, self.failure, self.memory = events, failure, {}
        self.calls = 0
        self.output_callback = None

    def event(self, name, *args):
        self.events.append((name,) + args)
        if self.failure == name:
            raise RuntimeError('test-only ' + name + ' failure')

    def load(self): self.event('load')
    def run(self): self.event('run')
    def stop(self): self.event('stop')

    def get_id(self, name):
        self.event('get_id', name)
        return 'test-id:' + name

    def memcpy_h2d(self, symbol, source, *region, **kwargs):
        self.event('h2d', symbol, region, kwargs)
        assert source.flags.c_contiguous
        self.memory[symbol] = source.copy()
        if self.failure == 'mutate_h2d':
            source.view(np.uint32)[0] ^= np.uint32(1)

    def memcpy_d2h(self, target, symbol, *region, **kwargs):
        self.event('d2h', symbol, region, kwargs)
        if self.failure == 'noop_d2h': return
        target[:] = self.memory[symbol]
        if target.dtype == np.uint32:
            target |= np.uint32(0xBEEF0000)
        if self.failure == 'mutate_x_echo' and symbol == 'test-id:x_tx_buf':
            target.view(np.uint32)[0] ^= np.uint32(1)
        if self.failure == 'mutate_matrix_after' and self.calls and symbol == 'test-id:mat_vals_buf':
            target.view(np.uint32)[0] ^= np.uint32(1)

    def launch(self, name, *args, **kwargs):
        self.event('launch', name, args, kwargs)
        if name == 'f_spmv':
            if self.failure == 'spmv': raise RuntimeError('test-only spmv failure')
            if self.output_callback:
                self.memory['test-id:y_local_buf'] = self.output_callback(self.calls).copy()
            self.calls += 1


class AdapterTests(unittest.TestCase):
    def setup_runtime(self, failure=None):
        events = []
        runtime = FakeRuntime(events, failure)
        def preflight():
            events.append(('preflight',))
            return True
        def loader():
            events.append(('sdk_loader',))
            def factory(*args, **kwargs):
                events.append(('factory', args, kwargs))
                if failure == 'factory': raise RuntimeError('test-only factory failure')
                return runtime
            return factory, DataType, Order
        return events, runtime, preflight, loader

    def session(self, preflight, loader):
        return a.simulator_session(Path('test-only-compiled'), preflight=preflight, sdk_loader=loader)

    def test_closed_preflight_never_loads_sdk(self):
        for value in (False, None, 1, {'passed': True}, np.bool_(True)):
            events, runtime, _, loader = self.setup_runtime()
            with self.assertRaisesRegex(ValueError, 'preflight'):
                with self.session(lambda: value, loader): pass
            self.assertEqual(events, [])
        events, runtime, _, loader = self.setup_runtime()
        def failed(): raise RuntimeError('test-only preflight')
        with self.assertRaisesRegex(RuntimeError, 'preflight'):
            with self.session(failed, loader): pass
        self.assertEqual(events, [])

    def test_one_runtime_no_endpoint_and_one_load_run_stop(self):
        events, runtime, preflight, loader = self.setup_runtime()
        with self.session(preflight, loader) as backend:
            backend.launch('f_enable_tsc')
        self.assertEqual(events[:5], [('preflight',), ('sdk_loader',),
                         ('factory', ('test-only-compiled',), {}), ('load',), ('run',)])
        self.assertEqual([e[1] for e in events if e[0] == 'get_id'], list(a.ARRAYS))
        self.assertEqual(events[-2:], [('launch', 'f_enable_tsc', (), {'nonblock': False}), ('stop',)])
        for kind in ('factory', 'load', 'run', 'stop'):
            self.assertEqual(sum(e[0] == kind for e in events), 1)
        with self.assertRaisesRegex(ValueError, 'closed'):
            backend.launch('f_spmv')

    def test_all_transfer_shapes_dtypes_flags_and_raw_bits(self):
        events, runtime, preflight, loader = self.setup_runtime()
        with self.session(preflight, loader) as backend:
            for name, (extent, dtype) in a.ARRAYS.items():
                wire = np.arange(a.WIDTH*a.HEIGHT*extent, dtype=dtype)
                original = wire.copy()
                backend.upload(name, wire)
                raw = backend.download(name, wire)
                expected_type = DataType.MEMCPY_32BIT if dtype == np.float32 else DataType.MEMCPY_16BIT
                flags = dict(streaming=False, data_type=expected_type, order=Order.COL_MAJOR, nonblock=False)
                self.assertEqual(events[-2:], [('h2d', 'test-id:'+name, (0,0,15,7,extent), flags),
                                              ('d2h', 'test-id:'+name, (0,0,15,7,extent), flags)])
                self.assertEqual(wire.tobytes(), original.tobytes())
                self.assertFalse(np.shares_memory(raw, wire))
                if dtype == np.uint32:
                    self.assertTrue(np.all(raw >> 16 == 0xBEEF))
                    self.assertEqual((raw & 65535).tobytes(), wire.tobytes())
                else:
                    self.assertEqual(raw.tobytes(), wire.tobytes())

    def test_bad_array_names_dtypes_lengths_and_upper_bits_rejected(self):
        events, runtime, preflight, loader = self.setup_runtime()
        with self.session(preflight, loader) as backend:
            before = len(events)
            for name in ('time_buf_u16', 'time_ref_u16', 'missing', 'f_spmv'):
                for operation in (backend.upload, backend.download):
                    with self.assertRaises(ValueError): operation(name, np.zeros(105, np.float32))
            for wire in (np.zeros(104, np.float32), np.zeros((7,15), np.float32),
                         np.zeros(105, np.float64), [0.]*105):
                for operation in (backend.upload, backend.download):
                    with self.assertRaises(ValueError): operation('x_tx_buf', wire)
            with self.assertRaises(ValueError): backend.upload('local_nnz', np.full(105, 65536, np.uint32))
            with self.assertRaises(ValueError): backend.upload('local_nnz', np.zeros(105, np.uint16))
            self.assertEqual(len(events), before)

    def test_timing_rpcs_and_argument_expansion_rejected(self):
        events, runtime, preflight, loader = self.setup_runtime()
        with self.session(preflight, loader) as backend:
            before = len(events)
            for name in ('f_sync', 'f_tic', 'f_toc', 'f_memcpy_timestamps', 'f_reference_timestamps', 'stop'):
                with self.assertRaises(ValueError): backend.launch(name)
            with self.assertRaises(TypeError): backend.launch('f_spmv', 1)
            self.assertEqual(len(events), before)

    def test_upload_isolates_aliases_and_malicious_binding_mutation(self):
        events, runtime, preflight, loader = self.setup_runtime('mutate_h2d')
        wire = np.arange(210, dtype=np.float32)[::2]
        before = wire.copy()
        with self.session(preflight, loader) as backend:
            backend.upload('x_tx_buf', wire)
        self.assertEqual(wire.tobytes(), before.tobytes())
        self.assertEqual(runtime.memory['test-id:x_tx_buf'].tobytes(), before.tobytes())

    def test_download_never_prefills_expected_values(self):
        events, runtime, preflight, loader = self.setup_runtime('noop_d2h')
        with self.session(preflight, loader) as backend:
            floats = backend.download('y_local_buf', np.zeros(105, np.float32))
            words = backend.download('local_nnz', np.zeros(105, np.uint32))
        self.assertTrue(np.isnan(floats).all())
        self.assertTrue(np.all(words == 0xFFFFFFFF))

    def test_factory_failure_is_not_retried_and_has_no_stop(self):
        events, runtime, preflight, loader = self.setup_runtime('factory')
        with self.assertRaisesRegex(RuntimeError, 'factory'):
            with self.session(preflight, loader): pass
        self.assertEqual([e[0] for e in events], ['preflight', 'sdk_loader', 'factory'])

    def test_load_run_symbol_and_transfer_failure_stop_once(self):
        for failure in ('load', 'run', 'get_id', 'h2d', 'd2h'):
            events, runtime, preflight, loader = self.setup_runtime(failure)
            with self.assertRaisesRegex(RuntimeError, failure):
                with self.session(preflight, loader) as backend:
                    backend.upload('x_tx_buf', np.zeros(105, np.float32))
                    backend.download('x_tx_buf', np.zeros(105, np.float32))
            self.assertEqual(sum(e[0] == failure for e in events), 1)
            self.assertEqual(events[-1], ('stop',))
            self.assertEqual(sum(e[0] == 'stop' for e in events), 1)

    def test_protocol_error_and_interrupt_stop_once(self):
        for error in (ValueError('test-only validation'), KeyboardInterrupt('test-only interruption')):
            events, runtime, preflight, loader = self.setup_runtime()
            with self.assertRaises(type(error)) as caught:
                with self.session(preflight, loader): raise error
            self.assertIs(caught.exception, error)
            self.assertEqual(events[-1], ('stop',))
            self.assertEqual(sum(e[0] == 'stop' for e in events), 1)

    def test_stop_failure_not_retried_and_double_error_retained(self):
        for body_fails in (False, True):
            events, runtime, preflight, loader = self.setup_runtime('stop')
            primary = ValueError('test-only numerical rejection')
            expected = a.SessionCleanupError if body_fails else RuntimeError
            with self.assertRaises(expected) as caught:
                with self.session(preflight, loader):
                    if body_fails: raise primary
            self.assertEqual(sum(e[0] == 'stop' for e in events), 1)
            if body_fails:
                self.assertIs(caught.exception.primary_error, primary)
                self.assertIn('stop failure', repr(caught.exception.stop_error))

    def test_module_has_only_delayed_sdk_import(self):
        tree = ast.parse(Path(a.__file__).read_text())
        imports = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                   and node.module and node.module.startswith('cerebras')]
        self.assertEqual(len(imports), 1)
        loader = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'load_sdk')
        self.assertIn(imports[0], loader.body)
        self.assertFalse(any(name.startswith('cerebras') for name in sys.modules))


class FrozenHarnessIntegrationTests(unittest.TestCase):
    setup_runtime = AdapterTests.setup_runtime
    session = AdapterTests.session

    @classmethod
    def setUpClass(cls):
        # Read only exact frozen Stage-B definitions; do not execute stock SDK run.py.
        root = Path(__file__).resolve().parent.parent
        frozen = root / 'stage_b_v1' / 'preparation-v1' / 'sources'
        import json
        manifest = json.loads((frozen.parent / 'preparation.json').read_text())
        cls.modules = {}
        saved = {name: sys.modules.get(name) for name in ('inputs', 'native_harness')}
        try:
            for name in ('inputs', 'native_harness'):
                path = frozen / (name + '.py')
                expected = manifest['files']['sources/' + path.name]
                assert hashlib.sha256(path.read_bytes()).hexdigest() == expected['sha256']
                spec = importlib.util.spec_from_file_location(name, path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                spec.loader.exec_module(module)
                cls.modules[name] = module
        finally:
            for name, original in saved.items():
                if original is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = original
        cls.bundle = cls.modules['inputs'].load_inputs(root / 'qualification-v1')

    def protocol(self, failure=None, numerical_accept=True, capture_fail=False):
        events, runtime, preflight, loader = self.setup_runtime(failure)
        harness, inputs = self.modules['native_harness'], self.modules['inputs']
        def output(index):
            label, rhs = harness.CALLS[index]
            # Historical arrays are an explicit mock response, never SDK evidence.
            return inputs.encode_output(self.bundle['historical_arrays'][label+'_parent_ap'][:, rhs])
        runtime.output_callback = output
        captured = {}
        def capture(label, arrays):
            if capture_fail: raise OSError('test-only capture failure')
            self.assertNotIn(label, captured)
            captured[label] = {key: value.copy() for key,value in arrays.items()}
        def validate(label, y):
            expected = self.bundle['historical_arrays'][label+'_parent_ap']
            self.assertEqual(y.tobytes(), expected.tobytes())
            return {'accepted': numerical_accept, 'evidence_kind': 'test-double-only'}
        return events, runtime, preflight, loader, captured, capture, validate

    def test_real_frozen_protocol_eight_mock_calls(self):
        events, runtime, preflight, loader, raw, capture, validate = self.protocol()
        with self.session(preflight, loader) as backend:
            result = self.modules['native_harness'].run_protocol(backend, self.bundle, validate, capture)
        self.assertEqual(runtime.calls, 8)
        self.assertEqual(len(raw), 17)
        self.assertEqual(result['first_pair_repeat_bitwise_equal_by_rhs'], [True, True])
        self.assertIsNone(result['performance_result'])
        self.assertEqual([e[1] for e in events if e[0] == 'launch'], ['f_enable_tsc']+['f_spmv']*8)
        for name in self.modules['inputs'].MATRIX_NAMES + ('y_local_buf',):
            self.assertEqual(sum(e[0] == 'h2d' and e[1] == 'test-id:'+name for e in events), 1)
        self.assertEqual(sum(e[0] == 'stop' for e in events), 1)

    def test_echo_mutations_launch_failure_capture_and_numerical_stop(self):
        for failure, accept, capture_fail, expected_calls, raw_key in (
                ('mutate_x_echo', True, False, 0, 'call-00-input'),
                ('mutate_matrix_after', True, False, 1, 'call-00-output'),
                ('spmv', True, False, 0, 'call-00-input'),
                (None, False, False, 2, 'call-01-output'),
                (None, True, True, 0, None)):
            events, runtime, preflight, loader, raw, capture, validate = self.protocol(failure, accept, capture_fail)
            with self.assertRaises((ValueError, RuntimeError, OSError)):
                with self.session(preflight, loader) as backend:
                    self.modules['native_harness'].run_protocol(backend, self.bundle, validate, capture)
            self.assertEqual(runtime.calls, expected_calls)
            if raw_key: self.assertIn(raw_key, raw)
            self.assertEqual(sum(e[0] == 'stop' for e in events), 1)
            self.assertEqual(sum(e[0] == 'factory' for e in events), 1)


if __name__ == '__main__':
    unittest.main()
