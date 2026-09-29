"""Small local-only independent check of the four R3 raw-SpMV captures.

Imports only stdlib and NumPy. Recomputes raw timing, fractions, repeatability
and interpretation gates. It does not revalidate package manifests, ELF memory
or chemistry; the separate main analyzer covers those checks. No SDK or solver
is imported and no source fallback is executed. Output is an exclusive JSON.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

sys.dont_write_bytecode = True
import numpy as np

RUNS = ('0-r3-off', '1-r3-on', '2-r3-on', '3-r3-off')
STATS = [46, 45, 46, 0, 0, 0, 6, 7]
TIME = {'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
SCIENCE = {'x', 'residual', 'z', 'p', 'ap', 'fresh_residual', 'q', 'row_ids',
           'diagnostics', 'metrics', 'stats', 'status_words', 'path_audit',
           'active_trace', 'gathered_p', 'p_trace', 'ap_trace',
           'diag', 'row_length', 'columns', 'values', 'rhs'}
PARENT_RAW_SHA = '602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b'
DEFAULT_PARENT = Path(__file__).resolve().parent.parent / 'solve_v1/evidence-v1'
MOD48, HALF48 = 2 ** 48, 2 ** 47


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def read_npz(path):
    with np.load(path, allow_pickle=False) as archive:
        require(len(archive.files) == len(set(archive.files)), 'Duplicate NPZ fields')
        return {key: archive[key].copy() for key in archive.files}


def bits(a, b, label):
    require(a.shape == b.shape and a.dtype == b.dtype
            and a.tobytes(order='C') == b.tobytes(order='C'), 'Bitwise mismatch: ' + label)


def shape(array, dtype, dimensions, label):
    require(array.dtype == np.dtype(dtype) and array.shape == dimensions, 'Wrong shape/dtype: ' + label)


def science_equal(a, b):
    require(set(a) == set(b) == SCIENCE | TIME and len(a) == 26, 'Core ABI must have exactly 26 fields')
    for key in sorted(SCIENCE):
        bits(a[key], b[key], key)


def word48(words):
    return sum(int(value) * 65536 ** index for index, value in enumerate(words))


def relative(words, reference):
    value = (word48(words) - reference) % MOD48
    require(value < HALF48, 'Timestamp precedes reference or exceeds half-wrap')
    return value


def clocks(core):
    """Use Python integers and the original 7x5 distance correction."""
    for key, dims in (('time_words', (35, 6)), ('time_ref', (35, 3)),
                      ('gather_time_words', (35, 6)), ('gather_trace_words', (35, 128, 6))):
        shape(core[key], 'uint16', dims, key)
    shape(core['stats'], 'uint32', (35, 8), 'stats')
    shape(core['path_audit'], 'uint32', (35, 5), 'path_audit')
    require(all(list(map(int, row)) == STATS for row in core['stats']), 'Frozen 46-step stats differ')
    require(all(list(map(int, row)) == [0, 46, 46, 0, 0] for row in core['path_audit']), 'Gather audit differs')
    require(not np.any(core['gather_trace_words'][:, 46:]), 'Nonzero unused gather timestamps')
    bits(core['gather_time_words'], core['gather_trace_words'][:, 45].copy(), 'final gather alias')
    starts, ends, references, gs, ge = [], [], [], [], []
    for rank in range(35):
        reference = (word48(core['time_ref'][rank]) - (6 - rank % 7) - (4 - rank // 7)) % MOD48
        start = relative(core['time_words'][rank, :3], reference)
        end = relative(core['time_words'][rank, 3:], reference)
        require(0 < end - start < 2 ** 31, 'Whole local interval outside (0,2^31)')
        previous, lefts, rights = start, [], []
        for words in core['gather_trace_words'][rank, :46]:
            left, right = relative(words[:3], reference), relative(words[3:], reference)
            require(previous <= left < right <= end, 'Unordered/out-of-bounds gather interval')
            lefts.append(left)
            rights.append(right)
            previous = right
        starts.append(start)
        ends.append(end)
        references.append(reference)
        gs.append(lefts)
        ge.append(rights)
    origin = min(starts)
    return {'whole_cycles': max(ends) - origin,
            'whole_start_common_origin_cycles': [value - origin for value in starts],
            'whole_end_common_origin_cycles': [value - origin for value in ends],
            'local_cycles': [end - start for start, end in zip(starts, ends)],
            'gather_start_common_origin_cycles': [[value - origin for value in row] for row in gs],
            'gather_end_common_origin_cycles': [[value - origin for value in row] for row in ge],
            '_references': references, '_origin': origin}


def summary(values):
    return {'min': min(values), 'median': float(statistics.median(values)),
            'mean': sum(values) / len(values), 'max': max(values), 'sum': sum(values), 'count': len(values)}


def profile_numbers(profile, timing, enabled):
    require(set(profile) == {'spmv_trace_words', 'spmv_profile_meta'}, 'Expected two SpMV profile arrays')
    shape(profile['spmv_trace_words'], 'uint16', (35, 55, 6), 'spmv_trace_words')
    shape(profile['spmv_profile_meta'], 'uint32', (35, 4), 'spmv_profile_meta')
    expected = [1, 1, 55, 0] if enabled else [1, 0, 0, 0]
    require(all(list(map(int, row)) == expected for row in profile['spmv_profile_meta']), 'SpMV metadata differs')
    if not enabled:
        require(not np.any(profile['spmv_trace_words']), 'Nonzero OFF trace')
        return {'enabled': False, 'call_count': 0, 'spmv_summary': None, 'per_pe': None, 'intervals': None}
    all_start, all_end, all_duration, pe = [], [], [], []
    for rank in range(35):
        previous = timing['whole_start_common_origin_cycles'][rank]
        finish = timing['whole_end_common_origin_cycles'][rank]
        lefts, rights, durations = [], [], []
        for words in profile['spmv_trace_words'][rank]:
            left = relative(words[:3], timing['_references'][rank]) - timing['_origin']
            right = relative(words[3:], timing['_references'][rank]) - timing['_origin']
            require(previous <= left < right <= finish, 'SpMV interval is nonpositive, unordered or outside whole solve')
            require(all(right <= gs or left >= ge for gs, ge in
                        zip(timing['gather_start_common_origin_cycles'][rank], timing['gather_end_common_origin_cycles'][rank])),
                    'SpMV interval overlaps a P-gather interval')
            lefts.append(left)
            rights.append(right)
            durations.append(right - left)
            previous = right
        total, local = sum(durations), timing['local_cycles'][rank]
        require(0 < total < local, 'Invalid per-PE SpMV sum')
        pe.append({'rank': rank, 'whole_local_cycles': local, 'spmv_sum_cycles': total,
                   'spmv_mean_per_call_cycles': total / 55, 'spmv_min_call_cycles': min(durations),
                   'spmv_max_call_cycles': max(durations), 'spmv_percent_of_local_whole': 100 * total / local,
                   'all_other_local_cycles': local - total})
        all_start.append(lefts)
        all_end.append(rights)
        all_duration.append(durations)
    totals = [row['spmv_sum_cycles'] for row in pe]
    fractions = [row['spmv_percent_of_local_whole'] for row in pe]
    latest = [rank for rank, value in enumerate(timing['whole_end_common_origin_cycles']) if value == timing['whole_cycles']]
    return {'enabled': True, 'call_count': 55, 'per_pe': pe, 'latest_finishing_pes': latest,
            'intervals': {'start_common_origin_cycles': all_start, 'end_common_origin_cycles': all_end,
                          'duration_cycles': all_duration},
            'spmv_summary': {'summed_cycles_per_pe': summary(totals),
                             'mean_call_cycles_per_pe': summary([value / 55 for value in totals]),
                             'percent_of_local_whole_distribution': summary(fractions),
                             'percent_of_summed_pe_duration': 100 * sum(totals) / sum(timing['local_cycles']),
                             'mean_local_percent': sum(fractions) / 35,
                             'all_other_local_cycles_per_pe': summary([row['all_other_local_cycles'] for row in pe])}}


def important_equal(actual, recorded, label='value'):
    """Require every independently calculated field; allow descriptive extras."""
    if isinstance(actual, dict):
        require(isinstance(recorded, dict), 'Wrong recorded object: ' + label)
        for key, value in actual.items():
            require(key in recorded, 'Missing recorded value: ' + label + '/' + key)
            important_equal(value, recorded[key], label + '/' + key)
    elif isinstance(actual, list):
        require(isinstance(recorded, list) and len(actual) == len(recorded), 'Recorded list differs: ' + label)
        for index, value in enumerate(actual):
            important_equal(value, recorded[index], label + '/' + str(index))
    elif isinstance(actual, float):
        require(isinstance(recorded, (int, float)) and math.isfinite(recorded)
                and math.isclose(actual, recorded, rel_tol=1e-12, abs_tol=1e-10), 'Recorded number differs: ' + label)
    else:
        require(actual == recorded, 'Recorded value differs: ' + label)


def overhead(original, off, on):
    require(all(type(value) is int and value > 0 for value in (original, off, on)), 'Invalid whole cycles')
    values = {}
    for name, baseline, candidate in (('off_vs_original', original, off), ('on_vs_off', off, on), ('on_vs_original', original, on)):
        values[name] = {'baseline_cycles': baseline, 'candidate_cycles': candidate,
                        'delta_cycles': candidate - baseline, 'percent': float(100 * Fraction(candidate - baseline, baseline))}
    gates = {'off_vs_original_within_1_percent': abs(Fraction(off - original, original)) <= Fraction(1, 100),
             'on_vs_off_within_5_percent': abs(Fraction(on - off, off)) <= Fraction(1, 20)}
    return {'overhead': values, 'attribution_gates': gates, 'all_attribution_gates_pass': all(gates.values()),
            'assessment': 'share-with-caveats' if all(gates.values()) else 'diagnostic-limited'}


def recheck(evidence, analysis_path, parent):
    analysis = read_json(analysis_path)
    require(analysis['schema'] == 'qeq-multirow-raw-spmv-local-revalidation-v1'
            and analysis['status'] == 'four-captures-validated' and set(analysis['runs']) == set(RUNS), 'Wrong/incomplete main analysis')
    parents, parent_timing = [], []
    for name in ('1-r3', '2-r3'):
        file = parent / 'captures/full' / name / 'raw.npz'
        require(sha(file) == PARENT_RAW_SHA, 'Frozen R3 parent raw hash differs')
        parents.append(read_npz(file))
        parent_timing.append(clocks(parents[-1]))
    science_equal(parents[0], parents[1])
    require([value['whole_cycles'] for value in parent_timing] == [988488, 988488], 'Parent whole cycles differ')
    require(analysis['parent_cycles']['r3'] == [988488, 988488], 'Recorded parent cycles differ')
    measurements, profiles, core, hashes = {}, {}, {}, {}
    for name in RUNS:
        folder, enabled = evidence / 'captures' / name, '-on' in name
        result = read_json(folder / 'result.json')
        require(result['schema'] == 'qeq-multirow-spmv-profile-capture-v1' and result['status'] == 'validated'
                and result['stage'] == 'solve' and result['solve_path'] == 'control'
                and result['layout'] == {'nrows': 105, 'rows_per_pe': 3, 'width': 7, 'height': 5}
                and result['profile'] == ('on' if enabled else 'off') and result['physical_endpoint'] is None,
                'Wrong capture identity: ' + name)
        recorded = analysis['runs'][name]
        hashes[name] = {'raw_sha256': sha(folder / 'raw.npz'), 'profile_sha256': sha(folder / 'profile.npz'),
                        'result_sha256': sha(folder / 'result.json')}
        for key, digest in hashes[name].items():
            require(recorded[key] == digest, 'Main analysis raw/result binding differs: ' + name + '/' + key)
            if key != 'result_sha256':
                require(result[key] == digest, 'Capture raw/profile binding differs: ' + name)
        raw, profile = read_npz(folder / 'raw.npz'), read_npz(folder / 'profile.npz')
        science_equal(raw, parents[0])
        time = clocks(raw)
        measured = profile_numbers(profile, time, enabled)
        compact_time = {key: value for key, value in time.items() if not key.startswith('_')}
        measurements[name], profiles[name], core[name] = compact_time, measured, raw
        for source in (recorded['timing'], result['timing_validation']):
            important_equal({key: time[key] for key in ('whole_cycles', 'whole_start_common_origin_cycles',
                                                       'whole_end_common_origin_cycles')}, source, name + '/whole')
        for source in (recorded['profile'], result['profile_validation']):
            important_equal({'enabled': enabled, 'whole_cycles': time['whole_cycles'], 'call_count': measured['call_count'],
                             'timing': {key: time[key] for key in ('whole_start_common_origin_cycles',
                                 'whole_end_common_origin_cycles', 'gather_start_common_origin_cycles', 'gather_end_common_origin_cycles')},
                             'spmv_summary': measured['spmv_summary']}, source, name + '/profile')
            if enabled:
                important_equal(measured['per_pe'], source['per_pe'], name + '/per_pe')
                important_equal(measured['intervals'], source['spmv_intervals'], name + '/intervals')
                require(source['latest_finishing_pe']['rank'] == measured['latest_finishing_pes'][0]
                        and source['latest_finishing_pe']['ties'] == measured['latest_finishing_pes'], 'Latest PE differs')
            else:
                require(source['spmv_intervals'] is None and source['latest_finishing_pe'] is None, 'OFF claims SpMV attribution')
    repeats = {}
    for mode, pair in (('off', ('0-r3-off', '3-r3-off')), ('on', ('1-r3-on', '2-r3-on'))):
        a, b = pair
        science_equal(core[a], core[b])
        require(measurements[a] == measurements[b] and profiles[a] == profiles[b], 'Normalized timing/profile repeat differs: ' + mode)
        repeats[mode] = {'captures': list(pair), 'science_22_fields_bitwise_equal': True,
                         'normalized_timing_and_profile_equal': True}
    comparison = overhead(988488, measurements['0-r3-off']['whole_cycles'], measurements['1-r3-on']['whole_cycles'])
    important_equal(comparison, analysis['comparison'], 'comparison')
    require(analysis['assessment'] == comparison['assessment'], 'Overall assessment differs')
    return {'schema': 'qeq-r3-spmv-independent-numbers-v1', 'status': 'four-captures-independently-rechecked',
        'assessment': comparison['assessment'], 'analysis_sha256': sha(analysis_path), 'source_sha256': sha(__file__),
        'parent_raw_sha256': PARENT_RAW_SHA, 'parent_root': str(parent), 'evidence_root': str(evidence),
        'run_order': list(RUNS), 'whole_cycles': {name: measurements[name]['whole_cycles'] for name in RUNS},
        'hashes': hashes, 'repeatability': repeats, 'comparison': comparison,
        'on_profile': {key: value for key, value in profiles['1-r3-on'].items() if key != 'intervals'},
        'checks': {'core_fields': 26, 'bitwise_science_fields': 22, 'physical_pes': 35, 'spmv_calls_per_on_pe': 55,
                   'raw_u48_decoded_independently': True, 'all_intervals_positive_ordered_whole_contained': True,
                   'spmv_and_p_gather_intervals_disjoint': True, 'off_trace_zero': True,
                   'manifest_elf_and_chemistry_checks_repeated_here': False,
                   'sdk_or_solver_imported': False},
        'caveats': ['Main analyzer separately checks package/retrieval identity, ELF memory and full scientific gates.',
                    'R3-only simulator measurements; 2 repetitions per arm do not estimate a timing distribution.',
                    'SpMV fractions describe instrumented PE-local time; the remainder is not communication-only.',
                    'No assumed timestamp overhead subtraction or causal critical-path claim.']}


def self_test():
    def encode(value): return [(value // 65536 ** k) % 65536 for k in range(3)]
    core = {'time_words': np.zeros((35, 6), np.uint16), 'time_ref': np.zeros((35, 3), np.uint16),
            'gather_trace_words': np.zeros((35, 128, 6), np.uint16),
            'stats': np.tile(np.array(STATS, np.uint32), (35, 1)),
            'path_audit': np.tile(np.array([0, 46, 46, 0, 0], np.uint32), (35, 1))}
    profile = {'spmv_trace_words': np.zeros((35, 55, 6), np.uint16),
               'spmv_profile_meta': np.tile(np.array([1, 1, 55, 0], np.uint32), (35, 1))}
    for rank in range(35):
        ref, start = MOD48 - 500, MOD48 - 400 + rank
        core['time_ref'][rank] = encode(ref + 10 - rank % 7 - rank // 7)
        core['time_words'][rank] = encode(start) + encode(start + 2000)
        for index in range(46):
            core['gather_trace_words'][rank, index] = encode(start + index * 20 + 10) + encode(start + index * 20 + 15)
        for index in range(55):
            profile['spmv_trace_words'][rank, index] = encode(start + index * 20 + 1) + encode(start + index * 20 + 4)
    core['gather_time_words'] = core['gather_trace_words'][:, 45].copy()
    timing = clocks(core)
    require(timing['whole_cycles'] == 2034, 'Wrap-clock fixture differs')
    measured = profile_numbers(profile, timing, True)
    require(measured['per_pe'][0]['spmv_sum_cycles'] == 165, 'SpMV sum differs')
    require(measured['per_pe'][0]['spmv_percent_of_local_whole'] == 8.25
            and measured['spmv_summary']['percent_of_summed_pe_duration'] == 8.25,
            'Fractions must use PE-local durations, not the whole envelope')
    count = 3
    off = {'spmv_trace_words': np.zeros_like(profile['spmv_trace_words']),
           'spmv_profile_meta': np.tile(np.array([1, 0, 0, 0], np.uint32), (35, 1))}
    profile_numbers(off, timing, False)
    count += 1
    # Shift every timed event, leaving corrected references unchanged. A fresh
    # untimed host gap must disappear under one common-origin normalization.
    shifted_core = {key: value.copy() for key, value in core.items()}
    shifted_profile = {key: value.copy() for key, value in profile.items()}
    for array, active in ((shifted_core['time_words'].reshape(35, -1, 3), 2),
                          (shifted_core['gather_time_words'].reshape(35, -1, 3), 2),
                          (shifted_core['gather_trace_words'].reshape(35, -1, 3), 92),
                          (shifted_profile['spmv_trace_words'].reshape(35, -1, 3), 110)):
        for rank in range(35):
            for event in range(active):
                array[rank, event] = encode(word48(array[rank, event]) + 23456)
    shifted = clocks(shifted_core)
    require({key: value for key, value in shifted.items() if not key.startswith('_')}
            == {key: value for key, value in timing.items() if not key.startswith('_')}, 'Normalized core clocks differ after host gap')
    require(profile_numbers(shifted_profile, shifted, True) == measured, 'Normalized SpMV profile differs after host gap')
    count += 1
    for kind in ('zero_duration', 'outside', 'unordered', 'gather_overlap', 'metadata', 'off_nonzero'):
        bad = {key: value.copy() for key, value in (off if kind == 'off_nonzero' else profile).items()}
        if kind == 'metadata': bad['spmv_profile_meta'][0, 2] = 54
        elif kind == 'off_nonzero': bad['spmv_trace_words'][0, 0, 0] = 1
        elif kind == 'zero_duration': bad['spmv_trace_words'][0, 0, 3:] = bad['spmv_trace_words'][0, 0, :3]
        elif kind == 'outside': bad['spmv_trace_words'][0, 54, 3:] = core['time_words'][0, 3:] + np.array([1, 0, 0], np.uint16)
        elif kind == 'unordered': bad['spmv_trace_words'][0, 1] = bad['spmv_trace_words'][0, 0]
        elif kind == 'gather_overlap': bad['spmv_trace_words'][0, 0] = core['gather_trace_words'][0, 0]
        try: profile_numbers(bad, timing, kind != 'off_nonzero')
        except ValueError: count += 1
        else: raise ValueError('Self-test did not reject ' + kind)
    for candidate, expected in ((1050, True), (1051, False), (950, True), (949, False)):
        require(overhead(1000, 1000, candidate)['attribution_gates']['on_vs_off_within_5_percent'] is expected, '5% boundary differs')
        count += 1
    for candidate, expected in ((1010, True), (1011, False), (990, True), (989, False)):
        require(overhead(1000, candidate, candidate)['attribution_gates']['off_vs_original_within_1_percent'] is expected, '1% boundary differs')
        count += 1
    return {'status': 'passed', 'checks': count, 'files_created': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--analysis', type=Path, help='Main analysis.json file, or its containing directory')
    parser.add_argument('--parent', type=Path, default=DEFAULT_PARENT, help='Frozen solve_v1 evidence root')
    parser.add_argument('--output', type=Path, help='Fresh JSON file; its parent directory must exist')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.evidence, args.analysis, args.output)), 'Self-test takes no input/output paths')
        print(json.dumps(self_test()))
        return
    require(all((args.evidence, args.analysis, args.output)), 'Require --evidence --analysis --output')
    evidence, parent = args.evidence.resolve(strict=True), args.parent.resolve(strict=True)
    analysis = args.analysis.resolve(strict=True)
    if analysis.is_dir(): analysis = analysis / 'analysis.json'
    output = args.output.resolve()
    require(not output.exists() and output.parent.is_dir(), 'Output must be fresh with an existing parent directory')
    require(output != analysis and evidence not in output.parents and parent not in output.parents,
            'Output must not modify either evidence tree or the main analysis file')
    result = recheck(evidence, analysis, parent)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': result['status'], 'whole_cycles': result['whole_cycles'],
                      'comparison': result['comparison'], 'output_sha256': sha(output)}, indent=2))


if __name__ == '__main__':
    main()
