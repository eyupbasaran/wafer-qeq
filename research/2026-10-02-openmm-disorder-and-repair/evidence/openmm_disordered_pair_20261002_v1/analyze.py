"""Exact same-vector witnesses on frozen geometry plus noncertifying controls."""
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
spec = importlib.util.spec_from_file_location('witnesses', W / 'openmm_warm_pair_artifact_20261002_v1/contracts.py')
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(name):
    receipt = json.loads((R / (name + '.json')).read_text(encoding='utf-8'))
    raw = R / (name + '.stdout')
    assert receipt['returncode'] == 0 and receipt['stdout']['sha256'] == sha(raw)
    return [json.loads(line) for line in raw.read_text(encoding='utf-8').splitlines()]


def difference(a, b):
    return max(abs(x - y) / max(1.0, abs(x), abs(y)) for x, y in zip(a, b))


def main():
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    N = pro['N']
    cases = []
    endpoints = 0
    raw_sources = []
    for seed in pro['seeds']:
        groups = {}
        geometry = json.loads((R / ('geometry-' + str(seed) + '.json')).read_text(encoding='utf-8'))
        geometry_hash = sha(R / ('geometry-' + str(seed) + '.json'))
        for group in pro['groups']:
            name = 's' + str(seed) + '-' + group
            groups[group] = load(name)
            expected_indices = [-1] if group == 'pcg-cold-control' else pro['indices']
            assert [r['index'] for r in groups[group]] == expected_indices
            for record in groups[group]:
                assert record['geometry_file_sha256'] == geometry_hash
                assert record['position_words_sha256'] == geometry['position_words_sha256']
                assert record['seed'] == seed and record['group'] == group and record['N'] == N
                assert record['tolerance'] == 1e-4 and record['mesh'] == [400, 400, 128] and record['width_factor'] == 1.01
                assert record['platform'] == 'Reference' and record['version'] == '8.6.1' and record['step_count'] == 0
                assert len(record['charges_e']) == N and all(math.isfinite(x) for x in record['charges_e'])
                endpoints += 1
            raw_sources.append({'name': name, 'stdout_sha256': sha(R / (name + '.stdout')), 'receipt_sha256': sha(R / (name + '.json'))})
        findings = {}
        for group in ['pcg-warm', 'cg-warm']:
            a, b = groups[group]
            va = [a['target_low']] * (N // 2) + [a['target_high']] * (N // 2)
            vb = [b['target_low']] * (N // 2) + [b['target_high']] * (N // 2)
            finding = C.identical_charge_pair_witness(a['charges_e'], b['charges_e'], va, vb, 1e-4)
            # Independent compact reconstruction for this equal-population two-target layout.
            low = Fraction(b['target_low']) - Fraction(a['target_low'])
            high = Fraction(b['target_high']) - Fraction(a['target_high'])
            variance = ((high - low) / 2)**2
            radius = 4 * Fraction(1e-4)**2
            identical = struct.pack('<20000d', *a['charges_e']) == struct.pack('<20000d', *b['charges_e'])
            expected = 'proven_inconsistent_pair' if identical and variance > radius else 'no_contradiction_detected' if identical else 'not_applicable_different_charges'
            assert finding['verdict'] == expected
            findings[group] = {'witness': finding, 'word_identical': identical,
                               'max_abs_charge_change_e': max(abs(x-y) for x, y in zip(a['charges_e'], b['charges_e'])),
                               'exact_target_variance': str(variance), 'exact_two_tolerance_radius_squared': str(radius)}
        first = difference(groups['pcg-warm'][0]['charges_e'], groups['cg-warm'][0]['charges_e'])
        second = difference(groups['pcg-cold-control'][0]['charges_e'], groups['cg-warm'][1]['charges_e'])
        q = groups['pcg-warm'][0]['charges_e']
        spread = [max(q[i*N//2:(i+1)*N//2]) - min(q[i*N//2:(i+1)*N//2]) for i in range(2)]
        cases.append({'seed': seed, 'findings': findings, 'first_point_control_scaled_difference': first,
                      'second_cold_control_scaled_difference': second, 'controls_passed': first <= 1e-7 and second <= 1e-7,
                      'first_pcg_within_sheet_charge_range_e': spread,
                      'maximum_coordinate_displacement_nm': geometry['maximum_coordinate_displacement_nm'],
                      'geometry_file_sha256': geometry_hash})
    assert endpoints == 15
    count = sum(c['findings']['pcg-warm']['witness']['verdict'] == 'proven_inconsistent_pair' for c in cases)
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'cases': cases, 'endpoints': endpoints,
              'contexts': 9, 'pcg_inconsistent_pairs': count, 'primary_symmetry_not_required_demonstrated': count > 0,
              'all_three_pcg_predictions_matched': count == 3,
              'all_cg_negative_witness_predictions_matched': all(c['findings']['cg-warm']['witness']['verdict'] == 'not_applicable_different_charges' for c in cases),
              'all_comparison_controls_passed': all(c['controls_passed'] for c in cases),
              'integration_steps': 0, 'raw_sources': raw_sources, 'limits': pro['limits']}
    with (R / 'RESULTS.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
