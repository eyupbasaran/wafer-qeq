"""Fresh local-only review of new host gates; no real subprocess or SDK calls."""
import argparse
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import types
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / 'native192_timing_v1'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    out = p.parse_args().output
    out.mkdir()
    reviewed = ['simulator_driver.py', 'remote_runner.py', 'launch_tiny.py', 'elf_gate.py']
    pins = {name: digest(ROOT / name) for name in reviewed}
    assert pins['simulator_driver.py'] == '5bea3c5262504c5461d9a081cb3e0fc30b5e3e6262300b85ca40270ea34de921'

    # Preserve original tests. Adapt their namespace/status literals only in memory;
    # all process operations in this reviewed suite are mocks.
    old_test = OLD / 'review/test_host_gate_independent.py'
    source = old_test.read_text()
    source = source.replace('qeq-native192-timing-20260910-v1', 'qeq-native192-rowowned-timing-20260910-v1')
    source = source.replace('PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS', 'PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS')
    suite_module = types.ModuleType('rowowned_independent_host_review')
    suite_module.__file__ = str(ROOT / 'review/adapted_in_memory_only.py')
    exec(compile(source, str(old_test) + ':namespace-adapted', 'exec'), suite_module.__dict__)
    sibling = load('rowowned_host_fixture_models', ROOT / 'review/test_driver.py')
    suite_module.golden = sibling.golden
    d = suite_module.d

    class NewAbiTests(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            cls.meta, cls.arrays = d.load_fixture(ROOT / 'host/evidence-v1/manifest.json', ROOT / 'host/evidence-v1/arrays.npz')

        def test_every_new_field_rejects_signed_or_wrong_extent(self):
            names = ('x_tx_buf', 'transpose_status', 'transpose_init_result', 'transpose_phase_results', 'transpose_received')
            for name in names:
                for fault in ('dtype', 'extent', 'missing'):
                    raw = sibling.golden(2, 1, self.arrays, 's')
                    if fault == 'dtype':
                        raw[name] = raw[name].astype('i4' if raw[name].dtype.kind == 'u' else 'f8')
                    elif fault == 'extent':
                        raw[name] = raw[name][:, :, :-1]
                    else:
                        del raw[name]
                    with self.subTest(name=name, fault=fault), self.assertRaises(ValueError):
                        d.validate_epoch(raw, self.arrays, 2, 1, 's')

        def test_transposed_owner_map_and_unordered_lane_bits_are_rejected(self):
            arrays = {k: v.copy() for k, v in self.arrays.items()}
            arrays['native_y_global_ids'] = arrays['native_y_global_ids'].transpose(1, 0, 2).copy()
            with self.assertRaises(ValueError):
                d.contract(self.meta, arrays)
            arrays = {k: v.copy() for k, v in self.arrays.items()}
            arrays['input_x_s'] = arrays['input_x_s'][:, :, ::-1].copy()
            with self.assertRaises(ValueError):
                d.row_input_bits(arrays, 's')

        def test_no_new_host_upload_of_native_x_and_exact_complete_inventory(self):
            source_tree = ast.parse((ROOT / 'simulator_driver.py').read_text())
            uploads = [n for n in ast.walk(source_tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'upload']
            self.assertTrue(uploads)
            self.assertFalse(any(n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == 'x_tx_buf' for n in uploads))
            self.assertEqual(sum(n for n, _ in d.TIMING_SPEC.values()), 63)
            initial = sum(n for n, _ in d.MATRIX.values()) + 3
            per_epoch = 2 + 3 + sum(n for n, _ in d.TIMING_SPEC.values()) + 3 + 2
            final = sum(n for n, _ in d.MATRIX.values())
            self.assertEqual(64 * (initial + 6 * per_epoch + final), 92096)
            self.assertEqual(10 + 6 * (2 + 13 + 2) + 9, 121)

        def test_harness_delta_is_namespace_status_scope_only(self):
            old_runner = (OLD / 'remote_runner.py').read_text()
            expected = old_runner.replace('qeq-native192-timing-20260910-v1', 'qeq-native192-rowowned-timing-20260910-v1').replace('PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS', 'PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS')
            self.assertEqual((ROOT / 'remote_runner.py').read_text(), expected)
            self.assertEqual((ROOT / 'elf_gate.py').read_bytes(), (OLD / 'elf_gate.py').read_bytes())
            left, right = ast.parse((OLD / 'launch_tiny.py').read_text()), ast.parse((ROOT / 'launch_tiny.py').read_text())
            # Normalize the two reviewed literal changes; every other AST node must match.
            class Normalize(ast.NodeTransformer):
                def visit_Constant(self, node):
                    if isinstance(node.value, str):
                        if node.value.startswith('/home/ubuntu/qeq-native192-'):
                            return ast.Constant(value='REMOTE_NAMESPACE')
                        if node.value.startswith('SDK-derived qualified row-scratch native192 SpMV'):
                            return ast.Constant(value='REVIEWED_SCOPE')
                    return node
            self.assertEqual(ast.dump(Normalize().visit(left), include_attributes=False), ast.dump(Normalize().visit(right), include_attributes=False))

    suite = unittest.defaultTestLoader.loadTestsFromModule(suite_module)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(NewAbiTests))
    stream = io.StringIO()
    with contextlib.redirect_stderr(io.StringIO()):
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    assert pins == {name: digest(ROOT / name) for name in reviewed}
    (out / 'tests.txt').open('x').write(stream.getvalue())
    record = dict(status='PASS_INDEPENDENT_HOST_HARNESS_REVIEW' if result.wasSuccessful() else 'FAIL',
                  tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  source_pins=pins, audit_script_sha256=digest(Path(__file__)),
                  adapted_previous_test_sha256=digest(old_test), sibling_model_sha256=digest(ROOT / 'review/test_driver.py'),
                  scope='Read-only source identity and synthetic validator/process mocks only. No SSH, compiler, SDK, solver or METIS execution.')
    with (out / 'result.json').open('x') as f:
        json.dump(record, f, indent=2)
    print(stream.getvalue())
    print(json.dumps(record, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
