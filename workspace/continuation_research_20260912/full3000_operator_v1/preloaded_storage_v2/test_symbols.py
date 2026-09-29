"""Exact CSL symbol spelling regression tests; no SDK or ELF writes."""
import json
from pathlib import Path
import struct
import unittest
import elf_initializers as e

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def symbol_table(data):
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, h[5]+h[10]*i) for i in range(h[11])]
    sym = next(s for s in sections if s[1] == 2)
    st = sections[sym[6]]
    strings = data[st[4]:st[4]+st[5]]
    entries = []
    for offset in range(sym[4], sym[4]+sym[5], 24):
        fields = struct.unpack_from('<IBBHQQ', data, offset)
        entries.append((offset, fields, e.string(strings, fields[0])))
    return st, entries


class ExactSymbolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = next((BASE / 'preloaded-compile-v1/retrieved/build/bin').glob('*.elf'))
        cls.raw = cls.path.read_bytes()
        cls.manifest = json.loads((BASE / 'preloaded_v1/initializer-manifest.json').read_text())

    def test_accept_only_exact_bare_or_observed_csl_spellings(self):
        for name in e.MATRIX:
            self.assertEqual(e.canonical_matrix_symbol(name), name)
            for marker in ('32', '33'):
                self.assertEqual(e.canonical_matrix_symbol('$$csl_base_address$$'+marker+'$$'+name), name)
        for name in ('x.mat_vals_buf', '$$csl_base_address$$x$$mat_vals_buf',
                     '$$csl_base_address$$-32$$mat_vals_buf', '$$csl_base_address$$32$$mat_vals_bufx',
                     '$$csl_base_address$$32$$mat_vals_buf\n', '$$csl_base_address$$32$$output_bits',
                     'x$$csl_base_address$$32$$mat_vals_buf', '$$csl_Base_address$$32$$mat_vals_buf'):
            self.assertIsNone(e.canonical_matrix_symbol(name))

    def test_actual_complete_payload_has_one_expected_owner(self):
        parsed = e.initialized_objects(self.raw)
        matches = [t for t in self.manifest['tiles'] if t['payload_sha256'] == parsed['payload_sha256']]
        self.assertEqual(len(matches), 1)
        self.assertEqual(set(parsed['objects']), set(e.MATRIX))
        self.assertTrue(parsed['objects']['y_rows_init_buf']['elf_symbol_name'].startswith('$$csl_base_address$$'))
        for name, obj in parsed['objects'].items():
            self.assertEqual(obj['sha256'], matches[0]['arrays'][name]['sha256'])

    def test_duplicate_same_address_alias_is_rejected(self):
        _, symbols = symbol_table(self.raw)
        wanted = next(fields for _, fields, name in symbols if name == 'mat_vals_buf')
        victim = next(offset for offset, _, name in reversed(symbols) if e.canonical_matrix_symbol(name) is None)
        altered = bytearray(self.raw)
        struct.pack_into('<IBBHQQ', altered, victim, *wanted)
        with self.assertRaisesRegex(ValueError, 'Unique matrix object'):
            e.initialized_objects(altered)

    def test_near_matching_actual_name_is_not_silently_accepted(self):
        st, symbols = symbol_table(self.raw)
        _, fields, name = next(x for x in symbols if 'csl_base_address' in x[2] and x[2].endswith('y_rows_init_buf'))
        altered = bytearray(self.raw)
        altered[st[4]+fields[0]+2] = ord('d')
        with self.assertRaisesRegex(ValueError, 'All nine matrix object symbols'):
            e.initialized_objects(altered)

    def test_wrong_declared_extent_remains_rejected(self):
        _, symbols = symbol_table(self.raw)
        offset, fields, _ = next(x for x in symbols if x[2] == 'mat_vals_buf')
        altered = bytearray(self.raw)
        fields = list(fields); fields[-1] -= 4
        struct.pack_into('<IBBHQQ', altered, offset, *fields)
        with self.assertRaisesRegex(ValueError, 'Exact declared object size'):
            e.initialized_objects(altered)

    def test_coefficient_corruption_changes_full_payload_identity(self):
        parsed = e.initialized_objects(self.raw)
        altered = bytearray(self.raw)
        altered[parsed['objects']['mat_vals_buf']['file_offset']] ^= 1
        corrupt = e.initialized_objects(altered)
        self.assertNotIn(corrupt['payload_sha256'], e.verify_manifest(self.manifest))


if __name__ == '__main__':
    unittest.main(verbosity=2)
