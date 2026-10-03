"""Describe the new coupled-cell evidence without pooling correlated frames."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
result = {'protocol':'independent_cell_protocol_v1.json','base_md_electrodes':1200,
    'base_md_waters':888,'base_md_steps':1000,'replay_electrodes':19200,
    'methods':{},'limitations':['One short non-equilibrated larger-cell trajectory, not six independent samples',
    'Same chemistry as the original fixture; velocities and coupled spatial construction differ',
    'Physical errors remain small and are not consistently reduced by native-gate certification',
    'No accepted-solution speedup against unsuccessful official endpoints']}
inputs = None
for short in ['pcg','cg','rescaled','homogeneous']:
    path = HERE/('independent-cell-'+short+'-v1-capture/files/summary.json')
    raw = path.read_bytes()
    summary = json.loads(raw)
    assert summary['complete_sequence']
    rows = summary['rows']
    hashes = [r['input_frame_sha256'] for r in rows]
    assert inputs is None or hashes == inputs
    inputs = hashes
    ratios = [r['native_rms_over_tau'] for r in rows]
    result['methods'][summary['variant']] = {
        'source':str(path.relative_to(HERE)), 'source_sha256':hashlib.sha256(raw).hexdigest(),
        'complete_frames':len(rows),'native_accepted':sum(r['native_pass'] for r in rows),
        'native_rms_over_tau_range':[min(ratios),max(ratios)],
        'solve_sequence_seconds':sum(r['solve_seconds'] for r in rows),
        'max_charge_error_e':max(r['max_charge_error_e'] for r in rows),
        'max_force_error_kj_mol_nm':max(r['max_force_error_kj_mol_nm'] for r in rows),
        'max_matrix_oracle_residual':max(r['matrix_oracle_rms'] for r in rows),
        'max_scaled_neutrality':max(r['scaled_neutrality'] for r in rows),
    }
result['input_frame_sha256'] = inputs
with (HERE/'independent_cell_comparison_v1.json').open('x') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
