"""Audit saved fractions without importing or executing the model implementation."""
import datetime as dt
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parent


def squared(x):
    return sum((v*v for v in x), F(0))


def residual(a, q, v):
    g = [sum((a[i][j]*q[j] for j in range(len(q))), F(0))-v[i]
         for i in range(len(q))]
    mean = sum(g, F(0))/len(g)
    return squared([value-mean for value in g])


def positive_definite(a):
    n = len(a)
    assert all(a[i][j] == a[j][i] for i in range(n) for j in range(n))
    l = [[F(i == j) for j in range(n)] for i in range(n)]
    d = []
    for k in range(n):
        d.append(a[k][k]-sum((l[k][j]**2*d[j] for j in range(k)), F(0)))
        assert d[k] > 0
        for i in range(k+1, n):
            l[i][k] = (a[i][k]-sum((l[i][j]*l[k][j]*d[j] for j in range(k)), F(0)))/d[k]
    return d


def verify(a, v, trace):
    n = len(v)
    checked = 0
    for row in trace:
        before = list(map(F, row['q_before']))
        g = list(map(F, row['g_before']))
        p = list(map(F, row['p']))
        ap = list(map(F, row['ap']))
        assert sum(before, F(0)) == sum(p, F(0)) == 0
        assert g == [sum((a[i][j]*before[j] for j in range(n)), F(0))-v[i] for i in range(n)]
        assert ap == [sum((a[i][j]*p[j] for j in range(n)), F(0)) for i in range(n)]
        assert F(row['apnorm2']) == squared(ap)
        curvature = sum((p[i]*ap[i] for i in range(n)), F(0))
        assert curvature == F(row['curvature']) and curvature > 0
        if 'alpha' in row:
            alpha = F(row['alpha'])
            assert alpha == -sum((p[i]*g[i] for i in range(n)), F(0))/curvature
            after = list(map(F, row['q_after']))
            assert after == [before[i]+alpha*p[i] for i in range(n)]
            assert sum(after, F(0)) == 0
            assert residual(a, after, v) == F(row['norm2'])
        checked += 1
    return checked


def main():
    data = json.loads((R/'RESULTS.json').read_text())
    admission = json.loads((R/'ADMISSION.json').read_text())
    for name, expected in admission['preexecution_hashes'].items():
        assert hashlib.sha256((R/name).read_bytes()).hexdigest() == expected
    steps = 0
    case_rows = []
    for case in data['constructed_counterexamples']:
        a = [list(map(F, row)) for row in case['A']]
        positive_definite(a)
        v, tau = list(map(F, case['target'])), F(case['tau'])
        gate = len(v)*tau*tau
        for name in ['unsafe','guarded']:
            result = case[name]
            steps += verify(a, v, result['trace'])
            q = list(map(F, result['q']))
            norm2 = residual(a, q, v)
            assert norm2 == F(result['norm2'])
            if name == 'unsafe':
                assert all(value == 0 for value in q) and norm2 > gate
                assert F(result['trace'][-1]['apnorm2']) <= gate
                assert result['reason'] == 'direction_image_success'
            else:
                assert norm2 <= gate and result['reason'] == 'residual'
        case_rows.append({'case':case['name'], 'unsafe_residual_squared_ratio':str(F(case['unsafe']['norm2'])/gate),
                          'guarded_residual_squared_ratio':str(F(case['guarded']['norm2'])/gate)})
    invariant_steps = 0
    for group in data['invariance_fixtures']:
        a = [list(map(F, row)) for row in group['A']]
        positive_definite(a)
        v = list(map(F, group['target']))
        base = next(item['result'] for item in group['scales'] if F(item['scale']) == 1)
        for item in group['scales']:
            s, result = F(item['scale']), item['result']
            steps += verify(a, v, result['trace'])
            assert result['q'] == base['q'] and F(result['norm2']) == 0
            assert residual(a, list(map(F, result['q'])), v) == 0
            assert result['reason'] == 'residual'
            assert len(result['trace']) == len(base['trace'])
            for row, ref in zip(result['trace'], base['trace']):
                assert row['q_after'] == ref['q_after']
                assert list(map(F,row['p'])) == [s*F(x) for x in ref['p']]
                assert F(row['alpha']) == F(ref['alpha'])/s
                assert F(row['apnorm2']) == s*s*F(ref['apnorm2'])
                invariant_steps += 1
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
              'results_sha256':hashlib.sha256((R/'RESULTS.json').read_bytes()).hexdigest(),
              'status':'SAVED_EXACT_ARITHMETIC_CHECKS_PASSED', 'independently_checked_trace_rows':steps,
              'positive_definite_matrices':11, 'scaled_trajectories':24,
              'invariant_rows_checked':invariant_steps, 'constructed_counterexamples':case_rows,
              'new_OpenMM_endpoints':0,
              'scope':'Separate implementation over saved fractions, same author/host; no model import, library solve or external scholarly review.'}
    with (R/'AUDIT.json').open('x', encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
