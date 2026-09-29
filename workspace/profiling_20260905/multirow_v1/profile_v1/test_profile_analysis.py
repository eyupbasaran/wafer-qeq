"""Synthetic host-only tests; no SDK, PCG oracle, files or network access."""
import copy
from types import SimpleNamespace
import unittest

import numpy as np

import profile_analysis as a


def words(value):
    value &= a.MASK48
    return [value & 65535, (value >> 16) & 65535, (value >> 32) & 65535]


def fixture(rows=1, enabled=True, origin=1000, elapsed_scale=1):
    layout = SimpleNamespace(nrows=105, rows_per_pe=rows,
                             width=15 if rows == 1 else 7, height=7 if rows == 1 else 5)
    npe = layout.width * layout.height
    profile = {key: np.zeros((npe, 16), np.uint32)
               for key in a.PROFILE_KEYS - {'profile_meta', 'profile_bounds'}}
    profile['profile_meta'] = np.zeros((npe, 8), np.uint32)
    profile['profile_bounds'] = np.zeros((npe, 6), np.uint16)
    core = {'stats': np.tile(np.asarray(a.FULL_STATS, np.uint32), (npe, 1)),
            'time_words': np.zeros((npe, 6), np.uint16),
            'time_ref': np.zeros((npe, 3), np.uint16),
            'gather_trace_words': np.zeros((npe, 128, 6), np.uint16)}
    contract = a.expected_contract()
    sequence = a.expected_sequence()
    for rank in range(npe):
        # Different phase maxima belong to different ranks. Their sum must
        # never be presented as one PE's total or the cross-PE envelope.
        durations = [elapsed_scale * (1 + category + (rank % 3 if category == rank % 15 else 0))
                     for category, _ in sequence[:-1]]
        start = origin + 100 + rank % 5
        end = start + sum(durations)
        correction = layout.width + layout.height - 2 - (rank % layout.width + rank // layout.width)
        core['time_ref'][rank] = words(origin + correction)
        core['time_words'][rank] = words(start) + words(end)
        timestamp, gather_id = start, 0
        for (category, phase), duration in zip(sequence[:-1], durations):
            if category == 3:
                core['gather_trace_words'][rank, gather_id] = words(timestamp) + words(timestamp + duration)
                gather_id += 1
            if enabled:
                profile['profile_cycles'][rank, category] += duration
                profile['profile_counts'][rank, category] += 1
                if category == 7:
                    profile['profile_scalar_phase_cycles'][rank, phase] += duration
                    profile['profile_scalar_phase_counts'][rank, phase] += 1
            timestamp += duration
        profile['profile_meta'][rank, 0] = 1
        if enabled:
            profile['profile_bounds'][rank] = core['time_words'][rank]
            profile['profile_meta'][rank] = [1, 1, 801, 0, 2, end - start,
                                           contract['sequence_hash_a16'], contract['sequence_hash_b16']]
    return profile, core, layout


class ProfileTests(unittest.TestCase):
    def test_expected_frozen_counts(self):
        contract = a.expected_contract()
        self.assertEqual(contract['markers'], 801)
        self.assertEqual(contract['counts'], [294, 1, 46, 46, 9, 9, 55, 193, 1, 46, 45, 45, 7, 1, 2, 0])
        self.assertEqual(contract['scalar_counts'], [0, 0, 1, 0, 1, 0, 46, 46, 0, 7, 45, 45, 0, 1, 1, 0])
        self.assertEqual(sum(contract['counts']), 800)

    def test_on_both_physical_layouts(self):
        for rows, npe in ((1, 105), (3, 35)):
            profile, core, layout = fixture(rows)
            result = a.validate_profile(profile, core, layout, True)
            self.assertEqual(len(result['per_pe']), npe)
            self.assertEqual(len(result['categories']), 15)
            self.assertAlmostEqual(sum(row['percent_of_summed_pe_duration'] for row in result['categories']), 100)
            latest = result['latest_finishing_pe']
            self.assertEqual(sum(latest['category_cycles']) + latest['start_skew_cycles'], result['whole_cycles'])
            self.assertTrue(result['p_gather_total_matches_existing_trace'])

    def test_off(self):
        for rows in (1, 3):
            profile, core, layout = fixture(rows, False)
            result = a.validate_profile(profile, core, layout, False)
            self.assertIsNone(result['categories'])
            self.assertEqual(len(result['per_pe']), 105 // rows)

    def test_u48_wrap_and_common_offset_normalization(self):
        for rows in (1, 3):
            p, c, layout = fixture(rows)
            normal = a.validate_profile(p, c, layout, True)
            p, c, layout = fixture(rows, origin=a.MASK48 - 110)
            self.assertEqual(normal, a.validate_profile(p, c, layout, True))

    def test_changed_pe_skew_is_retained(self):
        p, c, layout = fixture()
        normal = a.validate_profile(p, c, layout, True)
        rank = 1
        for offset in (0, 3):
            c['time_words'][rank, offset:offset + 3] = words(a._word_value(c['time_words'][rank, offset:offset + 3]) + 2)
        c['gather_trace_words'][rank, :46] = np.asarray(
            [words(a._word_value(event[:3]) + 2) + words(a._word_value(event[3:]) + 2)
             for event in c['gather_trace_words'][rank, :46]], np.uint16)
        p['profile_bounds'][rank] = c['time_words'][rank]
        shifted = a.validate_profile(p, c, layout, True)
        self.assertNotEqual(normal['per_pe'], shifted['per_pe'])

    def test_invalid_profile_mutations(self):
        mutations = {
            'schema': lambda p, c: p['profile_meta'].__setitem__((0, 0), 2),
            'enable': lambda p, c: p['profile_meta'].__setitem__((0, 1), 0),
            'markers': lambda p, c: p['profile_meta'].__setitem__((0, 2), 800),
            'error_bits': lambda p, c: p['profile_meta'].__setitem__((0, 3), 1),
            'lifecycle': lambda p, c: p['profile_meta'].__setitem__((0, 4), 1),
            'total': lambda p, c: p['profile_meta'].__setitem__((0, 5), 1),
            'hash_a': lambda p, c: p['profile_meta'].__setitem__((0, 6), 65536),
            'hash_b': lambda p, c: p['profile_meta'].__setitem__((0, 7), 65536),
            'bounds': lambda p, c: p['profile_bounds'].__setitem__((0, 0), 0),
            'counts': lambda p, c: p['profile_counts'].__setitem__((0, 2), 45),
            'scalar_counts': lambda p, c: p['profile_scalar_phase_counts'].__setitem__((0, 6), 45),
            'category_sum': lambda p, c: p['profile_cycles'].__setitem__((0, 0), 1),
            'scalar_sum': lambda p, c: p['profile_scalar_phase_cycles'].__setitem__((0, 6), 1),
            'done_cycles': lambda p, c: p['profile_cycles'].__setitem__((0, 15), 1),
            'unused_scalar': lambda p, c: p['profile_scalar_phase_cycles'].__setitem__((0, 0), 1),
            'stats': lambda p, c: c['stats'].__setitem__((0, 0), 43),
            'unused_gather': lambda p, c: c['gather_trace_words'].__setitem__((0, 46, 0), 1),
            'backwards_gather': lambda p, c: c['gather_trace_words'].__setitem__((0, 0, slice(3, 6)), c['gather_trace_words'][0, 0, :3]),
            'gather_cycles': lambda p, c: c['gather_trace_words'].__setitem__((0, 0, 3), int(c['gather_trace_words'][0, 0, 3]) + 1),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                p, c, layout = fixture()
                mutate(p, c)
                with self.assertRaises(ValueError):
                    a.validate_profile(p, c, layout, True)

    def test_invalid_shapes_and_disabled_nonzero(self):
        p, c, layout = fixture(3)
        p['profile_cycles'] = np.repeat(p['profile_cycles'], 3, axis=0)
        with self.assertRaises(ValueError):
            a.validate_profile(p, c, layout, True)
        p, c, layout = fixture()
        p['profile_bounds'] = p['profile_bounds'].astype(np.uint32)
        with self.assertRaises(ValueError):
            a.validate_profile(p, c, layout, True)
        p, c, layout = fixture(enabled=False)
        p['profile_cycles'][0, 0] = 1
        with self.assertRaises(ValueError):
            a.validate_profile(p, c, layout, False)

    def test_large_or_reversed_whole_interval(self):
        for length in (0, -1, a.LIMIT32):
            p, c, layout = fixture()
            start = a._word_value(c['time_words'][0, :3])
            c['time_words'][0, 3:] = words(start + length)
            with self.assertRaises(ValueError):
                a.validate_profile(p, c, layout, True)


def comparisons(cycles=None):
    cycles = cycles or {'r1-off': 832521, 'r1-on': 840000, 'r3-off': 988488, 'r3-on': 1000000}
    result = {}
    for name in a.RUN_ORDER:
        _, geometry, mode = name.split('-')
        result[name] = {'schema': 'qeq-multirow-cumulative-profile-validation-v1', 'status': 'validated',
                        'layout': {'rows_per_pe': int(geometry[1])}, 'enabled': mode == 'on',
                        'whole_cycles': cycles[geometry + '-' + mode]}
    return result


class ComparisonTests(unittest.TestCase):
    def test_pass_and_known_negative_parent_result(self):
        result = a.compare_arms(comparisons(), copy.deepcopy(a.PARENT_CYCLES))
        self.assertTrue(result['all_attribution_gates_pass'])
        self.assertAlmostEqual(result['cross_geometry']['off_r3_extra_cycles_percent_vs_r1'], 18.7343021977824)
        self.assertEqual(result['assessment'], 'share-with-caveats')

    def test_large_on_overhead_is_interpretation_failure(self):
        data = comparisons({'r1-off': 832521, 'r1-on': 1000000, 'r3-off': 988488, 'r3-on': 1200000})
        result = a.compare_arms(data, a.PARENT_CYCLES)
        self.assertFalse(result['all_attribution_gates_pass'])
        self.assertEqual(result['status'], 'validated')
        self.assertEqual(result['assessment'], 'diagnostic-limited')

    def test_cross_geometry_distortion_can_fail_with_small_individual_overhead(self):
        data = comparisons({'r1-off': 832521, 'r1-on': 832521, 'r3-off': 988488, 'r3-on': 1025000})
        result = a.compare_arms(data, a.PARENT_CYCLES)
        self.assertTrue(result['attribution_gates']['r3_on_vs_off_within_5_percent'])
        self.assertFalse(result['attribution_gates']['cross_geometry_slowdown_shift_within_2_percentage_points'])

    def test_off_layout_effect_fails(self):
        data = comparisons({'r1-off': 850000, 'r1-on': 850000, 'r3-off': 988488, 'r3-on': 988488})
        self.assertFalse(a.compare_arms(data, a.PARENT_CYCLES)['attribution_gates']['r1_off_vs_original_within_1_percent'])

    def test_wrong_parent_repeat_or_mode_rejected(self):
        with self.assertRaises(ValueError):
            a.compare_arms(comparisons(), {'r1': [781717, 781717], 'r3': [988488, 988488]})
        data = comparisons()
        data['7-r1-off']['whole_cycles'] += 1
        with self.assertRaises(ValueError):
            a.compare_arms(data, a.PARENT_CYCLES)
        data = comparisons()
        data['7-r1-off']['enabled'] = True
        with self.assertRaises(ValueError):
            a.compare_arms(data, a.PARENT_CYCLES)


if __name__ == '__main__':
    unittest.main()
