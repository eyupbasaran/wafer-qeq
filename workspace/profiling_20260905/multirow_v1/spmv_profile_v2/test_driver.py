"""Matched R1/R3 SpMV fake-SDK tests; no compiler or scientific runtime."""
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
import run_spmv_profile as driver

# Reuse the already reviewed, dimension-aware synthetic wire fixture and fake
# core SDK. Their independent numerical expectations are intentionally fake;
# real source/capture chemistry is tested separately by the frozen validators.
spec = importlib.util.spec_from_file_location('spmv_profile_parent_driver_tests', driver.PARENT / 'test_driver.py')
parent_tests = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent_tests)


def fixture(layout, enabled):
    frozen, core = parent_tests.fixture(layout, 'solve')
    profile = {}
    for i, (key, length) in enumerate(driver.PROFILE_FIELDS.items()):
        dtype = np.uint16 if key == 'spmv_trace_words' else np.uint32
        profile[key] = (np.arange(layout.npe * length, dtype=dtype).reshape(layout.npe, length)
                        + np.asarray((i + 1) * 1000 + int(enabled), dtype=dtype))
    profile['spmv_trace_words'] = profile['spmv_trace_words'].reshape(layout.npe, 55, 6)
    return frozen, core, profile


def fake_sdk(layout, frozen, core, profile, fail=None):
    ParentRunner, modules = parent_tests.fake_sdk(layout, 'solve', frozen, core, fail)

    class Runner(ParentRunner):
        def memcpy_d2h(self, destination, symbol, x, y, width, height, length, **kwargs):
            if symbol in driver.PROFILE_FIELDS:
                assert self.started
                assert (x, y, width, height) == (0, 0, layout.width, layout.height)
                assert length == driver.PROFILE_FIELDS[symbol]
                assert kwargs == {'streaming': False, 'data_type': 16 if symbol == 'spmv_trace_words' else 32,
                                  'order': 'F', 'nonblock': False}
                assert destination.dtype == np.uint32
                self.reads.append((symbol, length, destination.dtype, kwargs['data_type']))
                if fail == 'profile_trace' and symbol == 'spmv_trace_words':
                    raise RuntimeError('injected initial trace retrieval failure')
                if fail == 'profile' and symbol == 'spmv_profile_meta':
                    raise RuntimeError('injected profile retrieval failure')
                logical = profile[symbol].reshape(layout.height, layout.width, length)
                destination[:] = driver.flatten_sdk_col_major(logical, layout)
                if fail == 'profile_halfword' and symbol == 'spmv_trace_words':
                    destination[0] = np.uint32(65536)
                return
            super().memcpy_d2h(destination, symbol, x, y, width, height, length, **kwargs)
            if fail == 'echo' and not self.started and symbol == 'diag':
                destination[0] += np.float32(1)

    modules['cerebras.sdk.runtime.sdkruntimepybind'].SdkRuntime = Runner
    return Runner, modules


class CaptureTests(unittest.TestCase):
    def exercise(self, rows=3, mode='off', fail=None, gate_fail=None, preflight_only=False):
        layout = driver.ONE_ROW if rows == 1 else driver.THREE_ROWS
        frozen, core, profile = fixture(layout, mode == 'on')
        Runner, modules = fake_sdk(layout, frozen, core, profile, fail)
        anchor = {key: value.copy() for key, value in core.items()}
        if fail == 'science_parity':
            anchor['p'][0, 0] += np.float32(1)
        analysis = types.SimpleNamespace(validate_profile=lambda *args: {'status': 'fake-profile-validated'})
        package = {'package_manifest_sha256': 'fake-package', 'driver_sha256': 'fake-driver',
                   'reference_solve_sha256': driver.DEPENDENCY_PINS['reference_solve.py']}
        build = {'arm': f'r{rows}-{mode}', 'preload_inventory': {}, 'expected_inventory': {},
                 'prior_postload': None, 'support_files': {}, 'params': {}, 'qualification': {}}
        post = {'status': 'all-preload-files-preserved', 'added_runtime_files': {}, 'postload_inventory': {}}
        oracle = {'result': types.SimpleNamespace(stats=np.array([46, 45, 46, 0, 0, 0, 6, 7], np.uint32))}
        with tempfile.TemporaryDirectory(prefix='qeq-spmv-profile-driver-test-') as temporary:
            root, original_cwd = Path(temporary), Path.cwd()
            compiled, output = root / 'build', root / 'capture'
            compiled.mkdir()
            with ExitStack() as stack:
                stack.enter_context(patch.dict(sys.modules, modules))
                gates = {}
                for name, result in (('verify_package', (package, analysis, None)),
                                      ('qualify_build', build), ('qualify_anchor', (anchor, {}))):
                    gates[name] = stack.enter_context(patch.object(driver, name, return_value=result))
                stack.enter_context(patch.object(driver, 'inventory', return_value={}))
                stack.enter_context(patch.object(driver, 'materialization_record', return_value=post))
                stack.enter_context(patch.object(driver.numerics, 'load_frozen_inputs', return_value=frozen))
                gates['host_preflight'] = stack.enter_context(patch.object(driver.base, 'host_preflight', return_value=(oracle, {})))
                science = stack.enter_context(patch.object(driver.numerics, 'validate_full', return_value={'status': 'fake-science'}))
                profile_check = stack.enter_context(patch.object(analysis, 'validate_profile', return_value={'status': 'fake-profile'}))
                if gate_fail:
                    gates[gate_fail].side_effect = ValueError('injected pre-SDK gate failure')
                if fail == 'profile_validation':
                    profile_check.side_effect = ValueError('injected profile validation failure')
                imported_sdk = []
                original_import = builtins.__import__
                def track_import(name, *args, **kwargs):
                    if name.startswith('cerebras'):
                        imported_sdk.append(name)
                    return original_import(name, *args, **kwargs)
                stack.enter_context(patch('builtins.__import__', side_effect=track_import))
                if fail or gate_fail:
                    with self.assertRaises((RuntimeError, ValueError, AssertionError)):
                        driver.run(compiled, output, rows, mode)
                    self.assertTrue((output / 'failure.json').is_file())
                    self.assertFalse((output / 'result.json').exists())
                    if gate_fail:
                        self.assertEqual(imported_sdk, [])
                        self.assertEqual(Runner.instances, [])
                    else:
                        self.assertEqual(len(Runner.instances), 1)
                        self.assertEqual(Runner.instances[0].stops, 1)
                    if fail == 'echo':
                        self.assertEqual(Runner.instances[0].launches, [])
                        self.assertTrue((output / 'input_echo.npz').is_file())
                        self.assertFalse((output / 'raw.npz').exists())
                    if fail == 'partial':
                        self.assertTrue((output / 'partial_raw.npz').is_file())
                    if fail == 'profile':
                        self.assertTrue((output / 'raw.npz').is_file())
                        self.assertTrue((output / 'partial_profile.npz').is_file())
                        self.assertFalse((output / 'profile.npz').exists())
                        self.assertEqual(len(driver.read_npz(output / 'raw.npz')), 26)
                        partial = driver.read_npz(output / 'partial_profile.npz')
                        self.assertEqual(set(partial), {'spmv_trace_words'})
                        self.assertEqual(partial['spmv_trace_words'].shape, (layout.npe, 55, 6))
                        self.assertEqual(partial['spmv_trace_words'].dtype, np.uint16)
                    if fail in ('profile_trace', 'profile_halfword'):
                        self.assertTrue((output / 'raw.npz').is_file())
                        self.assertFalse((output / 'profile.npz').exists())
                        self.assertFalse((output / 'partial_profile.npz').exists())
                    if fail in ('stop', 'profile_validation', 'science_parity'):
                        self.assertTrue((output / 'raw.npz').is_file())
                        self.assertTrue((output / 'profile.npz').is_file())
                    self.assertEqual(Path.cwd(), original_cwd)
                    return
                driver.run(compiled, output, rows, mode, preflight_only=preflight_only)
                if preflight_only:
                    self.assertEqual(imported_sdk, [])
                    self.assertEqual(Runner.instances, [])
                    self.assertTrue((output / 'preflight_only.json').is_file())
                    self.assertFalse((output / 'raw.npz').exists())
                    return
                science.assert_called_once()
                profile_check.assert_called_once()
                self.assertIs(profile_check.call_args.args[2], layout)
                self.assertEqual(profile_check.call_args.args[3], mode == 'on')
                for file, expected in (('raw.npz', core), ('profile.npz', profile), ('input_echo.npz', frozen.inputs)):
                    actual = driver.read_npz(output / file)
                    self.assertEqual(set(actual), set(expected))
                    for key in expected:
                        driver.assert_bits(actual[key], expected[key], file + ':' + key)
                self.assertEqual(len(driver.read_npz(output / 'raw.npz')), 26)
                self.assertEqual(len(driver.read_npz(output / 'profile.npz')), 2)
                runner = Runner.instances[0]
                self.assertEqual(runner.stops, 1)
                self.assertEqual([name for name, _ in runner.launches],
                                 ['enable_timer', 'sync', 'reference_timestamps', 'solve_control'])
                args = runner.launches[-1][1]
                self.assertEqual(args, (np.int16(128), np.float32(5e-6), np.float32(1e-7), np.float32(0)))
                self.assertEqual([type(x) for x in args], [np.int16, np.float32, np.float32, np.float32])
                for key, (symbol, _) in driver.INPUT_FIELDS.items():
                    expected = driver.flatten_sdk_col_major(driver.local_buffer(driver.pack_rows(frozen.inputs[key], layout), layout), layout)
                    driver.assert_bits(runner.uploads[symbol], expected, 'H2D ' + key)
                time_reads = [item for item in runner.reads if item[0] in driver.TIME_FIELDS or item[0] == 'spmv_trace_words']
                self.assertEqual(len(time_reads), 5)
                self.assertTrue(all(dtype == np.uint32 and datatype == 16 for _, _, dtype, datatype in time_reads))
                self.assertEqual([item[0] for item in runner.reads[-2:]], list(driver.PROFILE_FIELDS))
                record = json.loads((output / 'result.json').read_text())
                self.assertEqual(record['schema'], 'qeq-multirow-spmv-profile-capture-v1')
                self.assertEqual(record['status'], 'validated')
                self.assertEqual(record['profile'], mode)
                self.assertEqual(record['parent_science_parity']['field_count'], 22)
                self.assertEqual(record['raw_sha256'], driver.sha(output / 'raw.npz'))
                self.assertEqual(record['profile_sha256'], driver.sha(output / 'profile.npz'))
                self.assertEqual(record['timing_validation']['whole_cycles'], 1000 + layout.npe - 1)
                self.assertEqual(Path.cwd(), original_cwd)
                before = (output / 'raw.npz').read_bytes()
                with self.assertRaises(FileExistsError):
                    driver.run(compiled, output, rows, mode)
                self.assertEqual((output / 'raw.npz').read_bytes(), before)
                self.assertEqual(len(Runner.instances), 1)

    def test_r3_off(self): self.exercise(3, 'off')
    def test_r3_on(self): self.exercise(3, 'on')
    def test_r1_off(self): self.exercise(1, 'off')
    def test_r1_on(self): self.exercise(1, 'on')
    def test_r1_profile_failure_preserves_core(self): self.exercise(1, 'on', fail='profile')
    def test_r1_science_difference_blocks_result(self): self.exercise(1, 'on', fail='science_parity')
    def test_r1_bad_input_echo_prevents_launch(self): self.exercise(1, 'on', fail='echo')
    def test_r1_preflight_only(self): self.exercise(1, 'on', preflight_only=True)
    def test_get_id_failure_stops(self): self.exercise(fail='get_id')
    def test_load_failure_stops(self): self.exercise(fail='load')
    def test_launch_failure_stops(self): self.exercise(fail='launch')
    def test_bad_input_echo_prevents_any_launch(self): self.exercise(fail='echo')
    def test_partial_core_preserved(self): self.exercise(3, 'on', fail='partial')
    def test_profile_failure_preserves_core(self): self.exercise(3, 'on', fail='profile')
    def test_initial_trace_failure_preserves_core(self): self.exercise(3, 'on', fail='profile_trace')
    def test_invalid_trace_halfword_preserves_core(self): self.exercise(3, 'on', fail='profile_halfword')
    def test_stop_failure_preserves_both(self): self.exercise(fail='stop')
    def test_profile_validation_failure_preserves_both(self): self.exercise(fail='profile_validation')
    def test_science_difference_blocks_result(self): self.exercise(fail='science_parity')
    def test_package_failure_before_sdk_import(self): self.exercise(gate_fail='verify_package')
    def test_build_failure_before_sdk_import(self): self.exercise(gate_fail='qualify_build')
    def test_host_failure_before_sdk_import(self): self.exercise(gate_fail='host_preflight')
    def test_anchor_failure_before_sdk_import(self): self.exercise(gate_fail='qualify_anchor')
    def test_preflight_only_never_imports_sdk(self): self.exercise(preflight_only=True)


class GuardTests(unittest.TestCase):
    def test_optimized_python_rejected_before_package_io(self):
        with patch.object(driver.sys, 'flags', types.SimpleNamespace(optimize=1)):
            with self.assertRaisesRegex(ValueError, 'assertions enabled'):
                driver.verify_package()

    def test_unknown_mode_or_rows(self):
        for rows, mode in ((0, 'off'), (5, 'on'), (2, 'on'), (3, 'original'), (3, 'exact')):
            with self.assertRaisesRegex(ValueError, 'Unknown geometry'):
                driver.run('.', '.', rows, mode)

    def test_capture_cannot_be_inside_compiled_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, 'separate'):
                driver.run(root, root / 'capture', 3, 'off')
            self.assertFalse((root / 'capture').exists())

    def test_unknown_qualification_geometry_rejected_before_io(self):
        with self.assertRaisesRegex(ValueError, 'R1/R3'):
            driver.qualify_build(None, None, 'off', None, None)
        with self.assertRaisesRegex(ValueError, 'R1/R3'):
            driver.qualify_anchor(None, None, None)

    def test_manifest_rejects_unsafe_path(self):
        for name in ('../escape', '/absolute', 'folder\\file', 'C:relative', 'a//b'):
            with self.subTest(path=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                driver.write_json(root / 'package_manifest.json', {'schema': 'test',
                    'files': [{'path': name, 'bytes': 0, 'sha256': ''}]})
                with self.assertRaisesRegex(ValueError, 'Unsafe manifest path'):
                    driver.verified_manifest(root, 'test')

    def test_exact_three_support_files_required(self):
        pre = {'bin/pe.elf': {'bytes': 1, 'sha256': 'a'}}
        support = {name: {'bytes': 2, 'sha256': name} for name in driver.GENERATED_FILES}
        post = {**pre, **support}
        record = driver.materialization_record(pre, post, support)
        self.assertEqual(record['added_runtime_files'], support)
        for bad in ({**post, 'extra': {}}, {key: item for key, item in post.items() if key != 'generated/coord.elf'},
                    {**post, 'bin/pe.elf': {'bytes': 3, 'sha256': 'changed'}}):
            with self.assertRaises(ValueError):
                driver.materialization_record(pre, bad, support)
        wrong = {**support, 'generated/coord.elf': {'bytes': 2, 'sha256': 'other'}}
        with self.assertRaisesRegex(ValueError, 'support ELF identity'):
            driver.materialization_record(pre, {**pre, **wrong}, support)

    def test_parity_excludes_only_four_times(self):
        _, core, _ = fixture(driver.THREE_ROWS, True)
        anchor = {key: value.copy() for key, value in core.items()}
        for key in driver.TIME_FIELDS:
            core[key].flat[0] ^= np.uint16(1)
        self.assertEqual(driver.compare_science(core, anchor)['field_count'], 22)
        core['gathered_p'][0, 0] += np.float32(1)
        with self.assertRaises(AssertionError):
            driver.compare_science(core, anchor)
        core['unexpected'] = np.zeros(1)
        with self.assertRaisesRegex(ValueError, 'ABI'):
            driver.compare_science(core, anchor)

    def test_u16_staging_rejects_large_halfword(self):
        with patch.object(driver.base, 'read_pe', return_value=np.full((35, 330), 65536, np.uint32)):
            with self.assertRaisesRegex(ValueError, 'halfword'):
                driver.read_time_words(None, None, 330, driver.THREE_ROWS, 16, 'F')

    def build_case(self, mutation=None, repeat=False, mode='on', rows=3):
        layout = driver.ONE_ROW if rows == 1 else driver.THREE_ROWS
        arm = f'r{rows}-{mode}'
        items = [{'name': '.text', 'address': 0, 'bytes': 64, 'type': 1},
                 {'name': '.bss', 'address': 64, 'bytes': 128, 'type': 8}]
        memory = types.SimpleNamespace(sections=lambda path: items)
        package = {'package_manifest_sha256': 'test-package'}
        with tempfile.TemporaryDirectory(prefix='qeq-spmv-profile-build-test-') as temporary:
            root = Path(temporary)
            build = root / 'builds' / arm
            (build / 'bin').mkdir(parents=True)
            (root / 'generated').mkdir()
            for name in driver.SOURCE_NAMES:
                driver.write_json(root / 'generated' / name, {'synthetic_source': name})
            support = root / 'parent_evidence/builds' / f'r{rows}'
            (support / 'generated').mkdir(parents=True)
            for name in driver.GENERATED_FILES:
                driver.write_json(support / name, {'synthetic_support': name})
            for index in range(layout.npe):
                driver.write_json(build / 'bin' / f'out_{index}_0.elf', {'synthetic_pe': index})
            params = {key: str(value) for key, value in {
                'width': layout.width, 'height': layout.height, 'N': 105, 'ROWS_PER_PE': rows, 'MAX_DEGREE': 66,
                'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8, 'MAX_GATHER_RECORDS': 128,
                'ENABLE_PROFILE': int(mode == 'on')}.items()}
            driver.write_json(build / 'out.json', {'params': params})
            pre = driver.inventory(build)
            record = {'schema': 'qeq-multirow-spmv-profile-build-v1', 'arm': arm,
                'params': params, 'preload_inventory': pre, 'physical_pes': layout.npe,
                'package_manifest_sha256': package['package_manifest_sha256'],
                'source_sha256': {name: driver.sha(root / 'generated' / name) for name in driver.SOURCE_NAMES},
                'per_pe_memory': [{'file': path.name, 'sections': items, 'low_memory_high_water_bytes': 192}
                                  for path in sorted((build / 'bin').glob('*.elf'))],
                'max_low_memory_high_water_bytes': 192}
            if mutation == 'memory': record['max_low_memory_high_water_bytes'] = 193
            if mutation == 'source': record['source_sha256']['pe_spmv_profile.csl'] = 'changed'
            if mutation == 'package': record['package_manifest_sha256'] = 'different'
            if mutation == 'mode': record['params'] = {**params, 'ENABLE_PROFILE': '0'}
            driver.write_json(root / 'builds' / (arm + '-qualification.json'), record)
            if repeat:
                (build / 'generated').mkdir()
                for name in driver.GENERATED_FILES:
                    driver.write_json(build / name, {'synthetic_support': name})
                post = driver.materialization_record(pre, driver.inventory(build), {
                    name: {'bytes': (support / name).stat().st_size, 'sha256': driver.sha(support / name)}
                    for name in driver.GENERATED_FILES})
                driver.write_json(root / 'builds' / (arm + '-postload.json'), post)
            if mutation == 'inventory': driver.write_json(build / 'extra.json', {'unknown': True})
            with patch.object(driver, 'ROOT', root):
                if mutation:
                    with self.assertRaises(ValueError):
                        driver.qualify_build(build, layout, mode, package, memory)
                else:
                    result = driver.qualify_build(build, layout, mode, package, memory)
                    self.assertEqual(result['arm'], arm)
                    self.assertEqual(result['expected_inventory'], driver.inventory(build))
                    self.assertEqual(result['prior_postload'] is not None, repeat)
                    self.assertEqual(result['qualification']['max_low_memory_high_water_bytes'], 192)

    def test_preload_build_qualification(self): self.build_case()
    def test_off_preload_build_qualification(self): self.build_case(mode='off')
    def test_postload_repeat_qualification(self): self.build_case(repeat=True)
    def test_r1_preload_build_qualification(self): self.build_case(rows=1)
    def test_r1_off_preload_build_qualification(self): self.build_case(mode='off', rows=1)
    def test_r1_postload_repeat_qualification(self): self.build_case(repeat=True, rows=1)
    def test_r1_compiled_mode_mismatch_rejected(self): self.build_case(mutation='mode', rows=1)
    def test_r1_unknown_build_file_rejected(self): self.build_case(mutation='inventory', rows=1)
    def test_memory_record_tamper_rejected(self): self.build_case(mutation='memory')
    def test_source_identity_tamper_rejected(self): self.build_case(mutation='source')
    def test_package_identity_tamper_rejected(self): self.build_case(mutation='package')
    def test_compiled_mode_mismatch_rejected(self): self.build_case(mutation='mode')
    def test_unknown_build_file_rejected(self): self.build_case(mutation='inventory')


if __name__ == '__main__':
    unittest.main()
