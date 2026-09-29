"""Synthetic clock/census tests only; no solver, SDK or device evidence."""
import copy
import json
import unittest
from types import SimpleNamespace

import numpy as np

import timeline_analysis as analysis


def words(value):
    return [value & 65535, (value >> 16) & 65535, (value >> 32) & 65535]


def layout_for(rows):
    width, height = (15, 7) if rows == 1 else (7, 5)
    return {'nrows': 105, 'rows_per_pe': rows, 'width': width, 'height': height,
            'npe': width * height}


def fixture(rows=3, enabled=True, origin=1000, host_gap=100, extra_rank_skew=None):
    layout = layout_for(rows)
    npe, width, height = layout['npe'], layout['width'], layout['height']
    trace = np.zeros((npe, 102, 3), np.uint16)
    meta = np.tile(np.asarray([1, int(enabled), 102 if enabled else 0, 0], np.uint32), (npe, 1))
    core = {'time_words': np.zeros((npe, 6), np.uint16),
            'time_ref': np.zeros((npe, 3), np.uint16),
            'gather_trace_words': np.zeros((npe, 128, 6), np.uint16),
            'stats': np.tile(np.asarray(analysis.FULL_STATS, np.uint32), (npe, 1))}
    p_indices = [m['index'] for m in analysis.expected_markers() if m['marker'] == 'p_update']
    for rank in range(npe):
        extra = 0 if extra_rank_skew is None else extra_rank_skew.get(rank, 0)
        start = origin + host_gap + rank % width + extra
        points = [start]
        for index in range(101):
            points.append(points[-1] + 20 + index % 7 + rank % 5)
        core['time_ref'][rank] = words(origin + width + height - 2 - (rank % width + rank // width))
        core['time_words'][rank] = words(points[0]) + words(points[-1])
        for event, index in enumerate(p_indices):
            core['gather_trace_words'][rank, event] = words(points[index] + 3) + words(points[index + 1] - 3)
        if enabled:
            trace[rank] = np.asarray([words(value) for value in points], np.uint16)
    return {'phase_trace_words': trace, 'timeline_meta': meta}, core, layout


def validate(rows=3, enabled=True, **kwargs):
    profile, core, layout = fixture(rows, enabled, **kwargs)
    return analysis.validate_profile(profile, core, layout, enabled)


def comparison_fixture():
    result = {}
    for name in analysis.RUN_ORDER:
        rows = int(name.split('-')[1][1:])
        on = name.endswith('-on')
        original = analysis.PARENT_CYCLES['r' + str(rows)][0]
        # These reports are synthetic comparison-layer inputs, not device captures.
        result[name] = {'schema': analysis.VALIDATION_SCHEMA, 'status': 'validated',
                        'enabled': on, 'layout': layout_for(rows),
                        'whole_cycles': original + (original // 50 if on else 0)}
    return result


class TimelineTests(unittest.TestCase):
    def test_independent_sequence_matches_generator_schema(self):
        # The production analyzer does not import the generator. This explicit
        # integration check compares independently assembled source contracts.
        import build_timeline
        schema = build_timeline.timeline_schema()
        path = schema['expected_successful_path']
        markers = analysis.expected_markers()
        remapped = [{'point_index': marker['index'],
                     **{key: value for key, value in marker.items() if key != 'index'}}
                    for marker in markers]
        self.assertEqual(path['points'], remapped)
        self.assertEqual(path['category_counts'], analysis.CATEGORY_COUNTS)
        self.assertEqual(path['point_count'], analysis.POINTS)
        self.assertEqual(path['interval_count'], analysis.INTERVALS)
        self.assertEqual(path['nested_p_gathers'], [
            {'gather_index': marker['iteration'] - 1, 'iteration': marker['iteration'],
             'start_point_index': marker['index'], 'end_point_index': marker['index'] + 1}
            for marker in markers if marker['marker'] == 'p_update'])
        self.assertEqual(schema['enabled_success_meta'], [1, 1, 102, 0])
        self.assertEqual(schema['disabled_meta'], [1, 0, 0, 0])
        self.assertEqual(schema['arrays']['phase_trace_words']['per_pe_shape'], [102, 3])
        self.assertEqual(schema['arrays']['timeline_meta']['per_pe_shape'], [4])

    def test_exact_marker_census(self):
        markers = analysis.expected_markers()
        self.assertEqual(len(markers), 102)
        self.assertEqual([m['index'] for m in markers], list(range(102)))
        self.assertEqual(markers[0], {'index': 0, 'marker': 'whole_start', 'iteration': 0,
                                     'interval_category': 'setup'})
        self.assertEqual(markers[-1]['marker'], 'whole_end')
        self.assertIsNone(markers[-1]['interval_category'])
        self.assertEqual([m['iteration'] for m in markers if m['marker'] == 'refresh_x'],
                         [8, 16, 24, 32, 40, 45, 46])
        self.assertEqual([m['iteration'] for m in markers if m['marker'] == 'rho_direction'], list(range(1, 46)))
        self.assertEqual([m['marker'] for m in markers[-4:]], ['p_update', 'refresh_x', 'final_x', 'whole_end'])
        self.assertEqual({cat: sum(m['interval_category'] == cat for m in markers)
                          for cat in analysis.CATEGORIES}, analysis.CATEGORY_COUNTS)

    def test_both_geometries_exact_local_partition(self):
        for rows in (1, 3):
            with self.subTest(rows=rows):
                result = validate(rows)
                npe = 105 // rows
                self.assertEqual(len(result['per_pe']), npe)
                self.assertEqual(result['category_counts'], analysis.CATEGORY_COUNTS)
                for rank, row in enumerate(result['per_pe']):
                    expected = sum(20 + i % 7 + rank % 5 for i in range(101))
                    self.assertEqual(row['whole_local_cycles'], expected)
                    self.assertEqual(sum(row['category_cycles'].values()), expected)
                    self.assertEqual(sum(result['timeline']['duration_cycles'][rank]), expected)
                    self.assertAlmostEqual(sum(row['category_percent_of_local_whole'].values()), 100)
                    self.assertLessEqual(row['p_gather_sum_cycles'], row['category_cycles']['p_update'])
                self.assertAlmostEqual(sum(cat['mean_local_percent'] for cat in result['categories']), 100)
                self.assertAlmostEqual(sum(cat['percent_of_summed_pe_duration'] for cat in result['categories']), 100)
                latest = result['latest_finishing_pe']
                self.assertEqual(latest['whole_local_cycles'] + latest['start_skew_cycles'], result['whole_cycles'])
                self.assertEqual(latest['completion_lag_cycles'], 0)
                self.assertTrue(result['p_gathers_nested_in_p_update_intervals'])

    def test_category_statistics_denominators(self):
        result = validate()
        total_local = sum(row['whole_local_cycles'] for row in result['per_pe'])
        for category in result['categories']:
            name = category['name']
            values = [row['category_cycles'][name] for row in result['per_pe']]
            self.assertEqual(category['summed_cycles_per_pe']['sum'], sum(values))
            self.assertEqual(category['summed_cycles_per_pe']['min'], min(values))
            self.assertEqual(category['summed_cycles_per_pe']['max'], max(values))
            self.assertEqual(category['percent_of_summed_pe_duration'], 100 * sum(values) / total_local)
            self.assertEqual(category['mean_local_percent'], sum(
                100 * row['category_cycles'][name] / row['whole_local_cycles'] for row in result['per_pe']) / 35)

    def test_off_does_not_claim_zero_phase_cost(self):
        for rows in (1, 3):
            result = validate(rows, False)
            self.assertEqual(result['marker_count'], 0)
            self.assertIsNone(result['categories'])
            self.assertIsNone(result['timeline'])
            self.assertIsNone(result['p_gathers_nested_in_p_update_intervals'])
            self.assertNotIn('category_cycles', result['per_pe'][0])

    def test_u48_low32_wrap_and_uniform_untimed_gap_normalize(self):
        for rows in (1, 3):
            for enabled in (False, True):
                expected = validate(rows, enabled)
                for origin, gap in ((analysis.MASK48 - 150, 100), ((1 << 32) - 150, 100), (50, 90000)):
                    with self.subTest(rows=rows, enabled=enabled, origin=origin):
                        self.assertEqual(validate(rows, enabled, origin=origin, host_gap=gap), expected)

    def test_cross_pe_skew_is_preserved(self):
        before = validate()
        after = validate(extra_rank_skew={1: 2})
        self.assertNotEqual(before, after)
        self.assertEqual(before['per_pe'][1]['whole_local_cycles'], after['per_pe'][1]['whole_local_cycles'])
        self.assertEqual(after['per_pe'][1]['start_skew_cycles'] - before['per_pe'][1]['start_skew_cycles'], 2)

    def test_object_layout_and_json_ready(self):
        profile, core, layout = fixture()
        result = analysis.validate_profile(profile, core, SimpleNamespace(**layout), True)
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_metadata_mutations(self):
        for enabled in (False, True):
            for field, bad in ((0, 2), (1, 1 - int(enabled)), (2, 101), (2, 103), (3, 1)):
                with self.subTest(enabled=enabled, field=field, bad=bad):
                    profile, core, layout = fixture(enabled=enabled)
                    profile['timeline_meta'][0, field] = bad
                    with self.assertRaisesRegex(ValueError, 'metadata'):
                        analysis.validate_profile(profile, core, layout, enabled)

    def test_off_nonzero_rejected(self):
        profile, core, layout = fixture(enabled=False)
        profile['phase_trace_words'][0, 100, 2] = 1
        with self.assertRaisesRegex(ValueError, 'OFF timeline'):
            analysis.validate_profile(profile, core, layout, False)

    def test_exact_keys_dtype_and_shapes(self):
        mutations = [lambda p: p.update(extra=np.zeros(1)),
                     lambda p: p.update(phase_trace_words=p['phase_trace_words'].astype(np.uint32)),
                     lambda p: p.update(timeline_meta=p['timeline_meta'].astype(np.uint16)),
                     lambda p: p.update(phase_trace_words=p['phase_trace_words'][:, :-1]),
                     lambda p: p.update(phase_trace_words=np.repeat(p['phase_trace_words'], 3, axis=0)),
                     lambda p: p.update(timeline_meta=p['timeline_meta'][:-1])]
        for mutate in mutations:
            profile, core, layout = fixture()
            mutate(profile)
            with self.assertRaises(ValueError):
                analysis.validate_profile(profile, core, layout, True)

    def test_invalid_layout_and_enable_type(self):
        for change in ({'nrows': 104}, {'width': 5, 'height': 7}, {'rows_per_pe': True},
                       {'npe': 105}, {'npe': True}, {'height': 5.0}):
            profile, core, layout = fixture()
            layout.update(change)
            with self.assertRaises(ValueError):
                analysis.validate_profile(profile, core, layout, True)
        profile, core, layout = fixture()
        with self.assertRaises(ValueError):
            analysis.validate_profile(profile, core, layout, 1)

    def test_core_shape_stats_and_unused_slots(self):
        mutations = [lambda c: c.update(time_words=c['time_words'].astype(np.uint32)),
                     lambda c: c.update(time_ref=c['time_ref'][:-1]),
                     lambda c: c.update(stats=np.zeros((35, 8), np.uint32)),
                     lambda c: c['gather_trace_words'].__setitem__((0, 46, 0), 1)]
        for mutate in mutations:
            profile, core, layout = fixture()
            mutate(core)
            with self.assertRaises(ValueError):
                analysis.validate_profile(profile, core, layout, True)

    def test_original_endpoints_exact(self):
        for point in (0, 101):
            profile, core, layout = fixture()
            profile['phase_trace_words'][0, point, 0] += 1
            with self.assertRaisesRegex(ValueError, 'original whole'):
                analysis.validate_profile(profile, core, layout, True)

    def test_nonpositive_unordered_and_outside_points(self):
        for value in ('equal', 'reverse', 'outside'):
            profile, core, layout = fixture()
            if value == 'equal':
                profile['phase_trace_words'][0, 10] = profile['phase_trace_words'][0, 9]
            elif value == 'reverse':
                profile['phase_trace_words'][0, [9, 10]] = profile['phase_trace_words'][0, [10, 9]]
            else:
                profile['phase_trace_words'][0, 10] = words(100000)
            with self.assertRaisesRegex(ValueError, 'positive and ordered'):
                analysis.validate_profile(profile, core, layout, True)

    def test_half_wrap_and_long_whole_rejected(self):
        profile, core, layout = fixture()
        profile['phase_trace_words'][0, 10] = words(1000 + analysis.HALF48)
        with self.assertRaisesRegex(ValueError, 'half-wrap'):
            analysis.validate_profile(profile, core, layout, True)
        profile, core, layout = fixture(enabled=False)
        core['time_words'][0, 3:] = words(1100 + (1 << 31))
        with self.assertRaisesRegex(ValueError, 'Whole PE-local'):
            analysis.validate_profile(profile, core, layout, False)

    def test_gather_nonpositive_overlap_and_whole_bounds(self):
        for change in ('equal', 'overlap', 'outside'):
            profile, core, layout = fixture()
            if change == 'equal':
                core['gather_trace_words'][0, 1, 3:] = core['gather_trace_words'][0, 1, :3]
            elif change == 'overlap':
                core['gather_trace_words'][0, 1, :3] = core['gather_trace_words'][0, 0, :3]
            else:
                core['gather_trace_words'][0, 45, 3:] = words(99999)
            with self.assertRaisesRegex(ValueError, 'P-gather intervals'):
                analysis.validate_profile(profile, core, layout, True)

    def test_gather_must_be_in_corresponding_macro(self):
        profile, core, layout = fixture()
        # Move the first gather to the following direction interval while
        # retaining positivity, global ordering and whole containment.
        p_index = next(m['index'] for m in analysis.expected_markers() if m['marker'] == 'p_update')
        left = analysis._word48(profile['phase_trace_words'][0, p_index + 1])
        core['gather_trace_words'][0, 0] = words(left + 1) + words(left + 2)
        with self.assertRaisesRegex(ValueError, 'corresponding p_update'):
            analysis.validate_profile(profile, core, layout, True)

    def test_outer_gather_equality_is_accepted(self):
        profile, core, layout = fixture()
        p_indices = [m['index'] for m in analysis.expected_markers() if m['marker'] == 'p_update']
        for event, index in enumerate(p_indices):
            core['gather_trace_words'][:, event, :3] = profile['phase_trace_words'][:, index]
            core['gather_trace_words'][:, event, 3:] = profile['phase_trace_words'][:, index + 1]
        result = analysis.validate_profile(profile, core, layout, True)
        for row in result['per_pe']:
            self.assertEqual(row['p_gather_sum_cycles'], row['category_cycles']['p_update'])


class ComparisonTests(unittest.TestCase):
    def test_scheduled_comparison_passes(self):
        result = analysis.compare_arms(comparison_fixture(), copy.deepcopy(analysis.PARENT_CYCLES))
        self.assertTrue(result['all_attribution_gates_pass'])
        self.assertEqual(result['assessment'], 'share-with-caveats')
        self.assertEqual(len(result['attribution_gates']), 5)
        self.assertEqual(len(result['repetitions']), 4)
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_exact_percent_boundaries(self):
        for percent in (1, 5):
            for sign in (-1, 1):
                self.assertTrue(analysis._within_percent(10000 + sign * percent * 100, 10000, percent))
                self.assertFalse(analysis._within_percent(10000 + sign * (percent * 100 + 1), 10000, percent))

    def test_exact_cross_geometry_boundary(self):
        self.assertTrue(analysis._within_slowdown_shift(10000, 12000, 10000, 12200))
        self.assertFalse(analysis._within_slowdown_shift(10000, 12000, 10000, 12201))
        self.assertTrue(analysis._within_slowdown_shift(10000, 12000, 10000, 11800))
        self.assertFalse(analysis._within_slowdown_shift(10000, 12000, 10000, 11799))
        big = 1 << 58
        self.assertTrue(analysis._within_slowdown_shift(big, 2 * big, big, 2 * big))

    def test_overhead_failure_is_diagnostic_not_scientific_failure(self):
        captures = comparison_fixture()
        for name in ('2-r3-on', '5-r3-on'):
            captures[name]['whole_cycles'] = 1200000
        result = analysis.compare_arms(captures, analysis.PARENT_CYCLES)
        self.assertEqual(result['status'], 'validated')
        self.assertEqual(result['assessment'], 'diagnostic-limited')
        self.assertFalse(result['attribution_gates']['r3_on_vs_off_within_5_percent'])
        self.assertFalse(result['attribution_gates']['cross_geometry_slowdown_shift_within_2_percentage_points'])

    def test_off_drift_separate_from_on_off(self):
        captures = comparison_fixture()
        for name, report in captures.items():
            if '-r1-' in name:
                report['whole_cycles'] = 850000
        result = analysis.compare_arms(captures, analysis.PARENT_CYCLES)
        self.assertFalse(result['attribution_gates']['r1_off_vs_original_within_1_percent'])
        self.assertTrue(result['attribution_gates']['r1_on_vs_off_within_5_percent'])

    def test_parent_and_run_names_are_fixed(self):
        captures = comparison_fixture()
        del captures['7-r1-off']
        with self.assertRaisesRegex(ValueError, 'eight scheduled'):
            analysis.compare_arms(captures, analysis.PARENT_CYCLES)
        parents = copy.deepcopy(analysis.PARENT_CYCLES)
        parents['r1'][0] += 1
        with self.assertRaisesRegex(ValueError, 'Parent cycle anchors'):
            analysis.compare_arms(comparison_fixture(), parents)

    def test_comparison_rejects_unvalidated_mode_geometry_and_cycles(self):
        changes = ({'status': 'failed'}, {'schema': 'old'}, {'enabled': True},
                   {'layout': layout_for(3)}, {'whole_cycles': 0}, {'whole_cycles': 832521.0})
        for change in changes:
            captures = comparison_fixture()
            captures['0-r1-off'].update(change)
            with self.assertRaises(ValueError):
                analysis.compare_arms(captures, analysis.PARENT_CYCLES)

    def test_non_timing_report_repeat_difference_is_rejected(self):
        captures = comparison_fixture()
        captures['5-r3-on']['new_key'] = 1
        with self.assertRaisesRegex(ValueError, 'normalized timing/profile repeats'):
            analysis.compare_arms(captures, analysis.PARENT_CYCLES)

    def test_actual_normalized_reports_repeat_and_skew_must_match(self):
        captures = {}
        for index, name in enumerate(analysis.RUN_ORDER):
            rows, enabled = int(name.split('-')[1][1:]), name.endswith('-on')
            captures[name] = validate(rows, enabled, origin=analysis.MASK48 - 50 + 10000 * index,
                                      host_gap=100 + 1000 * index)
        result = analysis.compare_arms(captures, analysis.PARENT_CYCLES)
        self.assertEqual(result['status'], 'validated')
        self.assertFalse(result['all_attribution_gates_pass'])  # synthetic durations are deliberately tiny
        captures['5-r3-on'] = validate(3, True, extra_rank_skew={1: 1})
        with self.assertRaisesRegex(ValueError, 'normalized timing/profile repeats'):
            analysis.compare_arms(captures, analysis.PARENT_CYCLES)


if __name__ == '__main__':
    unittest.main()
