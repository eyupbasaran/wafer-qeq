"""Classify all stronger controls against the same outer native-gradient gate."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'tight_control_protocol_v1.json').read_text())
rows = []
for cfg in spec['controls']:
    stage = 'tight-control-'+cfg['name']+'-v1'
    directory = HERE/(stage+'-capture')
    assert (directory/'retrieval.json').is_file(),f'Campaign incomplete: {stage}'
    terminal = json.loads((directory/'stdout.txt').read_text())
    path = directory/'files/summary.json'
    summary = json.loads(path.read_text()) if path.is_file() else None
    observed = summary['rows'] if summary else [json.loads(x) for x in (directory/'files/rows.jsonl').read_text().splitlines()] if (directory/'files/rows.jsonl').is_file() else []
    for row in observed:
        if not row['returned']:
            continue
        with np.load(directory/'files'/f"native-{row['frame']:04d}.npz") as f:
            g = f['native_gradient'].astype(np.float64)
        assert len(g)==19200
        mean = math.fsum(g)/len(g)
        rms = math.sqrt(math.fsum((v-mean)**2 for v in g)/len(g))
        assert math.isclose(rms,row['native_rms'],rel_tol=1e-15,abs_tol=1e-18)
        assert (rms<=float(np.float32(1e-4)))==row['accepted']
    eligible = bool(summary and summary['all_returned_and_accepted'])
    rows.append({'name':cfg['name'],'internal_tau':cfg['internal_tau'],'stage_returncode':terminal['returncode'],
        'terminal_reason':terminal['reason'],'registered_frames':len(spec['frames']),
        'returned_frames':sum(r['returned'] for r in observed),'accepted_frames':sum(r['accepted'] for r in observed),
        'all_registered_frames_accepted':eligible,
        'native_rms_by_returned_frame':{str(r['frame']):r['native_rms'] for r in observed if r['returned']},
        'sum_solve_seconds':summary.get('sum_solve_seconds') if eligible else None,
        'sum_solve_plus_acceptance_seconds':summary.get('sum_solve_plus_acceptance_seconds') if eligible else None,
        'summary_sha256':hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
        'partial_rows':observed if not summary else None})
eligible = [r for r in rows if r['all_registered_frames_accepted']]
out = {'registered_protocol':'tight_control_protocol_v1.json','outer_tau_float32':float(np.float32(1e-4)),
       'results':rows,'complete_predeclared_screen':True,
       'fastest_accepted_configuration_in_this_single_screen':min(eligible,key=lambda r:r['sum_solve_plus_acceptance_seconds'])['name'] if eligible else None,
       'scope':spec['screen_scope'],'does_not_establish':'Replicated strongest-control speedup, full MD intermediate acceptance, or unattainability for timed-out configurations.'}
with (HERE/'tight_control_comparison_v1.json').open('x') as f:
    json.dump(out,f,indent=2)
print(json.dumps(out,indent=2))
