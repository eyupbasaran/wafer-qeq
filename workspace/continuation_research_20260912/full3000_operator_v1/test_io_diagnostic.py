"""Offline diagnostic-driver, closed-package and durable guard-handoff tests."""
import ast
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import io_diagnostic_driver as driver
import io_diagnostic_once as launcher


class Kind:
    MEMCPY_32BIT = '32'


class Order:
    COL_MAJOR = 'F'


class FakeRuntime:
    fault = None
    last = None

    def __init__(self, name, suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.memory = {}
        self.events = []
        self.stopped = False
        FakeRuntime.last = self

    def load(self): pass
    def run(self): pass
    def get_id(self, name):
        assert name in ('run_config', 'mat_vals_buf')
        return name

    def stop(self):
        self.stopped = True
        if self.fault == 'stop':
            raise RuntimeError('Synthetic stop failure')

    def memcpy_h2d(self, symbol, wire, x, y, width, height, length, **kwargs):
        assert x == y == 0 and kwargs == dict(streaming=False, data_type='32', order='F', nonblock=False)
        assert (symbol, width, height, length) in (('run_config', 1, 1, 2),
               ('run_config', 40, 25, 2), ('mat_vals_buf', 40, 25, 16))
        self.memory[(symbol, width, height, length)] = wire.copy()
        self.events.append(('h2d', symbol, width, height, length))

    def memcpy_d2h(self, wire, symbol, x, y, width, height, length, **kwargs):
        self.events.append(('d2h', symbol, width, height, length))
        source = self.memory[(symbol, width, height, length)]
        if self.fault == 'partial':
            wire[0] = source[0]
            raise RuntimeError('Synthetic transfer interruption')
        wire[:] = source
        if self.fault == 'single-corrupt' and width == 1:
            wire.view('u4')[0] ^= np.uint32(1)
        if self.fault == 'prefix-corrupt' and symbol == 'mat_vals_buf':
            wire.view('u4')[-1] ^= np.uint32(1)


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        FakeRuntime.fault = None

    def run_fake(self, output):
        return driver.run_session(Path('fake-build'), output, lambda: (FakeRuntime, Kind, Order))

    def test_fixed_scope_and_complete_six_transfers(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)
            result = self.run_fake(output)
            self.assertEqual(result['words_checked'], 18002)
            self.assertEqual(result['entrypoint_calls'], 0)
            self.assertFalse(result['numerical_operator_qualified'])
            self.assertEqual(len(FakeRuntime.last.events), 6)
            self.assertTrue(FakeRuntime.last.stopped)
            capture = json.loads((output / 'capture.json').read_text())
            self.assertEqual(len(capture['records']), 3)
            self.assertTrue(all(r['exact'] and r['complete'] for r in capture['records']))

    def test_first_failure_prevents_later_transfers(self):
        FakeRuntime.fault = 'single-corrupt'
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                self.run_fake(Path(td))
            self.assertEqual(len(FakeRuntime.last.events), 2)
            self.assertTrue(FakeRuntime.last.stopped)

    def test_prefix_mismatch_preserved(self):
        FakeRuntime.fault = 'prefix-corrupt'
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                self.run_fake(Path(td))
            capture = json.loads((Path(td) / 'capture.json').read_text())
            self.assertEqual(len(capture['records']), 3)
            self.assertFalse(capture['records'][-1]['exact'])

    def test_partial_copy_and_stop_failure_preserved(self):
        for fault in ('partial', 'stop'):
            FakeRuntime.fault = fault
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as td:
                with self.assertRaises(RuntimeError):
                    self.run_fake(Path(td))
                capture = json.loads((Path(td) / 'capture.json').read_text())
                self.assertTrue(capture['primary_error'] or capture['stop_error'])
                if fault == 'partial':
                    self.assertFalse(capture['records'][0]['complete'])

    def test_coordinate_coded_prefix_exactly_representable_and_unique(self):
        label, symbol, width, height, array = driver.payloads()[-1]
        self.assertEqual((symbol, width, height, array.shape[-1]), ('mat_vals_buf', 40, 25, 16))
        self.assertEqual(array.dtype, np.dtype('f4'))
        self.assertEqual(np.unique(array).size, 16000)
        self.assertTrue(np.array_equal(array, array.astype('u4').astype('f4')))
        self.assertEqual(float(array[24, 39, 15]), 1 + 24 * 4096 + 39 * 64 + 15)

    def test_exact_actual_closed_build_package(self):
        files = launcher.payload_files()
        self.assertEqual(sum(name.startswith('build/') for name in files), 1018)
        self.assertEqual({n for n in files if n.endswith('.py')},
                         {'io_diagnostic_driver.py', 'io_diagnostic_remote.py', 'process_support.py', 'elf_gate.py'})
        self.assertFalse(any(n.endswith('.npz') or n.endswith('.csl') for n in files))

    def test_bootstrap_begin_precedes_prior_received(self):
        code = launcher.bootstrap()
        compile(code, 'diagnostic-bootstrap', 'exec')
        self.assertLess(code.index("guard+['begin',job]"), code.index("guard+['received',prior_job"))
        self.assertLess(code.index("guard+['received',prior_job"), code.index('root.mkdir'))
        self.assertIn("ack['state']['jobs'][job]['phase']=='active'", code)
        self.assertIn("ack['state']['deadline_uptime'] is None", code)
        self.assertNotIn("guard+['received',job", code)
        self.assertNotIn("guard+['arm'", code)
        self.assertIn('child.wait(timeout=300)', code)

    def test_durable_active_job_blocks_shutdown_after_controller_loss(self):
        path = launcher.HERE.parents[1] / 'vm_autostop_20260912/guard.py'
        spec = importlib.util.spec_from_file_location('diagnostic_guard_test', path)
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        config = dict(instance_id=guard.INSTANCE, shutdown_behavior='stop', verified_evidence='Observed Stop')
        state = guard.initial('boot')
        for action, values in (('begin', dict(job='prior')), ('finish', dict(job='prior', exit_code=2)),
                               ('begin', dict(job='next')), ('received', dict(job='prior', receipt='a' * 64))):
            state, fire = guard.transition(state, config, 'boot', 1, [], action, values)
            self.assertFalse(fire)
        for uptime in (2, 1801, 999999):
            state, fire = guard.transition(state, config, 'boot', uptime, [], 'tick')
            self.assertFalse(fire)
            self.assertIsNone(state['deadline_uptime'])
            self.assertEqual(state['jobs']['next']['phase'], 'active')
        state, fire = guard.transition(state, config, 'boot', 1000000, [], 'finish', dict(job='next', exit_code=0))
        self.assertFalse(fire)
        self.assertFalse(state['requested'])
        self.assertEqual(state['jobs']['next']['phase'], 'awaiting_results')

    def test_one_ssh_and_no_driver_entrypoint(self):
        tree = ast.parse(Path(launcher.__file__).read_text())
        self.assertEqual(sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == 'Popen' for n in ast.walk(tree)), 1)
        source = Path(driver.__file__).read_text()
        self.assertNotIn('runner.launch(', source)
        self.assertEqual(launcher.BOUNDS['runtime_seconds'], 180)


if __name__ == '__main__':
    unittest.main(verbosity=2)
