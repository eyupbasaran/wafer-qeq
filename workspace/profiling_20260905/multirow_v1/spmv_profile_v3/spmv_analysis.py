"""Pure NumPy/in-memory validation of the matched R1/R3 raw SpMV campaign.

No SDK, filesystem, network or solver execution. The caller separately gates
source/evidence identity, all scientific fields and unchanged chemistry limits.
The 55 raw intervals describe call-site envelopes around local SpMV, including
call/return and timed helper boundaries. Unobserved network times are not inferred.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np


MASK48 = (1 << 48) - 1
HALF48 = 1 << 47
FULL_STATS = [46, 45, 46, 0, 0, 0, 6, 7]
PROFILE_KEYS = {'spmv_trace_words', 'spmv_profile_meta'}
RUN_ORDER = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
             '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
PARENT_CYCLES = {'r1': [832521, 832521], 'r3': [988488, 988488]}
VALIDATION_SCHEMA = 'qeq-multirow-spmv-raw-profile-validation-v2'
COMPARISON_SCHEMA = 'qeq-multirow-spmv-raw-profile-comparison-v2'
REFRESH_UPDATES = (8, 16, 24, 32, 40, 45, 46)


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def expected_calls():
    calls = [{'kind': 'initial', 'p_update': 0}]
    for iteration in range(1, 47):
        calls.append({'kind': 'p', 'p_update': iteration})
        if iteration in REFRESH_UPDATES:
            calls.append({'kind': 'refresh', 'p_update': iteration})
    calls.append({'kind': 'final', 'p_update': 46})
    require(len(calls) == 55, 'Internal SpMV census differs')
    return [{'index': index, **call} for index, call in enumerate(calls)]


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
        start, end = _relative(words[rank, :3], reference), _relative(words[rank, 3:], reference)
        require(0 < end - start < 1 << 31, 'Whole PE-local interval outside (0, 2^31)')
        previous, gs, ge = start, [], []
        for event in range(46):
            left = _relative(gather[rank, event, :3], reference)
            right = _relative(gather[rank, event, 3:], reference)
            require(previous <= left < right <= end, 'P-gather intervals overlap, reverse or leave whole solve')
            gs.append(left)
            ge.append(right)
            previous = right
        starts.append(start)
        ends.append(end)
        references.append(reference)
        gather_start.append(gs)
        gather_end.append(ge)
    origin = min(starts)
    require(0 < max(ends) - origin < 1 << 31, 'Whole cross-PE envelope outside (0, 2^31)')
    return {'reference': references, 'start': starts, 'end': ends,
            'gather_start': gather_start, 'gather_end': gather_end,
            'origin': origin, 'whole_cycles': max(ends) - origin}


def validate_spmv_profile(profile, core, layout, enabled):
    """Validate two raw profile arrays and return JSON-ready diagnostics.

    Sequence identity is grounded in the frozen source and its 55-call census;
    timestamp placement alone cannot authenticate which function was executed.
    Existing P-gather boundaries constrain the known initial/p/refresh/final
    slots. Per-call durations are not cross-PE communication measurements.
    """
    require(type(enabled) is bool, 'enabled must be a bool')
    require(set(profile) == PROFILE_KEYS, 'Expected exactly the two SpMV profile fields')
    layout = _layout(layout)
    npe, width = layout['npe'], layout['width']
    trace = _shape(profile['spmv_trace_words'], np.uint16, (npe, 55, 6), 'spmv_trace_words')
    meta = _shape(profile['spmv_profile_meta'], np.uint32, (npe, 4), 'spmv_profile_meta')
    expected_meta = [1, 1, 55, 0] if enabled else [1, 0, 0, 0]
    require(np.all(meta == np.asarray(expected_meta, np.uint32)), 'SpMV metadata schema/enable/census/error mismatch')
    clocks = _core_clocks(core, layout)
    origin = clocks['origin']
    local = [end - start for start, end in zip(clocks['start'], clocks['end'])]
    starts = [value - origin for value in clocks['start']]
    ends = [value - origin for value in clocks['end']]
    normalized_gs = [[value - origin for value in row] for row in clocks['gather_start']]
    normalized_ge = [[value - origin for value in row] for row in clocks['gather_end']]
    latest = max(range(npe), key=lambda rank: ends[rank])
    result = {'schema': VALIDATION_SCHEMA, 'status': 'validated',
        'enabled': enabled, 'layout': layout, 'whole_cycles': clocks['whole_cycles'],
        'call_count': 55 if enabled else 0,
        'timing': {'whole_start_common_origin_cycles': starts,
                   'whole_end_common_origin_cycles': ends,
                   'gather_start_common_origin_cycles': normalized_gs,
                   'gather_end_common_origin_cycles': normalized_ge},
        'per_pe': [{'rank': rank, 'x': rank % width, 'y': rank // width,
                    'whole_local_cycles': local[rank], 'start_skew_cycles': starts[rank],
                    'completion_lag_cycles': clocks['whole_cycles'] - ends[rank]}
                   for rank in range(npe)]}
    if not enabled:
        require(np.all(trace == 0), 'OFF SpMV trace must be zero')
        result.update({'spmv_summary': None, 'latest_finishing_pe': None,
                       'call_sequence': None, 'spmv_intervals': None, 'by_call_kind': None})
        return result

    calls = expected_calls()
    all_start, all_end, all_durations = [], [], []
    totals, fractions, remainder = [], [], []
    for rank in range(npe):
        reference = clocks['reference'][rank]
        lefts, rights, durations = [], [], []
        previous = clocks['start'][rank]
        p_end = {}
        for call in calls:
            index, kind, update = call['index'], call['kind'], call['p_update']
            left = _relative(trace[rank, index, :3], reference)
            right = _relative(trace[rank, index, 3:], reference)
            require(previous <= left < right <= clocks['end'][rank],
                    'SpMV intervals must be positive, ordered, nonoverlapping and wholly contained')
            if kind == 'initial':
                require(right <= clocks['gather_start'][rank][0], 'Initial SpMV overlaps the first P gather')
            elif kind == 'p':
                require(left >= clocks['gather_end'][rank][update - 1],
                        'P SpMV starts before its corresponding P gather completes')
                if update < 46:
                    require(right <= clocks['gather_start'][rank][update],
                            'P SpMV ends after the next P gather starts')
                p_end[update] = right
            elif kind == 'refresh':
                require(left >= p_end[update], 'Refresh SpMV precedes its corresponding P SpMV')
                if update < 46:
                    require(right <= clocks['gather_start'][rank][update],
                            'Refresh SpMV ends after the next P gather starts')
            else:
                require(left >= clocks['gather_end'][rank][45] and left >= p_end[46],
                        'Final SpMV precedes the last P gather or P SpMV')
            lefts.append(left - origin)
            rights.append(right - origin)
            durations.append(right - left)
            previous = right
        total = sum(durations)
        gather_total = sum(right - left for left, right in zip(clocks['gather_start'][rank], clocks['gather_end'][rank]))
        require(0 < total < local[rank] and total + gather_total <= local[rank],
                'SpMV and existing P-gather local totals exceed whole local duration')
        all_start.append(lefts)
        all_end.append(rights)
        all_durations.append(durations)
        totals.append(total)
        fractions.append(100.0 * total / local[rank])
        remainder.append(local[rank] - total)
        result['per_pe'][rank].update({'spmv_sum_cycles': total,
            'spmv_mean_per_call_cycles': total / 55,
            'spmv_min_call_cycles': min(durations), 'spmv_max_call_cycles': max(durations),
            'spmv_percent_of_local_whole': fractions[-1],
            'all_other_local_cycles': remainder[-1]})
    kinds = []
    for kind in ('initial', 'p', 'refresh', 'final'):
        indices = [call['index'] for call in calls if call['kind'] == kind]
        values = [sum(row[index] for index in indices) for row in all_durations]
        kinds.append({'kind': kind, 'calls_per_pe': len(indices),
                      'summed_cycles_per_pe': _summary(values)})
    latest_row = result['per_pe'][latest].copy()
    latest_row['ties'] = [rank for rank, end in enumerate(ends) if end == clocks['whole_cycles']]
    require(latest_row['whole_local_cycles'] + latest_row['start_skew_cycles'] == clocks['whole_cycles'],
            'Latest finishing PE and start skew do not reconcile with whole envelope')
    result.update({'call_sequence': calls,
        'spmv_intervals': {'start_common_origin_cycles': all_start,
                           'end_common_origin_cycles': all_end, 'duration_cycles': all_durations},
        'spmv_summary': {'summed_cycles_per_pe': _summary(totals),
                         'mean_call_cycles_per_pe': _summary([value / 55 for value in totals]),
                         'percent_of_local_whole_distribution': _summary(fractions),
                         'percent_of_summed_pe_duration': 100.0 * sum(totals) / sum(local),
                         'mean_local_percent': sum(fractions) / npe,
                         'all_other_local_cycles_per_pe': _summary(remainder)},
        'by_call_kind': kinds, 'latest_finishing_pe': latest_row,
        'interpretation': [
            'Timing is physical-PE local: R1 has 105 PE timelines and R3 has 35; rows are not separate clocks.',
            'Call-site SpMV envelopes include call/return and timed helper-boundary work; assess ON/OFF overhead before attribution.',
            'Fractions use local whole duration or summed PE-local duration, never the cross-PE whole envelope.',
            'The remainder contains all other timed work and waiting; it is not communication-only time.',
            'No unobserved scalar-collective interval or pure network service time is inferred.',
            'Per-call or cross-PE maxima cannot be summed to reconstruct a causal critical path.',
            'The latest finishing PE breakdown is descriptive, not proof of the causal bottleneck.',
        ]})
    return result


# Compatibility for the authenticated driver call; the canonical API is explicit.
validate_profile = validate_spmv_profile


def _within_percent(candidate, baseline, percent):
    return abs(candidate - baseline) * 100 <= percent * baseline


def _within_slowdown_shift(off1, off3, on1, on3):
    return 100 * abs(on3 * off1 - off3 * on1) <= 2 * on1 * off1


def compare_arms(profiles, parents):
    """Compare eight already validated reports; authentication/science remain caller gates."""
    require(set(profiles) == set(RUN_ORDER), 'Expected exactly eight scheduled captures')
    require(isinstance(parents, Mapping) and set(parents) == {'r1', 'r3'}
            and all(type(values) is list and len(values) == 2
                    and all(type(value) is int for value in values) for values in parents.values()),
            'Parent cycle anchors must be two exact integer lists')
    require(parents == PARENT_CYCLES, 'Parent cycle anchors differ from frozen matched runs')
    pairs = {'r1-off': ('0-r1-off', '7-r1-off'), 'r3-off': ('1-r3-off', '6-r3-off'),
             'r3-on': ('2-r3-on', '5-r3-on'), 'r1-on': ('3-r1-on', '4-r1-on')}
    repetitions, values = {}, {}
    for arm, names in pairs.items():
        pair = [profiles[name] for name in names]
        rows, enabled = int(arm[1]), arm.endswith('-on')
        for capture in pair:
            require(capture.get('schema') == VALIDATION_SCHEMA and capture.get('status') == 'validated',
                    'Unvalidated raw SpMV capture')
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
