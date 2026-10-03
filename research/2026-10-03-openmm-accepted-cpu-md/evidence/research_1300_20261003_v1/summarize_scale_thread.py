"""All observed scale/thread outcomes, including the rejected default schedule."""
import hashlib
import json
from pathlib import Path
import statistics

import numpy as np

HERE = Path(__file__).resolve().parent
result = {'configurations':[], 'observed_runs':[],
          'scope':'Three correlated shared MD frames and one CPU host; no chemical diversity or independent physical replications. Paired block range is not a confidence interval.',
          'default_four_thread_rejection':'scale-k2-t4-b2-baseline-v1 is preserved and ineligible; default-four-thread campaign was halted. New deterministic scheduling is a separate implementation experiment.'}
for schedule,threads,prefix in [('default',1,'scale'),('default',4,'scale'),('deterministic',4,'deterministic')]:
    for k in [2,4,8]:
        configuration = {'schedule':schedule,'threads':threads,'electrodes':300*k*k,'particles':966*k*k,'pairs':[]}
        for block in range(3):
            paths = {m:HERE/f'{prefix}-k{k}-t{threads}-b{block}-{m}-v1-capture/files' for m in ['baseline','all-zero']}
            runs = {}
            for method,directory in paths.items():
                if not (directory/'summary.json').exists():
                    continue
                raw = (directory/'summary.json').read_bytes()
                s = json.loads(raw)
                runs[method] = s
                result['observed_runs'].append({'schedule':schedule,'threads':threads,'k':k,'block':block,'method':method,
                    'stage':directory.parent.name.removesuffix('-capture'),'summary_sha256':hashlib.sha256(raw).hexdigest(),
                    'complete_and_accepted':s['complete_and_accepted'],'seconds':s['sequence_seconds'],
                    'max_native_rms':max(r.get('native_rms',0) for r in s['rows'])})
            if len(runs) != 2:
                configuration['pairs'].append({'block':block,'eligible':False,'reason':'at least one unexecuted method; do not infer a successful pair'})
                continue
            good = all(s['complete_and_accepted'] for s in runs.values())
            pair = {'block':block,'eligible':good,'baseline_seconds':runs['baseline']['sequence_seconds'],
                    'all_zero_seconds':runs['all-zero']['sequence_seconds']}
            if good:
                a,b = runs['baseline'],runs['all-zero']
                assert [r['positions_sha256'] for r in a['rows']] == [r['positions_sha256'] for r in b['rows']]
                pair['speedup'] = a['sequence_seconds']/b['sequence_seconds']
                pair['time_saved_fraction'] = 1-b['sequence_seconds']/a['sequence_seconds']
                for key in ['q_sha256','native_gradient_sha256']:
                    pair[key+'_all_equal'] = [r[key] for r in a['rows']] == [r[key] for r in b['rows']]
                pair['full_trace_equal'] = (paths['baseline']/'stderr.txt').read_bytes() == (paths['all-zero']/'stderr.txt').read_bytes()
                errors = []
                for step in [0,500,1000]:
                    with np.load(paths['baseline']/f'endpoint-{step:04d}.npz') as aa, np.load(paths['all-zero']/f'endpoint-{step:04d}.npz') as bb:
                        errors.append(float(np.max(np.abs(aa['q']-bb['q']))))
                pair['max_charge_difference_e'] = max(errors)
            configuration['pairs'].append(pair)
        eligible = len(configuration['pairs'])==3 and all(p['eligible'] for p in configuration['pairs'])
        configuration['all_three_pairs_eligible'] = eligible
        if eligible:
            configuration['paired_speedup_range'] = [min(p['speedup'] for p in configuration['pairs']),max(p['speedup'] for p in configuration['pairs'])]
            configuration['median_speedup'] = statistics.median(p['speedup'] for p in configuration['pairs'])
            configuration['all_pair_q_and_gradients_bitwise_equal'] = all(p['q_sha256_all_equal'] and p['native_gradient_sha256_all_equal'] for p in configuration['pairs'])
        if any((HERE/f'{prefix}-k{k}-t{threads}-b{b}-baseline-v1-capture').exists() for b in range(3)):
            result['configurations'].append(configuration)
target = HERE/'scale_thread_comparison_v1.json'
with target.open('x') as f:
    json.dump(result,f,indent=2)
print(json.dumps(result['configurations'],indent=2))
