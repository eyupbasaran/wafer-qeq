"""Independent exact zero-state check from all saved vectors; no solver import."""
import datetime as dt
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct

R = Path(__file__).resolve().parent
W = R.parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def main():
    admission = read(R / 'ADMISSION.json')
    pro = read(R / 'protocol.json')
    result = read(R / 'RESULTS.json')
    driver = read(R / 'zero-driver.json')
    assert driver['returncode'] == 0
    for relative, digest in admission['hashes'].items():
        assert sha(W / relative) == digest
    for suffix in ['stdout', 'stderr']:
        assert sha(R / ('zero-driver.' + suffix)) == driver[suffix]['sha256']
    cases = []
    for seed in pro['seeds']:
        for group in pro['groups']:
            stem = 's' + str(seed) + '-' + group['name']
            receipt = read(R / (stem + '.json'))
            assert receipt['returncode'] == 0
            for suffix in ['stdout', 'stderr']:
                p = R / (stem + '.' + suffix)
                assert p.stat().st_size == receipt[suffix]['bytes'] and sha(p) == receipt[suffix]['sha256']
            lines = (R / (stem + '.stdout')).read_text(encoding='utf-8').splitlines()
            assert len(lines) == 1
            v = json.loads(lines[0])
            q = v['charges_e']
            assert len(q) == 20000 and all(math.isfinite(x) for x in q)
            assert v['fixed_charges'] == v['charge_constraint_target'] == v['step_count'] == 0
            assert v['external_field'] == [0, 0, 0]
            assert v['target_low'] == -v['target_high']
            assert v['tolerance'] == 1e-4 and v['mode'] == 'cold'
            all_zero = all(Fraction(x) == 0 for x in q)
            ratio = abs(Fraction(v['target_high']) / Fraction(v['tolerance']))
            witness = all_zero and ratio > 1
            old = next(x for x in result['cases'] if x['seed'] == seed and x['group'] == group['name'])
            assert all_zero == old['all_zero']
            assert witness == (old['witness']['verdict'] == 'proven_violation')
            assert hashlib.sha256(struct.pack('<20000d', *q)).hexdigest() == old['charge_words_sha256']
            if witness:
                assert ratio == 8 and group['name'] == 'pcg-small'
            cases.append({'seed': seed, 'group': group['name'], 'all_zero': all_zero,
                          'proven_default_tolerance_violation': witness,
                          'exact_residual_over_tolerance_if_zero': str(ratio) if all_zero else None,
                          'charge_words_checked': len(q), 'raw_sha256': sha(R / (stem + '.stdout'))})
    assert sum(x['proven_default_tolerance_violation'] for x in cases) == 3
    assert sum(not x['all_zero'] for x in cases) == 6
    failed = W / pro['predecessor_failed_attempt']
    assert read(failed / 'zero-driver.json')['returncode'] == 1
    assert (failed / 's20261002-pcg-small.stdout').stat().st_size == 0
    output = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'status': 'NINE_RAW_RECORDS_AND_THREE_EXACT_ZERO_WITNESSES_VERIFIED',
              'completed_endpoints': 9, 'charge_words_checked': 180000,
              'exact_violations': 3, 'nonzero_controls_not_residual_certified': 6,
              'prior_lost_charge_calls_excluded_from_endpoints': 1,
              'new_solver_calls': 0, 'cases': cases,
              'result_sha256': sha(R / 'RESULTS.json'), 'audit_sha256': sha(Path(__file__)),
              'scope': 'Separate same-author raw-data verification with exact represented-value arithmetic, not external execution. Zero witness needs no residual readback under the declared no-fixed-charge/field contract.'}
    with (R / 'AUDIT.json').open('x', encoding='utf-8') as f:
        json.dump(output, f, indent=2)
    print(json.dumps({k: v for k, v in output.items() if k != 'cases'}))


if __name__ == '__main__':
    main()
