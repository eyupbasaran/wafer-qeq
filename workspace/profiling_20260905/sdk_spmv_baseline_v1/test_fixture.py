"""Frozen trace qualification tests; no SDK, network or device execution."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

import fixture as f


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = Path(__file__).resolve().parents[2]
        cls.arrays, cls.report = f.load_fixture(cls.workspace)
        capture = cls.workspace / f.CAPTURE
        with np.load(capture / 'raw.npz', allow_pickle=False) as z:
            cls.raw = {k: z[k].copy() for k in z.files}
        with np.load(capture / 'input_echo.npz', allow_pickle=False) as z:
            cls.echo = {k: z[k].copy() for k in z.files}
        cls.result = json.loads((capture / 'result.json').read_text(encoding='utf-8'))

    def inputs(self):
        return copy.deepcopy((self.raw, self.echo, self.result))

    def test_authenticated_selected_cases(self):
        self.assertEqual([c['iteration_one_based'] for c in self.report['cases']], [1, 23, 46])
        self.assertEqual([c['active_rhs_mask'] for c in self.report['cases']], [3, 3, 2])
        self.assertEqual(len(self.report['sources']), 4)
        self.assertTrue(all(c['ordered_fp32_matches_parent_bits'] for c in self.report['cases']))

    def test_host_scope_and_zero_slots(self):
        self.assertEqual(int(self.arrays['row_length'].sum()) + f.N, 4253)
        self.assertEqual(np.count_nonzero(self.arrays['dense_h']), 4239)
        self.assertEqual(self.report['retained_explicit_zero_entries'], 14)
        self.assertFalse(self.report['device_executed'])
        self.assertFalse(self.report['new_pcg_solve_executed'])
        self.assertIsNone(self.report['performance_result'])

    def test_source_digest_rejected(self):
        with patch.object(f, 'sha_bytes', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'Frozen file hash differs'):
                f.load_fixture(self.workspace)

    def test_parent_identity_and_settings_rejected(self):
        for field, value in [('status', 'failed'), ('physical_endpoint', 'device'),
                             ('raw_sha256', '0' * 64)]:
            with self.subTest(field=field):
                raw, echo, result = self.inputs()
                result[field] = value
                with self.assertRaises(ValueError): f.validate_and_select(raw, echo, result)
        for field in ('solver_settings', 'layout'):
            raw, echo, result = self.inputs()
            result[field] = {}
            with self.assertRaises(ValueError): f.validate_and_select(raw, echo, result)
        raw, echo, result = self.inputs()
        result['science_validation']['settings']['replace_interval'] = 16
        with self.assertRaisesRegex(ValueError, 'scientific settings'):
            f.validate_and_select(raw, echo, result)

    def test_input_echo_bit_mutation_rejected(self):
        raw, echo, result = self.inputs()
        echo['diag'].view(np.uint32)[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'Input echo differs'):
            f.validate_and_select(raw, echo, result)

    def test_bad_initial_vector_rejected(self):
        for value in (np.zeros((105, 1), np.float32), np.full((105, 2), np.nan, np.float32)):
            raw, echo, result = self.inputs()
            echo['initial_x'] = value
            with self.assertRaises(ValueError): f.validate_and_select(raw, echo, result)

    def test_owner_stats_masks_rejected(self):
        for key in ('row_ids', 'stats', 'active_trace'):
            with self.subTest(key=key):
                raw, echo, result = self.inputs()
                raw[key].flat[0] ^= 1
                with self.assertRaises(ValueError): f.validate_and_select(raw, echo, result)

    def test_trace_value_mutation_rejected(self):
        raw, echo, result = self.inputs()
        raw['ap_trace'].view(np.uint32)[0, 22, 0] ^= 1
        with self.assertRaisesRegex(ValueError, 'ordered SpMV trace mismatch'):
            f.validate_and_select(raw, echo, result)

    def test_inactive_rhs_is_exact_positive_zero(self):
        for suffix in ('p', 'parent_ap', 'fp64_ap', 'sum_abs_terms'):
            a = self.arrays['event_046_' + suffix][:, 0]
            self.assertTrue(np.all(a == 0))
            self.assertFalse(np.any(np.signbit(a)))

    def test_invalid_ell_rejected(self):
        for mutation in ('length', 'range', 'duplicate', 'nonfinite', 'asymmetric'):
            a = {k: self.arrays[k].copy() for k in f.MATRIX_FIELDS}
            if mutation == 'length': a['row_length'][0] = 67
            if mutation == 'range': a['columns'][0, 0] = 105
            if mutation == 'duplicate': a['columns'][0, 0] = 0
            if mutation == 'nonfinite': a['values'][0, 0] = np.nan
            if mutation == 'asymmetric': a['values'].view(np.uint32)[0, 0] ^= 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                f.matrix_from_ell(*(a[k] for k in f.MATRIX_FIELDS))

    def test_fp64_oracle_independent_of_parent_output(self):
        a = self.arrays
        for label in ('event_001', 'event_023', 'event_046'):
            ref, scale = f.fp64_product(a['dense_h'], a[label + '_p'])
            self.assertTrue(f.bits_equal(ref, a[label + '_fp64_ap']))
            self.assertTrue(f.bits_equal(scale, a[label + '_sum_abs_terms']))


if __name__ == '__main__':
    unittest.main()
