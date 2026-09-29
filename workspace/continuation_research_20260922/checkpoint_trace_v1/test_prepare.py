"""Offline byte-level checks for the simulator-only trace derivative."""
import hashlib
import json
from pathlib import Path
import unittest
import prepare as p


class TraceSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = p.tree(p.PARENT)
        cls.full = p.derive(cls.before)
        cls.selected = p.derive(cls.before, True)

    def reverse(self, raw, edits):
        for edit in reversed(edits):
            raw = p.replace_once(raw, edit['new'].encode(), edit['old'].encode())
        return raw

    def test_reversible_fragment_kernel_native(self):
        meta = json.loads(self.full['manifest.json'])
        fragment = self.reverse(self.full['solver_math.csl'], meta['edits']['solver_math.csl'])
        self.assertEqual(fragment, self.before['solver_math.csl'])
        kernel = self.reverse(self.full['source/kernel.csl'], meta['edits']['source/kernel.csl'])
        kernel = p.replace_once(kernel, self.full['solver_math.csl'], fragment)
        self.assertEqual(kernel, self.before['source/kernel.csl'])
        native = self.reverse(self.full['source/hypersparse_spmv/pe.csl'],
                              meta['edits']['source/hypersparse_spmv/pe.csl'])
        self.assertEqual(native, self.before['source/hypersparse_spmv/pe.csl'])

    def test_closed_payload_changes(self):
        excluded = {'manifest.json', 'source/source-manifest.json'}
        actual = {k for k in self.full if k not in excluded and self.full[k] != self.before.get(k)}
        self.assertEqual(actual, {'source/kernel.csl', 'source/hypersparse_spmv/pe.csl', 'solver_math.csl'})

    def test_matrix_inputs_routes_identical(self):
        names = [k for k in self.before if k.startswith(('source/matrix/', 'input/',
                 'source/third_party/')) or k.endswith(('layout.csl', 'protocol.csl'))]
        self.assertGreater(len(names), 1500)
        for name in names:
            self.assertEqual(self.full[name], self.before[name], name)

    def test_selected_grid_is_compile_only(self):
        meta = json.loads(self.selected['manifest.json'])
        self.assertTrue(meta['stub_grid_must_never_run'])
        self.assertEqual(meta['stub_count'], 1492)
        self.assertEqual(meta['real_owner_count'], 8)
        for key in ('source/kernel.csl', 'source/hypersparse_spmv/pe.csl', 'solver_math.csl'):
            self.assertEqual(self.selected[key], self.full[key])

    def test_unchanged_abi_budget_and_no_claim(self):
        meta = json.loads(self.full['manifest.json'])
        self.assertEqual(meta['abi'], json.loads(self.before['manifest.json'])['abi'])
        self.assertEqual(meta['static_limit_bytes'], 48128)
        self.assertEqual(meta['reserve_bytes'], 1024)
        self.assertFalse(meta['numerical_qualification'])
        self.assertFalse(meta['performance_claimed'])

    def test_logging_only_helper_effects(self):
        for helper in (p.ROOT_HELPER, p.NATIVE_HELPER):
            for forbidden in ('@activate', '@load_to_dsr', '@mov', '@export', '+=', 'unblock', 'return;'):
                self.assertNotIn(forbidden, helper)
            self.assertIn('noinline fn', helper)
            self.assertIn('print_string("\\n")', helper)
            self.assertNotIn('fmt', helper)
        self.assertIn('if (IS_ROOT)', p.ROOT_HELPER)
        self.assertIn('h_mode == 1', p.NATIVE_HELPER)
        for col in p.SAMPLE_COLUMNS:
            self.assertIn('pcol_id == ' + str(col), p.NATIVE_HELPER)

    def test_marker_budget_success(self):
        #30SUMcallbacks+terminal101,start,Hlaunch/Hdone3each,Q_READY,terminalunblock.
        root = 31 + 1 + 6 + 1 + 1
        carry = 2 * len(p.SAMPLE_COLUMNS) * 30
        meta = json.loads(self.full['manifest.json'])
        self.assertEqual(root + carry, meta['trace']['expected_success_lines'])
        self.assertLessEqual(root + carry, meta['trace']['marker_budget_lines'])

    def test_modified_parent_rejected(self):
        altered = dict(self.before)
        altered['input/arrays.npz'] += b'x'
        with self.assertRaisesRegex(ValueError, 'Authenticate every parent byte'):
            p.derive(altered)

    def test_all_outputs_authenticated(self):
        for files in (self.full, self.selected):
            manifest = json.loads(files['manifest.json'])
            self.assertEqual(manifest['files'], {k: p.ident(v) for k, v in files.items() if k != 'manifest.json'})
            self.assertEqual(manifest['sources'], {k[7:]: p.ident(v) for k, v in files.items() if k.startswith('source/')})

    def test_parent_unchanged(self):
        self.assertEqual(p.tree(p.PARENT), self.before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
