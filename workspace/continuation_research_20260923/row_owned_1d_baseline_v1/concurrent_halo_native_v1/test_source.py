"""Bounded fixture/source/callback tests; no SDK/compiler/network calls."""
import re
import unittest
from pathlib import Path
import numpy as np
import fixture as f
import prepare as p
from buffer_model import Model

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = f.build()
        cls.sources, _, cls.entries = p.sources()
        cls.kernel = cls.sources['kernel.csl'].decode()

    def test_fixed_fixture_and_bitset_bounds(self):
        s = self.b['schedule']; m = self.b['metadata']
        self.assertEqual((s.w, s.h, s.n, s.l), (4, 3, 36, 3))
        self.assertEqual(max(map(len, s.cols)), 15)
        self.assertTrue(self.b['dependency_dag']['acyclic'])
        self.assertEqual(self.b['bitset_proof']['bytes_per_PE'], 48)
        for name in ('local_masks', 'farther_masks'): self.assertFalse(np.any(m[name] & np.uint32(0xfffff000)))
        self.assertEqual(f.SEQUENCE, ((1, 1), (2, 2), (3, 1)))

    def test_full_three_epoch_four_buffer_model_both_callback_orders(self):
        for receive_first in (False, True):
            model = Model(self.b)
            for epoch, rhs in f.SEQUENCE:
                result = model.run(epoch, rhs, receive_first)
                self.assertTrue(result['all_bits_equal'])
                self.assertLess(result['events'], 2000)
            self.assertEqual(model.completed, 3)

    def test_pinned_independent_schedule_model(self):
        old = f.load('schedule')
        for receive_first in (False, True):
            sim = old.Simulation(self.b['schedule'], 1)
            for epoch, rhs in f.SEQUENCE:
                sim.rhs = rhs
                result = sim.run(f.source(epoch, rhs)[:, :rhs].copy(), epoch, receive_first)
                self.assertTrue(result['all_demanded_bits_equal'])
                self.assertTrue(result['local_stage_skew'])

    def test_stale_header_and_epoch_fail(self):
        with self.assertRaisesRegex(ValueError, 'header'): Model(self.b).run(1, 1, header_fault=True)
        model = Model(self.b)
        with self.assertRaisesRegex(ValueError, 'progression'): model.run(2, 2)
        model.run(1, 1)
        with self.assertRaisesRegex(ValueError, 'progression'): model.run(1, 1)

    def test_zero_extent_never_packet_and_empty_column(self):
        for epoch, rhs in f.SEQUENCE:
            for o in (3, 7, 11):
                r = f.ledger(epoch, rhs, self.b['schedule'])[o]
                self.assertEqual(r['tx_headers'], [])
                self.assertEqual(r['rx_headers'], [])
            with self.assertRaisesRegex(ValueError, 'nonempty'):
                f.scan_packet(3, 1, np.empty(0, dtype='u4'), epoch, rhs, self.b['metadata'])

    def test_transit_and_local_plus_forward(self):
        s = self.b['schedule']; m = self.b['metadata']; old = f.load('schedule')
        for sy in (0, 2):
            cols = s.needsets[4, sy]
            values = f.canonical(f.source(2, 2)[cols])
            packet = np.r_[old.packet_header(2, sy, len(cols), 2), values.reshape(-1)].astype('u4')
            slots, kept, forward = f.scan_packet(4, sy, packet, 2, 2, m)
            self.assertEqual(len(slots), 1)
            self.assertEqual(len(forward), 2)
            self.assertTrue(any(np.array_equal(k, fw) for k in kept for fw in forward))

    def test_full_initializers_and_roundtrip(self):
        self.assertEqual(len(self.sources), 16)
        self.assertEqual(len(self.entries), 72)
        self.assertEqual(sum(e['bytes'] for e in self.entries), 12*52)
        for owner in range(12):
            raw = self.sources[f'metadata/pe_{owner:02d}.csl'].decode()
            for name, a in self.b['metadata'].items():
                match = re.search(r'pub const '+name+r': \[\d+\]u\d+ = \[\d+\]u\d+\{([^}]*)\};', raw)
                self.assertIsNotNone(match)
                values = [int(v.strip()) for v in match[1].split(',')]
                self.assertTrue(np.array_equal(values, a[owner].reshape(-1)))

    def test_bound_dsd_and_no_scientific_work(self):
        k = self.kernel
        self.assertEqual(k.count('if (length == 0 or length > 25)'), 8)
        self.assertEqual(k.count('@set_dsd_length(mem_'), 8)
        self.assertEqual(k.count('@set_dsd_length(fab_'), 8)
        for forbidden in ('@fmul', '@fadd', 'csr_', 'timestamp', 'message_passing', 'popcount', '@clz', '@ctz'):
            self.assertNotIn(forbidden, k)
        self.assertEqual(k.count('reduce_mod.allreduce('), 3)
        self.assertIn('last_completed + 1', k)
        self.assertIn('stage == 3', k); self.assertIn('stage == 2', k)
        self.assertIn('if (count == 0 or src[0] != header(sy, count))', k)
        self.assertIn('pack_forward(&tx0, &rx0, sy)', k)
        self.assertIn('pack_forward(&tx1, &rx1, sy)', k)
        self.assertNotRegex(k, r'@set_dsd_length\([^,]*,\s*(?:rx0|rx1)\[')

    def test_geometry_and_complete_exports(self):
        layout = self.sources['layout.csl'].decode()
        self.assertEqual(layout.count('@set_tile_code('), 12)
        self.assertIn('pcols == 4 and prows == 3', layout)
        self.assertNotIn('px == 39', self.kernel); self.assertNotIn('py == 24', self.kernel)
        for name in p.EXPORTS:
            self.assertIn(f'@export_name("{name}"', layout)
            self.assertIn(f'@export_symbol({name}_ptr, "{name}")', self.kernel)

    def test_epoch_width_padding_and_signed_zero(self):
        for epoch, rhs in f.SEQUENCE:
            src = f.source(epoch, rhs); expected = f.expected(epoch, rhs, self.b['schedule'])
            self.assertEqual(src[1, 0], 0x80000000)
            self.assertTrue(np.all(expected['compact_bits'].reshape(12, 15, 2)[:, :, 1] == f.POISON) if rhs == 1 else True)
            slot = int(self.b['schedule'].slots[8][1])
            self.assertEqual(expected['compact_bits'].reshape(12, 15, 2)[8, slot, 0], 0)
        self.assertNotEqual(int(f.source(1, 1)[10, 0]), int(f.source(3, 1)[10, 0]))

    def test_full_capture_oracle_and_tampering(self):
        for epoch, rhs in f.SEQUENCE:
            good = f.terminal_arrays(epoch, rhs, self.b['schedule'], self.b['metadata'])
            self.assertEqual(set(good), set(p.EXPORTS))
            self.assertEqual(f.check_capture(good, epoch, rhs, self.b)['status'], 'PASS_SMALL_HALO_WORDS_AND_PROTOCOL_ONLY')
            for name, at in (('compact_bits', (0, 0, 1)), ('status', (1, 1, 14)),
                             ('tx_headers', (1, 0, 0)), ('farther_masks', (1, 0, 0)),
                             ('row_valid', (0, 0, 0)), ('input_bits', (0, 0, 0))):
                bad = {k: a.copy() for k, a in good.items()}
                bad[name][at] ^= 1
                with self.assertRaisesRegex(ValueError, 'Every saved bit'):
                    f.check_capture(bad, epoch, rhs, self.b)
            with self.assertRaisesRegex(ValueError, 'Closed complete'):
                f.check_capture({k: a for k, a in good.items() if k != 'status'}, epoch, rhs, self.b)

    def test_source_terminal_and_guard_literals(self):
        k = self.kernel
        self.assertIn('const IDLE: u32 = 5;', k)
        self.assertIn('const IS_ROOT: bool = px == 3 and py == 2;', k)
        self.assertIn('status[1] = 1; phase = IDLE; status[3] = phase;', k)
        self.assertIn('status[27] = @as(u32, send_state); status[28] = @as(u32, recv_state);', k)
        self.assertIn('status[34] = starts; status[35] = completions;', k)
        self.assertEqual(k.count('status[39] += 1;'), 3)
        self.assertEqual(k.count('@as(u32, busy)'), 0)

if __name__ == '__main__': unittest.main()
