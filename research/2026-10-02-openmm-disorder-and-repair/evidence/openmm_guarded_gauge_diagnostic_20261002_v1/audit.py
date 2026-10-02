"""Reconcile all native records and exactly classify every final computed gradient."""
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import struct
from fractions import Fraction

R = Path(__file__).resolve().parent
N = 32768


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_variance(words):
    ratios = [x.as_integer_ratio() for x in words]
    exponent = max(den.bit_length() - 1 for _, den in ratios)
    ints = [num << (exponent - den.bit_length() + 1) for num, den in ratios]
    s = sum(ints)
    ss = sum(x * x for x in ints)
    return Fraction(N * ss - s * s, N * N * (1 << (2 * exponent)))


def main():
    result = json.loads((R / 'RESULTS.json').read_text(encoding='utf-8'))
    driver = json.loads((R / 'diagnostic-driver.json').read_text(encoding='utf-8'))
    assert driver['returncode'] == 0 and sha(R / 'diagnostic-driver.stdout') == driver['stdout']['sha256']
    finals = []
    audited_native_calls = 0
    raw_files = []
    for case in result['cases']:
        stem = case['fixture'] + '-' + case['arm']
        names = sorted(p.stem for p in R.glob(stem + '-*.bin'))
        assert len(names) == case['readbacks']
        last = None
        for name in names:
            receipt = json.loads((R / (name + '.json')).read_text(encoding='utf-8'))
            raw = R / (name + '.stdout')
            assert receipt['returncode'] == 0 and sha(raw) == receipt['stdout']['sha256']
            records = [json.loads(line) for line in raw.read_text(encoding='utf-8').splitlines()]
            assert len(records) == 1
            record = records[0]
            payload = (R / (name + '.bin')).read_bytes()
            assert len(payload) == 44 + N * 8 and payload[:8] == b'CPRBV1\0\0'
            n, points, factor, point, low, high = struct.unpack('<IIdIdd', payload[8:44])
            assert (n, points, factor, point) == (128, 1, 1.01, 0)
            assert record['n'] == n and record['factor'] == factor and record['low'] == low and record['high'] == high
            gradient = record['gradient']
            assert len(gradient) == N and all(math.isfinite(x) for x in gradient)
            assert record['charges_bitwise_unchanged'] and record['solver_calls'] == record['integration_steps'] == 0
            audited_native_calls += 1
            raw_files.append({'name': name, 'input_sha256': sha(R / (name + '.bin')), 'stdout_sha256': sha(raw)})
            if name.endswith('-final'):
                assert last is None
                last = (gradient, payload[44:])
        assert last is not None
        detail = json.loads((R / (stem + '-RESULT.json')).read_text(encoding='utf-8'))
        assert struct.pack('<32768d', *detail['charges_e']) == last[1]
        variance = exact_variance(last[0])
        exact_pass = variance <= Fraction(float(1e-4))**2
        assert exact_pass == case['passes_native_residual']
        approximate = math.sqrt(float(variance))
        assert abs(approximate - case['native_rms']) <= 1e-14
        assert len([t for t in case['trace'] if 'alpha' in t]) == case['updates']
        assert case['reports_success'] and not case['false_success'] and case['cold_charge_gate_passed']
        assert case['first_direction_words_equal_to_prior'] and case['first_step_words_equal_to_prior']
        finals.append({'fixture': case['fixture'], 'arm': case['arm'], 'updates': case['updates'],
                       'exact_computed_gradient_pass': exact_pass,
                       'exact_variance_numerator': str(variance.numerator),
                       'exact_variance_denominator': str(variance.denominator),
                       'approximate_rms': approximate, 'old_replay_qualified': case['old_official_replay_qualified']})
    assert audited_native_calls == result['native_evaluations'] == 38
    assert len(finals) == result['true_residual_passes'] == 8
    assert sum(not f['old_replay_qualified'] for f in finals) == 2
    audit = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'status': 'ALL_RAW_IDENTITIES_AND_EXACT_FINAL_CLASSIFICATIONS_PASSED',
             'native_readbacks_checked': audited_native_calls, 'raw_gradient_components_checked': audited_native_calls * N,
             'final_vectors': 8, 'exact_passes': 8, 'false_successes': 0, 'new_solver_calls': 0,
             'cases': finals, 'raw_files': raw_files, 'audit_sha256': sha(Path(__file__)),
             'scope': 'A separately implemented same-author audit of saved bytes and exact dyadic variance; not independent-machine reproduction, formal native PME arithmetic verification or new official solver execution.'}
    with (R / 'AUDIT.json').open('x', encoding='utf-8') as f:
        json.dump(audit, f, indent=2)
    print(json.dumps({k: v for k, v in audit.items() if k not in ['cases', 'raw_files']}), flush=True)


if __name__ == '__main__':
    main()
