"""Pure-local validation of cumulative, PE-local full-solve profiling.

No SDK, solver, filesystem, or network execution occurs in this module. The
caller must first validate the complete scientific capture and its provenance.
Only the frozen CHO105 46-update R1/R3 successful path is supported here.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np


MASK48 = (1 << 48) - 1
HALF48 = 1 << 47
LIMIT32 = 1 << 31
FULL_STATS = [46, 45, 46, 0, 0, 0, 6, 7]
CATEGORIES = (
    'local_control_and_audit', 'initial_setup_and_input_validation',
    'gather_p_buffer_and_audit_preparation', 'gather_p_launch_to_completion',
    'gather_x_buffer_preparation', 'gather_x_launch_to_callback',
    'fused_two_rhs_spmv', 'scalar_allreduce_launch_to_callback',
    'initial_residual_preconditioner_and_scalar_preparation',
    'alpha_x_r_update_and_residual_scalar_preparation',
    'jacobi_and_rho_scalar_preparation', 'beta_direction_update_and_flag_preparation',
    'fresh_residual_and_refresh_scalar_preparation',
    'final_residual_and_sum_scalar_preparation', 'charge_reconstruction_and_validation',
    'done',
)
PHASE_NAMES = (
    'idle', 'sync', 'validate', 'initial_x', 'initial_scalars', 'p_vector',
    'php_scalars', 'residual_scalars', 'refresh_x', 'refresh_scalars',
    'rho_scalars', 'direction_flags', 'final_x', 'final_scalars',
    'charge_scalars', 'done',
)
PROFILE_KEYS = {
    'profile_cycles', 'profile_counts', 'profile_scalar_phase_cycles',
    'profile_scalar_phase_counts', 'profile_meta', 'profile_bounds',
}
RUN_ORDER = (
    '0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
    '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off',
)
PARENT_CYCLES = {'r1': [832521, 832521], 'r3': [988488, 988488]}


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def expected_sequence():
    """Independent reconstruction of the preserved markers for the full path."""
    events = [(1, 0), (7, 2), (0, 2), (4, 2), (5, 3), (0, 3),
              (6, 3), (8, 3), (7, 4), (0, 4)]
    previous = 4
    for iteration in range(1, 47):
        events += [(2, previous), (3, 5), (0, 5), (6, 5), (0, 5),
                   (7, 6), (0, 6), (9, 6), (7, 7), (0, 7)]
        previous = 7
        if iteration in (8, 16, 24, 32, 40, 45, 46):
            events += [(4, 7), (5, 8), (0, 8), (6, 8), (12, 8), (7, 9), (0, 9)]
            previous = 9
        if iteration < 46:
            events += [(10, previous), (7, 10), (0, 10), (11, 10), (7, 11), (0, 11)]
            previous = 11
    events += [(4, previous), (5, 12), (0, 12), (6, 12), (13, 12),
               (7, 13), (0, 13), (14, 13), (7, 14), (0, 14), (14, 14), (15, 14)]
    require(len(events) == 801, 'Internal full-path marker count mismatch')
    return events


def expected_contract():
    sequence = expected_sequence()
    counts, scalar_counts = [0] * 16, [0] * 16
    for category, phase in sequence[:-1]:
        counts[category] += 1
        if category == 7:
            scalar_counts[phase] += 1
    a = b = 0
    for category, phase in sequence:
        value = 16 * category + phase + 1
        a = (251 * a + value) & 65535
        b = (257 * b + value) & 65535
    return {'markers': len(sequence), 'intervals': len(sequence) - 1,
            'counts': counts, 'scalar_counts': scalar_counts,
            'sequence_hash_a16': a, 'sequence_hash_b16': b}


def _shape(array, dtype, shape, name):
    require(isinstance(array, np.ndarray), name + ': expected ndarray')
    require(array.dtype == np.dtype(dtype) and array.shape == shape,
            f'{name}: expected {np.dtype(dtype)}{shape}, got {array.dtype}{array.shape}')
    return array


def _layout(layout):
    get = layout.__getitem__ if isinstance(layout, Mapping) else lambda key: getattr(layout, key)
    result = {key: get(key) for key in ('width', 'height', 'rows_per_pe', 'nrows')}
    require(all(isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))
                and value > 0 for value in result.values()), 'Invalid layout dimensions')
    result = {key: int(value) for key, value in result.items()}
    require(result in ({'width': 15, 'height': 7, 'rows_per_pe': 1, 'nrows': 105},
                       {'width': 7, 'height': 5, 'rows_per_pe': 3, 'nrows': 105}),
            'Only the frozen R1/R3 physical layouts are supported')
    result['npe'] = result['width'] * result['height']
    return result


def _word_value(words):
    return int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)


def _relative(words, reference):
    value = (_word_value(words) - reference) & MASK48
    require(value < HALF48, 'Timestamp precedes corrected reference or exceeds half-wrap')
    return value


def _whole(core, layout):
    npe, width, height = layout['npe'], layout['width'], layout['height']
    words = _shape(core['time_words'], np.uint16, (npe, 6), 'time_words')
    refs = _shape(core['time_ref'], np.uint16, (npe, 3), 'time_ref')
    starts, ends, references = [], [], []
    for rank in range(npe):
        correction = width + height - 2 - (rank % width + rank // width)
        reference = (_word_value(refs[rank]) - correction) & MASK48
        start, end = _relative(words[rank, :3], reference), _relative(words[rank, 3:], reference)
        require(0 < end - start < LIMIT32, 'Whole local duration outside (0, 2^31)')
        references.append(reference)
        starts.append(start)
        ends.append(end)
    origin = min(starts)
    return {'start': [value - origin for value in starts],
            'end': [value - origin for value in ends],
            'duration': [end - start for start, end in zip(starts, ends)],
            'whole_cycles': max(ends) - origin, 'references': references,
            'absolute_starts': starts, 'absolute_ends': ends}


def _summary(values):
    values = [int(value) for value in values]
    return {'min_cycles': min(values), 'median_cycles': float(np.median(values)),
            'mean_cycles': sum(values) / len(values), 'max_cycles': max(values),
            'sum_pe_cycles': sum(values)}


def validate_profile(profile, core, layout, enabled):
    """Validate the six profile arrays against a separately validated core capture.

    Returns JSON-ready physical-PE diagnostics. Sequence fingerprints detect
    accidental path drift; they are not cryptographic evidence authentication.
    OFF has no phase decomposition. No phase cost is corrected by subtraction.
    """
    require(type(enabled) is bool, 'enabled must be a bool')
    require(set(profile) == PROFILE_KEYS, 'Unexpected profiling array field set')
    layout = _layout(layout)
    npe = layout['npe']
    timing = _whole(core, layout)
    stats = _shape(core['stats'], np.uint32, (npe, 8), 'stats')
    require(np.all(stats == np.asarray(FULL_STATS, np.uint32)), 'Frozen full-solve stats differ')
    for name in PROFILE_KEYS - {'profile_meta', 'profile_bounds'}:
        _shape(profile[name], np.uint32, (npe, 16), name)
    meta = _shape(profile['profile_meta'], np.uint32, (npe, 8), 'profile_meta')
    bounds = _shape(profile['profile_bounds'], np.uint16, (npe, 6), 'profile_bounds')
    result = {'schema': 'qeq-multirow-cumulative-profile-validation-v1',
              'status': 'validated', 'enabled': enabled, 'layout': layout,
              'whole_cycles': timing['whole_cycles'],
              'per_pe': [{'rank': rank, 'x': rank % layout['width'], 'y': rank // layout['width'],
                          'start_skew_cycles': timing['start'][rank],
                          'end_from_earliest_start_cycles': timing['end'][rank],
                          'local_duration_cycles': timing['duration'][rank]}
                         for rank in range(npe)]}
    if not enabled:
        expected = np.zeros((npe, 8), np.uint32)
        expected[:, 0] = 1
        require(np.array_equal(meta, expected), 'Disabled profile metadata differs')
        require(all(np.all(value == 0) for key, value in profile.items() if key != 'profile_meta'),
                'Disabled profiling exports must be zero')
        result.update({'categories': None, 'scalar_phases': None, 'profile_contract': None,
                       'latest_finishing_pe': None})
        return result

    contract = expected_contract()
    require(np.array_equal(bounds, core['time_words']), 'Profile bounds differ from whole timestamp words')
    expected_meta = [1, 1, contract['markers'], 0, 2, 0,
                     contract['sequence_hash_a16'], contract['sequence_hash_b16']]
    expected = np.tile(np.asarray(expected_meta, np.uint32), (npe, 1))
    expected[:, 5] = np.asarray(timing['duration'], np.uint32)
    require(np.array_equal(meta, expected), 'Profile schema/enable/count/error/lifecycle/total/hash mismatch')
    cycles, counts = profile['profile_cycles'], profile['profile_counts']
    scalar, scalar_counts = profile['profile_scalar_phase_cycles'], profile['profile_scalar_phase_counts']
    require(np.all(counts == np.asarray(contract['counts'], np.uint32)), 'Category interval counts differ')
    require(np.all(scalar_counts == np.asarray(contract['scalar_counts'], np.uint32)), 'Scalar phase counts differ')
    require(np.all(cycles[:, 15] == 0), 'Done category must contain zero cycles')
    active_phases = [phase for phase, count in enumerate(contract['scalar_counts']) if count]
    require(all(np.all(scalar[:, phase] == 0) for phase in range(16) if phase not in active_phases),
            'Unused scalar phases must contain zero cycles')
    require(np.all(cycles[:, :15] > 0), 'Executed categories require positive cumulative durations')
    require(all(np.all(scalar[:, phase] > 0) for phase in active_phases),
            'Executed scalar phases require positive cumulative durations')
    for rank in range(npe):
        require(sum(map(int, cycles[rank])) == timing['duration'][rank],
                'Exclusive per-PE categories do not reconcile with whole local duration')
        require(sum(map(int, scalar[rank])) == int(cycles[rank, 7]),
                'Scalar phase cycles do not reconcile with category 7')

    # These existing markers are reused by both exports. This is an independent
    # cumulative check even though individual new phase boundaries are not saved.
    gather = _shape(core['gather_trace_words'], np.uint16, (npe, 128, 6), 'gather_trace_words')
    require(np.all(gather[:, 46:] == 0), 'Unused P-gather trace slots are nonzero')
    for rank in range(npe):
        total, previous = 0, timing['absolute_starts'][rank]
        for event in range(46):
            start = _relative(gather[rank, event, :3], timing['references'][rank])
            end = _relative(gather[rank, event, 3:], timing['references'][rank])
            require(previous <= start < end <= timing['absolute_ends'][rank],
                    'P-gather trace is unordered or outside whole solve')
            total += end - start
            previous = end
        require(total == int(cycles[rank, 3]), 'Profile P-gather total differs from existing trace')

    latest = max(range(npe), key=lambda rank: timing['end'][rank])
    denominator = sum(timing['duration'])
    category_rows, scalar_rows = [], []
    for category in range(15):
        values = [int(value) for value in cycles[:, category]]
        category_rows.append({'category': category, 'name': CATEGORIES[category],
            'calls_per_pe': contract['counts'][category], **_summary(values),
            'percent_of_summed_pe_duration': 100.0 * sum(values) / denominator,
            'mean_local_percent': sum(100.0 * value / duration for value, duration in
                                      zip(values, timing['duration'])) / npe,
            'latest_finishing_pe_cycles': values[latest],
            'latest_finishing_pe_local_percent': 100.0 * values[latest] / timing['duration'][latest]})
    for phase in active_phases:
        values = [int(value) for value in scalar[:, phase]]
        scalar_rows.append({'phase': phase, 'name': PHASE_NAMES[phase],
            'calls_per_pe': contract['scalar_counts'][phase], **_summary(values),
            'percent_of_summed_pe_duration': 100.0 * sum(values) / denominator,
            'percent_of_summed_scalar_pe_cycles': 100.0 * sum(values) / sum(map(int, cycles[:, 7])),
            'latest_finishing_pe_cycles': values[latest]})
    for rank, row in enumerate(result['per_pe']):
        row.update({'category_cycles': [int(value) for value in cycles[rank]],
                    'scalar_phase_cycles': [int(value) for value in scalar[rank]],
                    'completion_lag_cycles': timing['whole_cycles'] - timing['end'][rank]})
    latest_row = result['per_pe'][latest].copy()
    require(latest_row['local_duration_cycles'] + latest_row['start_skew_cycles'] == timing['whole_cycles'],
            'Latest-finishing PE plus start skew does not reconcile with whole envelope')
    latest_row['ties'] = [rank for rank, end in enumerate(timing['end']) if end == timing['whole_cycles']]
    result.update({'categories': category_rows, 'scalar_phases': scalar_rows,
        'profile_contract': contract, 'latest_finishing_pe': latest_row,
        'p_gather_total_matches_existing_trace': True,
        'interpretation': [
            'Phase shares describe instrumented PE-local time, including profiling work.',
            'Collective intervals include launch, scheduling, rank waiting and completion; they are not pure communication.',
            'Per-PE categories are exclusive and additive. Cross-PE category maxima are not additive.',
            'The latest-finishing PE timeline is not a causal critical-path proof.',
            'Cumulative counters preserve totals and path fingerprints, not individual event timings.',
            'Physical PE time is not duplicated across the three rows owned by an R3 PE.',
        ]})
    return result


def compare_arms(captures, parent_cycles):
    """Compare eight validated captures with preserved, authenticated parent runs.

    Authentication and science parity are the caller's separate hard gates.
    Here exact repeatability is required; interpretation thresholds never turn
    a failed scientific gate into a pass or authorize another experiment.
    """
    require(set(captures) == set(RUN_ORDER), 'Expected exactly eight named captures')
    require(parent_cycles == PARENT_CYCLES, 'Parent cycle anchors differ from sealed matched runs')
    pairs = {'r1-off': ('0-r1-off', '7-r1-off'), 'r3-off': ('1-r3-off', '6-r3-off'),
             'r3-on': ('2-r3-on', '5-r3-on'), 'r1-on': ('3-r1-on', '4-r1-on')}
    repetitions, values = {}, {}
    for arm, pair in pairs.items():
        a, b = (captures[name] for name in pair)
        rows, enabled = int(arm[1]), arm.endswith('-on')
        for capture in (a, b):
            require(capture.get('schema') == 'qeq-multirow-cumulative-profile-validation-v1'
                    and capture.get('status') == 'validated', 'Unvalidated profile capture')
            require(capture['layout']['rows_per_pe'] == rows and capture['enabled'] is enabled,
                    'Capture geometry/mode differs from scheduled arm')
            require(type(capture['whole_cycles']) is int and capture['whole_cycles'] > 0,
                    'Whole cycles must be positive integers')
        require(a == b, arm + ': normalized timing/profile repeats differ')
        values[arm] = a['whole_cycles']
        repetitions[arm] = {'captures': list(pair), 'cycles': [a['whole_cycles'], b['whole_cycles']],
                            'normalized_timing_and_profile_equal': True}
    overhead, gates = {}, {}
    for geometry in ('r1', 'r3'):
        original, off, on = parent_cycles[geometry][0], values[geometry + '-off'], values[geometry + '-on']
        overhead[geometry] = {}
        for name, candidate, baseline in (('off_vs_original', off, original),
                                          ('on_vs_off', on, off), ('on_vs_original', on, original)):
            overhead[geometry][name] = {'baseline_cycles': baseline, 'candidate_cycles': candidate,
                'delta_cycles': candidate - baseline, 'percent': 100.0 * (candidate - baseline) / baseline}
        # Integer inequalities include the exact threshold boundary and avoid
        # floating rounding changing a predeclared pass/fail outcome.
        gates[geometry + '_off_vs_original_within_1_percent'] = abs(off - original) * 100 <= original
        gates[geometry + '_on_vs_off_within_5_percent'] = abs(on - off) * 100 <= 5 * off
    off1, off3, on1, on3 = (values[key] for key in ('r1-off', 'r3-off', 'r1-on', 'r3-on'))
    off_slowdown, on_slowdown = 100.0 * (off3 - off1) / off1, 100.0 * (on3 - on1) / on1
    ratio_numerator = abs(on3 * off1 - off3 * on1)
    gates['cross_geometry_slowdown_shift_within_2_percentage_points'] = 100 * ratio_numerator <= 2 * on1 * off1
    return {'schema': 'qeq-multirow-cumulative-profile-comparison-v1', 'status': 'validated',
        'run_order': list(RUN_ORDER), 'parent_cycles': parent_cycles, 'repetitions': repetitions,
        'overhead': overhead,
        'cross_geometry': {'off_r3_extra_cycles_percent_vs_r1': off_slowdown,
            'on_r3_extra_cycles_percent_vs_r1': on_slowdown,
            'absolute_slowdown_shift_percentage_points': abs(on_slowdown - off_slowdown)},
        'attribution_gates': gates, 'all_attribution_gates_pass': all(gates.values()),
        'assessment': 'share-with-caveats' if all(gates.values()) else 'diagnostic-limited',
        'threshold_policy': {'off_vs_original_absolute_percent': 1, 'on_vs_off_absolute_percent': 5,
                             'cross_geometry_slowdown_shift_percentage_points': 2,
                             'kind': 'predeclared pragmatic interpretation thresholds, not scientific accuracy gates'},
        'caveats': ['Two repeats per arm check determinism; they do not estimate a performance distribution.',
                    'No constant timestamp cost is subtracted and no ON phase share is assigned directly to an OFF total.',
                    'Preserved parent comparisons require independently authenticated SDK, image, input and setting identities.',
                    'A failed attribution threshold permits only a limited diagnostic report, not an automatic new run.',
                    'R1/R3 changes PE count, row ownership, local arithmetic grouping and collective topology together.']}
