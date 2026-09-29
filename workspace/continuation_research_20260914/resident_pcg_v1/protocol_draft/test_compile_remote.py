"""Test pure remote source contracts and syntax without importing its runner."""
import ast
import copy
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = (HERE / 'compile_remote.py').read_bytes()
TREE = ast.parse(RAW, filename='compile_remote.py')
CONSTANTS = {}
for node in TREE.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        if node.targets[0].id in ('ABI', 'INITIALIZER_SHA', 'STATIC_LIMIT'):
            CONSTANTS[node.targets[0].id] = ast.literal_eval(node.value)
PURE = ast.Module(body=[node for node in TREE.body if isinstance(node, ast.FunctionDef)
                       and node.name in ('need', 'check_source_relationships')], type_ignores=[])
exec(compile(PURE, 'compile-remote-pure-contract', 'exec'), CONSTANTS)
CHECK = CONSTANTS['check_source_relationships']


class CompileRemoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = HERE / 'candidate-v1'
        cls.generation = json.loads((c / 'manifest.json').read_text())
        cls.initializer = json.loads((c / 'provenance/initializer-manifest.json').read_text())
        cls.source = json.loads((c / 'source/source-manifest.json').read_text())
        cls.package = dict(files=cls.generation['files'],
                           source_kernel_sha256=cls.generation['files']['source/kernel.csl']['sha256'],
                           source_layout_sha256=cls.generation['files']['source/layout.csl']['sha256'])

    def data(self):
        return tuple(copy.deepcopy(x) for x in (self.package, self.generation, self.initializer, self.source))

    def test_actual_candidate_source_contract(self):
        result = CHECK(*self.data())
        self.assertEqual(result['matrix_initializers_unchanged'], 1000)
        self.assertEqual(result['supporting_csl_files_unchanged'], 6)

    def test_kernel_pin_mismatch_rejected(self):
        p, g, i, s = self.data()
        p['source_kernel_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'kernel/layout'):
            CHECK(p, g, i, s)

    def test_coefficient_source_change_rejected_even_if_package_matches(self):
        p, g, i, s = self.data()
        name = 'source/matrix/pe_0000.csl'
        p['files'][name]['sha256'] = g['files'][name]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'remain unchanged'):
            CHECK(p, g, i, s)

    def test_missing_matrix_rejected(self):
        p, g, i, s = self.data()
        del p['files']['source/matrix/pe_0999.csl']
        with self.assertRaisesRegex(ValueError, 'inventory'):
            CHECK(p, g, i, s)

    def test_wrong_final_abi_rejected(self):
        p, g, i, s = self.data()
        g['abi']['pilot_h_trace']['words_per_pe'] = 144
        with self.assertRaisesRegex(ValueError, 'ABI'):
            CHECK(p, g, i, s)

    def test_stale_baseline_source_manifest_rejected(self):
        p, g, i, s = self.data()
        s['outputs']['kernel.csl'] = i['sources']['kernel.csl']
        with self.assertRaisesRegex(ValueError, 'actual generated'):
            CHECK(p, g, i, s)

    def test_source_generation_execution_claim_rejected(self):
        p, g, i, s = self.data()
        g['compiler_invocations'] = 1
        with self.assertRaisesRegex(ValueError, 'Host-only'):
            CHECK(p, g, i, s)

    def test_static_reserve_is_1024_bytes(self):
        self.assertEqual(CONSTANTS['STATIC_LIMIT'], 49152 - 1024)
        text = RAW.decode()
        self.assertIn("memory['max_low_memory_end'] <= STATIC_LIMIT", text)
        self.assertIn("initializers['compute_images'] == 1000", text)
        self.assertIn("memory['stored_compute_images'] == 1000", text)

    def test_single_compile_command_no_runtime_call(self):
        calls = [n for n in ast.walk(TREE) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == 'support' and n.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.literal_eval(calls[0].args[0]), 'compile')
        self.assertEqual(ast.literal_eval(calls[0].args[2]), 1200)
        imported = [n.module for n in ast.walk(TREE) if isinstance(n, ast.ImportFrom)]
        self.assertNotIn('cerebras.sdk.runtime.sdkruntimepybind', imported)

    def test_complete_runner_python_syntax(self):
        compile(RAW, 'compile_remote.py', 'exec')


if __name__ == '__main__':
    unittest.main(verbosity=2)
