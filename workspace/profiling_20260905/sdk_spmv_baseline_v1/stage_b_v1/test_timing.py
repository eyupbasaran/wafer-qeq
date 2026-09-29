"""Synthetic clocks only. No scientific performance results are produced."""
import unittest
import numpy as np

import timing as t


def words(clock):
    clock = np.asarray(clock, dtype=np.int64) % t.MODULUS
    return np.stack((clock & 65535, (clock >> 16) & 65535, (clock >> 32) & 65535), axis=-1).astype(np.uint16)


class TimingTests(unittest.TestCase):
    def clocks(self, base=10_000):
        py, px = np.indices((7, 15))
        ref = np.full((7, 15), base, np.int64) + (20 - px - py)
        start = np.full((7, 15), base, np.int64) + 100 + py + px
        end = start + 200 + 2 * px
        return np.concatenate((words(start), words(end)), axis=-1), words(ref), start-base, end-base

    def test_full_u48_no_small_integer_shift(self):
        values = np.full((7,15), 0xFEDCBA987654, np.int64)
        np.testing.assert_array_equal(t.decode_u48(words(values)), values)

    def test_alignment_and_envelope_distinct_from_local(self):
        clock, ref, start, end = self.clocks()
        r = t.analyze_intervals(clock, ref, max_reference_span_cycles=1000)
        self.assertEqual(r['rectangle_envelope_cycles'], int(end.max()-start.min()))
        self.assertEqual(r['mean_local_duration_cycles'], float((end-start).mean()))
        np.testing.assert_array_equal(r['relative_start_cycles'], start)

    def test_one_wrap_and_reference_wrap(self):
        for base in (t.MODULUS-150, t.MODULUS-10, 0):
            clock, ref, start, end = self.clocks(base)
            r = t.analyze_intervals(clock, ref, max_reference_span_cycles=1000)
            np.testing.assert_array_equal(r['local_duration_cycles'], end-start)

    def test_negative_aligned_reference_wrap(self):
        clock, ref, start, end = self.clocks(-10)
        r = t.analyze_intervals(clock, ref, max_reference_span_cycles=1000)
        np.testing.assert_array_equal(r['relative_end_cycles'], end)

    def test_reversed_interval_rejected(self):
        clock, ref, _, _ = self.clocks()
        clock[0,0,:3], clock[0,0,3:] = clock[0,0,3:].copy(), clock[0,0,:3].copy()
        with self.assertRaisesRegex(ValueError, 'Reversed'):
            t.analyze_intervals(clock, ref, max_reference_span_cycles=1000)

    def test_span_and_ambiguous_wrap_rejected(self):
        clock, ref, _, _ = self.clocks()
        with self.assertRaisesRegex(ValueError, 'span bound'):
            t.analyze_intervals(clock, ref, max_reference_span_cycles=300)
        for bound in (True, 0, -1, t.HALF, t.MODULUS):
            with self.subTest(bound=bound), self.assertRaises(ValueError):
                t.analyze_intervals(clock, ref, max_reference_span_cycles=bound)

    def test_shape_dtype_guard(self):
        clock, ref, _, _ = self.clocks()
        for bad in (clock.astype(np.uint32), clock[..., :5]):
            with self.assertRaises(ValueError): t.analyze_intervals(bad, ref, max_reference_span_cycles=1000)
        with self.assertRaises(ValueError): t.decode_u48(ref.astype(np.uint32))

    def test_uninitialized_and_mixed_zero_interval_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Nonpositive'):
            t.analyze_intervals(np.zeros((7,15,6), np.uint16), np.zeros((7,15,3), np.uint16),
                                max_reference_span_cycles=1000)
        clock, ref, _, _ = self.clocks()
        clock[2,3,3:] = clock[2,3,:3]
        with self.assertRaisesRegex(ValueError, 'Nonpositive'):
            t.analyze_intervals(clock, ref, max_reference_span_cycles=1000)


if __name__ == '__main__': unittest.main()
