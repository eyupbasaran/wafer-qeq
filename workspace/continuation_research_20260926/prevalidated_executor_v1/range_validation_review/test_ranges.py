"""Independent exhaustive mask oracle and failure-model tests; host only."""
import hashlib
import json
from pathlib import Path
import random
import unittest

from range_model import MASK32, POISON, Receiver, preflight, regular, segments

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parents[1] / 'operator_harness_v1' / 'fixture-v1'
COUNTS = {}


def bit_oracle(size, start, count):
    words = [0] * ((size + 31) // 32)
    for bit in range(start, start + count):
        words[bit // 32] |= 1 << (bit % 32)
    return words


class TestRanges(unittest.TestCase):
    def test_exhaustive_small_and_production_max_ranges(self):
        cases = 0
        # All legal starts/counts for all small sizes; all descriptor-sized
        # starts/counts for the actual maximum compact extent and full vector.
        for size in list(range(1, 66)) + [681, 3000]:
            for start in range(size):
                for count in range(1, min(120, size - start) + 1):
                    actual = [0] * ((size + 31) // 32)
                    for index, mask in segments(size, start, count):
                        self.assertGreater(mask, 0)
                        self.assertLessEqual(mask, MASK32)
                        self.assertEqual(actual[index], 0)
                        actual[index] = mask
                    self.assertEqual(actual, bit_oracle(size, start, count))
                    cases += 1
        COUNTS['exhaustive_legal_ranges'] = cases

    def test_all_offsets_lengths_and_every_single_overlap_bit(self):
        cases = 0
        size = 152
        for start in range(32):
            for count in range(1, 121):
                expected = set(range(start, start + count))
                for bit in range(size):
                    bitmap = [0] * ((size + 31) // 32)
                    bitmap[bit // 32] = 1 << (bit % 32)
                    saved = bitmap.copy()
                    self.assertEqual(preflight(bitmap, size, start, count), bit not in expected)
                    self.assertEqual(bitmap, saved)
                    cases += 1
        COUNTS['single_bit_overlap_or_disjoint_cases'] = cases

    def test_overlap_in_later_segment_never_partially_commits(self):
        r = Receiver(97)
        self.assertTrue(r.copy(64, [0x3F800000]))
        before = (r.data.copy(), r.bitmap.copy(), r.stored)
        self.assertFalse(r.copy(1, [0x40000000] * 64))
        self.assertEqual((r.data, r.bitmap, r.stored), before)

    def test_repeated_write_and_covered_adjacent_ranges(self):
        for size in range(1, 130):
            r = Receiver(size)
            for start in range(0, size, 31):
                self.assertTrue(r.copy(start, [0x3F800000] * min(31, size - start)))
            self.assertTrue(r.accepted())
            before = (r.data.copy(), r.bitmap.copy(), r.stored)
            self.assertFalse(r.copy(size - 1, [0x40000000]))
            self.assertEqual((r.data, r.bitmap, r.stored), before)
            self.assertFalse(r.accepted())

    def test_all_invalid_ranges_near_u16_and_tail_boundaries(self):
        cases = 0
        for size in [1, 31, 32, 33, 63, 64, 65, 681, 3000, 65535]:
            for start in [-1, 0, 1, size - 1, size, size + 1, 65534, 65535]:
                for count in [-1, 0, 1, 31, 32, 33, 120, 121, 65535]:
                    valid = 0 < count <= 120 and count <= size and 0 <= start <= size - count
                    if valid:
                        self.assertEqual(sum(mask.bit_count() for _, mask in segments(size, start, count)), count)
                    else:
                        with self.assertRaises(ValueError):
                            list(segments(size, start, count))
                    cases += 1
        COUNTS['boundary_input_cases'] = cases

    def test_missing_coverage_is_rejected_at_every_position(self):
        for missing in range(97):
            r = Receiver(97)
            for start in range(97):
                if start != missing:
                    self.assertTrue(r.copy(start, [0x3F800000]))
            self.assertFalse(r.accepted())
            self.assertEqual(r.data[missing], POISON)

    def test_signed_zero_normal_and_invalid_ieee_payloads(self):
        good = [0, 0x80000000, 0x00800000, 0x80800000, 0x3F800000,
                0xBF800000, 0x7F7FFFFF, 0xFF7FFFFF]
        bad = [1, 0x80000001, 0x007FFFFF, 0x807FFFFF,
               0x7F800000, 0xFF800000, 0x7FC00000, 0x7F800001, 0xFFFFFFFF]
        self.assertTrue(all(map(regular, good)))
        self.assertFalse(any(map(regular, bad)))
        for bad_word in bad:
            for position in range(65):
                data = [0x3F800000] * 65
                data[position] = bad_word
                old, new = Receiver(65, debug=True), Receiver(65)
                self.assertFalse(old.copy(0, data))
                self.assertTrue(new.copy(0, data))  # deliberately later rejection
                self.assertFalse(old.accepted())
                self.assertFalse(new.accepted())
                self.assertFalse(new.copy(position, [0x3F800000]))  # cannot repair by overwrite
                self.assertFalse(new.accepted())
        r = Receiver(len(good))
        self.assertTrue(r.copy(0, good))
        self.assertTrue(r.accepted())

    def test_random_serialized_histories_same_terminal_acceptance(self):
        rng = random.Random(260926)
        for _ in range(4000):
            size = rng.randrange(1, 130)
            old, new = Receiver(size, debug=True), Receiver(size)
            pieces = []
            start = 0
            while start < size:
                count = min(rng.randrange(1, 33), size - start)
                values = [rng.choice([0, 0x80000000, 0x3F800000, 0xBF000000]) for _ in range(count)]
                pieces.append((start, values))
                start += count
            mode = rng.randrange(4)
            if mode == 1:
                pieces.pop(rng.randrange(len(pieces)))
            elif mode == 2:
                index = rng.randrange(len(pieces))
                pieces[index][1][0] = 0x7FC00000
            elif mode == 3:
                pieces.append(rng.choice(pieces))
            rng.shuffle(pieces)
            for start, values in pieces:
                old.copy(start, values)
                new.copy(start, values)
            self.assertEqual(old.accepted(), new.accepted())
            if old.accepted():
                self.assertEqual(old.data, new.data)
                self.assertEqual(old.bitmap, new.bitmap)
                self.assertEqual(old.stored, new.stored)
        COUNTS['random_terminal_histories'] = 4000

    def test_actual_all_owner_store_descriptors_exact_coverage(self):
        # This is a descriptor/bitmap test, not the original numerical oracle.
        import numpy as np
        path = FIXTURE / 'initialization.npz'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b')
        with np.load(path, allow_pickle=False) as z:
            sizes = z['compact_slots']
            offsets = z['descriptor_offsets']
            bases = z['owner_descriptor_base']
            descriptors = z['descriptors']
            runs = words = mask_steps = 0
            for owner in range(1000):
                r = Receiver(int(sizes[owner]))
                for group in [0] + list(range(3, 28)):
                    for di in range(int(offsets[owner, group]), int(offsets[owner, group + 1])):
                        _source, dest, count = map(int, descriptors[int(bases[owner]) + di])
                        self.assertTrue(r.copy(dest, [0x3F800000] * count))
                        runs += 1
                        words += count
                        mask_steps += len(list(segments(r.size, dest, count)))
                self.assertTrue(r.accepted(), owner)
            COUNTS.update(actual_owners=1000, actual_store_descriptors=runs,
                          actual_store_words=words, actual_bitmap_segments_per_pass=mask_steps)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestRanges)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps({'status': 'PASS_HOST_RANGE_TESTS' if result.wasSuccessful() else 'FAIL_HOST_RANGE_TESTS',
                      'tests_run': result.testsRun, 'counts': COUNTS,
                      'native_compiler_or_runtime_executed': False}, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 2)
