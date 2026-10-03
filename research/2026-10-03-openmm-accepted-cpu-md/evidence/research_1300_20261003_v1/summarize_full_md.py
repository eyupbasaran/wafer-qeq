"""Summarize the registered actual-MD pair without conflating it with replay."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
result = {
    'question': 'Actual coupled MD performance against the matched strongest accurate control',
    'runs': {},
    'scope': 'One paired 24 fs segment, 61824 particles and 19200 electrodes, CPU1/PME1. Not equilibrium or long-time dynamics, and not independent timing replications.',
    'timing_boundary': 'Sum of 24 integrator.step(1)-through-getCharges brackets, including force, constraint and integration work; excludes extraction, hashing, snapshot serialization and additional energy/force readbacks. Initial solve and setup excluded and reported separately.',
}
summaries = {}
for method in ['baseline', 'all-zero']:
    directory = HERE / ('full-md-' + method + '-v1-capture')
    capture = json.loads((directory / 'stdout.txt').read_text())
    path = directory / 'files/summary.json'
    raw = path.read_bytes()
    summary = summaries[method] = json.loads(raw)
    rows = summary['rows']
    result['runs'][method] = {
        'stage_returncode': capture['returncode'],
        'stage_reason': capture['reason'],
        'summary_sha256': hashlib.sha256(raw).hexdigest(),
        'completed_24_md_steps_and_native_accepted': summary['completed_24_md_steps_and_native_accepted'],
        'completed_positions': len(rows),
        'sum_24_step_brackets_seconds': summary['sum_24_step_brackets_seconds'],
        'initial_charge_solve_seconds': summary['initial_charge_solve_seconds'],
        'setup_seconds': summary['setup_seconds'],
        'max_native_rms': max(r.get('native_rms', 0) for r in rows),
        'max_scaled_neutrality': max(r.get('scaled_neutrality', 0) for r in rows),
        'build': summary['build'],
    }

baseline, candidate = [summaries[m] for m in ['baseline', 'all-zero']]
complete = all(s['completed_24_md_steps_and_native_accepted'] for s in summaries.values())
result['both_complete_and_native_accepted'] = complete
if complete:
    assert [r['step'] for r in baseline['rows']] == [r['step'] for r in candidate['rows']] == list(range(25))
    hashes = ['positions_sha256', 'velocities_sha256', 'q_sha256', 'native_gradient_sha256']
    result['stepwise_bitwise_equal'] = {
        key: all(a[key] == b[key] for a, b in zip(baseline['rows'], candidate['rows']))
        for key in hashes
    }
    result['snapshot_force_and_energy_equal'] = all(
        all(a[key] == b[key] for key in ['forces_sha256', 'potential_kj_mol', 'kinetic_kj_mol'])
        for a, b in zip(baseline['rows'], candidate['rows']) if a['step'] in [0, 12, 24]
    )
    base_seconds = baseline['sum_24_step_brackets_seconds']
    opt_seconds = candidate['sum_24_step_brackets_seconds']
    result['paired_speedup'] = base_seconds / opt_seconds
    result['paired_time_saved_fraction'] = 1 - opt_seconds / base_seconds
else:
    result['performance_claim_admitted'] = False
    result['failure_interpretation'] = 'Preserved incomplete or unaccepted MD; no accepted-solution speedup claim.'
with (HERE / 'full_supercell_md_comparison_v1.json').open('x') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
