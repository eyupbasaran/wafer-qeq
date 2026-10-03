"""Compare complete consecutive-frame replays without treating frames as replicates."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
stages = ['consecutive-official-pcg-v1', 'consecutive-official-cg-v1',
          'consecutive-rescaled-v1', 'consecutive-homogeneous-v1']
comparison = {'scope': 'One correlated 25-frame consecutive-1fs MD-derived sequence; not 25 independent physical trials.',
              'methods': {}, 'source_frame_sha256': None,
              'performance_warning': 'No accepted-solution speedup may be computed against official solvers that fail the native gate. Timing boundaries differ for the external official observer and internal endpoint trace.'}
for stage in stages:
    path = HERE / (stage+'-capture/files/summary.json')
    raw = path.read_bytes()
    summary = json.loads(raw)
    assert summary['complete_25_frame_sequence']
    sha = summary['source_frames_sha256']
    assert comparison['source_frame_sha256'] in [None, sha]
    comparison['source_frame_sha256'] = sha
    rows = summary['rows']
    assert [r['frame'] for r in rows] == list(range(25))
    rms = [r['native_rms_over_tau'] for r in rows]
    comparison['methods'][summary['variant']] = {
        'evidence': str(path.relative_to(HERE)), 'sha256': hashlib.sha256(raw).hexdigest(),
        'complete_frames': len(rows), 'native_accepted': sum(r['native_pass'] for r in rows),
        'native_rms_over_tau_min': min(rms), 'native_rms_over_tau_max': max(rms),
        'sequence_solve_seconds': sum(r['solve_seconds'] for r in rows),
        'max_charge_error_e': max(r['max_charge_error_e'] for r in rows),
        'max_scaled_neutrality': max(r['scaled_neutrality'] for r in rows),
        'physical_readback_frames': [r['frame'] for r in rows if 'max_force_error_kj_mol_nm' in r],
        'max_sampled_force_error_kj_mol_nm': max(r.get('max_force_error_kj_mol_nm', 0) for r in rows),
    }
target = HERE / 'consecutive_comparison_v1.json'
with target.open('x', encoding='utf-8') as f:
    json.dump(comparison, f, indent=2)
print(json.dumps(comparison, indent=2))
