"""Fake-SDK R3 control/unroll2 driver tests; no compiler or scientific runtime."""
from __future__ import annotations

import builtins
from contextlib import ExitStack
import importlib.util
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
import run_unroll2 as driver

# The historical synthetic core fixture exercises wire layout, not chemistry.
# Numerical validators are mocked in I/O tests and checked separately on the
# actual frozen host oracle and parent captures before campaign qualification.
spec = importlib.util.spec_from_file_location('unroll2_parent_driver_tests', driver.PARENT / 'test_driver.py')
parent_tests = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent_tests)


def fake_sdk(frozen, core, fail):
    layout = driver.THREE_ROWS
    ParentRunner, modules = parent_tests.fake_sdk(layout, 'solve', frozen, core, fail)
    class Runner(ParentRunner):
        def get_id(self, name):
            assert 'profile' not in name and not name.startswith('spmv_')
            if not hasattr(self, 'ids'): self.ids = []
            self.ids.append(name)
            return super().get_id(name)

        def memcpy_d2h(self, destination, symbol, x, y, width, height, length, **kwargs):
            assert 'profile' not in symbol and not symbol.startswith('spmv_')
            super().memcpy_d2h(destination, symbol, x, y, width, height, length, **kwargs)
            if fail == 'echo' and not self.started and symbol == 'diag':
                destination[0] += np.float32(1)
            if fail == 'halfword' and self.started and symbol == 'time_words':
                destination[0] = np.uint32(65536)
    modules['cerebras.sdk.runtime.sdkruntimepybind'].SdkRuntime = Runner
    return Runner, modules


class CaptureTests(unittest.TestCase):
    def exercise(self, variant='control', fail=None, gate_fail=None, preflight_only=False):
        layout = driver.THREE_ROWS
        frozen, core = parent_tests.fixture(layout, 'solve')
        Runner, modules = fake_sdk(frozen, core, fail)
        anchor = {key: value.copy() for key, value in core.items()}
        if fail == 'parity': anchor['p'][0, 0] += np.float32(1)
        package = {'package_manifest_sha256': 'fake-package', 'driver_sha256': 'fake-driver',
                   'reference_solve_sha256': driver.DEPENDENCY_PINS['reference_solve.py']}
        build = {'arm': 'r3-' + variant, 'preload_inventory': {}, 'expected_inventory': {},
                 'prior_postload': None, 'support_files': {}, 'params': {}, 'qualification': {}}
        post = {'status': 'all-preload-files-preserved', 'added_runtime_files': {}, 'postload_inventory': {}}
        oracle = {'result': types.SimpleNamespace(stats=np.array([46, 45, 46, 0, 0, 0, 6, 7], np.uint32))}
        with tempfile.TemporaryDirectory(prefix='qeq-unroll2-driver-test-') as temporary:
            root, original_cwd = Path(temporary), Path.cwd()
            compiled, output = root / 'build', root / 'capture'
            compiled.mkdir()
            with ExitStack() as stack:
                stack.enter_context(patch.dict(sys.modules, modules))
                gates = {}
                for name, result in (('verify_package', (package, None)), ('qualify_build', build),
                                      ('qualify_anchor', (anchor, {}))):
                    gates[name] = stack.enter_context(patch.object(driver, name, return_value=result))
                stack.enter_context(patch.object(driver, 'inventory', return_value={}))
                material = stack.enter_context(patch.object(driver, 'materialization_record', return_value=post))
                stack.enter_context(patch.object(driver.numerics, 'load_frozen_inputs', return_value=frozen))
                gates['host_preflight'] = stack.enter_context(patch.object(driver.base, 'host_preflight', return_value=(oracle, {})))
                science = stack.enter_context(patch.object(driver.numerics, 'validate_full', return_value={'status': 'fake-science'}))
                if gate_fail: gates[gate_fail].side_effect = ValueError('injected pre-SDK gate failure')
                if fail == 'science': science.side_effect = ValueError('injected science failure')
                if fail == 'materialization': material.side_effect = ValueError('injected image preservation failure')
                if fail == 'timing': stack.enter_context(patch.object(driver.base, 'validate_times', side_effect=ValueError('injected timing failure')))
                imports, original_import = [], builtins.__import__
                def track(name, *args, **kwargs):
                    if name.startswith('cerebras'): imports.append(name)
                    return original_import(name, *args, **kwargs)
                stack.enter_context(patch('builtins.__import__', side_effect=track))
                if fail or gate_fail:
                    with self.assertRaises((RuntimeError, ValueError, AssertionError)):
                        driver.run(compiled, output, 3, variant)
                    self.assertTrue((output / 'failure.json').is_file())
                    self.assertFalse((output / 'result.json').exists())
                    self.assertFalse((output / 'profile.npz').exists())
                    self.assertFalse((output / 'partial_profile.npz').exists())
                    if gate_fail:
                        self.assertEqual(imports, [])
                        self.assertEqual(Runner.instances, [])
                    else:
                        self.assertEqual(len(Runner.instances), 1)
                        self.assertEqual(Runner.instances[0].stops, 1)
                    if fail == 'echo':
                        self.assertEqual(Runner.instances[0].launches, [])
                        self.assertTrue((output / 'input_echo.npz').is_file())
                    if fail in ('partial', 'halfword'):
                        self.assertTrue((output / 'partial_raw.npz').is_file())
                    if fail in ('stop', 'science', 'timing', 'parity', 'materialization'):
                        self.assertTrue((output / 'raw.npz').is_file())
                    self.assertEqual(Path.cwd(), original_cwd)
                    return
                driver.run(compiled, output, 3, variant, preflight_only=preflight_only)
                if preflight_only:
                    self.assertEqual(imports, [])
                    self.assertEqual(Runner.instances, [])
                    self.assertTrue((output / 'preflight_only.json').is_file())
                    self.assertFalse((output / 'raw.npz').exists())
                    return
                science.assert_called_once()
                for file, expected in (('raw.npz', core), ('input_echo.npz', frozen.inputs)):
                    actual = driver.read_npz(output / file)
                    self.assertEqual(set(actual), set(expected))
                    for key in expected: driver.assert_bits(actual[key], expected[key], file + ':' + key)
                self.assertEqual(len(driver.read_npz(output / 'raw.npz')), 26)
                self.assertFalse((output / 'profile.npz').exists())
                self.assertFalse((output / 'partial_profile.npz').exists())
                runner = Runner.instances[0]
                self.assertEqual(runner.stops, 1)
                expected_ids = ({item[0] for item in driver.INPUT_FIELDS.values()}
                    | {item[0] for item in driver.ROW_OUTPUTS.values()}
                    | {item[0] for item in driver.PE_OUTPUTS.values()}
                    | driver.TIME_FIELDS | {'p_trace', 'ap_trace'})
                self.assertEqual(set(runner.ids), expected_ids)
                self.assertEqual([name for name, _ in runner.launches],
                                 ['enable_timer', 'sync', 'reference_timestamps', 'solve_control'])
                args = runner.launches[-1][1]
                self.assertEqual(args, (np.int16(128), np.float32(5e-6), np.float32(1e-7), np.float32(0)))
                self.assertEqual([type(x) for x in args], [np.int16, np.float32, np.float32, np.float32])
                for key, (symbol, _) in driver.INPUT_FIELDS.items():
                    expected = driver.flatten_sdk_col_major(driver.local_buffer(driver.pack_rows(frozen.inputs[key], layout), layout), layout)
                    driver.assert_bits(runner.uploads[symbol], expected, 'H2D ' + key)
                time_reads = [item for item in runner.reads if item[0] in driver.TIME_FIELDS]
                self.assertEqual(len(time_reads), 4)
                self.assertTrue(all(dtype == np.uint32 and datatype == 16 for _, _, dtype, datatype in time_reads))
                result = json.loads((output / 'result.json').read_text())
                self.assertEqual(result['schema'], 'qeq-multirow-unroll2-capture-v1')
                self.assertEqual(result['status'], 'validated')
                self.assertEqual(result['variant'], variant)
                self.assertEqual(result['arm'], 'r3-' + variant)
                self.assertFalse(any(key.startswith('profile') for key in result))
                self.assertEqual(result['parent_science_parity']['field_count'], 22)
                self.assertEqual(result['raw_sha256'], driver.sha(output / 'raw.npz'))
                self.assertEqual(result['timing_validation']['whole_cycles'], 1034)
                self.assertEqual(Path.cwd(), original_cwd)
                before = (output / 'raw.npz').read_bytes()
                with self.assertRaises(FileExistsError): driver.run(compiled, output, 3, variant)
                self.assertEqual((output / 'raw.npz').read_bytes(), before)
                self.assertEqual(len(Runner.instances), 1)

    def test_control(self): self.exercise('control')
    def test_unroll2(self): self.exercise('unroll2')
    def test_get_id_failure_stops(self): self.exercise(fail='get_id')
    def test_load_failure_stops(self): self.exercise(fail='load')
    def test_launch_failure_stops(self): self.exercise(fail='launch')
    def test_bad_echo_prevents_all_launches(self): self.exercise(fail='echo')
    def test_partial_raw_preserved(self): self.exercise(fail='partial')
    def test_bad_halfword_preserves_partial(self): self.exercise(fail='halfword')
    def test_stop_failure_preserves_raw(self): self.exercise(fail='stop')
    def test_science_failure_preserves_raw(self): self.exercise(fail='science')
    def test_timing_failure_preserves_raw(self): self.exercise(fail='timing')
    def test_parity_failure_preserves_raw(self): self.exercise(fail='parity')
    def test_image_failure_preserves_raw(self): self.exercise(fail='materialization')
    def test_package_gate_before_sdk_import(self): self.exercise(gate_fail='verify_package')
    def test_build_gate_before_sdk_import(self): self.exercise(gate_fail='qualify_build')
    def test_host_gate_before_sdk_import(self): self.exercise(gate_fail='host_preflight')
    def test_anchor_gate_before_sdk_import(self): self.exercise(gate_fail='qualify_anchor')
    def test_preflight_only_no_sdk(self): self.exercise(preflight_only=True)


class GuardTests(unittest.TestCase):
    def test_geometry_and_variant_rejected_before_io(self):
        for rows, variant in ((1, 'control'), (1, 'unroll2'), (2, 'control'), (3, 'off'), (3, 'on'), (3, 'exact')):
            with self.assertRaisesRegex(ValueError, 'Unknown geometry'): driver.run('.', '.', rows, variant)
        with self.assertRaisesRegex(ValueError, 'R3'): driver.qualify_build(None, driver.base.ONE_ROW, 'control', None, None)
        with self.assertRaisesRegex(ValueError, 'R3'): driver.qualify_anchor(None, driver.base.ONE_ROW, None)

    def test_output_outside_image(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, 'separate'): driver.run(root, root / 'capture', 3, 'control')
            self.assertFalse((root / 'capture').exists())

    def test_manifest_path_validation(self):
        for name in ('../escape', '/absolute', 'folder\\file', 'C:relative', 'a//b'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                driver.write_json(root / 'package_manifest.json', {'schema': 'test',
                    'files': [{'path': name, 'bytes': 0, 'sha256': ''}]})
                with self.assertRaisesRegex(ValueError, 'Unsafe'): driver.verified_manifest(root, 'test')

    def test_exact_support_materialization(self):
        pre = {'bin/pe.elf': {'bytes': 1, 'sha256': 'a'}}
        support = {name: {'bytes': 2, 'sha256': name} for name in driver.GENERATED_FILES}
        post = {**pre, **support}
        self.assertEqual(driver.materialization_record(pre, post, support)['added_runtime_files'], support)
        for bad in ({**post, 'extra': {}}, {key: value for key, value in post.items() if key != 'generated/coord.elf'},
                    {**post, 'bin/pe.elf': {'bytes': 2, 'sha256': 'changed'}},
                    {**post, 'generated/coord.elf': {'bytes': 3, 'sha256': 'changed'}}):
            with self.assertRaises(ValueError): driver.materialization_record(pre, bad, support)

    def test_only_four_time_fields_excluded_from_parity(self):
        _, core = parent_tests.fixture(driver.THREE_ROWS, 'solve')
        anchor = {key: value.copy() for key, value in core.items()}
        for key in driver.TIME_FIELDS: core[key].flat[0] ^= np.uint16(1)
        self.assertEqual(driver.compare_science(core, anchor)['field_count'], 22)
        core['gathered_p'][0, 0] += np.float32(1)
        with self.assertRaises(AssertionError): driver.compare_science(core, anchor)
        core['unexpected'] = np.zeros(1)
        with self.assertRaisesRegex(ValueError, 'ABI'): driver.compare_science(core, anchor)

    def build_case(self, variant='unroll2', mutation=None, repeat=False):
        layout, arm = driver.THREE_ROWS, 'r3-' + variant
        items = [{'name': '.text', 'address': 0, 'bytes': 64, 'type': 1},
                 {'name': '.bss', 'address': 64, 'bytes': 128, 'type': 8}]
        memory = types.SimpleNamespace(sections=lambda path: items)
        package = {'package_manifest_sha256': 'test-package'}
        with tempfile.TemporaryDirectory(prefix='qeq-unroll2-build-test-') as temporary:
            root = Path(temporary)
            build = root / 'builds' / arm
            (build / 'bin').mkdir(parents=True)
            (root / 'generated').mkdir()
            for name in driver.SOURCE_NAMES: driver.write_json(root / 'generated' / name, {'synthetic_source': name})
            support = root / 'parent_evidence/builds/r3'
            (support / 'generated').mkdir(parents=True)
            for name in driver.GENERATED_FILES: driver.write_json(support / name, {'synthetic_support': name})
            for index in range(layout.npe): driver.write_json(build / 'bin' / f'out_{index}_0.elf', {'synthetic_pe': index})
            params = {key: str(value) for key, value in {
                'width': 7, 'height': 5, 'N': 105, 'ROWS_PER_PE': 3, 'MAX_DEGREE': 66,
                'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8, 'MAX_GATHER_RECORDS': 128,
                'UNROLL2': int(variant == 'unroll2')}.items()}
            driver.write_json(build / 'out.json', {'params': params})
            pre = driver.inventory(build)
            record = {'schema': 'qeq-multirow-unroll2-build-v1', 'arm': arm, 'params': params,
                'preload_inventory': pre, 'physical_pes': layout.npe,
                'package_manifest_sha256': package['package_manifest_sha256'],
                'source_sha256': {name: driver.sha(root / 'generated' / name) for name in driver.SOURCE_NAMES},
                'per_pe_memory': [{'file': path.name, 'sections': items, 'low_memory_high_water_bytes': 192}
                                  for path in sorted((build / 'bin').glob('*.elf'))], 'max_low_memory_high_water_bytes': 192}
            if mutation == 'memory': record['max_low_memory_high_water_bytes'] = 193
            if mutation == 'source': record['source_sha256']['pe_unroll2.csl'] = 'changed'
            if mutation == 'package': record['package_manifest_sha256'] = 'different'
            if mutation == 'variant': record['params'] = {**params, 'UNROLL2': '0'}
            if mutation == 'old_schema': record['schema'] = 'qeq-multirow-spmv-profile-build-v1'
            if mutation == 'extra_parameter': record['params'] = {**params, 'ENABLE_PROFILE': '0'}
            driver.write_json(root / 'builds' / (arm + '-qualification.json'), record)
            if repeat:
                (build / 'generated').mkdir()
                for name in driver.GENERATED_FILES: driver.write_json(build / name, {'synthetic_support': name})
                post = driver.materialization_record(pre, driver.inventory(build), {
                    name: {'bytes': (support / name).stat().st_size, 'sha256': driver.sha(support / name)} for name in driver.GENERATED_FILES})
                driver.write_json(root / 'builds' / (arm + '-postload.json'), post)
            if mutation == 'inventory': driver.write_json(build / 'extra.json', {'unknown': True})
            with patch.object(driver, 'ROOT', root):
                if mutation:
                    with self.assertRaises(ValueError): driver.qualify_build(build, layout, variant, package, memory)
                else:
                    result = driver.qualify_build(build, layout, variant, package, memory)
                    self.assertEqual(result['arm'], arm)
                    self.assertEqual(result['expected_inventory'], driver.inventory(build))
                    self.assertEqual(result['prior_postload'] is not None, repeat)

    def test_control_preload(self): self.build_case('control')
    def test_unroll2_preload(self): self.build_case()
    def test_exact_postload_repeat(self): self.build_case(repeat=True)
    def test_bad_memory_record(self): self.build_case(mutation='memory')
    def test_bad_source_record(self): self.build_case(mutation='source')
    def test_bad_package_record(self): self.build_case(mutation='package')
    def test_wrong_loop_parameter(self): self.build_case(mutation='variant')
    def test_profiler_build_schema_rejected(self): self.build_case(mutation='old_schema')
    def test_profiler_parameter_rejected(self): self.build_case(mutation='extra_parameter')
    def test_unknown_compiled_file(self): self.build_case(mutation='inventory')


if __name__ == '__main__':
    unittest.main()
