"""Split validated OFF PE-local time using the already existing P-gather trace.

No new instrumentation, SDK or scientific solver is used. The remainder is
all other timed work and waiting, not a claim about SpMV or communication alone.
"""
import argparse
import json
from pathlib import Path

import recheck_independent as audit


def distribution(values):
    return {'minimum': min(values), 'maximum': max(values),
            'mean': sum(values) / len(values), 'sum': sum(values), 'count': len(values)}


def summarize(evidence, checked):
    assert checked['status'] == 'eight-captures-independently-rechecked'
    assert audit.sha(evidence / 'retrieval_manifest.json') == checked['retrieval_manifest_sha256']
    result = {}
    for rows, names in ((1, ('0-r1-off', '7-r1-off')), (3, ('1-r3-off', '6-r3-off'))):
        repeat = []
        for name in names:
            path = evidence / 'captures' / name / 'raw.npz'
            assert audit.sha(path) == checked['runs'][name]['raw_sha256']
            time = audit.clocks(audit.npz(path), rows)
            assert time['whole_cycles'] == checked['runs'][name]['whole_cycles']
            whole, gather = time['local_duration_cycles'], time['gather_total_per_pe']
            remainder = [a - b for a, b in zip(whole, gather)]
            assert all(x > 0 for x in remainder)
            assert sum(whole) == sum(gather) + sum(remainder)
            start, end = time['gather_start_common_origin'], time['gather_end_common_origin']
            launch_skew = [max(row[i] for row in start) - min(row[i] for row in start) for i in range(46)]
            finish_skew = [max(row[i] for row in end) - min(row[i] for row in end) for i in range(46)]
            repeat.append({'physical_pes': len(whole), 'whole_solve_envelope_cycles': time['whole_cycles'],
                'whole_start_skew_cycles': distribution(time['start_skew_cycles']),
                'whole_completion_lag_cycles': distribution([time['whole_cycles'] - x for x in time['end_from_earliest_start_cycles']]),
                'whole_local_cycles_per_pe': distribution(whole),
                'p_gather_local_cycles_per_pe': distribution(gather),
                'all_other_local_cycles_per_pe': distribution(remainder),
                'per_event_launch_skew_cycles': distribution(launch_skew),
                'per_event_completion_skew_cycles': distribution(finish_skew),
                'per_event_gather_envelope_cycles': distribution(time['gather_event_envelopes'])})
        assert repeat[0] == repeat[1], 'OFF decomposition does not repeat'
        result[f'r{rows}'] = {'captures': list(names), 'repeat_equal': True, **repeat[0]}
    deltas = {}
    for field in ('whole_local_cycles_per_pe', 'p_gather_local_cycles_per_pe', 'all_other_local_cycles_per_pe'):
        a, b = result['r1'][field]['mean'], result['r3'][field]['mean']
        deltas[field] = {'r3_minus_r1_mean_cycles': b - a, 'percent_vs_r1_mean': 100 * (b - a) / a}
    return {'schema': 'qeq-multirow-off-gather-accounting-v1', 'status': 'validated-off-gather-accounting',
        'runs': result, 'mean_local_differences': deltas,
        'caveats': [
            'The two regions are exclusive and additive within each PE; their reported means are PE-local quantities.',
            'Mean PE-local time is not the whole-solve envelope; PE start/end skew is retained separately.',
            'P-gather includes its existing launch/completion work and waiting, not pure network service.',
            'The remainder includes SpMV, other arithmetic, scalar and X collectives, preparation, checks, traces and control.',
            'No detailed ON phase share is applied to these OFF totals.',
            'CHO105 frame zero and two simulator repeats per geometry only.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--recheck', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    evidence, output = args.evidence.resolve(strict=True), args.output.resolve()
    assert not output.exists() and output.parent.is_dir() and evidence not in output.parents
    report = summarize(evidence, audit.read_json(args.recheck))
    report.update({'independent_recheck_sha256': audit.sha(args.recheck),
                   'source_sha256': audit.sha(Path(__file__))})
    with output.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
    print(json.dumps(report, indent=2))
