"""Bounded source invariants and toy fill/insert bit equivalence only."""
import unittest
import numpy as np
import derive as d
from model import fill_and_insert


class FillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = d.derive()
        cls.before, cls.after = cls.old['kernel.csl'], cls.new['kernel.csl']

    def test_complete_inventory_and_only_two_source_edits(self):
        self.assertEqual(len(self.old), 1004)
        self.assertEqual({n for n in self.old if self.old[n] != self.new[n]}, {'kernel.csl'})
        self.assertEqual(d.one(d.one(self.after, d.NEW, d.OLD), d.ADDED, b''), self.before)
        self.assertEqual(self.after.count(d.NEW), 1)
        self.assertEqual(self.after.count(d.ADDED), 1)

    def test_all_clock_hooks_and_owned_insertion_unchanged(self):
        before = self.before.decode(); after = self.after.decode()
        for begin, end in [('fn profile_at(', '// HP-SUBPHASE-PROFILE-END'),
                           ('fn before_root_broadcast()', 'fn external_completion()')]:
            self.assertEqual(before[before.index(begin):before.index(end)], after[after.index(begin):after.index(end)])
        self.assertIn(b'        profile_at(2);\n' + d.NEW + b'        for (@range(u16, 3)) |j| {', self.after)
        start = '        for (@range(u16, 3)) |j| {\n            const value: f32 = @bitcast(f32, input_bits[j]);'
        end = '        begin_exact_gather();'
        self.assertEqual(before[before.index(start):before.index(end)], after[after.index(start):after.index(end)])

    def test_validation_and_arithmetic_byte_identical(self):
        before = self.before.decode(); after = self.after.decode()
        for begin, end in [('fn error()', '// EXACT-COPY-GATHER-PROTOTYPE-BEGIN'),
                           ('fn start()', 'var values_ptr:')]:
            self.assertEqual(before[before.index(begin):before.index(end)], after[after.index(begin):after.index(end)])

    def test_DSR_lifetime_is_synchronous_before_gather(self):
        text = self.after.decode()
        self.assertIn('const dst = @get_dsr(dsr_dest, 2);', text)
        self.assertIn('.dest_dsr_ids = [1]u16{1}', text)
        self.assertNotIn('async', d.NEW.decode()); self.assertNotIn('activate', d.NEW.decode())
        branch = text[text.index('    if (phase == READY) {', text.index('fn barrier_done()')):text.index('    if (phase == GATHER)')]
        self.assertLess(branch.index('if (status[2] != 0)'), branch.index('@fmovs('))
        self.assertLess(branch.index('@fmovs('), branch.index('phase = GATHER'))
        self.assertLess(branch.index('@fmovs('), branch.index('begin_exact_gather();'))
        for direction in ('east', 'west', 'north', 'south'):
            fn = text[text.index('fn exchange_send_'+direction+'('):]
            fn = fn[:fn.index('\n}')]
            self.assertLess(fn.index('@load_to_dsr(exchange_dest_dsr_send'), fn.index('@mov32('))

    def compare_memory(self, n, owner, values):
        # Poison, NaNs, infinities and signed zero may be stale buffer contents;
        # none may survive fill except the three admitted owned input words.
        pattern = np.array([0xdeadbeef, 0x7fc0c0de, 0xff800000, 0x80000000, 1, 0x3f800000], dtype='u4')
        storage = np.resize(pattern, n+14)
        a = fill_and_insert(storage, 7, n, owner, values, scalar=True)
        b = fill_and_insert(storage, 7, n, owner, values, scalar=False)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(b[:7], storage[:7]); np.testing.assert_array_equal(b[7+n:], storage[7+n:])
        expected = np.zeros(n, dtype='u4')
        for j, value in enumerate(values): expected[3*owner+j] = 0 if value & 0x7fffffff == 0 else value
        np.testing.assert_array_equal(b[7:7+n], expected)

    def test_all_1000_owner_spans_signed_zero_poison_and_tail(self):
        values = np.array([0x80000000, 0x00000000, 0x00800000], dtype='u4')
        for owner in range(1000): self.compare_memory(3000, owner, values)

    def test_small_extents_extremes_and_repeated_prior_contents(self):
        for n in (3, 6, 9, 105, 3000):
            for owner in (0, n//3-1):
                self.compare_memory(n, owner, np.array([0x7f7fffff, 0xff7fffff, 0xbf800000], dtype='u4'))

    def test_invalid_input_domain_and_span_fail_closed(self):
        storage = np.zeros(20, dtype='u4')
        for bad in (1, 0x007fffff, 0x7f800000, 0xff800000, 0x7fc00000):
            with self.assertRaises(ValueError): fill_and_insert(storage, 1, 9, 0, np.array([bad, 0, 0], dtype='u4'), scalar=False)
        for offset, n, owner in ((-1, 9, 0), (1, 8, 0), (1, 30, 0), (1, 9, 3)):
            with self.assertRaises(ValueError): fill_and_insert(storage, offset, n, owner, np.zeros(3, dtype='u4'), scalar=False)

    def test_source_anchor_fail_closed(self):
        for value in (b'', d.OLD+d.OLD):
            with self.assertRaises(ValueError): d.one(value, d.OLD, d.NEW)

    def test_native_profile_all_PE_archive_join(self):
        info = d.profile_review()
        self.assertEqual(info['owners'], 1000)
        self.assertEqual(info['phases']['zero_fill_owned_insert']['median'], 90144)
        self.assertLess(info['arithmetic_fraction_of_same_PE_local_total']['max'], .5)
        self.assertFalse(info['speedup_predicted'])


if __name__ == '__main__': unittest.main()
