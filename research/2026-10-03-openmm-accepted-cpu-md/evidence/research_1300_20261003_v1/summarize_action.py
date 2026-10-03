"""Numerical cancellation measured on the unchanged solver's own directions."""
import hashlib
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
case = HERE/'action-probe-k8-v1-capture/files'
official = HERE/'official-water-k8-v2-capture/files'
events = json.loads((case/'events.json').read_text())['events']
rows = []
for event in events:
    if not event.get('action_probe'):
        continue
    raw = np.fromfile(case/event['file'], dtype='<f4').astype(np.float64).reshape(4,19200)
    p, affine, scaled, homogeneous = raw
    project = lambda v: v-np.mean(v, dtype=np.float64)
    denominator = np.linalg.norm(project(homogeneous))
    a = float(np.linalg.norm(project(affine-homogeneous))/denominator)
    s = float(np.linalg.norm(project(scaled-homogeneous))/denominator)
    rows.append(dict(event, recomputed_relative_affine_discrepancy=a,
                     recomputed_relative_scaled_discrepancy=s,
                     discrepancy_reduction_factor=a/s,
                     input_sha256=hashlib.sha256((case/event['file']).read_bytes()).hexdigest()))
preserved = []
for point in range(4):
    # Compare the diagnostic-path endpoint to the pre-existing unmodified wheel result.
    q = np.load(case/f'point-{point}.npz')['q']
    reference = np.load(official/f'point-{point}.npz')['q']
    preserved.append(bool(np.array_equal(q, reference)))
out = {'rows':rows, 'q_words_match_official_at_four_points':preserved,
       'comparison':'Projected action discrepancy relative to the same CPU engine homogeneous action; not an exact-Hessian error bound.',
       'interpretation':'At the original exit directions, affine gradient subtraction differs by roughly 15-27 percent from the homogeneous action. N-amplified affine action divided by N sharply reduces that discrepancy without changing the exact linear action. This isolates an avoidable floating-point cancellation mechanism.',
       'nonclaims':['Not a new Krylov convergence theorem', 'Not an exact arithmetic Hessian oracle',
                    'A private diagnostic on one exposed static fixture; dynamic candidate evaluation is separate']}
with (HERE/'action_comparison_v1.json').open('x') as f:
    json.dump(out, f, indent=2)
print(json.dumps(out, indent=2))
