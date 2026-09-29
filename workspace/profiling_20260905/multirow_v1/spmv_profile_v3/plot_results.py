"""Render a checked local-SpMV/P-gather/remainder figure; no SDK imports."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


COLORS = {'spmv': '#407EB0', 'p_gather': '#C69B35', 'other': '#D8DCE0'}
LABELS = {'spmv': 'Local SpMV envelope', 'p_gather': 'P-vector gather', 'other': 'Other work / waiting'}
HATCHES = {'spmv': None, 'p_gather': '///', 'other': '..'}
INK = '#28313B'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(report):
    assert report['status'] == 'eight-captures-validated'
    assert all(r['normalized_timings_and_profiles_equal']
               and r['all_22_science_fields_bitwise_equal'] for r in report['repeatability'].values())
    rows = []
    for geometry, name, npe in (('r1', '3-r1-on', 105), ('r3', '2-r3-on', 35)):
        run = report['runs'][name]['profile']
        assert run['enabled'] and len(run['per_pe']) == npe
        t = run['timing']
        pe_rows = []
        for rank, pe in enumerate(run['per_pe']):
            gather = sum(end - start for start, end in zip(
                t['gather_start_common_origin_cycles'][rank], t['gather_end_common_origin_cycles'][rank]))
            values = {'spmv': pe['spmv_sum_cycles'], 'p_gather': gather,
                      'other': pe['whole_local_cycles'] - pe['spmv_sum_cycles'] - gather}
            assert all(type(v) is int and v >= 0 for v in values.values())
            assert sum(values.values()) == pe['whole_local_cycles']
            pe_rows.append({'rank': rank, 'whole_local_cycles': pe['whole_local_cycles'], **values})
        total = sum(pe['whole_local_cycles'] for pe in pe_rows)
        parts = {key: {'sum_cycles': sum(pe[key] for pe in pe_rows),
                       'mean_cycles_per_pe': sum(pe[key] for pe in pe_rows) / npe,
                       'percent_of_summed_pe_duration': 100 * sum(pe[key] for pe in pe_rows) / total}
                 for key in LABELS}
        assert sum(value['sum_cycles'] for value in parts.values()) == total
        rows.append({'geometry': geometry, 'capture': name, 'physical_pes': npe,
                     'mean_whole_local_cycles': total / npe, 'summed_pe_local_whole_cycles': total,
                     'parts': parts, 'per_pe': pe_rows,
                     'on_off_percent': report['comparison']['overhead'][geometry]['on_vs_off']['percent']})
    return rows


def main():
    if sys.flags.optimize:
        raise RuntimeError('Plot validation requires Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', required=True, type=Path)
    parser.add_argument('--independent', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = json.loads(args.analysis.read_text())
    checked = json.loads(args.independent.read_text())
    assert checked['status'] == 'passed' and checked['analysis_sha256'] == sha(args.analysis)
    rows = prepare(report)
    output = args.output.resolve()
    assert output.parent == Path(__file__).resolve().parent and output.name.startswith('figures-'), \
        'Use a fresh figures-* sibling directory outside all preserved input trees'
    assert not output.exists(), 'No overwrite'
    assert args.analysis.resolve().parent not in output.parents
    assert args.independent.resolve().parent not in output.parents
    passed = report['comparison']['all_attribution_gates_pass']
    gate = ('All predeclared instrumentation gates passed.' if passed else
            'DIAGNOSTIC ONLY: at least one instrumentation gate failed.')
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'text.color': INK, 'axes.labelcolor': INK,
                         'xtick.color': '#56616C', 'ytick.color': INK, 'svg.fonttype': 'none'})
    fig = plt.figure(figsize=(12, 6.0), facecolor='white')
    fig.text(.055, .95, 'SpMV, P-gather and other PE-local time', fontsize=20, weight='bold', va='top')
    fig.text(.055, .88, 'CHO105 frame 0 | 46 updates | Fabric Simulator | instrumented ON captures | mean across physical PEs', fontsize=10)
    if not passed:
        shift = report['comparison']['cross_geometry']['absolute_slowdown_shift_percentage_points']
        fig.text(.055, .83, f'Diagnostic comparison: slowdown shift {shift:.3f} percentage points; predeclared limit 2.',
                 fontsize=10, weight='bold')
    ax = fig.add_axes([.19, .39, .68, .32])
    for index, row in enumerate(rows):
        left = 0
        for key in LABELS:
            part = row['parts'][key]
            value = part['mean_cycles_per_pe'] / 1000
            ax.barh(index, value, left=left, height=.48, color=COLORS[key],
                    edgecolor='#56616C', linewidth=.7, hatch=HATCHES[key],
                    label=LABELS[key] if index == 0 else None)
            text_color = 'white' if key == 'spmv' else INK
            ax.text(left + value / 2, index, f"{part['percent_of_summed_pe_duration']:.1f}%",
                    ha='center', va='center', color=text_color, fontsize=11, weight='bold',
                    bbox={'facecolor': COLORS[key], 'edgecolor': 'none', 'pad': 1.1})
            left += value
        ax.text(left + 15, index, f'{left:,.1f}k', va='center', fontsize=10)
    ax.set_yticks([0, 1], ['R1: 105 PEs\n1 row/PE', 'R3: 35 PEs\n3 rows/PE'])
    ax.set_xlim(0, max(row['mean_whole_local_cycles'] for row in rows) / 1000 * 1.13)
    ax.invert_yaxis()
    ax.set_xlabel('Mean PE-local whole-solve duration (thousand cycles)', labelpad=10)
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color='#E7EAED', linewidth=.7)
    ax.tick_params(axis='y', length=0, pad=12)
    for spine in ('top', 'right', 'left'):
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color('#56616C')
    ax.legend(loc='lower left', bbox_to_anchor=(-.02, 1.08), ncol=3, frameon=False, fontsize=10)
    fig.text(.055, .28, f"ON/OFF whole-envelope change: R1 {rows[0]['on_off_percent']:+.3f}% | R3 {rows[1]['on_off_percent']:+.3f}%.  {gate}", fontsize=10)
    fig.text(.055, .22, 'Segment percentages divide summed region cycles by summed PE-local whole cycles within the same capture.', fontsize=10)
    fig.text(.055, .175, '55 local SpMV calls and 46 P-gathers are disjoint. The nine X-gathers and all scalar collectives remain in Other.', fontsize=10)
    fig.text(.055, .13, 'Other mixes arithmetic, checks, recording and waiting. These bars do not reconstruct a causal critical path.', fontsize=10)
    fig.text(.055, .085, 'SpMV call-site envelopes include call/return and timed helper boundaries. Values describe instrumented code.', fontsize=10)
    fig.text(.055, .04, 'Source: independently rechecked spmv_profile_v3 analysis; exact values, denominators and source hashes are in chart_data.json.', fontsize=9, color='#56616C')
    output.mkdir(exist_ok=False)
    with (output / 'chart_data.json').open('x') as stream:
        json.dump({'rows': rows, 'comparison': report['comparison'],
                   'analysis_path': str(args.analysis.resolve()), 'analysis_sha256': sha(args.analysis),
                   'independent_path': str(args.independent.resolve()), 'independent_sha256': sha(args.independent)},
                  stream, indent=2, sort_keys=True)
    for ext in ('png', 'svg'):
        fig.savefig(output / ('spmv_and_other.' + ext), dpi=180, facecolor='white')
    plt.close(fig)
    print(json.dumps({'status': 'rendered', 'output': str(output), 'attribution_gates_pass': passed}))


if __name__ == '__main__':
    main()
