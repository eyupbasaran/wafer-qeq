"""Bounded structural/address-model checks; no CSL compiler or runtime."""
import json
import re
import struct
import unittest
from pathlib import Path
import generate as g


def function(text, name):
    match = re.search(r'^(?:fn|task) '+re.escape(name)+r'\(', text, re.M)
    if match is None:
        raise AssertionError('Missing function '+name)
    start = text.index('{', match.start())
    # Comments contain braces; strip comments while retaining byte offsets.
    code = re.sub(r'//[^\n]*', lambda m: ' '*len(m.group()), text)
    depth = 1
    pos = start+1
    while depth:
        if code[pos] == '{': depth += 1
        if code[pos] == '}': depth -= 1
        pos += 1
    return text[match.start():pos]


def normalize_accesses(text):
    # Independent narrow reverse normalization of scalar pointer syntax only.
    text = text.replace('y_vals_buf: [*]f32', 'y_vals_buf: *[max_local_nnz_rows]f32')
    text = text.replace('y_vals_buf[', '(y_vals_buf.*)[')
    text = text.replace('= @ptrcast([*]f32, &y_vals_west_buf);', '= &y_vals_west_buf;')
    text = text.replace('= @ptrcast([*]f32, &y_vals_east_buf);', '= &y_vals_east_buf;')
    for direction in ('north', 'south'):
        name = 'y_vals_'+direction+'_buf'
        text = text.replace('('+name+',', '(&'+name+',')
        text = text.replace('= '+name+';', '= &'+name+';')
    return text


class OverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = g.originals()
        cls.raw, cls.changes = g.transform(cls.before[g.PE])
        cls.old = cls.before[g.PE].decode('utf8')
        cls.new = cls.raw.decode('utf8')
        cls.saved = g.HERE/'source-v1'

    def test_saved_generation_and_only_one_changed_csl(self):
        for name, old in self.before.items():
            expected = self.raw if name == g.PE else old
            self.assertEqual((self.saved/name).read_bytes(), expected, name)
        changed = [name for name, old in self.before.items() if (self.saved/name).read_bytes() != old]
        self.assertEqual(changed, [g.PE])

    def test_generator_is_deterministic_and_fail_closed(self):
        self.assertEqual(g.transform(self.before[g.PE]), (self.raw, self.changes))
        with self.assertRaisesRegex(ValueError, 'Exact baseline PE'):
            g.transform(self.before[g.PE]+b'\n')

    def test_no_clobber_or_escape(self):
        before = {p.relative_to(self.saved): p.read_bytes() for p in self.saved.rglob('*') if p.is_file()}
        with self.assertRaises(FileExistsError):
            g.generate_to(self.saved)
        after = {p.relative_to(self.saved): p.read_bytes() for p in self.saved.rglob('*') if p.is_file()}
        self.assertEqual(after, before)
        with self.assertRaisesRegex(ValueError, 'fresh direct child'):
            g.generate_to(g.BASE)

    def test_manifest_claims_and_identities(self):
        manifest = json.loads((self.saved/'source-manifest.json').read_text())
        self.assertEqual(manifest['status'], 'GENERATED_UNCOMPILED_MEMORY_OVERLAY_A')
        self.assertFalse(manifest['compiled'])
        self.assertFalse(manifest['simulator_executed'])
        self.assertEqual(manifest['raw_backing_reduction_bytes'], 960)
        self.assertIsNone(manifest['measured_linked_reduction_bytes'])
        for name in self.before:
            self.assertEqual(manifest['outputs'][name], g.identity((self.saved/name).read_bytes()))

    def test_exact_one_arena_and_no_removed_backings(self):
        self.assertEqual(self.new.count('var hq_packet = @zeros([241]u32);'), 1)
        self.assertNotRegex(self.new, r'var y_vals_(?:north|south)_buf\s*=\s*@zeros')
        self.assertIn('const y_vals_north_buf = @ptrcast([*]f32, &hq_packet[0]);', self.new)
        self.assertIn('const y_vals_south_buf = @ptrcast([*]f32, &hq_packet[120]);', self.new)
        self.assertIn('@comptime_assert(max_local_nnz_rows == 120)', self.new)
        self.assertEqual(2*120*4+241*4-241*4, 960)

    def test_every_function_preserved_modulo_scalar_pointer_syntax(self):
        old_names = re.findall(r'^(?:fn|task) (\w+)\(', self.old, re.M)
        self.assertEqual(old_names, re.findall(r'^(?:fn|task) (\w+)\(', self.new, re.M))
        self.assertEqual(len(old_names), len(set(old_names)))
        for name in old_names:
            self.assertEqual(normalize_accesses(function(self.new, name)), function(self.old, name), name)

    def test_all_kahan_function_bodies_identical(self):
        for name in ('sign_flip', 'hq_error', 'hq_regular', 'hq_add', 'hq_multiply', 'hq_tag',
                     'reset_hq', 'gather_chunk', 'begin_carry', 'compute_block', 'begin_west_receive',
                     'commit_and_return', 'complete_hq', 'start_h'):
            self.assertEqual(function(self.new, name), function(self.old, name), name)

    def test_no_many_pointer_dereference_or_pointer_to_pointer(self):
        self.assertNotIn('(y_vals_buf.*)', self.new)
        self.assertNotIn('y_vals_buf: *[max_local_nnz_rows]f32', self.new)
        self.assertNotIn('&y_vals_north_buf', self.new)
        self.assertNotIn('&y_vals_south_buf', self.new)
        self.assertEqual(self.new.count('y_vals_buf: [*]f32'), 4)

    def test_ordinary_buffer1_dsds_share_correct_arena_ranges(self):
        for name, target in (('west', 'hq_packet[i]'), ('east', 'hq_packet[120 + i]')):
            pattern = rf'const y_vals_{name}_buf1_dsd = @get_dsd\(mem1d_dsd, \.\{{(.*?)\n\}}\);'
            block = re.search(pattern, self.new, re.S).group(1)
            self.assertIn('.tensor_access = |i|{max_local_nnz_rows} -> '+target+',', block)
        # Buffer0 and both word-width offset expressions remain untouched.
        for direction in ('west', 'east'):
            self.assertIn(f'-> y_vals_{direction}_buf[i],', self.new)
            self.assertIn(f'tx_{direction}_buf_off[1], f32)', self.new)
        self.assertIn('.tensor_access = |i|{241} -> hq_packet[i],', self.new)
        self.assertIn('.tensor_access = |i|{121} -> hq_packet[i],', self.new)

    def test_routing_queues_tasks_and_move_instructions_unchanged(self):
        for token in ('@bind_local_task', '@initialize_queue', '@set_local_color_config',
                      '@get_dsr', '@mov16', '@mov32', '@fadds', '@fmuls'):
            pattern = re.escape(token)+r'\([^;]+;'
            self.assertEqual(re.findall(pattern, self.new), re.findall(pattern, self.old), token)

    def test_other_backing_allocations_remain_separate(self):
        old = re.findall(r'^var (\w+)\s*=\s*@zeros\(([^;]+);', self.old, re.M)
        new = dict(re.findall(r'^var (\w+)\s*=\s*@zeros\(([^;]+);', self.new, re.M))
        for name, declaration in old:
            if name in ('y_vals_north_buf', 'y_vals_south_buf'):
                self.assertNotIn(name, new)
            else:
                self.assertEqual(new[name], declaration, name)
        self.assertEqual(set(new), {name for name, _ in old}-{'y_vals_north_buf', 'y_vals_south_buf'})
        self.assertIn('var q_column_bits = @zeros([75]u32);', self.before['kernel.csl'].decode())

    def test_kahan_does_not_touch_ordinary_value_aliases(self):
        for name in ('compute_north_fn', 'compute_south_fn', 'compute_local_task', 'compute_done', 'zero_out_flags_and_data'):
            block = function(self.new, name)
            first_branch = block[block.index('if (h_mode == 1)'):block.index('        return;')]
            self.assertNotIn('y_vals_north_buf', first_branch)
            self.assertNotIn('y_vals_south_buf', first_branch)
        post = function(self.new, 'post_processing')
        self.assertIn('is_tx_east_active or is_tx_west_active or is_rx_east_active or is_rx_west_active', post)
        complete = function(self.new, 'complete_hq')
        self.assertIn('hq_rx_armed or hq_tx_armed', complete)
        tx = function(self.new, 'tx_east_task')
        self.assertLess(tx.index('hq_tx_armed = false'), tx.index('begin_west_receive()'))

    def test_byte_address_model_disjoint_ordinary_views(self):
        # Host byte model checks offset arithmetic, not compiler alias lowering.
        arena = bytearray(b'\xad'*964)
        for i in range(120):
            struct.pack_into('<f', arena, 4*i, float(i+1))
            struct.pack_into('<f', arena, 480+4*i, float(-(i+1)))
        for i in range(120):
            self.assertEqual(struct.unpack_from('<f', arena, 4*i)[0], i+1)
            self.assertEqual(struct.unpack_from('<f', arena, 480+4*i)[0], -(i+1))
        self.assertEqual(arena[960:964], b'\xad'*4)

    def test_byte_model_mixed_reset_and_separate_column(self):
        arena = bytearray(964)
        column = bytearray(struct.pack('<I', 0xdeadbeef)*75)
        for mode in (0, 1, 1, 0):
            arena[:] = struct.pack('<I', 0xdeadbeef)*241
            if mode:
                for i in range(241): struct.pack_into('<I', arena, i*4, 1000+i)
                self.assertEqual(struct.unpack_from('<I', arena, 960)[0], 1240)
            else:
                for i in range(240): struct.pack_into('<f', arena, i*4, 0.0)
                self.assertEqual(arena[:960], bytes(960))
                self.assertEqual(struct.unpack_from('<I', arena, 960)[0], 0xdeadbeef)
            self.assertEqual(column, bytearray(struct.pack('<I', 0xdeadbeef)*75))


if __name__ == '__main__':
    unittest.main(verbosity=2)
