"""Accepted-to-accepted comparison; whole sequences are the timing units."""
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
protocol = json.loads((HERE/'accepted_timing_protocol_v1.json').read_text())
label = {'projected-affine':'affine', 'projected-homogeneous':'homogeneous', 'rescaled-projected':'rescaled'}
sequences = []
for block, order in enumerate(protocol['blocks']):
    for variant in order:
        stage = f'accepted-timing-b{block}-{label[variant]}-v1'
        folder = HERE/(stage+'-capture')/'files'
        summary = json.loads((folder/'summary.json').read_text())
        assert summary['variant'] == variant
        assert summary['plugin_sha256'] == protocol['methods'][variant]['plugin_sha256']
        events = [json.loads(line) for line in (folder/'stderr.txt').read_text().splitlines() if line.startswith('{')]
        gates, traces = [], []
        for event in events:
            if event.get('gate'):
                gates.append(event)
            if event.get('native_trace'):
                last = event['iteration']
                if event['reason'] == 'initial_residual':
                    calls = 2  # initial gradient and endpoint readback
                    updates = 0
                elif event['reason'] == 'true_residual':
                    assert gates and gates[-1]['accepted']
                    updates = last+1
                    calls = 2 + updates + last//32 + len(gates) + 1
                else:
                    calls, updates = None, None
                traces.append({'last_iteration_index':last, 'updates':updates,
                    'native_derivative_evaluations':calls, 'true_gate_evaluations':len(gates),
                    'failed_true_gates':sum(not g['accepted'] for g in gates),
                    'endpoint_reason':event['reason'], 'q_preserved':event['charge_words_preserved']})
                gates = []
        assert len(traces) == len(summary['rows'])
        accepted = summary['complete_and_accepted']
        assert accepted == (len(summary['rows']) == 6 and all(r.get('native_pass',False) for r in summary['rows']))
        sequences.append({'stage':stage, 'block':block, 'variant':variant,
            'all_six_native_accepted':accepted,
            'solve_sequence_seconds':summary['solve_sequence_seconds'],
            'context_construction_seconds':summary['context_construction_seconds'],
            'native_derivative_evaluations':sum(t['native_derivative_evaluations'] for t in traces) if accepted else None,
            'updates':sum(t['updates'] for t in traces) if accepted else None,
            'max_native_rms':max(r['native_rms'] for r in summary['rows'] if r.get('returned',False)),
            'q_sha256':[r.get('q_sha256') for r in summary['rows']],
            'traces':traces,
            'summary_sha256':hashlib.sha256((folder/'summary.json').read_bytes()).hexdigest()})
methods = {}
for variant in label:
    records = [s for s in sequences if s['variant'] == variant]
    times = [r['solve_sequence_seconds'] for r in records]
    methods[variant] = {'all_three_sequences_native_accepted':all(r['all_six_native_accepted'] for r in records),
        'seconds':times, 'median_seconds':statistics.median(times), 'range_seconds':[min(times),max(times)],
        'native_derivative_evaluations':[r['native_derivative_evaluations'] for r in records],
        'updates':[r['updates'] for r in records]}
comparisons = []
for control in ['projected-affine','projected-homogeneous']:
    eligible = methods[control]['all_three_sequences_native_accepted'] and methods['rescaled-projected']['all_three_sequences_native_accepted']
    pairs = []
    for block in range(3):
        a = next(s for s in sequences if s['block'] == block and s['variant'] == control)
        b = next(s for s in sequences if s['block'] == block and s['variant'] == 'rescaled-projected')
        pairs.append({'block':block, 'time_saved_fraction':1-b['solve_sequence_seconds']/a['solve_sequence_seconds'] if eligible else None,
                      'derivative_calls_saved_fraction':1-b['native_derivative_evaluations']/a['native_derivative_evaluations'] if eligible else None})
    comparisons.append({'control':control, 'candidate':'rescaled-projected', 'eligible':eligible, 'paired_blocks':pairs})
out = {'methods':methods, 'comparisons':comparisons, 'sequences':sequences,
       'scope':'Three rotated-order repetitions of one six-frame correlated physical sequence, on one CPU/PME thread and one host. All source variants share tracing and scalar-precision/gate contracts. Not independent configurations or robust cross-hardware speedup.',
       'derivative_call_formula':'Initial + zero-charge + (last index + 1) actions + floor(last index/32) refreshes + explicit true gates + diagnostic endpoint. Derived from pinned source; initial-residual return has 2 calls.',
       'no_failed_official_baseline_used_for_speedup':True}
with (HERE/'accepted_timing_comparison_v1.json').open('x') as f:
    json.dump(out, f, indent=2)
print(json.dumps({'methods':methods,'comparisons':comparisons}, indent=2))
