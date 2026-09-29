"""JSON-only comparison after both complete sequences pass independent audits."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'warm_start_v1'
BASE_AUDIT = 'f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee'
BASE_OUTER = '91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c'
STEPS = list(range(997, 1017))


def need(value, message):
    if not value:
        raise ValueError(message)


def read(path, pin, sources):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular JSON input')
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == pin, 'JSON identity: ' + str(path))
    sources[path.resolve().as_posix()] = pin
    return json.loads(raw)


def qualified(audit, outer):
    need(audit['status'].startswith('PASS_INDEPENDENT_') and audit['scientific_gate_pass'] is True,
         'Independent scientific pass')
    need(outer['passed'] is True and outer['known_terminated'] is True and
         outer['processes'] == 1 and outer['returncode'] == 0 and outer['failure'] is None,
         'Clean audit termination')
    need([f['step'] for f in audit['frames']] == STEPS and
         all(f['dependent_sequence_valid'] is True for f in audit['frames']), 'All twenty qualified frames')


def frame_rows(audit, candidate_root, sources):
    rows = []
    for frame in audit['frames']:
        path = candidate_root / f"frame-{frame['step']}" / 'result.json'
        pin = audit['inputs'][path.resolve().as_posix()]['sha256']
        candidate = read(path, pin, sources)
        need(candidate['counts'] == frame['counts'], 'Same audited core counters')
        trace = frame['trace']
        cps = candidate['checkpoints']
        first = next((cp['step'] for cp in cps if 'RECURSIVE_CANDIDATE' in cp['reasons']), None)
        c = frame['counts']
        rows.append(dict(step=frame['step'], updates=trace['updates'],
            checkpoint_h=trace['checkpoints'], total_h=c.get('H32_krylov', 0) + c['H32_checkpoint'],
            scalar_reductions=c['global_scalar_reductions_fp32'], restarts=trace['restarts'],
            first_recursive_candidate=first,
            updates_after_first_candidate=None if first is None else trace['updates'] - first,
            initial_eta_true=trace['checkpoint_quality'][0]['eta_true'],
            initial_eta_online=cps[0]['eta_online'],
            initial_accepted=trace['initial_checkpoint_accepted'],
            endpoint=trace['endpoint_quality'], counts=c))
    return rows


def group(rows):
    counts = Counter()
    for row in rows:
        counts.update(row['counts'])
    endpoint = [r['endpoint'] for r in rows]
    return dict(frames=len(rows), updates=sum(r['updates'] for r in rows),
        checkpoint_h=sum(r['checkpoint_h'] for r in rows), total_h=sum(r['total_h'] for r in rows),
        scalar_reductions=sum(r['scalar_reductions'] for r in rows),
        restarts=sum(r['restarts'] for r in rows), median_updates=statistics.median(r['updates'] for r in rows),
        min_updates=min(r['updates'] for r in rows), max_updates=max(r['updates'] for r in rows),
        min_total_h=min(r['total_h'] for r in rows), max_total_h=max(r['total_h'] for r in rows),
        immediate_acceptances=sum(r['initial_accepted'] for r in rows),
        initial_eta_true_min=min(r['initial_eta_true'] for r in rows),
        initial_eta_true_max=max(r['initial_eta_true'] for r in rows),
        max_eta_true=max(e['eta_true'] for e in endpoint),
        max_charge_error=max(e['max_charge_error'] for e in endpoint),
        max_scaled_neutrality=max(e['xi_true'] for e in endpoint),
        max_absolute_charge_sum=max(abs(e['charge_sum']) for e in endpoint),
        old_absolute_neutrality_passes=sum(e['old_absolute_neutrality_pass'] for e in endpoint),
        core_counts=dict(counts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--audit', type=Path, required=True)
    ap.add_argument('--audit-sha256', required=True)
    ap.add_argument('--outer', type=Path, required=True)
    ap.add_argument('--outer-sha256', required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    sources = {}
    baseline = read(BASE/'review/evidence-v1/result.json', BASE_AUDIT, sources)
    baseline_outer = read(BASE/'review/launch-v1/result.json', BASE_OUTER, sources)
    current = read(args.audit, args.audit_sha256, sources)
    current_outer = read(args.outer, args.outer_sha256, sources)
    qualified(baseline, baseline_outer)
    qualified(current, current_outer)
    need(baseline['preparation_result_sha256'] == current['preparation_result_sha256'], 'Same represented inputs/references')
    for directory in (args.audit.parent, args.outer.parent, BASE/'review/evidence-v1'):
        need(not (directory/'final_resource_failure.json').exists(), 'No final resource failure')
    old = frame_rows(baseline, BASE/'candidate/evidence-v1', sources)
    new = frame_rows(current, HERE/'candidate/evidence-v1', sources)
    comparisons = {}
    for name, select in [('all', lambda r: True), ('bootstrap', lambda r: r['step'] <= 1000),
                         ('evaluation', lambda r: r['step'] >= 1001)]:
        a = group([r for r in old if select(r)])
        b = group([r for r in new if select(r)])
        for observed, audit in ((a, baseline), (b, current)):
            need(observed['core_counts'] == audit['groups'][name]['all_attempted_counts'], 'Recomputed aggregate core ledger')
        delta = {key: b[key] - a[key] for key in ('updates', 'checkpoint_h', 'total_h', 'scalar_reductions', 'restarts')}
        percent = {key: 100 * (a[key] - b[key]) / a[key] for key in ('updates', 'total_h', 'scalar_reductions')}
        comparisons[name] = dict(previous_charge=a, linear_charge=b, delta_new_minus_previous=delta,
            percent_reduction=percent)
    result = dict(status='PASS_JSON_COMPARISON_OF_QUALIFIED_SEQUENCES', comparisons=comparisons,
        previous_rows=old, linear_rows=new, sources=sources,
        predictor_history_costs='Separate audited candidate ledger; not included in core counters or H/reduction percentages.',
        limits=['Single source-prescribed MD development window.', 'No device timing or coupled MD accuracy result.',
                'Standard linear charge predictor; competent dual-history and matched cold controls remain outstanding.'])
    for path, pin in sources.items():
        need(hashlib.sha256(Path(path).read_bytes()).hexdigest() == pin, 'JSON postcheck')
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps(dict(status=result['status'], evaluation=comparisons['evaluation']), indent=2))


if __name__ == '__main__':
    main()
