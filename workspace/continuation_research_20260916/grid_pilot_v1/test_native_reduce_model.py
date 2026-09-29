import struct
import unittest
from pathlib import Path
from unittest import mock
import numpy as np
from native_reduce_model import (add_words, authenticate_sources, native_reduce,
                                 native_reduce_words, UnsupportedReduction)


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


class NativeReductionTests(unittest.TestCase):
    def test_source_pins(self):
        root = Path(__file__).resolve().parent / 'full-candidate-50x30-v1/source'
        self.assertEqual(len(authenticate_sources(root)), 3)

    def test_source_change_rejected_without_writes(self):
        with mock.patch.object(Path, 'read_bytes', return_value=b'changed source'):
            with self.assertRaisesRegex(UnsupportedReduction, 'Source identity'):
                authenticate_sources(Path('unused'))

    def test_all_ones(self):
        self.assertEqual(native_reduce_words([bits(1)]*1500), bits(1500))
        result = native_reduce(np.ones(1500, dtype='f4'))
        self.assertIsInstance(result, np.float32)
        self.assertEqual(result, np.float32(1500))

    def test_own_last_column_first(self):
        values = [bits(0)]*1500
        values[49], values[0], values[1] = bits(2**25), bits(-(2**25)), bits(1)
        self.assertEqual(native_reduce_words(values), bits(1))
        conventional = bits(0)
        for value in values[:50]:
            conventional = add_words(conventional, value)
        self.assertEqual(conventional, bits(0))

    def test_incoming_columns_ascending(self):
        values = [bits(0)]*1500
        values[49], values[0], values[48] = bits(2**25), bits(-(2**25)), bits(1)
        self.assertEqual(native_reduce_words(values), bits(1))
        reverse = values[49]
        for x in range(48, -1, -1):
            reverse = add_words(reverse, values[x])
        self.assertEqual(reverse, bits(0))

    def test_own_bottom_row_first(self):
        values = [bits(0)]*1500
        values[1499], values[49], values[99] = bits(2**25), bits(-(2**25)), bits(1)
        self.assertEqual(native_reduce_words(values), bits(1))
        conventional = bits(0)
        for y in range(30):
            conventional = add_words(conventional, values[50*y+49])
        self.assertEqual(conventional, bits(0))

    def test_no_implicit_positive_zero(self):
        self.assertEqual(native_reduce_words([0x80000000]*1500), 0x80000000)
        self.assertEqual(add_words(0, 0x80000000), 0)

    def test_ties_to_even(self):
        self.assertEqual(add_words(bits(1), bits(2**-24)), bits(1))
        self.assertEqual(add_words(bits(1)+1, bits(2**-24)), bits(1)+2)
        self.assertEqual(add_words(bits(-1), bits(-(2**-24))), bits(-1))

    def test_exact_cancellation(self):
        self.assertEqual(add_words(bits(2**100), bits(-(2**100))), 0)

    def test_unsupported_subnormal_cancellation(self):
        with self.assertRaisesRegex(UnsupportedReduction, 'subnormal'):
            add_words(0x00800001, 0x80800000)

    def test_overflow(self):
        with self.assertRaisesRegex(UnsupportedReduction, 'overflow'):
            add_words(0x7f7fffff, 0x7f7fffff)

    def test_nonfinite_rejected(self):
        values = [0]*1500
        values[25] = 0x7f800000
        with self.assertRaisesRegex(UnsupportedReduction, 'Nonfinite'):
            native_reduce_words(values)

    def test_exact_shape(self):
        with self.assertRaisesRegex(UnsupportedReduction, '1500'):
            native_reduce_words([0]*1499)
        with self.assertRaisesRegex(UnsupportedReduction, 'float32'):
            native_reduce(np.ones(1500, dtype='f8'))

    def test_integer_rounder_matches_independent_scalar_fp32(self):
        rng = np.random.default_rng(0)
        for _ in range(4096):
            words = []
            for _ in range(2):
                sign = int(rng.integers(0, 2)) << 31
                exponent = int(rng.integers(60, 195)) << 23
                fraction = int(rng.integers(0, 1 << 23))
                words.append(sign | exponent | fraction)
            values = np.asarray(words, dtype='u4').view('f4')
            expected = np.add(values[0], values[1], dtype=np.float32)
            expected_word = int(np.asarray(expected).view('u4'))
            self.assertEqual(add_words(*words), expected_word)


if __name__ == '__main__':
    unittest.main()

