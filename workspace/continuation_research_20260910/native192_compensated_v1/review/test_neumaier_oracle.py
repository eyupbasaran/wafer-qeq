import struct
import unittest
from fractions import Fraction

import numpy as np

import neumaier_oracle as o


def subject_float(bits):
    return np.array([bits], dtype=np.uint32).view(np.float32)[0]


def subject_bits(value):
    return int(np.array([value], dtype=np.float32).view(np.uint32)[0])


def subject_step(s, c, x):
    s, c, x = map(subject_float, (s, c, x))
    t = np.float32(s + x)
    if abs(s) >= abs(x):
        error = np.float32(np.float32(s - t) + x)
    else:
        error = np.float32(np.float32(x - t) + s)
    return subject_bits(t), subject_bits(np.float32(c + error))


def exact_sum(values):
    return sum((Fraction.from_float(o.to_float(x)) for x in values), Fraction(0))


class Tests(unittest.TestCase):
    def test_primitive_rounding_and_range(self):
        self.assertEqual(o.add_bits(o.from_float(2**24), o.from_float(1)), o.from_float(2**24))
        self.assertEqual(o.add_bits(o.from_float(2**24 + 2), o.from_float(1)), o.from_float(2**24 + 4))
        self.assertEqual(o.mul_bits(1, o.from_float(.5)), 0)
        self.assertEqual(o.mul_bits(3, o.from_float(.5)), 2)
        self.assertEqual(o.add_bits(0x007FFFFF, 1), 0x00800000)
        self.assertEqual(o.add_bits(o.SIGN, o.SIGN), o.SIGN)
        self.assertEqual(o.add_bits(o.SIGN, 0), 0)
        self.assertEqual(o.mul_bits(o.SIGN, o.from_float(2)), o.SIGN)
        self.assertEqual(o.add_bits(o.from_float(-1), o.from_float(1)), 0)
        for bad in (-1, 2**32, True, 0x7F800000, 0x7FC00000):
            with self.assertRaises(ValueError):
                o.add_bits(bad, 0)
        with self.assertRaises(o.ArithmeticRangeError):
            o.mul_bits(0x7F7FFFFF, o.from_float(2))

    def test_primitive_matches_numpy_fixed_population(self):
        values = [0, o.SIGN, 1, 3, 0x007FFFFF, 0x00800000,
                  o.from_float(.25), o.from_float(-.5), o.from_float(1),
                  o.from_float(2**24), o.from_float(-2**25), o.from_float(1e10)]
        with np.errstate(over="raise", invalid="raise", under="ignore"):
            for a in values:
                for b in values:
                    self.assertEqual(o.add_bits(a, b), subject_bits(np.float32(subject_float(a) + subject_float(b))))
                    self.assertEqual(o.mul_bits(a, b), subject_bits(np.float32(subject_float(a) * subject_float(b))))

    def test_neumaier_all_states_match_numpy(self):
        streams = [[1e8, 1, -1e8], [-1e8, -1, 1e8], [2**24, 1, 1, -2**24],
                   [0.0, -0.0, .25, -.5, .25], [1e-20, 1e-20, -1e-20], []]
        for stream in streams:
            s = c = 0
            bits = list(map(o.from_float, stream))
            oracle = o.accumulate(bits, 1)
            for x, state in zip(bits, oracle["trace"]):
                s, c = subject_step(s, c, x)
                self.assertEqual((s, c), (state["sum_bits"], state["correction_bits"]))
            self.assertEqual(oracle["value_bits"], subject_bits(np.float32(subject_float(s) + subject_float(c))))

    def test_cancellation_empty_zero_and_ordinary_bypass(self):
        values = list(map(o.from_float, [1e8, 1, -1e8]))
        self.assertEqual(o.accumulate(values, 0)["value_bits"], 0)
        self.assertEqual(o.accumulate(values, 1)["value_bits"], o.from_float(1))
        for mode in (0, 1):
            self.assertEqual(o.accumulate([], mode)["value_bits"], 0)
            self.assertEqual(o.accumulate([0, o.SIGN], mode)["value_bits"], 0)
        ordinary = o.accumulate(values, 0)
        self.assertTrue(all(x["correction_bits"] == 0 for x in ordinary["trace"]))
        with self.assertRaises(ValueError):
            o.directional_merge(0, o.from_float(1), 0, 0, 0)

    def test_directional_merge_uses_unfinalized_corrections(self):
        north = o.accumulate(list(map(o.from_float, [2**24, 1])), 1)
        south = o.accumulate([o.from_float(-2**24)], 1)
        merged = o.directional_merge(north["sum_bits"], north["correction_bits"], south["sum_bits"], south["correction_bits"], 1)
        self.assertEqual(merged["value_bits"], o.from_float(1))
        self.assertEqual([x["input_bits"] for x in merged["trace"]],
                         [north["sum_bits"], north["correction_bits"], south["sum_bits"], south["correction_bits"]])
        premature = o.add_bits(north["value_bits"], south["value_bits"])
        self.assertEqual(premature, 0)

    def test_separate_product_rounding_and_repeated_reset(self):
        operands = [(o.from_float(1 + 2**-23), o.from_float(1 - 2**-23)),
                    (o.from_float(-1), o.from_float(1))]
        first = o.evaluate_directional(operands, [], 1)
        self.assertEqual(first["partial_bits"], 0)
        self.assertNotEqual(Fraction.from_float(o.to_float(operands[0][0])) * Fraction.from_float(o.to_float(operands[0][1])) - 1, 0)
        o.evaluate_directional([(o.from_float(1e8), o.from_float(1))], [], 0)
        self.assertEqual(first, o.evaluate_directional(operands, [], 1))

    def test_single_word_partial_can_lose_a_recovered_bit(self):
        local = o.accumulate(list(map(o.from_float, [2**24, 1])), 1)
        self.assertEqual(local["correction_bits"], o.from_float(1))
        wire = local["value_bits"]
        owner = o.replay_owner([wire, o.from_float(-2**24)], 1)
        self.assertEqual(owner["value_bits"], 0)
        self.assertEqual(o.accumulate(list(map(o.from_float, [2**24, 1, -2**24])), 1)["value_bits"], o.from_float(1))

    def test_compensated_partition_is_not_always_more_accurate(self):
        # Exact original total is zero. Ordinary local errors cancel; improving
        # only one representable partial destroys that accidental cancellation.
        groups = [[2**24, 1, 1], [-2**25, -2], [2**24]]
        exact = exact_sum([o.from_float(x) for g in groups for x in g])
        self.assertEqual(exact, 0)
        result = []
        for mode in (0, 1):
            partials = [o.accumulate(list(map(o.from_float, g)), mode)["value_bits"] for g in groups]
            result.append(o.replay_owner(partials, mode)["value_bits"])
        self.assertEqual(result, [o.from_float(0), o.from_float(2)])

    def test_strict_normal_contract_observes_internal_results(self):
        with o.arithmetic_contract(require_normal_or_zero=True) as ledger:
            self.assertEqual(o.add_bits(0x00800000, 0x80800000), 0)
            self.assertEqual(o.mul_bits(o.from_float(2), o.from_float(3)), o.from_float(6))
        self.assertEqual((ledger["additions"], ledger["multiplications"]), (1, 1))
        with o.arithmetic_contract(require_normal_or_zero=True):
            with self.assertRaisesRegex(o.ArithmeticRangeError, "exact nonzero intermediate"):
                o.mul_bits(0x00800000, o.from_float(.5))
            with self.assertRaisesRegex(o.ArithmeticRangeError, "subnormal operand"):
                o.add_bits(1, 0)
        with o.arithmetic_contract(require_normal_or_zero=False) as ledger:
            self.assertEqual(o.mul_bits(0x00800000, o.from_float(.5)), 0x00400000)
        self.assertEqual(ledger["subnormal_exact_results"], 1)


if __name__ == "__main__":
    unittest.main()
