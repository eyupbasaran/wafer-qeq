"""Compiler-free tests of the conditional, outcome-independent numerical gate."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

import numerics as n


class NumericalGateTests(unittest.TestCase):
    def inputs(self):
        return np.eye(2, dtype=np.float32), np.array([[1., -2.], [3., 4.]], dtype=np.float32)

    def test_exact_binary32_reference_not_binary64_reduction(self):
        H = np.array([[1., 1., 1.], [0., 0., 0.], [0., 0., 0.]], dtype=np.float32)
        P = np.array([[2.**100, 1.], [1., 2.], [-2.**100, 3.]], dtype=np.float32)
        oracle = n.build_oracle(H, P, 3, width=1, height=1)
        self.assertEqual(oracle.exact[0], (Fraction(1), Fraction(6)))
        self.assertEqual(np.dot(H.astype(np.float64), P.astype(np.float64))[0, 0], 0.)

    def test_source_depth_and_gamma(self):
        H = np.eye(105, dtype=np.float32)
        P = np.ones((105, 2), dtype=np.float32)
        oracle = n.build_oracle(H, P, 3)
        self.assertEqual((oracle.max_local_terms, oracle.depth), (7, 24))
        self.assertEqual(n.gamma(24), Fraction(24, 2**24-24))
        self.assertEqual(sum(oracle.report()['depth_parts'].values()), 24)
        with self.assertRaises(ValueError):
            n.gamma(2**24)

    def test_exact_identity_and_fixed_zero_bound(self):
        H, P = self.inputs()
        oracle = n.build_oracle(H, P, 3)
        result = oracle.validate_output(P.copy())
        self.assertTrue(result['passed'])
        self.assertFalse(result['device_gate_ready'])
        zero = n.build_oracle(np.zeros_like(H), P, 3)
        y = np.zeros_like(P)
        self.assertTrue(zero.validate_output(y)['passed'])
        y[0, 0] = np.float32(2.**-126)
        self.assertFalse(zero.validate_output(y)['passed'])

    def test_error_rejected_without_bound_enlargement(self):
        H, P = self.inputs()
        oracle = n.build_oracle(H, P, 3)
        before = oracle.report()
        wrong = P.copy()
        wrong[0, 0] += np.float32(.001)
        self.assertFalse(oracle.validate_output(wrong)['passed'])
        self.assertEqual(before, oracle.report())

    def test_cancellation_accepts_active_zero_signs(self):
        H = np.array([[1., -1.], [0., 0.]], dtype=np.float32)
        P = np.ones((2, 2), dtype=np.float32)
        oracle = n.build_oracle(H, P, 3)
        self.assertEqual(oracle.exact[0][0], 0)
        self.assertEqual(oracle.abs_sum[0][0], 2)
        output = np.zeros((2, 2), dtype=np.float32)
        output[0, 0] = np.float32(-0.)
        self.assertTrue(oracle.validate_output(output)['passed'])
        self.assertTrue(oracle.report()['entries'][0]['cancellation_zero_exact_nonzero_scale'])

    def test_inactive_input_requires_positive_zero(self):
        H, P = self.inputs()
        P[:, 0] = np.float32(0.)
        self.assertEqual(n.build_oracle(H, P, 2).active_mask, 2)
        for value in (-0., 1.):
            P[0, 0] = np.float32(value)
            with self.assertRaisesRegex(ValueError, 'Inactive P'):
                n.build_oracle(H, P, 2)

    def test_inactive_output_requires_positive_zero(self):
        H, P = self.inputs()
        P[:, 0] = np.float32(0.)
        oracle = n.build_oracle(H, P, 2)
        for value in (-0., 1.):
            Y = P.copy()
            Y[0, 0] = np.float32(value)
            with self.assertRaisesRegex(ValueError, 'Inactive output'):
                oracle.validate_output(Y)

    def test_nonfinite_inputs_and_outputs(self):
        H, P = self.inputs()
        oracle = n.build_oracle(H, P, 3)
        for value in (np.nan, np.inf, -np.inf):
            for which in ('H', 'P'):
                h, p = H.copy(), P.copy()
                (h if which == 'H' else p)[0, 0] = value
                with self.assertRaisesRegex(ValueError, 'Nonfinite'):
                    n.build_oracle(h, p, 3)
            Y = P.copy()
            Y[0, 0] = value
            with self.assertRaisesRegex(ValueError, 'Nonfinite captured'):
                oracle.validate_output(Y)

    def test_wrong_types_shapes_masks_and_geometry(self):
        H, P = self.inputs()
        for mask in (-1, 4, True, np.int32(3)):
            with self.assertRaises(ValueError):
                n.build_oracle(H, P, mask)
        for h, p in ((H.astype(np.float64), P), (H, P.astype(np.float64)),
                     (H[:, :1], P), (H, P[:, :1])):
            with self.assertRaises(ValueError):
                n.build_oracle(h, p, 3)
        for width, height in ((0, 1), (1, -1), (65536, 1), (True, 1)):
            with self.assertRaises(ValueError):
                n.build_oracle(H, P, 3, width=width, height=height)
        oracle = n.build_oracle(H, P, 3)
        for Y in (P.astype(np.float64), P[:, :1], P.tolist()):
            with self.assertRaises(ValueError):
                oracle.validate_output(Y)

    def test_subnormal_inputs_rejected(self):
        H, P = self.inputs()
        tiny = np.array([1], dtype=np.uint32).view(np.float32)[0]
        for which in ('H', 'P'):
            h, p = H.copy(), P.copy()
            (h if which == 'H' else p)[0, 0] = tiny
            with self.assertRaisesRegex(ValueError, 'Subnormal input'):
                n.build_oracle(h, p, 3)

    def test_product_grid_underflow_certificate(self):
        H = np.array([[2.**-126]], dtype=np.float32)
        P = np.array([[.5, 1.]], dtype=np.float32)
        with self.assertRaisesRegex(ValueError, 'Underflow grid'):
            n.build_oracle(H, P, 3, width=1, height=1)
        P[:] = 1.
        oracle = n.build_oracle(H, P, 3, width=1, height=1)
        self.assertEqual(oracle.grid_exponent, ((-126, -126),))
        self.assertTrue(oracle.validate_output(np.full((1, 2), 2.**-126, dtype=np.float32))['passed'])

    def test_subnormal_output_rejected_even_if_error_bound_would_allow(self):
        H = np.array([[1., -1.], [0., 0.]], dtype=np.float32)
        P = np.ones((2, 2), dtype=np.float32)
        oracle = n.build_oracle(H, P, 3)
        Y = np.zeros_like(P)
        Y[0, 0] = np.array([1], dtype=np.uint32).view(np.float32)[0]
        self.assertLess(n.exact_f32(Y[0, 0]), oracle.bound[0][0])
        with self.assertRaisesRegex(ValueError, 'Subnormal captured'):
            oracle.validate_output(Y)

    def test_overflow_certificate_conservatively_rejects_cancellation(self):
        maximum = np.finfo(np.float32).max
        H = np.array([[maximum, -maximum], [0., 0.]], dtype=np.float32)
        P = np.ones((2, 2), dtype=np.float32)
        with self.assertRaisesRegex(ValueError, 'Overflow certificate'):
            n.build_oracle(H, P, 3)
        self.assertEqual(n.exact_f32(maximum), n.MAX_FINITE)

    def test_grouped_rounding_orders_satisfy_bound(self):
        rng = np.random.default_rng(6103)
        size, width = 17, 4
        H = np.ldexp(rng.integers(-100, 101, (size, size)).astype(np.float32), -7)
        P = np.ldexp(rng.integers(-100, 101, (size, 2)).astype(np.float32), -8)
        oracle = n.build_oracle(H, P, 3, width=width, height=3)
        bx = oracle.max_local_terms
        for reverse in (False, True):
            Y = np.zeros_like(P)
            for row in range(size):
                for rhs in range(2):
                    blocks = []
                    for base in range(0, size, bx):
                        terms = [np.float32(H[row, j] * P[j, rhs]) for j in range(base, min(size, base+bx))]
                        if reverse:
                            terms.reverse()
                        north = south = np.float32(0.)
                        for j, term in enumerate(terms):
                            if j % 2:
                                north = np.float32(north + term)
                            else:
                                south = np.float32(south + term)
                        blocks.append(np.float32(north + south))
                    if reverse:
                        blocks.reverse()
                    for block in blocks:
                        Y[row, rhs] = np.float32(Y[row, rhs] + block)
            self.assertTrue(oracle.validate_output(Y)['passed'])

    def test_deterministic_json_and_hash_identity(self):
        H, P = self.inputs()
        first = n.build_oracle(H, P, 3)
        second = n.build_oracle(H.copy(order='F'), P.copy(order='F'), 3)
        self.assertEqual(first.report(), second.report())
        json.dumps(first.report(), allow_nan=False)
        json.dumps(first.validate_output(P), allow_nan=False)
        self.assertEqual(dict(first.input_hashes)['P_fp32_c_order'], hashlib.sha256(P.tobytes()).hexdigest())
        for value in (Fraction(0), Fraction(1, 3), Fraction(2**130, 7)):
            self.assertGreaterEqual(Fraction.from_float(n.upper_float(value)), value)

    def test_all_three_frozen_fixture_domains(self):
        path = Path(__file__).resolve().parent.parent / 'qualification-v1' / 'fixture.npz'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         '0b8e07f7a5610c92d735fc37dfd715b73aa7fc641c166cf3c71713e9c302a710')
        with np.load(path, allow_pickle=False) as archive:
            for label, mask, expected_exponent in (('event_001', 3, -96), ('event_023', 3, -109), ('event_046', 2, -118)):
                oracle = n.build_oracle(archive['dense_h'], archive[label+'_p'], mask)
                self.assertEqual(oracle.depth, 24)
                self.assertEqual(min(e for row in oracle.grid_exponent for e in row if e is not None), expected_exponent)
                self.assertFalse(oracle.report()['device_gate_ready'])


if __name__ == '__main__':
    unittest.main()
