"""Local independent raw-clock/science/numbers check after final retrieval.

Reuses a SHA-pinned stdlib/NumPy helper. Does not import the main analyzer,
driver, SDK or solver. Package, ELF and chemistry checks remain with the main
analyzer. This script creates only an exclusive JSON outside evidence trees.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import types

sys.dont_write_bytecode = True
import numpy as np

HERE = Path(__file__).resolve().parent
HELPER = HERE.parent / 'spmv_profile_v1/recheck_independent.py'
HELPER_SHA = '21bbced7c2ca6d63dc201d9a7d05e60d24b937b2cbd487bc0b4ce7e6ccbc57fc'
PARENT = HERE.parent / 'solve_v1/evidence-v1'
PARENT_RAW_SHA = '602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b'
RUNS = ('0-r3-control', '1-r3-unroll2', '2-r3-unroll2', '3-r3-control')


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper():
    data = HELPER.read_bytes()
    require(hashlib.sha256(data).hexdigest() == HELPER_SHA, 'Frozen independent helper hash differs')
    module = types.ModuleType('_frozen_spmv_independent_helpers')
    module.__file__ = str(HELPER)
    # Execute the authenticated bytes, not a second unbound filesystem read.
    exec(compile(data, str(HELPER), 'exec'), module.__dict__)
    return module


def metric_numbers(original, control, candidate):
    require(all(type(x) is int and 0 < x < 2**31 for x in (original, control, candidate)),
            'Cycles must be positive bounded integers')
    drift = Fraction(control - original, original)
    reduction = Fraction(control - candidate, control)
    speedup = Fraction(control, candidate)
    passed = abs(drift) <= Fraction(1, 100)
    return {
        'control_original_gate': {
            'absolute_percent_limit': 1, 'passed': passed,
            'original_cycles': original, 'control_cycles': control,
            'control_minus_original_cycles': control - original,
            'control_minus_original_percent': float(100 * drift),
            'interpretation': 'fresh-control-consistent-with-original' if passed else 'original-baseline-interpretation-limited',
        },
        'paired_comparison': {
            'control_cycles': control, 'unroll2_cycles': candidate,
            'unroll2_minus_control_cycles': candidate - control,
            'unroll2_minus_control_percent': float(-100 * reduction),
            'latency_reduction_percent': float(100 * reduction),
            'speedup_control_over_unroll2': float(speedup),
            'direction': 'faster' if candidate < control else 'slower' if candidate > control else 'equal',
        },
        'exact_ratios': {key: {'numerator': value.numerator, 'denominator': value.denominator}
                         for key, value in (('control_drift', drift), ('latency_reduction', reduction), ('speedup', speedup))},
    }


def compact_clocks(timing):
    return {key: value for key, value in timing.items() if not key.startswith('_')}


def recorded_timing_fields(timing):
    starts, ends = timing['gather_start_common_origin_cycles'], timing['gather_end_common_origin_cycles']
    envelopes = [max(row[i] for row in ends) - min(row[i] for row in starts) for i in range(46)]
    return {
        'status': 'validated', 'physical_pes': 35, 'geometry': [7, 5], 'hardware_claim': False,
        'whole_cycles': timing['whole_cycles'], 'gather_count': 46,
        'whole_start_common_origin_cycles': timing['whole_start_common_origin_cycles'],
        'whole_end_common_origin_cycles': timing['whole_end_common_origin_cycles'],
        'gather_event_envelope_cycles': envelopes, 'gather_envelope_sum_cycles': sum(envelopes),
        'per_pe_gather_duration_cycles': [[end - start for start, end in zip(left, right)]
                                        for left, right in zip(starts, ends)],
    }


def recheck(evidence, analysis_path):
    helper = load_helper()
    analysis = helper.read_json(analysis_path)
    require(analysis['schema'] == 'qeq-multirow-unroll2-local-revalidation-v1'
            and analysis['status'] == 'four-captures-validated' and set(analysis['runs']) == set(RUNS),
            'Wrong or incomplete main analysis')
    parents = []
    for name in ('1-r3', '2-r3'):
        file = PARENT / 'captures/full' / name / 'raw.npz'
        require(sha(file) == PARENT_RAW_SHA, 'Frozen parent raw hash differs')
        parents.append(helper.read_npz(file))
        require(helper.clocks(parents[-1])['whole_cycles'] == 988488, 'Parent cycles differ')
    helper.science_equal(*parents)
    require(analysis['parent_cycles']['r3'] == [988488, 988488], 'Recorded parent cycles differ')
    times, core, hashes = {}, {}, {}
    for name in RUNS:
        folder = evidence / 'captures' / name
        result = helper.read_json(folder / 'result.json')
        variant = name.split('-')[-1]
        require(result['schema'] == 'qeq-multirow-unroll2-capture-v1' and result['status'] == 'validated'
                and result['stage'] == 'solve' and result['solve_path'] == 'control'
                and result['variant'] == variant and result['arm'] == 'r3-' + variant
                and result['layout'] == {'nrows': 105, 'rows_per_pe': 3, 'width': 7, 'height': 5}
                and result['physical_endpoint'] is None and result['automatic_retry'] is False,
                'Wrong capture identity: ' + name)
        recorded = analysis['runs'][name]
        hashes[name] = {'raw_sha256': sha(folder / 'raw.npz'), 'result_sha256': sha(folder / 'result.json')}
        for key, digest in hashes[name].items():
            require(recorded[key] == digest, 'Main analysis raw/result binding differs: ' + name + '/' + key)
        require(result['raw_sha256'] == hashes[name]['raw_sha256'], 'Result raw binding differs: ' + name)
        raw = helper.read_npz(folder / 'raw.npz')
        helper.science_equal(raw, parents[0])
        time = helper.clocks(raw)
        for source in (recorded['timing'], result['timing_validation']):
            helper.important_equal(recorded_timing_fields(time), source, name + '/timing')
        times[name], core[name] = compact_clocks(time), raw
    repetitions = {}
    for arm, names in (('r3-control', (RUNS[0], RUNS[3])), ('r3-unroll2', (RUNS[1], RUNS[2]))):
        a, b = names
        helper.science_equal(core[a], core[b])
        require(times[a] == times[b], 'All normalized clocks must repeat: ' + arm)
        repetitions[arm] = {'captures': list(names), 'cycles': [times[a]['whole_cycles'], times[b]['whole_cycles']],
                            'normalized_timing_equal': True}
    metrics = metric_numbers(988488, times[RUNS[0]]['whole_cycles'], times[RUNS[1]]['whole_cycles'])
    expected = {key: value for key, value in metrics.items() if key != 'exact_ratios'}
    expected.update({'schema': 'qeq-multirow-unroll2-comparison-v1', 'status': 'validated',
                     'assessment': 'share-with-caveats', 'run_order': list(RUNS),
                     'parent_cycles': [988488, 988488], 'repetitions': repetitions})
    helper.important_equal(expected, analysis['comparison'], 'comparison')
    require(analysis['assessment'] == expected['assessment'], 'Overall assessment differs')
    return {
        'schema': 'qeq-r3-unroll2-independent-numbers-v1', 'status': 'four-captures-independently-rechecked',
        'source_sha256': sha(__file__), 'helper_sha256': HELPER_SHA, 'analysis_sha256': sha(analysis_path),
        'evidence_root': str(evidence), 'parent_root': str(PARENT), 'parent_raw_sha256': PARENT_RAW_SHA,
        'run_order': list(RUNS), 'whole_cycles': {name: times[name]['whole_cycles'] for name in RUNS},
        'hashes': hashes, 'repetitions': repetitions, 'comparison': metrics,
        'normalized_clock_sha256': {name: hashlib.sha256(json.dumps(times[name], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                                    for name in RUNS},
        'checks': {'core_fields': 26, 'bitwise_science_fields': 22, 'all_captures_equal_frozen_parent_science': True,
                   'physical_pes': 35, 'u48_whole_and_all_46_gathers_per_pe_checked': True,
                   'all_normalized_clocks_repeat_within_each_arm': True,
                   'manifest_elf_chemistry_or_solver_checks_repeated_here': False,
                   'sdk_driver_main_analyzer_or_solver_imported': False},
        'caveats': ['The main analyzer separately covers manifests, ELF memory and unchanged scientific gates.',
                    'R3-only simulator comparison; two exact repeats do not estimate a timing distribution.',
                    'The 1% drift gate governs comparison with the original; fresh paired latency is calculated separately.',
                    'No instruction-level, phase-attribution, larger-system, hardware or novelty claim.'],
    }


def self_test():
    helper = load_helper()
    encode = lambda value: [(value // 65536 ** k) % 65536 for k in range(3)]
    core = {'time_words': np.zeros((35, 6), np.uint16), 'time_ref': np.zeros((35, 3), np.uint16),
            'gather_trace_words': np.zeros((35, 128, 6), np.uint16),
            'stats': np.tile(np.array(helper.STATS, np.uint32), (35, 1)),
            'path_audit': np.tile(np.array([0, 46, 46, 0, 0], np.uint32), (35, 1))}
    for rank in range(35):
        reference, start = 2**48 - 500, 2**48 - 400 + rank
        core['time_ref'][rank] = encode(reference + 10 - rank % 7 - rank // 7)
        core['time_words'][rank] = encode(start) + encode(start + 2000)
        for i in range(46):
            core['gather_trace_words'][rank, i] = encode(start + 20 * i + 10) + encode(start + 20 * i + 15)
    core['gather_time_words'] = core['gather_trace_words'][:, 45].copy()
    timing = helper.clocks(core)
    require(timing['whole_cycles'] == 2034 and timing['local_cycles'] == [2000] * 35, 'Wrap/origin fixture differs')
    require(recorded_timing_fields(timing)['gather_event_envelope_cycles'] == [39] * 46, 'Envelope arithmetic differs')
    shifted = {key: value.copy() for key, value in core.items()}
    for key, count in (('time_words', 2), ('gather_time_words', 2), ('gather_trace_words', 92)):
        rows = shifted[key].reshape(35, -1, 3)
        for rank in range(35):
            for i in range(count): rows[rank, i] = encode(helper.word48(rows[rank, i]) + 23456)
    require(compact_clocks(helper.clocks(shifted)) == compact_clocks(timing), 'Host gap changes normalized clocks')
    count = 3
    bad = {key: value.copy() for key, value in core.items()}
    bad['time_words'][0, 3:] = bad['time_words'][0, :3]
    try: helper.clocks(bad)
    except ValueError: count += 1
    else: raise ValueError('Zero-duration clock accepted')
    values = metric_numbers(1000, 1000, 800)
    require(values['paired_comparison']['latency_reduction_percent'] == 20.0
            and values['paired_comparison']['speedup_control_over_unroll2'] == 1.25, 'Wrong metric denominators')
    count += 1
    for control, passed in ((1010, True), (1011, False), (990, True), (989, False)):
        require(metric_numbers(1000, control, 800)['control_original_gate']['passed'] is passed, '1% boundary differs')
        count += 1
    for candidate, direction in ((800, 'faster'), (1000, 'equal'), (1200, 'slower')):
        require(metric_numbers(1000, 1000, candidate)['paired_comparison']['direction'] == direction, 'Direction differs')
        count += 1
    for args in ((0, 1, 1), (1, 0, 1), (1, 1, 0), (1, 1, True), (1, 1, 2**31)):
        try: metric_numbers(*args)
        except ValueError: count += 1
        else: raise ValueError('Invalid cycles accepted')
    return {'status': 'passed', 'checks': count, 'helper_sha256': HELPER_SHA,
            'helper_functions_reused': ['clocks', 'science_equal', 'read_npz', 'important_equal'], 'files_created': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--analysis', type=Path, help='Main analysis.json or its directory')
    parser.add_argument('--output', type=Path, help='Fresh JSON file outside evidence trees')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.evidence, args.analysis, args.output)), 'Self-test takes no data/output paths')
        print(json.dumps(self_test(), indent=2))
        return
    require(all((args.evidence, args.analysis, args.output)), 'Require --evidence --analysis --output')
    evidence, analysis = args.evidence.resolve(strict=True), args.analysis.resolve(strict=True)
    if analysis.is_dir(): analysis = analysis / 'analysis.json'
    output = args.output.resolve()
    require(not output.exists() and output.parent.is_dir(), 'Output must be fresh with existing parent directory')
    require(output != analysis and evidence not in output.parents and PARENT.resolve() not in output.parents,
            'Output cannot be inside evidence or overwrite the analysis')
    report = recheck(evidence, analysis)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': report['status'], 'whole_cycles': report['whole_cycles'],
                     'comparison': report['comparison'], 'output_sha256': sha(output)}, indent=2))


if __name__ == '__main__':
    main()
