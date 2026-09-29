"""One source-bound physical-PE work/duration scatter; no SDK or solver imports."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
PACKAGE_PIN = '25a6f1243c8ebb24f7117e800635fc749b9f88e53c5a77f63fd5d5504d02b271'
SOURCE = HERE.parent / 'device_v1/package-v1/repo/experiments/006_cho105_sparse_wse/pe_multirow_control.csl'
SOURCE_PIN = 'f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea'
RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
INPUT_PINS = {
    'diag_sha256': '1df950b42fccab13482adbeba3904aeb991c7b4a12b6efd987d2ed389d508a09',
    'row_length_sha256': '857ad7ecda253b86bbd935bce95ac2a2f8fb8e02f14ab1fc4df1f939f0b73a51',
    'columns_sha256': '042309ba231b3ea6bbfe5717d2ad56864fd497f3bcc5d65d4df0c129bcf3ced6',
    'values_sha256': '60a6aaa557e7c1ac414fd36cdb685013f3178cf01ce70207cc32d97fdb0e1f36',
    'rhs_sha256': '7ff3fbb8dffa5df67f9bae8e0beba1e9f47fd567890f11ae58777ef5ccb6f9a8',
    'initial_x_sha256': '5e7cd42fa86234be61338cad64e891c172824ddca62501f29d11df04b6ef03aa',
}
CORE_FIELDS = {'x', 'residual', 'z', 'p', 'ap', 'fresh_residual', 'q', 'row_ids',
    'diagnostics', 'metrics', 'stats', 'status_words', 'path_audit', 'active_trace',
    'gathered_p', 'p_trace', 'ap_trace', 'diag', 'row_length', 'columns', 'values', 'rhs',
    'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
LAYOUTS = {'r1': {'nrows': 105, 'rows_per_pe': 1, 'width': 15, 'height': 7},
           'r3': {'nrows': 105, 'rows_per_pe': 3, 'width': 7, 'height': 5}}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def captured_bytes(path, expected=None):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), 'Missing or symlink input: ' + str(path))
    data = path.read_bytes()
    if expected is not None:
        require(digest(data) == expected, 'Input byte hash differs: ' + str(path))
    return data


def json_value(data):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=unique)


def array(raw, name, shape, dtype):
    value = raw[name]
    require(value.shape == shape and value.dtype == np.dtype(dtype), 'Wrong shape/dtype: ' + name)
    return value


def stats(values):
    return {'count': len(values), 'min': min(values), 'mean': sum(values) / len(values), 'max': max(values)}


def capture_points(raw, result, profile, independent_pe, geometry, name, source_hashes):
    layout = LAYOUTS[geometry]
    rows, width, height = layout['rows_per_pe'], layout['width'], layout['height']
    npe = width * height
    require(set(raw) == CORE_FIELDS, 'Wrong 26-field core ABI')
    require(result['schema'] == 'qeq-multirow-spmv-profile-capture-v1'
            and result['status'] == 'validated' and result['profile'] == 'on'
            and result['stage'] == 'solve' and result['solve_path'] == 'control'
            and result['physical_endpoint'] is None and result['layout'] == layout
            and result['arm'] == geometry + '-on', 'Capture scope differs')
    require(result['input_hashes'] == INPUT_PINS, 'Frozen input identities differ')
    for field, shape, dtype in (('diag', (105,), np.float32), ('row_length', (105,), np.uint32),
            ('columns', (105, 66), np.uint32), ('values', (105, 66), np.float32),
            ('rhs', (105, 2), np.float32)):
        value = array(raw, field, shape, dtype)
        require(digest(np.ascontiguousarray(value).tobytes()) == INPUT_PINS[field + '_sha256'],
                'Immutable captured array differs: ' + field)
    lengths = raw['row_length']
    require(np.all(lengths <= 66), 'ELL length exceeds frozen capacity')
    ids = array(raw, 'row_ids', (105,), np.uint32)
    require(np.array_equal(ids, np.arange(105, dtype=np.uint32)), 'Identity row ownership differs')
    local_slots = lengths.reshape(npe, rows).sum(axis=1, dtype=np.uint64)
    status = array(raw, 'status_words', (npe, 4), np.uint32)
    require(np.all(status[:, 0] == 2) and np.all(status[:, 3] == 15)
            and np.array_equal(status[:, 1], np.arange(npe, dtype=np.uint32))
            and np.array_equal(status[:, 2], local_slots), 'Physical PE status or slot ownership differs')
    solver_stats = array(raw, 'stats', (npe, 8), np.uint32)
    require(np.all(solver_stats == np.asarray([46, 45, 46, 0, 0, 0, 6, 7], np.uint32)), 'Full-solve path differs')
    require(profile['schema'] == 'qeq-multirow-spmv-raw-profile-validation-v2'
            and profile['status'] == 'validated' and profile['enabled'] is True
            and profile['layout'] == {**layout, 'npe': npe} and profile['call_count'] == 55,
            'ON profile geometry or census differs')
    require(result['profile_validation'] == profile, 'Primary profile differs from authenticated result')
    require(len(profile['per_pe']) == len(independent_pe) == npe, 'Physical PE count differs')
    durations = profile['spmv_intervals']['duration_cycles']
    require(len(durations) == npe, 'SpMV interval PE count differs')
    points = []
    for rank, (pe, checked) in enumerate(zip(profile['per_pe'], independent_pe)):
        require(pe['rank'] == checked['rank'] == rank and pe['x'] == rank % width
                and pe['y'] == rank // width, 'Physical PE order differs')
        spmv, whole = pe['spmv_sum_cycles'], pe['whole_local_cycles']
        require(type(spmv) is int and type(whole) is int and 0 < spmv <= whole,
                'Invalid local duration')
        require(spmv == checked['spmv_sum_cycles'] and whole == checked['whole_local_cycles'],
                'Independent PE-local cycle totals differ')
        require(len(durations[rank]) == 55 and all(type(v) is int and v > 0 for v in durations[rank])
                and sum(durations[rank]) == spmv, '55-call local interval sum differs')
        slots = int(local_slots[rank])
        points.append({'geometry': geometry, 'capture': name, 'rank': rank,
            'x': rank % width, 'y': rank // width, 'rows_per_pe': rows, 'physical_pes': npe,
            'owned_row_ids': ids.reshape(npe, rows)[rank].tolist(),
            'stored_offdiagonal_slots_per_spmv': slots,
            'stored_offdiagonal_slot_visits_55_calls': 55 * slots,
            'spmv_calls': 55, 'spmv_sum_cycles': spmv, 'whole_local_cycles': whole,
            'spmv_percent_of_local_whole': 100 * spmv / whole, 'source_hashes': dict(source_hashes)})
    return points


def prepare(analysis_path, independent_path, evidence):
    analysis_bytes, check_bytes = captured_bytes(analysis_path), captured_bytes(independent_path)
    report, checked = json_value(analysis_bytes), json_value(check_bytes)
    require(report['schema'] == 'qeq-multirow-raw-spmv-local-revalidation-v2'
            and report['status'] == 'eight-captures-validated', 'Primary analysis is incomplete')
    require(checked['schema'] == 'qeq-multirow-raw-spmv-independent-recheck-v2'
            and checked['status'] == 'passed' and checked['analysis_sha256'] == digest(analysis_bytes),
            'Independent check does not bind this analysis')
    require(report['package']['package_manifest_sha256'] == checked['package_manifest_sha256'] == PACKAGE_PIN,
            'Wrong matched campaign package')
    require(set(report['runs']) == set(RUNS) and set(checked['capture_hashes']) == set(RUNS), 'Incomplete capture set')
    require(set(report['repeatability']) == {'r1-off', 'r3-off', 'r3-on', 'r1-on'}, 'Incomplete repeat set')
    for arm, repeat in report['repeatability'].items():
        require(repeat['captures'] == [name for name in RUNS if name.endswith('-' + arm)]
                and repeat['normalized_timings_and_profiles_equal'] is True
                and repeat['all_22_science_fields_bitwise_equal'] is True, 'Repeat qualification differs')
    require(report['comparison']['all_attribution_gates_pass'] is checked['comparison']['all_attribution_gates_pass'],
            'Independent attribution-gate outcome differs')
    captured_bytes(evidence / 'package_manifest.json', PACKAGE_PIN)
    retrieval = captured_bytes(evidence / 'retrieval_manifest.json', checked['retrieval_manifest_sha256'])
    require(digest(retrieval) == report['retrieval']['retrieval_manifest_sha256'], 'Retrieval identity differs')
    captured_bytes(SOURCE, SOURCE_PIN)
    source = {'analysis_sha256': digest(analysis_bytes), 'independent_sha256': digest(check_bytes),
              'package_manifest_sha256': PACKAGE_PIN, 'kernel_sha256': SOURCE_PIN,
              'row_length_sha256': INPUT_PINS['row_length_sha256']}
    points, captures = [], {}
    for geometry, name in (('r1', '3-r1-on'), ('r3', '2-r3-on')):
        run, binding = report['runs'][name], checked['capture_hashes'][name]
        folder = evidence / 'captures' / name
        for field in ('raw_sha256', 'result_sha256'):
            require(run[field] == binding[field], 'Independent capture hash differs: ' + field)
        raw_bytes = captured_bytes(folder / 'raw.npz', run['raw_sha256'])
        result = json_value(captured_bytes(folder / 'result.json', run['result_sha256']))
        require(result['raw_sha256'] == run['raw_sha256'] and result['package_manifest_sha256'] == PACKAGE_PIN,
                'Authenticated raw/result binding differs')
        with np.load(io.BytesIO(raw_bytes), allow_pickle=False) as archive:
            require(len(archive.files) == len(set(archive.files)), 'Duplicate NPZ members')
            raw = {name: archive[name].copy() for name in archive.files}
        hashes = {**source, 'raw_sha256': run['raw_sha256'], 'result_sha256': run['result_sha256']}
        group = capture_points(raw, result, run['profile'], checked['on_spmv_profiles'][name]['per_pe'],
                               geometry, name, hashes)
        points.extend(group)
        duplicate_counts = Counter((p['stored_offdiagonal_slots_per_spmv'], p['spmv_sum_cycles']) for p in group)
        captures[geometry] = {'capture': name, 'physical_pes': len(group),
            'stored_offdiagonal_slots_per_spmv': stats([p['stored_offdiagonal_slots_per_spmv'] for p in group]),
            'spmv_sum_cycles': stats([p['spmv_sum_cycles'] for p in group]),
            'whole_local_cycles': stats([p['whole_local_cycles'] for p in group]),
            'spmv_percent_of_local_whole': stats([p['spmv_percent_of_local_whole'] for p in group]),
            'unique_scatter_coordinates': len(duplicate_counts),
            'points_hidden_by_exact_coordinate_overlap': sum(n - 1 for n in duplicate_counts.values()),
            'on_off_whole_envelope_percent': report['comparison']['overhead'][geometry]['on_vs_off']['percent']}
    require(len(points) == 140, 'Expected 140 physical PE points')
    return {'schema': 'qeq-spmv-work-distribution-chart-v1', 'points': points, 'captures': captures,
        'comparison': report['comparison'], 'source_hashes': source,
        'source_paths': {'analysis': str(analysis_path), 'independent': str(independent_path),
                         'evidence': str(evidence), 'kernel': str(SOURCE), 'kernel_lines': [254, 271]},
        'definitions': {'x': 'Stored off-diagonal ELL slots per PE per SpMV, including numeric zeros',
                        'y': 'Sum of 55 instrumented ON local SpMV intervals, cycles',
                        'share_denominator': 'The same physical PE and capture local whole-solve duration'},
        'caveats': ['PE points describe work distribution, not independent timing replicates.',
            'Coincident points overlap; no jitter or fitted line is used.',
            'Diagonal work and loop overhead are also timed; slots are not mathematical nonzeros.',
            'Geometry and reduction grouping also differ; the scatter does not establish causality.',
            'ON call-site envelopes include call/return and timed helper boundaries; no uninstrumented breakdown is inferred.']}


def render(data, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'text.color': '#28313B', 'axes.labelcolor': '#28313B', 'svg.fonttype': 'none'})
    fig = plt.figure(figsize=(12, 7.3), facecolor='white')
    fig.text(.065, .95, 'Stored SpMV work and instrumented local duration', fontsize=18, weight='bold', va='top')
    fig.text(.065, .89, 'CHO105 frame 0 | instrumented ON captures | 55 SpMV calls | Fabric Simulator', fontsize=11)
    if not data['comparison']['all_attribution_gates_pass']:
        shift = data['comparison']['cross_geometry']['absolute_slowdown_shift_percentage_points']
        fig.text(.065, .835, f'Diagnostic comparison: slowdown shift {shift:.3f} percentage points; predeclared limit 2.',
                 fontsize=10, weight='bold')
    ax = fig.add_axes([.12, .31, .82, .49])
    for geometry, color, marker, label in (('r1', '#407EB0', 'o', 'R1: 105 PEs, one row/PE'),
                                          ('r3', '#C69B35', '^', 'R3: 35 PEs, three rows/PE')):
        points = [point for point in data['points'] if point['geometry'] == geometry]
        ax.scatter([p['stored_offdiagonal_slots_per_spmv'] for p in points],
                   [p['spmv_sum_cycles'] / 1000 for p in points],
                   s=48, marker=marker, color=color, edgecolors='#56616C', linewidths=.55, alpha=.8, label=label)
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.set_xlabel('Stored off-diagonal ELL slots owned per PE (per SpMV call)', labelpad=9)
    ax.set_ylabel('Sum of 55 local SpMV intervals\n(thousand cycles)', labelpad=9)
    ax.set_axisbelow(True)
    ax.grid(True, color='#E7EAED', linewidth=.7)
    for spine in ('top', 'right'):
        ax.spines[spine].set_visible(False)
    ax.legend(loc='upper left', frameon=False, fontsize=10)
    gate = ('Instrumentation gates passed.' if data['comparison']['all_attribution_gates_pass']
            else 'DIAGNOSTIC ONLY: instrumentation gate failure.')
    r1, r3 = data['captures']['r1'], data['captures']['r3']
    fig.text(.065, .21, f"ON/OFF whole-envelope change: R1 {r1['on_off_whole_envelope_percent']:+.3f}% | "
             f"R3 {r3['on_off_whole_envelope_percent']:+.3f}%.  {gate}", fontsize=10)
    fig.text(.065, .16, '140 physical PE points; coincident points can overlap. These are work-distribution observations, not timing replicates.', fontsize=9)
    fig.text(.065, .12, 'Stored slots include numeric zeros. Diagonal work, loop control, call/return and timed helper boundaries are included.', fontsize=9)
    fig.text(.065, .08, 'No fitted line or causal claim. R1/R3 also differ in row ownership, mesh and reduction grouping.', fontsize=9)
    fig.text(.065, .04, 'Source: independently checked spmv_profile_v3 ON captures; exact points, summaries and hashes are in chart_data.json.', fontsize=9, color='#56616C')
    for extension in ('png', 'svg'):
        with (output / ('work_distribution.' + extension)).open('xb') as stream:
            fig.savefig(stream, format=extension, dpi=180, facecolor='white')
    plt.close(fig)


def main():
    if sys.flags.optimize:
        raise RuntimeError('Plot validation requires Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('analysis', 'independent', 'evidence', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    require(output.parent == HERE and output.name.startswith('figures-work-') and not output.exists(),
            'Use a fresh figures-work-* sibling directory; no overwrite or preserved-tree output')
    for input_path in (args.analysis, args.independent, args.evidence):
        resolved = input_path.resolve(strict=True)
        require(output != resolved and resolved not in output.parents
                and output not in resolved.parents, 'Output overlaps an input tree')
    data = prepare(args.analysis.resolve(strict=True), args.independent.resolve(strict=True),
                   args.evidence.resolve(strict=True))
    output.mkdir(exist_ok=False)
    with (output / 'chart_data.json').open('x', encoding='utf-8') as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write('\n')
    render(data, output)
    print(json.dumps({'status': 'rendered', 'points': len(data['points']), 'output': str(output)}))


if __name__ == '__main__':
    main()
