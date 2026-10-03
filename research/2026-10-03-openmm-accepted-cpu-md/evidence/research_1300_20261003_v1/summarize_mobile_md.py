"""Separate actual mobile-electrode MD result; never hide an incomplete pair."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
result = {'runs':{},'scope':'One paired48fs upstream model-electrode/SPCE MD segment, CPU1/PME1,61824particles,19200electrodes including12800mobile atoms. Not equilibrium, long-time stability or a material-specific prediction.',
          'timing_boundary':'Sum of48 integrator.step(1)-through-getCharges brackets; initial solve, setup, hashing, additional energy/force readback and serialization excluded.',
          'matrix_alternative':'OpenMM Matrix method is inapplicable when electrode particles have nonzero mass; this is still not a universal fastest-iterative-solver claim.'}
raws = {}
for method in ['baseline','all-zero']:
    directory = HERE/f'mobile-md-{method}-v1-capture/files'
    if not (directory/'summary.json').exists():
        result['runs'][method] = {'terminal_summary_present':False}
        continue
    raw = (directory/'summary.json').read_bytes()
    s = raws[method] = json.loads(raw)
    result['runs'][method] = {'terminal_summary_present':True,'summary_sha256':hashlib.sha256(raw).hexdigest(),
        'complete_and_accepted':s['completed_48_md_steps_and_native_accepted'],
        'rows':len(s['rows']),'sum_48_step_brackets_seconds':s['sum_48_step_brackets_seconds'],
        'initial_charge_solve_seconds':s['initial_charge_solve_seconds'],
        'max_native_rms':max(r.get('native_rms',0) for r in s['rows']),
        'max_scaled_neutrality':max(r.get('scaled_neutrality',0) for r in s['rows']),
        'max_electrode_displacement_nm':max(r.get('max_electrode_displacement_nm',0) for r in s['rows']),
        'build':s['build']}
good = len(raws)==2 and all(s['completed_48_md_steps_and_native_accepted'] for s in raws.values())
result['both_complete_and_native_accepted'] = good
if good:
    a,b = raws['baseline'],raws['all-zero']
    assert [r['step'] for r in a['rows']] == [r['step'] for r in b['rows']] == list(range(49))
    result['stepwise_bitwise_equal'] = {key:all(x[key]==y[key] for x,y in zip(a['rows'],b['rows']))
        for key in ['positions_sha256','velocities_sha256','q_sha256','native_gradient_sha256']}
    result['retained_forces_and_energies_bitwise_equal'] = all(
        all(x[key]==y[key] for key in ['forces_sha256','potential_kj_mol','kinetic_kj_mol'])
        for x,y in zip(a['rows'],b['rows']) if x['step'] in [0,48])
    result['paired_speedup'] = a['sum_48_step_brackets_seconds']/b['sum_48_step_brackets_seconds']
    result['paired_time_saved_fraction'] = 1-b['sum_48_step_brackets_seconds']/a['sum_48_step_brackets_seconds']
    result['moving_electrodes_observed'] = all(v['max_electrode_displacement_nm']>0 for v in result['runs'].values())
else:
    result['accepted_speedup_claim'] = False
with (HERE/'mobile_electrode_md_comparison_v1.json').open('x') as f:
    json.dump(result,f,indent=2)
print(json.dumps(result,indent=2))
