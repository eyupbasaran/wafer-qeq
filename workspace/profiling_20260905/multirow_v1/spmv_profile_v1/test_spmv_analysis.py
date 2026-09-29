"""Synthetic-only tests of R3 raw SpMV timing; no SDK, files or solver runs."""
import copy
from types import SimpleNamespace
import unittest

import numpy as np

import spmv_analysis as a


LAYOUT = SimpleNamespace(nrows=105, rows_per_pe=3, width=7, height=5)


def words(value):
    value &= a.MASK48
    return [value & 65535, (value >> 16) & 65535, (value >> 32) & 65535]


def fixture(enabled=True, origin=1000):
    profile = {'spmv_trace_words': np.zeros((35, 55, 6), np.uint16),
               'spmv_profile_meta': np.tile(np.asarray([1, 1, 55, 0] if enabled else [1, 0, 0, 0], np.uint32), (35, 1))}
    core = {'time_words': np.zeros((35, 6), np.uint16), 'time_ref': np.zeros((35, 3), np.uint16),
            'stats': np.tile(np.asarray(a.FULL_STATS, np.uint32), (35, 1)),
            'gather_trace_words': np.zeros((35, 128, 6), np.uint16)}
    for rank in range(35):
        start = origin + 100 + rank % 7
        time = start + 10
        intervals = [(time, time + 3 + rank % 3)]
        time = intervals[-1][1] + 10
        for iteration in range(1, 47):
            core['gather_trace_words'][rank, iteration - 1] = words(time) + words(time + 8)
            time += 11
            duration = 4 + rank % 5 + iteration % 3
            intervals.append((time, time + duration))
            time += duration + 5
            if iteration in a.REFRESH_UPDATES:
                intervals.append((time, time + 6 + rank % 4))
                time = intervals[-1][1] + 7
        intervals.append((time + 10, time + 19 + rank % 2))
        end = intervals[-1][1] + 100 + rank
        assert len(intervals) == 55
        core['time_words'][rank] = words(start) + words(end)
        correction = 10 - rank % 7 - rank // 7
        core['time_ref'][rank] = words(origin + correction)
        if enabled:
            profile['spmv_trace_words'][rank] = np.asarray([words(left) + words(right) for left, right in intervals], np.uint16)
    return profile, core


def set_interval(profile, rank, index, left, right):
    profile['spmv_trace_words'][rank, index] = words(left) + words(right)


class ValidationTests(unittest.TestCase):
    def test_sequence_census_and_refresh_slots(self):
        calls = a.expected_calls()
        self.assertEqual(len(calls), 55)
        self.assertEqual([call['kind'] for call in (calls[0], calls[-1])], ['initial', 'final'])
        self.assertEqual([call['p_update'] for call in calls if call['kind'] == 'p'], list(range(1, 47)))
        self.assertEqual([call['p_update'] for call in calls if call['kind'] == 'refresh'], [8, 16, 24, 32, 40, 45, 46])

    def test_valid_on_and_local_denominators(self):
        profile, core = fixture()
        result = a.validate_profile(profile, core, LAYOUT, True)
        self.assertEqual(len(result['per_pe']), 35)
        totals, whole = [], []
        for row in result['per_pe']:
            self.assertEqual(row['spmv_sum_cycles'] + row['all_other_local_cycles'], row['whole_local_cycles'])
            self.assertEqual(row['spmv_mean_per_call_cycles'], row['spmv_sum_cycles'] / 55)
            self.assertAlmostEqual(row['spmv_percent_of_local_whole'], 100 * row['spmv_sum_cycles'] / row['whole_local_cycles'])
            totals.append(row['spmv_sum_cycles'])
            whole.append(row['whole_local_cycles'])
        summary = result['spmv_summary']
        self.assertEqual(summary['percent_of_summed_pe_duration'], 100 * sum(totals) / sum(whole))
        self.assertEqual(summary['mean_local_percent'], sum(row['spmv_percent_of_local_whole'] for row in result['per_pe']) / 35)
        self.assertNotEqual(summary['mean_local_percent'], summary['percent_of_summed_pe_duration'])
        self.assertNotEqual(summary['percent_of_summed_pe_duration'], 100 * sum(totals) / (35 * result['whole_cycles']))
        latest = result['latest_finishing_pe']
        self.assertEqual(latest['whole_local_cycles'] + latest['start_skew_cycles'], result['whole_cycles'])
        self.assertEqual([row['calls_per_pe'] for row in result['by_call_kind']], [1, 46, 7, 1])

    def test_disabled_trace_is_not_a_zero_spmv_measurement(self):
        profile, core = fixture(False)
        result = a.validate_profile(profile, core, LAYOUT, False)
        self.assertIsNone(result['spmv_summary'])
        self.assertIsNone(result['spmv_intervals'])
        self.assertEqual(result['call_count'], 0)

    def test_u48_wrap_and_common_origin_normalization(self):
        p, c = fixture()
        expected = a.validate_profile(p, c, LAYOUT, True)
        p, c = fixture(origin=a.MASK48 - 115)
        self.assertEqual(expected, a.validate_profile(p, c, LAYOUT, True))
        p, c = fixture(origin=(1 << 32) - 115)
        self.assertEqual(expected, a.validate_profile(p, c, LAYOUT, True))

    def test_pe_skew_is_preserved(self):
        p, c = fixture()
        expected = a.validate_profile(p, c, LAYOUT, True)
        rank = 2
        for value, count in ((p['spmv_trace_words'], 55), (c['gather_trace_words'], 46)):
            for event in range(count):
                old = value[rank, event].copy()
                value[rank, event] = words(a._word48(old[:3]) + 30) + words(a._word48(old[3:]) + 30)
        old = c['time_words'][rank].copy()
        c['time_words'][rank] = words(a._word48(old[:3]) + 30) + words(a._word48(old[3:]) + 30)
        changed = a.validate_profile(p, c, LAYOUT, True)
        self.assertNotEqual(expected['timing'], changed['timing'])
        self.assertEqual(expected['per_pe'][rank]['spmv_sum_cycles'], changed['per_pe'][rank]['spmv_sum_cycles'])

    def test_metadata_rejections(self):
        for position, value in ((0, 2), (1, 0), (2, 54), (2, 56), (3, 1)):
            with self.subTest(position=position, value=value):
                p, c = fixture()
                p['spmv_profile_meta'][0, position] = value
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    a.validate_profile(p, c, LAYOUT, True)

    def test_shape_dtype_geometry_and_unused_gather_rejections(self):
        for field, change in (('spmv_trace_words', lambda x: x[:, :54]),
                              ('spmv_trace_words', lambda x: np.repeat(x, 3, axis=0)),
                              ('spmv_trace_words', lambda x: x.astype(np.uint32)),
                              ('spmv_profile_meta', lambda x: x.astype(np.uint16))):
            p, c = fixture()
            p[field] = change(p[field])
            with self.assertRaises(ValueError):
                a.validate_profile(p, c, LAYOUT, True)
        p, c = fixture()
        with self.assertRaisesRegex(ValueError, 'R3'):
            a.validate_profile(p, c, SimpleNamespace(nrows=105, rows_per_pe=1, width=15, height=7), True)
        c['gather_trace_words'][0, 46, 0] = 1
        with self.assertRaisesRegex(ValueError, 'Unused'):
            a.validate_profile(p, c, LAYOUT, True)

    def test_zero_reverse_overlap_and_outside_intervals(self):
        for kind in ('zero', 'reverse', 'overlap', 'before_whole', 'after_whole'):
            with self.subTest(kind=kind):
                p, c = fixture()
                left, right = map(a._word48, (p['spmv_trace_words'][0, 1, :3], p['spmv_trace_words'][0, 1, 3:]))
                if kind == 'zero': right = left
                elif kind == 'reverse': right = left - 1
                elif kind == 'overlap': left = a._word48(p['spmv_trace_words'][0, 0, 3:]) - 1
                elif kind == 'before_whole': left = a._word48(c['time_words'][0, :3]) - 1
                else: right = a._word48(c['time_words'][0, 3:]) + 1
                set_interval(p, 0, 1, left, right)
                with self.assertRaises(ValueError):
                    a.validate_profile(p, c, LAYOUT, True)

    def test_initial_and_p_gather_boundary_violations(self):
        calls = a.expected_calls()
        p_indices = {call['p_update']: call['index'] for call in calls if call['kind'] == 'p'}
        for kind in ('initial', 'p_start', 'p_end'):
            p, c = fixture()
            if kind == 'initial':
                index = 0
                left = a._word48(p['spmv_trace_words'][0, index, :3])
                right = a._word48(c['gather_trace_words'][0, 0, :3]) + 1
            elif kind == 'p_start':
                index = p_indices[1]
                left = a._word48(c['gather_trace_words'][0, 0, 3:]) - 1
                right = a._word48(p['spmv_trace_words'][0, index, 3:])
            else:
                index = p_indices[1]
                left = a._word48(p['spmv_trace_words'][0, index, :3])
                right = a._word48(c['gather_trace_words'][0, 1, :3]) + 1
            set_interval(p, 0, index, left, right)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                a.validate_profile(p, c, LAYOUT, True)

    def test_refresh_must_fit_before_next_p_gather(self):
        p, c = fixture()
        index = next(call['index'] for call in a.expected_calls() if call['kind'] == 'refresh')
        left = a._word48(p['spmv_trace_words'][0, index, :3])
        right = a._word48(c['gather_trace_words'][0, 8, :3]) + 1
        set_interval(p, 0, index, left, right)
        with self.assertRaisesRegex(ValueError, 'Refresh'):
            a.validate_profile(p, c, LAYOUT, True)

    def test_refresh_and_final_order_cannot_be_swapped(self):
        for indices in ((8, 9), (53, 54)):
            p, c = fixture()
            p['spmv_trace_words'][0, list(indices)] = p['spmv_trace_words'][0, list(reversed(indices))]
            with self.assertRaises(ValueError):
                a.validate_profile(p, c, LAYOUT, True)

    def test_boundary_equality_is_accepted(self):
        p, c = fixture()
        index = next(call['index'] for call in a.expected_calls() if call['kind'] == 'p')
        set_interval(p, 0, index, a._word48(c['gather_trace_words'][0, 0, 3:]),
                     a._word48(c['gather_trace_words'][0, 1, :3]))
        a.validate_profile(p, c, LAYOUT, True)

    def test_disabled_nonzero_and_stats_rejected(self):
        p, c = fixture(False)
        p['spmv_trace_words'][0, 0, 0] = 1
        with self.assertRaisesRegex(ValueError, 'OFF'):
            a.validate_profile(p, c, LAYOUT, False)
        p, c = fixture()
        c['stats'][0, 0] = 45
        with self.assertRaisesRegex(ValueError, 'stats'):
            a.validate_profile(p, c, LAYOUT, True)

    def test_invalid_whole_or_gather_interval(self):
        for which in ('whole_zero', 'whole_long', 'gather_zero', 'gather_overlap'):
            p, c = fixture()
            if which.startswith('whole'):
                start = a._word48(c['time_words'][0, :3])
                c['time_words'][0, 3:] = words(start + (0 if which == 'whole_zero' else 1 << 31))
            elif which == 'gather_zero':
                c['gather_trace_words'][0, 0, 3:] = c['gather_trace_words'][0, 0, :3]
            else:
                c['gather_trace_words'][0, 1, :3] = c['gather_trace_words'][0, 0, :3]
            with self.subTest(which=which), self.assertRaises(ValueError):
                a.validate_profile(p, c, LAYOUT, True)


def captures(off=988488, on=1000000):
    return {name: {'schema': 'qeq-r3-spmv-raw-profile-validation-v1', 'status': 'validated',
                   'layout': {'rows_per_pe': 3}, 'enabled': name.endswith('on'),
                   'whole_cycles': on if name.endswith('on') else off}
            for name in a.RUN_ORDER}


class ComparisonTests(unittest.TestCase):
    def test_pass(self):
        result = a.compare_arms(captures(), [988488, 988488])
        self.assertTrue(result['all_attribution_gates_pass'])
        self.assertEqual(result['assessment'], 'share-with-caveats')

    def test_overhead_failure_is_diagnostic_only(self):
        result = a.compare_arms(captures(on=1177621), a.PARENT_CYCLES)
        self.assertEqual(result['status'], 'validated')
        self.assertEqual(result['assessment'], 'diagnostic-limited')
        self.assertFalse(result['attribution_gates']['on_vs_off_within_5_percent'])

    def test_exact_threshold_boundaries(self):
        for percent in (1, 5):
            self.assertTrue(a._within_percent(10000 + percent * 100, 10000, percent))
            self.assertTrue(a._within_percent(10000 - percent * 100, 10000, percent))
            self.assertFalse(a._within_percent(10001 + percent * 100, 10000, percent))
            self.assertFalse(a._within_percent(9999 - percent * 100, 10000, percent))
        for delta, expected in ((9884, True), (9885, False), (-9884, True), (-9885, False)):
            result = a.compare_arms(captures(off=988488 + delta), a.PARENT_CYCLES)
            self.assertEqual(result['attribution_gates']['off_vs_original_within_1_percent'], expected)
        for delta, expected in ((49424, True), (49425, False), (-49424, True), (-49425, False)):
            result = a.compare_arms(captures(on=988488 + delta), a.PARENT_CYCLES)
            self.assertEqual(result['attribution_gates']['on_vs_off_within_5_percent'], expected)

    def test_changed_normalized_repeat_rejected(self):
        data = captures()
        data['3-r3-off']['whole_cycles'] += 1
        with self.assertRaisesRegex(ValueError, 'repeats'):
            a.compare_arms(data, a.PARENT_CYCLES)
        p, c = fixture()
        on = a.validate_profile(p, c, LAYOUT, True)
        data = captures()
        data['1-r3-on'], data['2-r3-on'] = on, copy.deepcopy(on)
        data['2-r3-on']['spmv_intervals']['start_common_origin_cycles'][0][0] += 1
        with self.assertRaisesRegex(ValueError, 'repeats'):
            a.compare_arms(data, a.PARENT_CYCLES)

    def test_wrong_parent_mode_population_or_missing_run(self):
        with self.assertRaisesRegex(ValueError, 'Parent'):
            a.compare_arms(captures(), [988498, 988498])
        for mutation in ('mode', 'rows', 'missing', 'bool_cycles'):
            data = captures()
            if mutation == 'mode': data['3-r3-off']['enabled'] = True
            elif mutation == 'rows': data['3-r3-off']['layout']['rows_per_pe'] = 1
            elif mutation == 'bool_cycles': data['3-r3-off']['whole_cycles'] = True
            else: del data['3-r3-off']
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                a.compare_arms(data, a.PARENT_CYCLES)


if __name__ == '__main__':
    unittest.main()
