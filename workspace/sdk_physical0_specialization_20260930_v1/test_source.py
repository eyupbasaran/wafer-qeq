"""Closed source, preservation and adversarial tests; no native/network actions."""
import json
import re
import unittest
from pathlib import Path
import derive as d

PIN = 'c77b7995db2d84fbe3d45e6d20241cee379dc55ace4f1811c5706791e6854162'
C = d.H / 'candidate-v1'


def verify_files(parent, candidate):
    d.need(set(parent) == set(candidate), 'Closed exact source set')
    for name, original in parent.items():
        expected = d.transform(original) if name == d.PE else original
        d.need(candidate[name] == expected, 'Exact source transformation ' + name)
    return d.validate_native(parent[d.PE].decode(), candidate[d.PE].decode())


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent_manifest, cls.parent = d.read_base()
        raw = (C / 'manifest.json').read_bytes()
        d.need(d.ident(raw)['sha256'] == PIN, 'Frozen candidate manifest')
        cls.manifest = json.loads(raw)
        actual = {p.relative_to(C/'source').as_posix() for p in (C/'source').rglob('*') if p.is_file()}
        d.need(actual == set(cls.manifest['sources']), 'Exact candidate inventory')
        cls.files = {name:(C/'source'/name).read_bytes() for name in actual}
        for name, data in cls.files.items():
            d.need(d.ident(data) == cls.manifest['sources'][name], 'Candidate pin ' + name)

    def test_01_complete_source(self):
        self.assertEqual(len(self.files), 1009)
        self.assertTrue(verify_files(self.parent, self.files)['live_function_projection_exact'])

    def test_02_kernel_and_solver_identical(self):
        self.assertEqual(self.parent['kernel.csl'], self.files['kernel.csl'])
        self.assertEqual(d.call_contract(self.files['kernel.csl'].decode())[-1][1].split(',')[-1].strip(), '0')
        self.assertEqual(self.files['kernel.csl'].count(b'// QFP-BEGIN'), 1)

    def test_03_manifest_contract(self):
        for key in ('abi', 'compiler_params', 'checkpoint_period', 'max_h', 'max_updates',
                    'online_tolerance', 'neutrality_tolerance', 'initial_q', 'host_inputs', 'clock'):
            self.assertEqual(self.parent_manifest[key], self.manifest[key], key)
        self.assertEqual(self.manifest['schema'], d.SCHEMA)
        self.assertFalse(self.manifest['runtime_qualified'])
        self.assertFalse(self.manifest['compiled_fit'])
        self.assertFalse(self.manifest['publication_claim'])

    def test_04_neumaier_and_reset_preserved(self):
        before, after = d.functions(self.parent[d.PE].decode()), d.functions(self.files[d.PE].decode())
        for name in ('compensated_abs', 'compensated_add', 'post_processing', 'hq_error', 'hq_regular'):
            self.assertEqual(before[name][2], after[name][2], name)
        for text in ('for (@range(u16, 75)) |i| { (q_column_bits.*)[i] = HQ_POISON; }',
                     'for (@range(u16, 3)) |i| { (output_bits.*)[i] = HQ_POISON; }'):
            self.assertIn(text, after['reset_hq'][2])

    def test_05_all_shared_task_bindings_identical(self):
        for pattern in (r'@bind_local_task\([^;]+;', r'@bind_data_task\([^;]+;',
                        r'@export_symbol\([^;]+;'):
            for name in self.files:
                self.assertEqual(re.findall(pattern, self.parent[name].decode()),
                                 re.findall(pattern, self.files[name].decode()), name)

    def mutate(self, name, old, new):
        files = dict(self.files)
        self.assertEqual(files[name].count(old), 1)
        files[name] = files[name].replace(old, new)
        with self.assertRaises(ValueError):
            verify_files(self.parent, files)

    def test_06_reject_live_arithmetic_mutation(self):
        old = (b'const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];\n'
               b'            compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_north_buf[y_idx], product);')
        self.mutate(d.PE, old, old.replace(b'x_val *', b'x_val +'))

    def test_07_reject_poison_removal(self):
        self.mutate(d.PE, b'    for (@range(u16, 75)) |i| { (q_column_bits.*)[i] = HQ_POISON; }\n', b'')

    def test_08_reject_native_error_weakening(self):
        self.mutate(d.PE, b'if ((native_status.*)[19] < 65535)', b'if (false)')

    def test_09_reject_physical_one_call(self):
        kernel = self.files['kernel.csl'].decode().replace('&y_local_buf, epoch_config[0], 0);',
                                                        '&y_local_buf, epoch_config[0], 1);')
        with self.assertRaises(ValueError):
            d.call_contract(kernel)

    def test_10_reject_direct_spmv_entry(self):
        with self.assertRaises(ValueError):
            d.call_contract(self.files['kernel.csl'].decode() + '\nspmv_mod.spmv(&x, &y);\n')

    def test_11_reject_missing_or_added_source(self):
        files = dict(self.files)
        files.pop('layout.csl')
        with self.assertRaises(ValueError): verify_files(self.parent, files)
        files = dict(self.files)
        files['unexpected.csl'] = b''
        with self.assertRaises(ValueError): verify_files(self.parent, files)

    def test_12_reject_private_state_reintroduced(self):
        files = dict(self.files)
        files[d.PE] += b'\nvar hq_packet = @zeros([241]u32);\n'
        with self.assertRaises(ValueError): verify_files(self.parent, files)

    def test_13_reject_parent_identity_change(self):
        with self.assertRaises(ValueError): d.transform(self.parent[d.PE] + b'\n')

    def test_14_reject_static_live_buffer_change(self):
        files = dict(self.files)
        code = files[d.PE].decode()
        match = re.search(r'var y_corr_north_buf[^;]+;', code)
        self.assertIsNotNone(match)
        files[d.PE] = code[:match.start()].encode() + b'var y_corr_north_buf = @zeros([1]f32);' + code[match.end():].encode()
        with self.assertRaises(ValueError): verify_files(self.parent, files)

    def test_15_reject_task_binding_change(self):
        files = dict(self.files)
        files[d.PE] = files[d.PE].replace(b'@bind_local_task', b'@changed_local_task', 1)
        self.assertNotEqual(files[d.PE], self.files[d.PE])
        with self.assertRaises(ValueError): verify_files(self.parent, files)

    def test_16_exact_deletion_counts(self):
        before, after = self.parent[d.PE].decode(), self.files[d.PE].decode()
        self.assertEqual(before.count('if (h_mode == 1)'), 9)
        self.assertNotIn('if (h_mode == 1)', after)
        self.assertEqual(len(self.parent[d.PE])-len(self.files[d.PE]), 11963)
        self.assertEqual(set(d.functions(before))-set(d.functions(after)), set(d.DEAD_FUNCTIONS))


if __name__ == '__main__':
    unittest.main(verbosity=2)
