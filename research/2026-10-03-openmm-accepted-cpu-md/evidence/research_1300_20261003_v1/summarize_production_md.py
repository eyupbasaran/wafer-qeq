"""Summarize all registered no-trace timing pairs without selecting successes."""
import hashlib
import json
from pathlib import Path
import statistics
import numpy as np

HERE = Path(__file__).resolve().parent
rows = []
for trial in range(3):
    pair = {}
    for method in ['baseline','all-zero']:
        directory = HERE/f'production-md-b{trial}-{method}-v2-capture/files'
        path = directory/'summary.json'
        if not path.is_file():
            raise SystemExit(f'Incomplete registered campaign: missing{path}. No summary produced.')
        result = json.loads(path.read_text())
        assert result['trial'] == trial and result['variant'] == method
        pair[method] = {'summary':result,'directory':directory,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    a,b = pair['baseline']['summary'],pair['all-zero']['summary']
    passed = a['completed_and_endpoint_accepted'] and b['completed_and_endpoint_accepted']
    hashes = ['positions_sha256','velocities_sha256','q_sha256','native_gradient_sha256','forces_sha256']
    matched = {key:all(x[key]==y[key] for x,y in zip(a['rows'],b['rows'])) for key in hashes}
    energies_equal = all(x[key]==y[key] for x,y in zip(a['rows'],b['rows']) for key in ['potential_kj_mol','kinetic_kj_mol'])
    arrays = {}
    for step in [0,48]:
        with np.load(pair['baseline']['directory']/f'endpoint-{step:02d}.npz') as x, np.load(pair['all-zero']['directory']/f'endpoint-{step:02d}.npz') as y:
            arrays[str(step)] = {key:x[key].tobytes()==y[key].tobytes() for key in ['electrode_q','native_gradient','system_indices']}
    row = {'trial':trial,'seed':a['seed'],'complete_and_endpoint_accepted':passed,
        'baseline_seconds':a['continuous_48_step_seconds'],'optimized_seconds':b['continuous_48_step_seconds'],
        'speedup':a['continuous_48_step_seconds']/b['continuous_48_step_seconds'] if passed else None,
        'time_saved_fraction':1-b['continuous_48_step_seconds']/a['continuous_48_step_seconds'] if passed else None,
        'initial_and_final_hashes_equal':matched,'retained_energies_equal':energies_equal,'retained_arrays_bitwise_equal':arrays,
        'summary_sha256':{method:pair[method]['sha256'] for method in pair},
        'max_endpoint_native_rms':max(r['native_rms'] for result in [a,b] for r in result['rows']),
        'max_scaled_neutrality':max(r['scaled_neutrality'] for result in [a,b] for r in result['rows']),
        'max_electrode_displacement_nm':max(r['max_electrode_displacement_nm'] for result in [a,b] for r in result['rows'])}
    rows.append(row)

eligible = all(row['complete_and_endpoint_accepted'] for row in rows)
same = all(all(row['initial_and_final_hashes_equal'].values()) and row['retained_energies_equal'] and
           all(all(arrays.values()) for arrays in row['retained_arrays_bitwise_equal'].values()) for row in rows)
out = {'protocol':'production_md_protocol_v1.json + production_md_protocol_v2.json','pairs':rows,
    'all_registered_pairs_accepted':eligible,'all_retained_endpoint_states_bitwise_equal':same,
    'scope':'Three matched48fs continuous MD segments, distinct whole-system thermal/thermostat seeds, moving model electrodes/SPCE, CPU1/PME1, one host. Not equilibrium sampling or independent chemistry/hardware replication.',
    'timing_boundary':'Continuous integrator.step(48) through immediate getCharges return; no hot-path tracing or intermediate Python/native readback. Initial solve, setup, endpoint observations and serialization excluded.',
    'readback_boundary':'Independent native gradients retained only at initial and final states. Internal unchanged full-model true-residual gate retained throughout; no externally observed every-step acceptance claim for this campaign.',
    'retained_failure':'production-md-b0-baseline-v1 SIGSEGV is separate retained negative evidence, not counted as a timing. v2 prospectively fixes mixed CPU-library loading without changing solver or model.'}
if eligible:
    speedups = [r['speedup'] for r in rows]
    out['paired_speedup_range'] = [min(speedups),max(speedups)]
    out['median_paired_speedup'] = statistics.median(speedups)
    out['median_baseline_seconds'] = statistics.median(r['baseline_seconds'] for r in rows)
    out['median_optimized_seconds'] = statistics.median(r['optimized_seconds'] for r in rows)
with (HERE/'production_md_comparison_v2.json').open('x') as f:
    json.dump(out,f,indent=2)
print(json.dumps(out,indent=2))
