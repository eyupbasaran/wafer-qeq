"""Pure in-memory validation of the R1/R3 raw transition timeline.

The caller separately authenticates source, builds, inputs and all scientific
outputs. This module uses no SDK, filesystem, network or solver. Its six coarse
categories partition instrumented PE-local time, not pure communication or a
causal cross-PE critical path.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np


MASK48 = (1 << 48) - 1
HALF48 = 1 << 47
POINTS = 102
INTERVALS = 101
FULL_STATS = [46, 45, 46, 0, 0, 0, 6, 7]
REFRESH_UPDATES = (8, 16, 24, 32, 40, 45, 46)
PROFILE_KEYS = {'phase_trace_words', 'timeline_meta'}
CATEGORIES = ('setup', 'initial_x', 'p_update', 'refresh_x', 'direction', 'final_x')
CATEGORY_COUNTS = dict(zip(CATEGORIES, (1, 1, 46, 7, 45, 1)))
RUN_ORDER = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
             '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
PARENT_CYCLES = {'r1': [832521, 832521], 'r3': [988488, 988488]}
VALIDATION_SCHEMA = 'qeq-multirow-raw-timeline-validation-v1'
COMPARISON_SCHEMA = 'qeq-multirow-raw-timeline-comparison-v1'


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def expected_markers():
    """Return the source-qualified point sequence; a point labels its next interval."""
    markers = [('whole_start', 0, 'setup'), ('initial_x', 0, 'initial_x')]
    for iteration in range(1, 47):
        markers.append(('p_update', iteration, 'p_update'))
        if iteration in REFRESH_UPDATES:
            markers.append(('refresh_x', iteration, 'refresh_x'))
        if iteration < 46:
            markers.append(('rho_direction', iteration, 'direction'))
    markers.extend([('final_x', 46, 'final_x'), ('whole_end', 46, None)])
    require(len(markers) == POINTS, 'Internal marker census differs')
    require({category: sum(row[2] == category for row in markers)
             for category in CATEGORIES} == CATEGORY_COUNTS, 'Internal interval census differs')
    return [{'index': index, 'marker': marker, 'iteration': iteration,
             'interval_category': category}
            for index, (marker, iteration, category) in enumerate(markers)]


def _shape(value, dtype, shape, name):
    require(isinstance(value, np.ndarray), name + ': expected ndarray')
    require(value.dtype == np.dtype(dtype) and value.shape == shape,
            f'{name}: expected {np.dtype(dtype)}{shape}, got {value.dtype}{value.shape}')
    return value


def _layout(layout):
    get = layout.__getitem__ if isinstance(layout, Mapping) else lambda key: getattr(layout, key)
    result = {key: get(key) for key in ('nrows', 'rows_per_pe', 'width', 'height')}
    require(all(isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))
                for value in result.values()), 'Layout dimensions must be integers')
    result = {key: int(value) for key, value in result.items()}
    accepted = ({'nrows': 105, 'rows_per_pe': 1, 'width': 15, 'height': 7},
                {'nrows': 105, 'rows_per_pe': 3, 'width': 7, 'height': 5})
    require(result in accepted, 'Only frozen R1 (15 by 7) and R3 (7 by 5) layouts are supported')
    npe = result['width'] * result['height']
    supplied_npe = layout.get('npe', npe) if isinstance(layout, Mapping) else getattr(layout, 'npe', npe)
    require(isinstance(supplied_npe, (int, np.integer))
            and not isinstance(supplied_npe, (bool, np.bool_)) and supplied_npe == npe,
            'Physical PE count differs from geometry')
    return {**result, 'npe': npe}


def _word48(words):
    return int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)


def _relative(words, reference):
    value = (_word48(words) - reference) & MASK48
    require(value < HALF48, 'Timestamp precedes corrected reference or exceeds half-wrap window')
    return value


def _summary(values):
    require(len(values) > 0, 'Cannot summarize an empty population')
    return {'min': min(values), 'median': float(np.median(values)),
            'mean': sum(values) / len(values), 'max': max(values),
            'sum': sum(values), 'count': len(values)}


def _core_clocks(core, layout):
    npe, width, height = layout['npe'], layout['width'], layout['height']
    words = _shape(core['time_words'], np.uint16, (npe, 6), 'time_words')
    refs = _shape(core['time_ref'], np.uint16, (npe, 3), 'time_ref')
    gather = _shape(core['gather_trace_words'], np.uint16, (npe, 128, 6), 'gather_trace_words')
    stats = _shape(core['stats'], np.uint32, (npe, 8), 'stats')
    require(np.all(stats == np.asarray(FULL_STATS, np.uint32)), 'Frozen full-solve stats differ')
    require(np.all(gather[:, 46:] == 0), 'Unused P-gather records are nonzero')
    starts, ends, references, gather_start, gather_end = [], [], [], [], []
    for rank in range(npe):
        correction = width + height - 2 - (rank % width + rank // width)
        reference = (_word48(refs[rank]) - correction) & MASK48
        start = _relative(words[rank, :3], reference)
        end = _relative(words[rank, 3:], reference)
        require(0 < end - start < 1 << 31, 'Whole PE-local interval outside (0, 2^31)')
        previous, gs, ge = start, [], []
        for event in range(46):
            left = _relative(gather[rank, event, :3], reference)
            right = _relative(gather[rank, event, 3:], reference)
            require(previous <= left < right <= end,
                    'P-gather intervals overlap, reverse or leave whole solve')
            gs.append(left)
            ge.append(right)
            previous = right
        starts.append(start)
        ends.append(end)
        references.append(reference)
        gather_start.append(gs)
        gather_end.append(ge)
    origin = min(starts)
    whole = max(ends) - origin
    require(0 < whole < 1 << 31, 'Whole cross-PE envelope outside (0, 2^31)')
    return {'reference': references, 'start': starts, 'end': ends,
            'gather_start': gather_start, 'gather_end': gather_end,
            'origin': origin, 'whole_cycles': whole}


def validate_profile(profile, core, layout, enabled):
    """Validate two physical-PE arrays against original clocks and P-gather traces.

    Metadata and source-qualified census identify the coarse intervals. Clock
    ordering alone cannot authenticate the executed functions. Every point is
    normalized with one common origin, preserving cross-PE skew while allowing
    absolute clocks and the untimed reference-to-start gap to vary across runs.
    """
    require(type(enabled) is bool, 'enabled must be a bool')
    require(set(profile) == PROFILE_KEYS, 'Expected exactly the two timeline profile fields')
    layout = _layout(layout)
    npe, width = layout['npe'], layout['width']
    trace = _shape(profile['phase_trace_words'], np.uint16, (npe, POINTS, 3), 'phase_trace_words')
    meta = _shape(profile['timeline_meta'], np.uint32, (npe, 4), 'timeline_meta')
    expected_meta = [1, 1, POINTS, 0] if enabled else [1, 0, 0, 0]
    require(np.all(meta == np.asarray(expected_meta, np.uint32)),
            'Timeline metadata schema/enable/census/error mismatch')
    clocks = _core_clocks(core, layout)
    origin, whole = clocks['origin'], clocks['whole_cycles']
    local = [end - start for start, end in zip(clocks['start'], clocks['end'])]
    starts = [value - origin for value in clocks['start']]
    ends = [value - origin for value in clocks['end']]
    gather_totals = [sum(right - left for left, right in zip(gs, ge))
                     for gs, ge in zip(clocks['gather_start'], clocks['gather_end'])]
    latest = max(range(npe), key=lambda rank: ends[rank])
    result = {'schema': VALIDATION_SCHEMA, 'status': 'validated', 'enabled': enabled,
        'layout': layout, 'whole_cycles': whole,
        'marker_count': POINTS if enabled else 0, 'interval_count': INTERVALS if enabled else 0,
        'timing': {'whole_start_common_origin_cycles': starts,
                   'whole_end_common_origin_cycles': ends,
                   'gather_start_common_origin_cycles': [[v - origin for v in row]
                                                        for row in clocks['gather_start']],
                   'gather_end_common_origin_cycles': [[v - origin for v in row]
                                                      for row in clocks['gather_end']]},
        'per_pe': [{'rank': rank, 'x': rank % width, 'y': rank // width,
                    'whole_local_cycles': local[rank], 'start_skew_cycles': starts[rank],
                    'completion_lag_cycles': whole - ends[rank],
                    'p_gather_sum_cycles': gather_totals[rank]}
                   for rank in range(npe)]}
    if not enabled:
        require(np.all(trace == 0), 'OFF timeline trace must be zero')
        result.update({'marker_sequence': None, 'timeline': None, 'category_counts': None,
                       'categories': None, 'latest_finishing_pe': None,
                       'p_gathers_nested_in_p_update_intervals': None})
        return result

    require(np.array_equal(trace[:, 0], core['time_words'][:, :3]),
            'First timeline point differs from original whole-start words')
    require(np.array_equal(trace[:, -1], core['time_words'][:, 3:]),
            'Last timeline point differs from original whole-end words')
    markers = expected_markers()
    category_indices = {category: [m['index'] for m in markers if m['interval_category'] == category]
                        for category in CATEGORIES}
    p_indices = category_indices['p_update']
    normalized_points, all_durations, totals = [], [], []
    for rank in range(npe):
        points = [_relative(words, clocks['reference'][rank]) for words in trace[rank]]
        durations = [right - left for left, right in zip(points, points[1:])]
        require(all(value > 0 for value in durations),
                'Timeline intervals must be strictly positive and ordered')
        require(points[0] == clocks['start'][rank] and points[-1] == clocks['end'][rank],
                'Timeline endpoints are outside the original whole interval')
        require(len(durations) == INTERVALS and sum(durations) == local[rank],
                'Timeline intervals do not partition whole PE-local duration')
        for event, index in enumerate(p_indices):
            require(points[index] <= clocks['gather_start'][rank][event]
                    < clocks['gather_end'][rank][event] <= points[index + 1],
                    'P gather is not nested in its corresponding p_update interval')
        row_totals = {category: sum(durations[index] for index in indices)
                      for category, indices in category_indices.items()}
        require(sum(row_totals.values()) == local[rank], 'Category totals do not equal whole PE-local duration')
        require(gather_totals[rank] <= row_totals['p_update'], 'P-gather total exceeds enclosing p_update total')
        totals.append(row_totals)
        normalized_points.append([point - origin for point in points])
        all_durations.append(durations)
        result['per_pe'][rank].update({'category_cycles': row_totals,
            'category_percent_of_local_whole': {key: 100.0 * value / local[rank]
                                               for key, value in row_totals.items()}})
    categories = []
    for category in CATEGORIES:
        values = [row[category] for row in totals]
        fractions = [100.0 * value / duration for value, duration in zip(values, local)]
        categories.append({'name': category, 'intervals_per_pe': CATEGORY_COUNTS[category],
            'summed_cycles_per_pe': _summary(values),
            'percent_of_local_whole_distribution': _summary(fractions),
            'mean_local_percent': sum(fractions) / npe,
            'percent_of_summed_pe_duration': 100.0 * sum(values) / sum(local),
            'latest_finishing_pe_cycles': values[latest],
            'latest_finishing_pe_local_percent': fractions[latest]})
    latest_row = result['per_pe'][latest].copy()
    latest_row['ties'] = [rank for rank, end in enumerate(ends) if end == whole]
    require(latest_row['whole_local_cycles'] + latest_row['start_skew_cycles'] == whole,
            'Latest finishing PE and start skew do not reconcile with whole envelope')
    result.update({'marker_sequence': markers,
        'timeline': {'points_common_origin_cycles': normalized_points, 'duration_cycles': all_durations},
        'category_counts': CATEGORY_COUNTS.copy(), 'categories': categories,
        'latest_finishing_pe': latest_row, 'p_gathers_nested_in_p_update_intervals': True,
        'interpretation': [
            'The six categories exactly partition instrumented PE-local whole duration.',
            'Coarse intervals include local work, collective launch/completion, rank waiting and measurement work.',
            'P-gather intervals are nested measurements, not an additional additive category.',
            'Fractions use local duration or summed PE-local duration, not the cross-PE whole envelope.',
            'Physical PE time is not duplicated across the three rows owned by an R3 PE.',
            'Category maxima across PEs cannot be added to form a causal critical path.',
            'The latest finishing PE breakdown is descriptive; pure network service time is not inferred.',
            'Use matched overhead gates before interpreting ON phase shares; no constant timestamp cost is subtracted.',
        ]})
    return result


def _within_percent(candidate, baseline, percent):
    return abs(candidate - baseline) * 100 <= percent * baseline


def _within_slowdown_shift(off1, off3, on1, on3):
    return 100 * abs(on3 * off1 - off3 * on1) <= 2 * on1 * off1


def compare_arms(profiles, parents):
    """Compare eight already validated reports; authentication/science remain caller gates."""
    require(set(profiles) == set(RUN_ORDER), 'Expected exactly eight scheduled captures')
    require(parents == PARENT_CYCLES, 'Parent cycle anchors differ from frozen matched runs')
    pairs = {'r1-off': ('0-r1-off', '7-r1-off'), 'r3-off': ('1-r3-off', '6-r3-off'),
             'r3-on': ('2-r3-on', '5-r3-on'), 'r1-on': ('3-r1-on', '4-r1-on')}
    repetitions, values = {}, {}
    for arm, names in pairs.items():
        pair = [profiles[name] for name in names]
        rows, enabled = int(arm[1]), arm.endswith('-on')
        for capture in pair:
            require(capture.get('schema') == VALIDATION_SCHEMA and capture.get('status') == 'validated',
                    'Unvalidated timeline capture')
            layout = _layout(capture['layout'])
            require(layout['rows_per_pe'] == rows and capture['enabled'] is enabled,
                    'Capture geometry/mode differs from scheduled arm')
            require(type(capture['whole_cycles']) is int and capture['whole_cycles'] > 0,
                    'Whole cycles must be positive integers')
        require(pair[0] == pair[1], arm + ': normalized timing/profile repeats differ')
        values[arm] = pair[0]['whole_cycles']
        repetitions[arm] = {'captures': list(names), 'cycles': [r['whole_cycles'] for r in pair],
                            'normalized_timing_and_profile_equal': True}
    overhead, gates = {}, {}
    for geometry in ('r1', 'r3'):
        original, off, on = parents[geometry][0], values[geometry + '-off'], values[geometry + '-on']
        overhead[geometry] = {}
        for label, candidate, baseline in (('off_vs_original', off, original), ('on_vs_off', on, off),
                                           ('on_vs_original', on, original)):
            overhead[geometry][label] = {'baseline_cycles': baseline, 'candidate_cycles': candidate,
                'delta_cycles': candidate - baseline, 'percent': 100.0 * (candidate - baseline) / baseline}
        gates[geometry + '_off_vs_original_within_1_percent'] = _within_percent(off, original, 1)
        gates[geometry + '_on_vs_off_within_5_percent'] = _within_percent(on, off, 5)
    off1, off3, on1, on3 = (values[key] for key in ('r1-off', 'r3-off', 'r1-on', 'r3-on'))
    numerator, denominator = 100 * abs(on3 * off1 - off3 * on1), on1 * off1
    gates['cross_geometry_slowdown_shift_within_2_percentage_points'] = _within_slowdown_shift(off1, off3, on1, on3)
    passed = all(gates.values())
    return {'schema': COMPARISON_SCHEMA, 'status': 'validated',
        'run_order': list(RUN_ORDER), 'parent_cycles': {key: list(value) for key, value in parents.items()},
        'repetitions': repetitions, 'overhead': overhead,
        'cross_geometry': {'off_r3_extra_cycles_percent_vs_r1': 100.0 * (off3 - off1) / off1,
            'on_r3_extra_cycles_percent_vs_r1': 100.0 * (on3 - on1) / on1,
            'absolute_slowdown_shift_percentage_points': numerator / denominator,
            'absolute_shift_exact_numerator': numerator, 'absolute_shift_exact_denominator': denominator},
        'attribution_gates': gates, 'all_attribution_gates_pass': passed,
        'assessment': 'share-with-caveats' if passed else 'diagnostic-limited',
        'threshold_policy': {'off_vs_original_absolute_percent': 1, 'on_vs_off_absolute_percent': 5,
            'cross_geometry_slowdown_shift_percentage_points': 2,
            'arithmetic': 'exact integer inequalities, inclusive threshold boundaries',
            'kind': 'predeclared interpretation thresholds, separate from scientific accuracy gates'},
        'caveats': [
            'CHO105 frame zero, frozen ownership and two simulator geometries; no scale or hardware claim.',
            'Two repeats check determinism and do not estimate a timing distribution.',
            'Matched source, SDK, settings, all scientific fields and evidence identity require separate caller gates.',
            'An ON phase fraction is not automatically a fraction of the OFF or original whole duration.',
            'No timestamp-cost subtraction, pure-network attribution or causal critical-path inference is made.',
            'R1/R3 changes PE count, row ownership, local arithmetic grouping and collective topology together.',
            'A failed interpretation gate permits a limited diagnostic report, not an automatic follow-up run.',
        ]}
