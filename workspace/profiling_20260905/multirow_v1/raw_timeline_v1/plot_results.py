"""Static figures from completed, locally validated raw-timeline evidence only.

This postprocessing utility is outside the frozen experiment package. It never
imports the SDK or writes to package, evidence, or analysis directories.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


INK, BLUE, GOLD, GREY = '#28313B', '#407EB0', '#C69B35', '#C6CBD0'
EDGE, GRID = '#56616C', '#E7EAED'
LABELS = {
    'setup': 'Setup and input checks',
    'initial_x': 'Initial x stage',
    'p_gather': 'P gather (nested interval)',
    'p_remainder': 'Remaining P-update work',
    'refresh_x': 'Residual-refresh x stages',
    'direction': 'Direction-update stages',
    'final_x': 'Final x and charge checks',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_data(report):
    assert report['status'] == 'eight-captures-validated'
    assert all(row['normalized_timings_and_profiles_equal']
               and row['all_22_science_fields_bitwise_equal']
               for row in report['repeatability'].values())
    result = {'comparison': report['comparison'], 'whole': {}, 'regions': {}}
    for geometry, name, npe in (('r1', '3-r1-on', 105), ('r3', '2-r3-on', 35)):
        overhead = report['comparison']['overhead'][geometry]
        result['whole'][geometry] = {
            'original': overhead['off_vs_original']['baseline_cycles'],
            'off': overhead['off_vs_original']['candidate_cycles'],
            'on': overhead['on_vs_off']['candidate_cycles'],
            'on_off_percent': overhead['on_vs_off']['percent'],
            'off_original_percent': overhead['off_vs_original']['percent'],
        }
        profile = report['runs'][name]['profile']
        assert len(profile['per_pe']) == npe and profile['enabled']
        assert profile['p_gathers_nested_in_p_update_intervals']
        rows = []
        for pe in profile['per_pe']:
            c = pe['category_cycles']
            row = {key: c[key] for key in ('setup', 'initial_x', 'refresh_x', 'direction', 'final_x')}
            row['p_gather'] = pe['p_gather_sum_cycles']
            row['p_remainder'] = c['p_update'] - row['p_gather']
            assert all(value >= 0 for value in row.values())
            assert sum(row.values()) == pe['whole_local_cycles']
            rows.append(row)
        denominator = sum(pe['whole_local_cycles'] for pe in profile['per_pe'])
        regions = []
        for key, label in LABELS.items():
            values = [row[key] for row in rows]
            regions.append({'category': key, 'label': label, 'physical_pes': npe,
                            'mean_cycles_per_pe': sum(values) / npe,
                            'min_cycles_per_pe': min(values), 'max_cycles_per_pe': max(values),
                            'summed_cycles': sum(values), 'summed_whole_cycles': denominator,
                            'share_of_summed_pe_duration_percent': 100 * sum(values) / denominator})
        assert sum(row['summed_cycles'] for row in regions) == denominator
        result['regions'][geometry] = {'capture': name, 'mean_whole_local_cycles': denominator / npe,
                                       'regions': regions}
    return result


def style(ax):
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color=GRID, linewidth=.7)
    for spine in ('top', 'right', 'left'):
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color(EDGE)
    ax.tick_params(axis='y', length=0, pad=10)


def save(fig, output, name):
    for ext in ('png', 'svg'):
        fig.savefig(output / (name + '.' + ext), dpi=180, facecolor='white')
    plt.close(fig)


def render(data, output):
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'text.color': INK, 'axes.labelcolor': INK,
                         'xtick.color': EDGE, 'ytick.color': INK,
                         'svg.fonttype': 'none'})
    passed = data['comparison']['all_attribution_gates_pass']
    gate_line = ('All predeclared instrumentation gates passed.' if passed else
                 'DIAGNOSTIC ONLY: at least one predeclared instrumentation gate failed.')

    fig = plt.figure(figsize=(11.6, 6.2), facecolor='white')
    fig.text(.065, .95, 'Whole-solve duration with profiling disabled and enabled',
             fontsize=17, weight='bold', va='top')
    fig.text(.065, .89, 'CHO105 frame 0 | 46 PCG updates | Fabric Simulator | two identical repeats per arm', fontsize=10)
    ax = fig.add_axes([.25, .29, .64, .50])
    entries = [(geometry, mode) for geometry in ('r1', 'r3') for mode in ('original', 'off', 'on')]
    positions = np.array([0, 1, 2, 4, 5, 6])
    for position, (geometry, mode) in zip(positions, entries):
        value = data['whole'][geometry][mode]
        color = GREY if mode == 'original' else BLUE if geometry == 'r1' else GOLD
        ax.barh(position, value, color=color, edgecolor=EDGE, linewidth=.7,
                height=.72, hatch='///' if mode == 'on' else None)
        ax.text(value + 11000, position, f'{value:,}', va='center', fontsize=10)
    ax.set_yticks(positions, [f"{geometry.upper()}  {mode.upper()}" for geometry, mode in entries])
    ax.invert_yaxis()
    maximum = max(data['whole'][g][m] for g, m in entries)
    ax.set_xlim(0, maximum * 1.20)
    ax.set_xlabel('Synchronized whole-solve envelope (cycles)', labelpad=10)
    ax.ticklabel_format(style='plain', axis='x')
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x/1000:,.0f}k'))
    style(ax)
    a, b = data['whole']['r1'], data['whole']['r3']
    fig.text(.065, .19, f"ON/OFF: R1 {a['on_off_percent']:+.3f}% | R3 {b['on_off_percent']:+.3f}%    "
             f"OFF/original: R1 {a['off_original_percent']:+.3f}% | R3 {b['off_original_percent']:+.3f}%", fontsize=10)
    fig.text(.065, .145, gate_line, fontsize=10, weight='bold')
    fig.text(.065, .095, 'R1: one row/PE, 105 PEs (15 x 7). R3: three rows/PE, 35 PEs (7 x 5).', fontsize=10)
    fig.text(.065, .05, 'Source: independently rechecked raw_timeline_v1 analysis. Repeats test determinism, not a timing distribution.', fontsize=9, color=EDGE)
    save(fig, output, 'whole_duration')

    fig = plt.figure(figsize=(12, 7.5), facecolor='white')
    fig.text(.045, .95, 'Instrumented solver macro-region costs', fontsize=19, weight='bold', va='top')
    fig.text(.045, .9, 'CHO105 frame 0 | 46 updates | mean local cycles across physical PEs | simulator', fontsize=10)
    ax = fig.add_axes([.29, .29, .59, .50])
    y = np.arange(len(LABELS))
    for geometry, offset, color, hatch, label in (
            ('r1', -.19, BLUE, None, 'R1: 105 PEs'),
            ('r3', .19, GOLD, '///', 'R3: 35 PEs')):
        rows = data['regions'][geometry]['regions']
        values = [r['mean_cycles_per_pe'] / 1000 for r in rows]
        ax.barh(y + offset, values, height=.34, color=color, edgecolor=EDGE,
                linewidth=.7, hatch=hatch, label=label)
        for pos, value in zip(y + offset, values):
            ax.text(value + 3, pos, f'{value:.1f}', va='center', fontsize=9)
    ax.set_yticks(y, list(LABELS.values()))
    ax.invert_yaxis()
    maximum = max(r['mean_cycles_per_pe'] / 1000 for group in data['regions'].values() for r in group['regions'])
    ax.set_xlim(0, maximum * 1.19 + 12)
    ax.set_xlabel('Mean PE-local duration (thousand cycles)', labelpad=10)
    style(ax)
    ax.legend(loc='lower right', bbox_to_anchor=(1, 1.01), ncol=2, frameon=False, fontsize=10)
    fig.text(.045, .21, gate_line, fontsize=10, weight='bold')
    fig.text(.045, .16, 'P gather and remaining P-update work are disjoint, same-capture intervals. All seven regions sum to mean local time.', fontsize=9)
    fig.text(.045, .12, 'Macro-regions mix arithmetic, collective waiting, checks and recording. These are not pure network or compute costs.', fontsize=9)
    fig.text(.045, .08, 'PE-local means describe where time occurs; they do not reconstruct the causal critical path or an uninstrumented breakdown.', fontsize=9)
    fig.text(.045, .04, 'Source: independently rechecked raw_timeline_v1 analysis; see chart_data.json for exact values, denominators and source hashes.', fontsize=9, color=EDGE)
    save(fig, output, 'macro_regions')


def main():
    if sys.flags.optimize:
        raise RuntimeError('Plot validation requires Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--independent', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.analysis.read_text())
    checked = json.loads(args.independent.read_text())
    assert checked['status'] == 'passed'
    assert checked['analysis_sha256'] == sha(args.analysis)
    data = plot_data(report)
    data['source'] = {'analysis_path': str(args.analysis.resolve()), 'analysis_sha256': sha(args.analysis),
                      'independent_path': str(args.independent.resolve()), 'independent_sha256': sha(args.independent)}
    output = args.output.resolve()
    assert output.parent == Path(__file__).resolve().parent and output.name.startswith('figures-'), \
        'Use a fresh figures-* sibling directory outside all preserved input trees'
    assert not output.exists(), 'No overwrite'
    for file in (args.analysis, args.independent):
        assert file.resolve().parent not in output.parents, 'Keep figures outside validated analysis'
    output.mkdir(exist_ok=False)
    with (output / 'chart_data.json').open('x') as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
    render(data, output)
    print(json.dumps({'status': 'rendered', 'output': str(output), 'attribution_gates_pass':
                      data['comparison']['all_attribution_gates_pass']}))


if __name__ == '__main__':
    main()
