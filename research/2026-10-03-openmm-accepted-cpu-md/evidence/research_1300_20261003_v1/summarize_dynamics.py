"""Derive the pre-registered shared-frame comparison; no new simulation."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
stages = [
    'dynamics-official-pcg-k8-v1',
    'dynamics-official-cg-k8-v1',
    'dynamics-repaired-k8-v1',
]
out = {'protocol': 'dynamics_replay_protocol.json', 'methods': []}
expected_steps = [0, 100, 250, 500, 750, 1000]
frame_hashes = None
for stage in stages:
    path = HERE / (stage+'-capture') / 'files' / 'summary.json'
    record = json.loads(path.read_text())
    rows = record['rows']
    complete = len(rows) == 6 and all(r.get('returned', False) for r in rows)
    accepted = sum(r.get('native_pass', False) for r in rows)
    valid = [r for r in rows if r.get('returned', False)]
    if complete:
        assert [r['step'] for r in rows] == expected_steps
        hashes = [r['input_frame_sha256'] for r in rows]
        if frame_hashes is None:
            frame_hashes = hashes
        else:
            assert frame_hashes == hashes
    out['methods'].append({
        'stage': stage, 'variant': record['variant'],
        'summary_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'frames_returned': len(valid), 'frames_native_accepted': accepted,
        'complete_six_frame_sequence': complete,
        'native_rms_over_tau': [r['native_rms_over_tau'] for r in valid],
        'solve_seconds': [r['solve_seconds'] for r in valid],
        'solve_sequence_seconds': math.fsum(r['solve_seconds'] for r in valid),
        'max_charge_error_e': max((r['max_charge_error'] for r in valid), default=None),
        'max_force_error_kj_mol_nm': max((r['max_force_error'] for r in valid), default=None),
        'max_scaled_neutrality': max((r['scaled_neutrality'] for r in valid), default=None),
        'max_matrix_oracle_rms': max((r['matrix_oracle_rms'] for r in valid), default=None),
        'eligible_as_an_accepted_solution_timing': complete and accepted == 6,
    })
out['input_frame_sha256'] = frame_hashes
out['timing_boundary'] = ('setPositions plus getCharges, excluding context construction, '
    'independent official observer for the unmodified methods, and Reference readback. '
    'The candidate includes its own gate and diagnostic endpoint trace. '
    'This is not a fair accepted-to-accepted speedup measurement: failed endpoints are ineligible, '
    'and diagnostic overhead differs between official and candidate methods.')
out['nonclaims'] = ['One short non-equilibrated trajectory; six correlated frames',
    'Periodic replicas are not independent samples', 'No full supercell MD',
    'Small force/charge deviations do not establish a macroscopic physical effect',
    'No candidate tuning on these prospectively selected frames']
target = HERE / 'dynamics_comparison_v1.json'
with target.open('x', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print(json.dumps(out, indent=2))
