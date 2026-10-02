"""Exact zero-output certificate and noncertifying controls; no new science."""
import datetime as dt
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('contracts', W / 'openmm_warm_pair_artifact_20261002_v1/contracts.py')
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    cases = []
    for seed in pro['seeds']:
        geometry_path = W / pro['geometry_source'] / ('geometry-' + str(seed) + '.json')
        geometry = json.loads(geometry_path.read_text(encoding='utf-8'))
        for group in pro['groups']:
            stem = 's' + str(seed) + '-' + group['name']
            receipt = json.loads((R / (stem + '.json')).read_text(encoding='utf-8'))
            raw = R / (stem + '.stdout')
            assert receipt['returncode'] == 0 and sha(raw) == receipt['stdout']['sha256']
            lines = raw.read_text(encoding='utf-8').splitlines()
            assert len(lines) == 1
            record = json.loads(lines[0])
            q = record['charges_e']
            assert len(q) == pro['N'] == 20000 and all(math.isfinite(x) for x in q)
            assert record['seed'] == seed and record['group'] == group['name']
            assert record['target_high'] == -record['target_low'] == group['half_potential_kj_mol_e']
            assert record['tolerance'] == 1e-4 and record['version'] == '8.6.1' and record['platform'] == 'Reference'
            assert record['step_count'] == 0 and record['charge_solver_calls'] == 1
            assert record['geometry_sha256'] == sha(geometry_path)
            assert record['position_words_sha256'] == geometry['position_words_sha256']
            targets = [record['target_low']] * 10000 + [record['target_high']] * 10000
            witness = C.zero_charge_witness(q, targets, pro['tolerance_kj_mol_e'])
            zeros = sum(x == 0 for x in q)
            exact_ratio2 = (Fraction(record['target_high']) / Fraction(record['tolerance']))**2
            expected_violation = zeros == 20000 and exact_ratio2 > 1
            assert (witness['verdict'] == 'proven_violation') == expected_violation
            expected_zero = group['name'] == 'pcg-small'
            cases.append({'seed': seed, 'group': group['name'], 'all_zero': zeros == 20000,
                          'zero_words': zeros, 'witness': witness, 'prediction_matched': (zeros == 20000) == expected_zero,
                          'exact_zero_state_rms_over_tolerance_squared': str(exact_ratio2),
                          'max_abs_charge_e': max(abs(x) for x in q),
                          'charge_words_sha256': hashlib.sha256(struct.pack('<20000d', *q)).hexdigest(),
                          'raw_sha256': sha(raw), 'receipt_sha256': sha(R / (stem + '.json')),
                          'geometry_sha256': sha(geometry_path)})
    small = [c for c in cases if c['group'] == 'pcg-small']
    controls = [c for c in cases if c['group'] != 'pcg-small']
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'endpoints': 9, 'contexts': 9,
              'integration_steps': 0, 'cases': cases,
              'small_pcg_exact_violations': sum(c['witness']['verdict'] == 'proven_violation' for c in small),
              'nonzero_controls': sum(not c['all_zero'] for c in controls),
              'all_nine_predictions_matched': all(c['prediction_matched'] for c in cases),
              'geometry_status': pro['geometry_status'],
              'limits': 'Post-negative mechanistic cold-start test on exposed synthetic geometries. Zero witness certifies the documented residual violation under the frozen zero-fixed-charge/field conditions, not acceptance of nonzero controls. No native readback, MD, realistic chemistry or 1 V retained-history generalization. This cohort is separate from both 504 native endpoints and the prior 15 disordered endpoints.'}
    with (R / 'RESULTS.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
