"""Matched accepted-performance summary, bitwise endpoints and solver traces."""
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
methods = ['baseline','direct-zero','all-zero']
result = {'methods':{},'blocks':[],
    'scope':'Three rotated-order same-host timing blocks of one six-frame correlated MD-derived sequence. CPU1/PME1, 19200 electrode and 61824 total particles. Not independent physical samples or cross-hardware measurements.',
    'control':'Strong reliable projected-homogeneous solver, matched CPU and PME rebuild. Both control and optimized CPU use the same non-electrode scatter memory guard.',
    'mechanism':'Skip exact zero contributions; frozen Krylov recurrence, full charged-model native acceptance, force field and measurement boundaries unchanged.',
    'timing_boundary':'setPositions through getCharges return, including native true gates and diagnostic endpoint readback; construction and endpoint serialization excluded'}
old = json.loads((HERE/'accepted-timing-b0-homogeneous-v1-capture/files/summary.json').read_text())
old_q = [r['q_sha256'] for r in old['rows']]
reference_gradients = None
reference_trace = None
reference_inputs = None
for block in range(3):
    runs = {}
    for variant in methods:
        stage = f'zero-work-b{block}-{variant}-v1'
        path = HERE/(stage+'-capture/files/summary.json')
        raw = path.read_bytes()
        summary = json.loads(raw)
        assert summary['complete_and_accepted']
        q = [r['q_sha256'] for r in summary['rows']]
        g = [r['gradient_sha256'] for r in summary['rows']]
        inputs = [r['input_sha256'] for r in summary['rows']]
        trace = (path.parent/'stderr.txt').read_bytes()
        if reference_gradients is None:
            reference_gradients, reference_trace, reference_inputs = g, trace, inputs
        assert inputs == reference_inputs
        runs[variant] = {'stage':stage,'summary_sha256':hashlib.sha256(raw).hexdigest(),
            'seconds':summary['solve_sequence_seconds'],
            'q_bitwise_matches_original_strong_control':q == old_q,
            'gradient_bitwise_matches_matched_baseline':g == reference_gradients,
            'full_trace_matches_matched_baseline':trace == reference_trace,
            'max_native_rms':max(r['native_rms'] for r in summary['rows'])}
    for variant in methods[1:]:
        runs[variant]['time_saved_fraction_vs_matched_baseline'] = 1-runs[variant]['seconds']/runs['baseline']['seconds']
        runs[variant]['speedup_vs_matched_baseline'] = runs['baseline']['seconds']/runs[variant]['seconds']
    result['blocks'].append({'block':block,'runs':runs})
for variant in methods:
    rows = [b['runs'][variant] for b in result['blocks']]
    times = [r['seconds'] for r in rows]
    result['methods'][variant] = {'seconds':times,'median_seconds':statistics.median(times),
        'all_18_endpoints_accepted':True,
        'all_q_words_match_original_strong_control':all(r['q_bitwise_matches_original_strong_control'] for r in rows),
        'all_gradients_match_matched_baseline':all(r['gradient_bitwise_matches_matched_baseline'] for r in rows),
        'all_traces_match_matched_baseline':all(r['full_trace_matches_matched_baseline'] for r in rows)}
    if variant != 'baseline':
        result['methods'][variant]['paired_speedups'] = [r['speedup_vs_matched_baseline'] for r in rows]
        result['methods'][variant]['paired_time_saved_fractions'] = [r['time_saved_fraction_vs_matched_baseline'] for r in rows]
with (HERE/'zero_work_comparison_v1.json').open('x') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result['methods'], indent=2))
