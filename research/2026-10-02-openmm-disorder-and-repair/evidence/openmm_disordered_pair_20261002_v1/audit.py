"""Separate saved-record audit; no OpenMM import, Context, solver or derivative call."""
import datetime as dt
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import struct

R = Path(__file__).resolve().parent
W = R.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    pro = read(R / 'protocol.json')
    admission = read(R / 'ADMISSION.json')
    frozen = read(R / 'GEOMETRIES_FROZEN.json')
    result = read(R / 'RESULTS.json')
    driver = read(R / 'disordered-driver.json')
    for path, digest in admission['hashes'].items():
        assert sha(W / path) == digest
    assert driver['returncode'] == 0
    assert sha(R / 'disordered-driver.stdout') == driver['stdout']['sha256']
    assert sha(R / 'disordered-driver.stderr') == driver['stderr']['sha256']
    assert dt.datetime.fromisoformat(driver['finished_utc']) < dt.datetime.fromisoformat(pro['stage_deadline_utc'])
    rows, pairs, comparisons = [], [], []
    for seed in pro['seeds']:
        name = 'geometry-' + str(seed) + '.json'
        assert sha(R / name) == frozen['hashes'][name]
        geometry = read(R / name)
        assert geometry['seed'] == seed
        positions = geometry['positions_nm']
        assert len(positions) == pro['N'] == 20000
        assert all(len(p) == 3 and all(math.isfinite(x) for x in p) for p in positions)
        words = b''.join(struct.pack('<ddd', *p) for p in positions)
        assert hashlib.sha256(words).hexdigest() == geometry['position_words_sha256']
        # Reconstruct the predeclared generator; this verifies saved geometry,
        # not independence of the generation procedure or the physics.
        rng = random.Random(seed)
        maximum_displacement = 0.0
        for k, position in enumerate(positions):
            plane, rest = divmod(k, 10000)
            i, j = divmod(rest, 100)
            base = [(i + .5) * .288, (j + .5) * .288, 2 + (plane - .5) * .288]
            expected = [x + rng.uniform(-.03 * .288, .03 * .288) for x in base]
            assert struct.pack('<ddd', *position) == struct.pack('<ddd', *expected)
            maximum_displacement = max(maximum_displacement, *(abs(x-y) for x, y in zip(position, base)))
        assert maximum_displacement == geometry['maximum_coordinate_displacement_nm']
        groups = {}
        for group in pro['groups']:
            stem = 's' + str(seed) + '-' + group
            receipt = read(R / (stem + '.json'))
            assert receipt['returncode'] == 0
            assert dt.datetime.fromisoformat(frozen['utc']) <= dt.datetime.fromisoformat(receipt['started_utc'])
            for kind in ['stdout', 'stderr']:
                raw = R / (stem + '.' + kind)
                assert raw.stat().st_size == receipt[kind]['bytes']
                assert sha(raw) == receipt[kind]['sha256']
            records = [json.loads(line) for line in (R / (stem + '.stdout')).read_text(encoding='utf-8').splitlines()]
            indices = [-1] if group == 'pcg-cold-control' else [-2, -1]
            assert [v['index'] for v in records] == indices
            for v in records:
                q = v['charges_e']
                assert len(q) == 20000 and all(math.isfinite(x) for x in q)
                assert v['seed'] == seed and v['group'] == group and v['N'] == 20000
                assert v['platform'] == 'Reference' and v['version'] == '8.6.1'
                assert v['step_count'] == 0 and v['tolerance'] == 1e-4
                assert v['geometry_file_sha256'] == sha(R / name)
                assert v['position_words_sha256'] == geometry['position_words_sha256']
                rows.append({'seed': seed, 'group': group, 'index': v['index'],
                             'charge_word_sha256': hashlib.sha256(struct.pack('<20000d', *q)).hexdigest()})
            groups[group] = records
        existing = next(v for v in result['cases'] if v['seed'] == seed)
        for group in ['pcg-warm', 'cg-warm']:
            a, b = groups[group]
            changed = sum(struct.pack('<d', x) != struct.pack('<d', y) for x, y in zip(a['charges_e'], b['charges_e']))
            dl = Fraction(b['target_low']) - Fraction(a['target_low'])
            dh = Fraction(b['target_high']) - Fraction(a['target_high'])
            target_variance = (dh - dl)**2 / 4
            radius_squared = 4 * Fraction(1e-4)**2
            contradiction = changed == 0 and target_variance > radius_squared
            assert not contradiction and changed > 0
            assert existing['findings'][group]['word_identical'] is False
            assert existing['findings'][group]['witness']['verdict'] == 'not_applicable_different_charges'
            pairs.append({'seed': seed, 'group': group, 'changed_charge_words': changed,
                          'same_vector_contradiction': contradiction,
                          'target_variance_over_two_tolerance_radius_squared': str(target_variance / radius_squared)})
        for label, a, b in [
            ('first_point', groups['pcg-warm'][0], groups['cg-warm'][0]),
            ('second_cold', groups['pcg-cold-control'][0], groups['cg-warm'][1])]:
            differences = [abs(Fraction(x)-Fraction(y)) / max(Fraction(1), abs(Fraction(x)), abs(Fraction(y)))
                           for x, y in zip(a['charges_e'], b['charges_e'])]
            exact_max = max(differences)
            passed = exact_max <= Fraction(1e-7)
            key = 'first_point_control_scaled_difference' if label == 'first_point' else 'second_cold_control_scaled_difference'
            assert abs(float(exact_max) - existing[key]) <= 1e-21
            comparisons.append({'seed': seed, 'comparison': label, 'exact_pass': passed,
                                'max_scaled_difference': float(exact_max),
                                'exact_maximum_numerator': str(exact_max.numerator),
                                'exact_maximum_denominator': str(exact_max.denominator)})
    assert len(rows) == 15 and len(pairs) == 6 and len(comparisons) == 6
    assert sum(c['exact_pass'] for c in comparisons) == 1
    assert result['pcg_inconsistent_pairs'] == 0 and result['primary_symmetry_not_required_demonstrated'] is False
    output = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'status': 'ALL_SAVED_IDENTITIES_RECONCILED_NEGATIVE_RESULT_RETAINED',
              'endpoints': len(rows), 'contexts_recorded': 9,
              'pcg_pairs_with_contradiction': 0, 'pcg_pairs_with_changed_words': 3,
              'cg_pairs_with_changed_words': 3, 'controls_passed': 1, 'controls_failed': 5,
              'geometries_reconstructed_word_for_word': 3,
              'new_science_calls': 0, 'pairs': pairs, 'comparisons': comparisons, 'endpoints_by_identity': rows,
              'sources': {p.name: sha(p) for p in [R / 'RESULTS.json', R / 'protocol.json', Path(__file__)]},
              'limit': 'Same-author separate saved-data calculation, not external replication or residual acceptance. No native residual for these altered positions. Failed controls remain failed.'}
    with (R / 'AUDIT.json').open('x', encoding='utf-8') as f:
        json.dump(output, f, indent=2)
    print(json.dumps({k: v for k, v in output.items() if k not in ['pairs', 'comparisons', 'endpoints_by_identity']}))


if __name__ == '__main__':
    main()
