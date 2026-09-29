"""Local fake-SDK tests only; no compiler, VM, simulator or physical endpoint."""
from __future__ import annotations

from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import run_solve as driver
from packing import pack_trace


def encode_u48(values):
    values = np.asarray(values, np.uint64)
    return np.stack([(values >> np.uint64(16 * k)).astype(np.uint16)
                     for k in range(3)], axis=-1)


def fixture(layout, stage):
    """Distinct row/event/PE words expose accidental transposes or duplication."""
    row = np.arange(105, dtype=np.float32)
    inputs = {'diag': row + 2, 'row_length': np.ones(105, np.uint32),
              'columns': np.tile(np.arange(66, dtype=np.uint32), (105, 1)),
              'values': np.arange(105 * 66, dtype=np.float32).reshape(105, 66),
              'rhs': np.column_stack((row + 1, -(row + 1))),
              'initial_x': np.column_stack((row * 0, -(row * 0))).astype(np.float32)}
    frozen = types.SimpleNamespace(inputs=inputs, input_hashes={'test': 'synthetic'})
    count = 1 if stage == 'one_update' else 2
    arrays = {}
    for index, (key, (_, shape, dtype)) in enumerate(driver.ROW_OUTPUTS.items()):
        array = np.arange(105 * int(np.prod(shape or (1,))), dtype=dtype).reshape((105,) + shape)
        arrays[key] = array + np.asarray(index * 1000, dtype=dtype)
    arrays['row_ids'] = np.arange(105, dtype=np.uint32)
    for index, (key, (_, length, dtype)) in enumerate(driver.PE_OUTPUTS.items()):
        arrays[key] = (np.arange(layout.npe * length, dtype=dtype).reshape(layout.npe, length)
                       + np.asarray(index * 1000, dtype=dtype))
    arrays['stats'] = np.tile(np.array([1, 1, 1, 7, 7, 5, 0, 0] if count == 1
                                      else [2, 2, 2, 0, 0, 0, 0, 0], np.uint32), (layout.npe, 1))
    arrays['path_audit'] = np.tile(np.array([0, count, count, 0, 0], np.uint32), (layout.npe, 1))
    arrays['active_trace'] = np.zeros((layout.npe, 128), np.uint32)
    arrays['active_trace'][:, :count] = 3
    slots = inputs['row_length'].reshape(layout.npe, layout.rows_per_pe).sum(axis=1, dtype=np.uint32)
    arrays['status_words'] = np.column_stack((np.full(layout.npe, 1 if count == 1 else 2, np.uint32),
                                              np.arange(layout.npe, dtype=np.uint32), slots,
                                              np.full(layout.npe, 15, np.uint32)))
    for index, key in enumerate(('p_trace', 'ap_trace')):
        arrays[key] = np.zeros((105, 128, 2), np.float32)
        arrays[key][:, :count] = (np.arange(105 * count * 2, dtype=np.float32).reshape(105, count, 2)
                                   + np.float32(index * 10000))
    ranks = np.arange(layout.npe, dtype=np.int64)
    correction = layout.width + layout.height - 2 - (ranks % layout.width + ranks // layout.width)
    starts, ends = 1100 + ranks, 2100 + ranks
    arrays['time_ref'] = encode_u48(1000 + correction)
    arrays['time_words'] = np.concatenate((encode_u48(starts), encode_u48(ends)), axis=1)
    arrays['gather_trace_words'] = np.zeros((layout.npe, 128, 6), np.uint16)
    for event in range(count):
        gs = starts + 100 + event * 300
        arrays['gather_trace_words'][:, event] = np.concatenate((encode_u48(gs), encode_u48(gs + 80)), axis=1)
    arrays['gather_time_words'] = arrays['gather_trace_words'][:, count - 1].copy()
    arrays.update({key: value.copy() for key, value in inputs.items() if key != 'initial_x'})
    return frozen, arrays


def fake_sdk(layout, stage, frozen, capture, fail=None):
    class Runner:
        instances = []

        def __init__(self, compiled, cmaddr, suppress_simfab_trace):
            assert cmaddr is None and suppress_simfab_trace is True
            self.compiled, self.uploads, self.launches = compiled, {}, []
            self.started, self.stops, self.reads = False, 0, []
            Runner.instances.append(self)

        def get_id(self, name):
            if fail == 'get_id':
                raise RuntimeError('injected get_id failure')
            return name

        def load(self):
            if fail == 'load':
                raise RuntimeError('injected load failure')

        def run(self):
            pass

        def stop(self):
            self.stops += 1
            if fail == 'stop':
                raise RuntimeError('injected stop failure')

        def memcpy_h2d(self, symbol, data, x, y, width, height, length, **kwargs):
            assert (x, y, width, height) == (0, 0, layout.width, layout.height)
            assert kwargs == {'streaming': False, 'data_type': 32, 'order': 'F', 'nonblock': False}
            self.uploads[symbol] = np.asarray(data).copy()

        def launch(self, name, *args, nonblock):
            assert nonblock is False
            self.launches.append((name, args))
            if name in ('one_update_control', 'solve_control'):
                assert name == ('one_update_control' if stage == 'one_update' else 'solve_control')
                self.started = True
                if fail == 'launch':
                    raise RuntimeError('injected launch failure')

        def memcpy_d2h(self, destination, symbol, x, y, width, height, length, **kwargs):
            assert (x, y, width, height) == (0, 0, layout.width, layout.height)
            assert kwargs['streaming'] is False and kwargs['nonblock'] is False and kwargs['order'] == 'F'
            self.reads.append((symbol, length, destination.dtype, kwargs['data_type']))
            if self.started and fail == 'partial' and symbol == 'ap_local':
                raise RuntimeError('injected partial capture failure')
            if not self.started:
                destination[:] = self.uploads[symbol]
                return
            row_symbols = {value[0]: key for key, value in driver.ROW_OUTPUTS.items()}
            pe_symbols = {value[0]: key for key, value in driver.PE_OUTPUTS.items()}
            input_symbols = {value[0]: key for key, value in driver.INPUT_FIELDS.items()}
            if symbol in row_symbols:
                logical = driver.local_buffer(driver.pack_rows(capture[row_symbols[symbol]], layout), layout)
            elif symbol in ('p_trace', 'ap_trace'):
                logical = driver.local_buffer(pack_trace(capture[symbol], layout), layout)
            elif symbol in pe_symbols:
                logical = capture[pe_symbols[symbol]].reshape(layout.height, layout.width, length)
            elif symbol in ('time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'):
                assert kwargs['data_type'] == 16 and destination.dtype == np.uint32
                logical = capture[symbol].reshape(layout.height, layout.width, length)
            elif symbol in input_symbols:
                logical = driver.local_buffer(driver.pack_rows(frozen.inputs[input_symbols[symbol]], layout), layout)
            else:
                raise AssertionError('Unexpected symbol ' + symbol)
            destination[:] = driver.flatten_sdk_col_major(logical, layout)

    module = types.ModuleType('cerebras.sdk.runtime.sdkruntimepybind')
    module.SdkRuntime = Runner
    module.MemcpyDataType = types.SimpleNamespace(MEMCPY_32BIT=32, MEMCPY_16BIT=16)
    module.MemcpyOrder = types.SimpleNamespace(COL_MAJOR='F')
    modules = {name: types.ModuleType(name) for name in ('cerebras', 'cerebras.sdk', 'cerebras.sdk.runtime')}
    modules[module.__name__] = module
    return Runner, modules


class DriverTests(unittest.TestCase):
    def exercise(self, rows=1, stage='one_update', fail=None, preflight_fail=False, missing_one_steps=False):
        layout = driver.ONE_ROW if rows == 1 else driver.THREE_ROWS
        frozen, capture = fixture(layout, stage)
        Runner, modules = fake_sdk(layout, stage, frozen, capture, fail)
        with tempfile.TemporaryDirectory(prefix='qeq-staged-driver-test-') as temporary:
            root = Path(temporary)
            compiled = root / 'build'
            compiled.mkdir()
            output = root / 'capture'
            package_record = {'package_manifest_sha256': 'test-package', 'driver_sha256': 'test-driver',
                              'reference_solve_sha256': 'test-reference'}
            validator = 'validate_one_update' if stage == 'one_update' else 'validate_full'
            original_cwd = Path.cwd()
            with ExitStack() as stack:
                stack.enter_context(patch.dict(sys.modules, modules))
                stack.enter_context(patch.object(driver, 'verify_new_package', return_value=package_record))
                stack.enter_context(patch.object(driver, 'qualify_build', return_value=(frozen, {}, {}, {})))
                stack.enter_context(patch.object(driver, 'inventory', return_value={}))
                stack.enter_context(patch.object(driver, 'sha', return_value='test-sha'))
                preflight = stack.enter_context(patch.object(driver, 'host_preflight'))
                preflight.return_value = ({}, {'status': 'test-preflight'})
                if preflight_fail:
                    preflight.side_effect = ValueError('injected host gate failure')
                if not missing_one_steps:
                    stack.enter_context(patch.object(driver, 'qualify_one_steps', return_value={'status': 'test-both-qualified'}))
                science = stack.enter_context(patch.object(driver.numerics, validator, return_value={'status': 'test-science'}))
                if fail or preflight_fail or missing_one_steps:
                    with self.assertRaises((RuntimeError, ValueError)):
                        driver.run(compiled, output, rows, root / 'qualification', stage)
                    self.assertTrue((output / 'failure.json').is_file())
                    self.assertFalse((output / 'result.json').exists())
                    if preflight_fail or missing_one_steps:
                        self.assertEqual(Runner.instances, [])
                    else:
                        self.assertEqual(len(Runner.instances), 1)
                        self.assertEqual(Runner.instances[0].stops, 1)
                    if fail == 'partial':
                        self.assertTrue((output / 'partial_raw.npz').is_file())
                    if fail == 'stop':
                        self.assertTrue((output / 'raw.npz').is_file())
                        self.assertTrue((output / 'runtime_stop_failure.json').is_file())
                    self.assertEqual(Path.cwd(), original_cwd)
                    return
                driver.run(compiled, output, rows, root / 'qualification', stage)
                science.assert_called_once()
                args, kwargs = science.call_args
                self.assertEqual(kwargs['input_echo'].keys(), frozen.inputs.keys())
                with np.load(output / 'raw.npz', allow_pickle=False) as raw:
                    self.assertEqual(set(raw.files), set(capture))
                    for key in capture:
                        driver.assert_bits(raw[key], capture[key], key)
                with np.load(output / 'input_echo.npz', allow_pickle=False) as echo:
                    for key in frozen.inputs:
                        driver.assert_bits(echo[key], frozen.inputs[key], key)
                runner = Runner.instances[0]
                self.assertEqual(runner.stops, 1)
                self.assertEqual([name for name, _ in runner.launches],
                                 ['enable_timer', 'sync', 'reference_timestamps',
                                  'one_update_control' if stage == 'one_update' else 'solve_control'])
                solver_args = runner.launches[-1][1]
                if stage == 'one_update':
                    self.assertEqual(solver_args, ())
                else:
                    self.assertEqual(len(solver_args), 4)
                    self.assertEqual(solver_args[0], np.int16(128))
                    self.assertEqual(solver_args[1], np.float32(5e-6))
                    self.assertEqual(solver_args[2], np.float32(1e-7))
                    self.assertEqual(solver_args[3], np.float32(0.0))
                for key, (symbol, _) in driver.INPUT_FIELDS.items():
                    expected = driver.flatten_sdk_col_major(driver.local_buffer(driver.pack_rows(frozen.inputs[key], layout), layout), layout)
                    driver.assert_bits(runner.uploads[symbol], expected, 'upload ' + key)
                times = [read for read in runner.reads if read[0] in ('time_words', 'time_ref', 'gather_time_words', 'gather_trace_words')]
                self.assertEqual(len(times), 4)
                self.assertTrue(all(dtype == np.uint32 and datatype == 16 for _, _, dtype, datatype in times))
                result = json.loads((output / 'result.json').read_text())
                self.assertEqual(result['stage'], stage)
                self.assertEqual(result['convergence_claim'], stage == 'solve')
                self.assertEqual(result['timing_validation']['whole_cycles'], 1000 + layout.npe - 1)
                self.assertEqual(Path.cwd(), original_cwd)
                # Existing capture is never overwritten or retried.
                before = (output / 'raw.npz').read_bytes()
                with self.assertRaises(FileExistsError):
                    driver.run(compiled, output, rows, root / 'qualification', stage)
                self.assertEqual((output / 'raw.npz').read_bytes(), before)
                self.assertEqual(len(Runner.instances), 1)

    def test_r1_one_update(self): self.exercise(rows=1, stage='one_update')
    def test_r3_one_update(self): self.exercise(rows=3, stage='one_update')
    def test_r1_full(self): self.exercise(rows=1, stage='solve')
    def test_r3_full(self): self.exercise(rows=3, stage='solve')
    def test_get_id_failure_stops(self): self.exercise(fail='get_id')
    def test_load_failure_stops(self): self.exercise(fail='load')
    def test_launch_failure_stops(self): self.exercise(fail='launch')
    def test_partial_capture_preserved(self): self.exercise(rows=3, fail='partial')
    def test_stop_failure_preserves_raw(self): self.exercise(fail='stop')
    def test_host_failure_prevents_sdk(self): self.exercise(preflight_fail=True)
    def test_missing_both_one_steps_prevents_full(self): self.exercise(stage='solve', missing_one_steps=True)

    def test_unknown_stage_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown stage'):
            driver.run('.', '.', 1, '.', 'exact')

    def test_bad_time_alias_and_wrong_pe_shape_rejected(self):
        for layout in (driver.ONE_ROW, driver.THREE_ROWS):
            _, arrays = fixture(layout, 'one_update')
            arrays['gather_time_words'][0, 0] ^= np.uint16(1)
            with self.assertRaises(AssertionError):
                driver.validate_times(arrays, layout)
            _, arrays = fixture(layout, 'one_update')
            arrays['time_ref'] = np.zeros((106, 3), np.uint16)
            with self.assertRaises(ValueError):
                driver.validate_times(arrays, layout)

    def one_step_records(self, tamper=False, omit_r3=False):
        with tempfile.TemporaryDirectory(prefix='qeq-one-step-gate-test-') as temporary:
            root = Path(temporary)
            captures, qualification = root / 'captures', root / 'qualification'
            captures.mkdir()
            (qualification / 'builds').mkdir(parents=True)
            driver.write_json(qualification / 'package_manifest.json', {'test': 'probe identity'})
            package = {'package_manifest_sha256': 'package', 'driver_sha256': 'driver',
                       'reference_solve_sha256': 'reference'}
            frozen, _ = fixture(driver.ONE_ROW, 'one_update')
            for layout in (driver.ONE_ROW, driver.THREE_ROWS):
                if layout.rows_per_pe == 3 and omit_r3:
                    continue
                arm = 'r' + str(layout.rows_per_pe)
                folder = captures / arm
                folder.mkdir()
                _, arrays = fixture(layout, 'one_update')
                driver.save_npz(folder / 'raw.npz', arrays)
                driver.save_npz(folder / 'input_echo.npz', frozen.inputs)
                driver.write_json(qualification / 'builds' / (arm + '-postload.json'),
                                  {'postload_inventory': {}})
                result = {'schema': 'qeq-multirow-solve-capture-v1', 'status': 'validated',
                          'stage': 'one_update', 'layout': driver.asdict(layout),
                          'convergence_claim': False, 'physical_endpoint': None,
                          'solver_settings': driver.solver_settings('one_update'),
                          **package, 'input_hashes': frozen.input_hashes,
                          'raw_sha256': driver.sha(folder / 'raw.npz'),
                          'input_echo_sha256': driver.sha(folder / 'input_echo.npz'),
                          'compiled_inventory_sha256': driver.inventory_sha({}),
                          'qualification': {'package_manifest_sha256': driver.sha(qualification / 'package_manifest.json')}}
                if tamper and layout.rows_per_pe == 3:
                    result['raw_sha256'] = 'tampered'
                driver.write_json(folder / 'result.json', result)
            with patch.object(driver.numerics, 'validate_one_update', return_value={'status': 'test-validated'}) as validator:
                if tamper:
                    with self.assertRaisesRegex(ValueError, 'raw/echo identity'):
                        driver.qualify_one_steps(captures, qualification, frozen, package)
                    self.assertEqual(validator.call_count, 1)
                elif omit_r3:
                    with self.assertRaises(FileNotFoundError):
                        driver.qualify_one_steps(captures, qualification, frozen, package)
                    self.assertEqual(validator.call_count, 1)
                else:
                    result = driver.qualify_one_steps(captures, qualification, frozen, package)
                    self.assertEqual(set(result['captures']), {'r1', 'r3'})
                    self.assertEqual(validator.call_count, 2)

    def test_both_one_steps_raw_revalidated(self): self.one_step_records()
    def test_tampered_r3_one_step_blocked(self): self.one_step_records(tamper=True)
    def test_only_r1_one_step_insufficient(self): self.one_step_records(omit_r3=True)

    def test_single_backslash_manifest_path_rejected(self):
        with tempfile.TemporaryDirectory(prefix='qeq-package-path-test-') as temporary:
            root = Path(temporary)
            driver.write_json(root / 'package_manifest.json', {
                'schema': 'qeq-multirow-solve-package-v1',
                'files': [{'path': 'a\\b', 'bytes': 0, 'sha256': 'unused'}]})
            with patch.object(driver, 'ROOT', root):
                with self.assertRaisesRegex(ValueError, 'Unsafe staged path'):
                    driver.verify_new_package()


if __name__ == '__main__':
    unittest.main(verbosity=2)
