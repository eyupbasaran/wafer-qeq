"""Offline source/data tests. These do not qualify compiled arithmetic/runtime."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import unittest

import numpy as np

import derive as d

OUT = d.HERE / 'candidate-v1'


def function(code, name):
    start = code.index('fn ' + name + '(')
    lexical = re.sub(r'//[^\n]*|"(?:[^"\\]|\\.)*"', lambda m: ' ' * len(m[0]), code)
    cursor = lexical.index('{', start) + 1
    depth = 1
    while depth:
        depth += (lexical[cursor] == '{') - (lexical[cursor] == '}')
        cursor += 1
    return code[start:cursor]


def phase_ast(code):
    body = function(code, 'outgoing_phase')
    body = body[body.index('@comptime_assert(owner < 35);') + len('@comptime_assert(owner < 35);'):].strip()
    tokens = re.findall(r'\d+|\w+|[<{}();]', body)
    pos = 0
    def take(word=None):
        nonlocal pos
        val = tokens[pos]; pos += 1
        if word is not None:
            d.need(val == word, 'ownership AST syntax ' + word)
        return val
    def statement():
        word = take()
        if word == 'return':
            value = int(take()); take(';'); return value
        d.need(word == 'if', 'ownership AST if')
        take('('); take('owner'); take('<'); pivot = int(take()); take(')')
        take('{'); left = statement(); take('}'); take('else'); take('{'); right = statement(); take('}')
        return pivot, left, right
    result = statement(); take('}')
    d.need(pos == len(tokens), 'ownership AST fully consumed')
    return result


def phase_eval(node, owner):
    while isinstance(node, tuple):
        pivot, left, right = node
        node = left if owner < pivot else right
    return node


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((OUT / 'manifest.json').read_text())
        cls.host, cls.lineage = d.exact_data()
        cls.kernel = (OUT / 'source/kernel.csl').read_text()
        cls.parent = (d.BASE / 'source/kernel.csl').read_text()
        cls.native = (OUT / 'source/hypersparse_spmv/pe.csl').read_text()
        cls.tiles = [d.parse_matrix((OUT / 'source' / f'matrix/pe_{i:04d}.csl').read_text()) for i in range(35)]
        cls.owners = json.loads((OUT / 'ownership.json').read_text())

    def test_01_closed_inventory_and_hashes(self):
        self.assertEqual(44, len(self.manifest['sources']))
        actual = {p.relative_to(OUT / 'source').as_posix() for p in (OUT / 'source').rglob('*') if p.is_file()}
        self.assertEqual(actual, set(self.manifest['sources']))
        for name, record in self.manifest['sources'].items():
            self.assertEqual(record, d.identity((OUT / 'source' / name).read_bytes()))
        for name, record in self.manifest['artifacts'].items():
            self.assertEqual(record, d.identity((OUT / name).read_bytes()))

    def test_02_exact_export_H64_H32_chi_and_cold_inputs(self):
        self.assertEqual(self.manifest['provenance'], self.lineage)
        with np.load(OUT / 'inputs.npz', allow_pickle=False) as z:
            self.assertEqual(z.files, ['pilot_input_bits'])
            bits = z['pilot_input_bits']
        self.assertEqual(bits.shape, (7, 5, 6))
        self.assertEqual(bits.dtype, np.dtype('<u4'))
        np.testing.assert_array_equal(bits[:, :, :3].reshape(105), self.host['chi32'].view('<u4'))
        np.testing.assert_array_equal(bits[:, :, 3:].reshape(105), self.host['B'].view('<u4'))
        self.assertIn('pilot_q[j] = 0.0;', function(self.kernel, 'pilot_start'))
        self.assertEqual(self.manifest['inactive_atom_padding'], 0)

    def test_03_every_literal_of_all35_tiles_and_global_decode(self):
        packed = d.pack_matrix(self.host['H32'])
        for owner in range(35):
            for name in d.MATRIX_SPEC:
                self.assertEqual(self.tiles[owner][name].tobytes(), packed[owner][name].tobytes())
                self.assertEqual(self.manifest['tiles'][owner]['arrays'][name], d.identity(packed[owner][name].tobytes()))
        np.testing.assert_array_equal(d.decode_tiles(self.tiles).view('<u4'), self.host['H32'].view('<u4'))
        self.assertEqual(sum(int(t['local_nnz'][0]) for t in self.tiles), 4239)
        self.assertEqual(max(int(t['local_nnz'][0]) for t in self.tiles), 294)

    def test_04_initializer_mutation_rejected(self):
        bad = copy.deepcopy(self.tiles)
        bad[0]['mat_vals_buf'].view('<u4')[0] ^= 1
        self.assertFalse(np.array_equal(d.decode_tiles(bad).view('<u4'), self.host['H32'].view('<u4')))
        bad = copy.deepcopy(self.tiles)
        bad[0]['mat_col_loc_buf'][0] = 1
        with self.assertRaisesRegex(ValueError, 'CSC column bounds'):
            d.decode_tiles(bad)

    def test_05_all35_unique_matrix_payloads(self):
        identifiers = [hashlib.sha256(b''.join(t[n].tobytes() for n in d.MATRIX_SPEC)).hexdigest() for t in self.tiles]
        self.assertEqual(len(set(identifiers)), 35)

    def test_06_compile_time_ownership_source_tree_all35(self):
        source = (OUT / 'source/ownership_layout.csl').read_text()
        tree = phase_ast(source)
        self.assertEqual([phase_eval(tree, i) for i in range(35)], [r['send_phase'] for r in self.owners['owners']])
        self.assertIn('const WIDTH: u16 = 5;', source)
        self.assertIn('const HEIGHT: u16 = 7;', source)
        self.assertIn('const source: u16 = HEIGHT * px + py;', source)
        self.assertIn('const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;', source)

    def test_07_all35_transpose_and_three_phases(self):
        words = np.arange(105, dtype=np.uint32).reshape(35, 3)
        received = np.full((35, 3), 0xdeadbeef, dtype=np.uint32)
        owners = self.owners['owners']
        for rec in owners:
            r = rec['owner']; target = rec['destination_owner']; source = rec['source_owner']
            self.assertEqual(owners[target]['source_owner'], r)
            self.assertEqual(owners[source]['destination_owner'], r)
            self.assertEqual(rec['receive_phase'], owners[source]['send_phase'])
            if rec['local_copy']:
                self.assertEqual(r, target)
                self.assertEqual(rec['send_phase'], 3)
                received[r] = words[r]
            else:
                self.assertNotEqual(rec['send_phase'], rec['receive_phase'])
        for phase in range(3):
            senders = [r for r in owners if r['send_phase'] == phase]
            active = set()
            for rec in senders:
                r, t = rec['owner'], rec['destination_owner']
                self.assertNotIn(r, active); self.assertNotIn(t, active)
                active.update((r, t)); received[t] = words[r]
            self.assertEqual(len(senders), [16, 16, 0][phase])
        for y in range(7):
            for x in range(5):
                np.testing.assert_array_equal(received[5*y+x], np.arange(21*x+3*y, 21*x+3*y+3))
        self.assertEqual(self.owners['local_copies'], 3)

    def test_08_full_ownership_to_native_columns_and_output_rows(self):
        # Every original vector element is mapped exactly, including boundaries.
        words = np.arange(105).reshape(35, 3)
        transposed = np.stack([words[r['source_owner']] for r in self.owners['owners']]).reshape(7, 5, 3)
        for x in range(5):
            np.testing.assert_array_equal(transposed[:, x, :].reshape(21), np.arange(21*x, 21*x+21))
        for y in range(7):
            for x in range(5):
                expected = np.arange(15*y+3*x, 15*y+3*x+3)
                np.testing.assert_array_equal(words[5*y+x], expected)

    def test_09_all35_layout_instances_and_params(self):
        layout = (OUT / 'source/layout.csl').read_text()
        blocks = re.findall(r'const pcol_id: u16 = (\d+);\s+const prow_id: u16 = (\d+);.*?\.initialization_module = "matrix/pe_(\d+)\.csl"', layout, re.S)
        self.assertEqual(blocks, [(str(i%5), str(i//5), f'{i:04d}') for i in range(35)])
        self.assertEqual(layout.count('@set_tile_code('), 35)
        self.assertEqual(self.manifest['compiler_params'], d.PARAMS)
        self.assertIn('px == 4 and py == 6', self.kernel)
        self.assertIn('@as(f32, 16) else @as(f32, 0)', self.kernel)

    def test_10_controller_is_exact_parent_except_required_dimensions_ABI(self):
        names = re.findall(r'\bfn (pilot_\w+)\(', self.parent)
        changed = set()
        for name in names:
            old, new = function(self.parent, name), function(self.kernel, name)
            if old != new:
                changed.add(name)
                expected = old.replace('pilot_div(total, 3000.0)', 'pilot_div(total, 105.0)')
                expected = expected.replace('collective[1] != 1000.0', 'collective[1] != 35.0')
                expected = expected.replace('pilot_status[23] = 28;', 'pilot_status[23] = 29;').replace('qfp_root(1, 28);', 'qfp_root(1, 29);')
                self.assertEqual(new, expected, name)
        self.assertEqual(changed, {'pilot_project', 'pilot_barrier_done', 'pilot_start'})
        for text in ['PILOT_MAX_UPDATES: u32 = 200', 'PILOT_MAX_H: u32 = 400',
                     'PILOT_ONLINE_TOL: f32 = 5.0e-7', '0.000000059604644775390625',
                     'pilot_status[5] % 16', 'run_config[1] = 0;', 'noinline fn pilot_inspect']:
            self.assertIn(text, self.kernel)

    def test_11_operator_math_and_communication_unchanged_except_dimensions(self):
        parent_native = (d.BASE / 'source/hypersparse_spmv/pe.csl').read_text()
        changed = []
        for name in re.findall(r'\bfn (\w+)\(', parent_native):
            old, new = function(parent_native, name), function(self.native, name)
            if old != new:
                changed.append(name)
                expected = old
                for a,b in [('0x01ffffff','0x0000007f'), ('24 - prow_id','6 - prow_id'),
                            ('40 * @as(u32, prow_id)','5 * @as(u32, prow_id)'),
                            ('@range(u16, 75)','@range(u16, 21)'), ('@range(u16, 241)','@range(u16, 31)'),
                            ('low > 72','low > 18'), ('@range(u16, 240)','@range(u16, 30)'),
                            ('x=0..39','x=0..4'), ('121 + row','16 + row'),
                            ('pcol_id == 39','pcol_id == 4'), ('@range(u16, 121)','@range(u16, 16)'),
                            ('pcol_id < 39','pcol_id < 4')]:
                    expected = expected.replace(a,b)
                self.assertEqual(new, expected, name)
        self.assertTrue(changed)
        for name in ['hypersparse_spmv/layout.csl', 'third_party/cerebras_allreduce/layout.csl', 'third_party/cerebras_allreduce/pe.csl']:
            self.assertEqual((OUT / 'source' / name).read_bytes(), (d.BASE / 'source' / name).read_bytes())

    def test_12_no_inherited_admission_or_execution_tools(self):
        for name in ['compiled_fit', 'runtime_qualified', 'publication_claim', 'all_3000_success_claim', 'reference_q_input']:
            self.assertFalse(self.manifest[name])
        tree = ast.parse((d.HERE / 'derive.py').read_text())
        imports = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        imports += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        self.assertFalse(any(x and x.startswith(('subprocess','socket','cerebras')) for x in imports))
        source = (d.HERE / 'derive.py').read_text()
        self.assertNotRegex(source, r"z\[['\"]source_charges['\"]\]")


if __name__ == '__main__':
    unittest.main(verbosity=2)
