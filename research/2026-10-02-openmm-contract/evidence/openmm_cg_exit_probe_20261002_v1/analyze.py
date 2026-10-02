"""Post-run verification under the preregistered exit-contract protocol.

No OpenMM import. The exact q=0 witness does not depend on PME or this
independent Ewald calculation. Nonzero witnesses need both oracle gates.
"""
import datetime as dt
import hashlib
import itertools
import json
import math
from pathlib import Path
import time
import numpy as np

ROOT = Path(__file__).resolve().parent
E_CHARGE = 1.602176634e-19
AVOGADRO = 6.02214076e23
VOLT = E_CHARGE * AVOGADRO / 1000
EPSILON0 = 1e-6 * 8.8541878128e-12 / (E_CHARGE**2 * AVOGADRO)
COULOMB = 1 / (4 * math.pi * EPSILON0)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def terms(bound):
    n = np.array([v for v in itertools.product(range(-bound, bound + 1), repeat=3) if v != (0, 0, 0)], dtype=float)
    k = (2 * math.pi / 4) * n
    k2 = np.sum(k * k, axis=1)
    weight = (4 * math.pi / 64) * np.exp(-k2 / 36) / k2
    return k[:, 0], weight


def curvature(d, reciprocal):
    # The constant neutralizing-background term cancels in K11-K12.
    # Gaussian eta is 1/sqrt(w1^2+w2^2), with w1=w2=.1 nm.
    alpha = 3.0
    eta = 1 / math.sqrt(.02)
    if d <= .01:
        # Exact analytic Taylor expansion, with constant terms cancelled
        # algebraically before floating-point evaluation.
        real = (2 / math.sqrt(math.pi)) * math.fsum(
            (-1)**n * (alpha**(2*n+1) - eta**(2*n+1)) * d**(2*n)
            / (math.factorial(n) * (2*n+1)) for n in range(1, 25)
        )
    else:
        real = math.sqrt(2 / math.pi) / .1 - 2 * alpha / math.sqrt(math.pi)
        real += (math.erf(alpha*d) - math.erf(eta*d)) / d
    kx, weight = reciprocal
    rec = float(np.dot(weight, 2 * np.sin(kx*d / 2)**2))
    return COULOMB * (real + rec)


def main():
    start = time.monotonic()
    pro = json.loads((ROOT / 'protocol.json').read_text())
    cohort = json.loads((ROOT / 'COHORT_COMPLETE.json').read_text())
    assert cohort['count'] == 96 and len(set(cohort['jobs'])) == 96
    identities = {p.name: sha(p) for p in [ROOT/'protocol.json', ROOT/'worker.py', ROOT/'run.py', Path(__file__)]}
    assert all(cohort['hashes'][k] == identities[k] for k in ['protocol.json', 'worker.py', 'run.py'])
    reciprocal = {b: terms(b) for b in [24, 28]}
    tol = pro['grid']['cg_tolerance_kj_mol_e']
    rows = []
    curvature_rows = []
    for i, d in enumerate(pro['grid']['separation_nm']):
        direct = {b: curvature(d, t) for b, t in reciprocal.items()}
        assert all(math.isfinite(v) and v > 0 for v in direct.values())
        convergence = abs(direct[24]-direct[28])/abs(direct[28])
        curvature_rows.append({'d_nm': d, 'direct_curvature_kj_mol_e2': direct, 'relative_convergence': convergence})
        for j, u in enumerate(pro['grid']['half_potential_kj_mol_e']):
            matrix = json.loads((ROOT/'runs'/f'd{i}-u{j}-matrix'/'endpoint.json').read_text())
            matrix_lambda = u / matrix['charges_e'][1]
            disagreement = abs(matrix_lambda-direct[28])/abs(direct[28])
            qualified = convergence <= 1e-10 and disagreement <= 1e-4
            for method in pro['grid']['solvers']:
                name = f'd{i}-u{j}-{method}'
                p = ROOT/'runs'/name/'endpoint.json'
                endpoint = json.loads(p.read_text())
                receipt = json.loads((ROOT/(name+'.json')).read_text())
                assert receipt['returncode'] == 0
                for stream in ['stdout', 'stderr']:
                    s = ROOT/(name+'.'+stream)
                    assert sha(s) == receipt[stream]['sha256'] and s.stat().st_size == receipt[stream]['bytes']
                assert endpoint['hashes']['protocol'] == identities['protocol.json']
                assert endpoint['hashes']['worker'] == identities['worker.py']
                assert endpoint['version'] == '8.6.1' and endpoint['platform'] == 'Reference'
                assert endpoint['step_count'] == 0 and endpoint['actual_pme'] == [3, 96, 96, 96]
                assert endpoint['d_nm'] == d and endpoint['u_kj_mol_e'] == u and endpoint['method'] == method
                q = endpoint['charges_e']
                assert all(math.isfinite(x) for x in q) and abs(sum(q)) < 1e-10
                zero = q == [0.0, 0.0]
                inferred_rms = abs(matrix_lambda * q[1] - u)
                direct_rms = abs(direct[28] * q[1] - u)
                exact_violation = method != 'matrix' and zero and abs(u) > tol
                numerical_witness = method != 'matrix' and not zero and qualified and inferred_rms > 1.01*tol
                rows.append({
                    'name': name, 'd_nm': d, 'half_potential_kj_mol_e': u, 'half_potential_volts': u/VOLT,
                    'method': method, 'charges_e': q, 'charge_error_vs_matrix_max_e': max(abs(a-b) for a,b in zip(q,matrix['charges_e'])),
                    'grand_energy_kj_mol': endpoint['grand_energy_kj_mol'], 'matrix_grand_energy_kj_mol': matrix['grand_energy_kj_mol'],
                    'force_x_kj_mol_nm': endpoint['forces_kj_mol_nm'][0][0], 'matrix_force_x_kj_mol_nm': matrix['forces_kj_mol_nm'][0][0],
                    'matrix_curvature_kj_mol_e2': matrix_lambda, 'matrix_direct_relative_disagreement': disagreement,
                    'oracle_qualified': qualified, 'zero_charge_endpoint': zero,
                    'projected_gradient_rms_kj_mol_e': abs(u) if zero else inferred_rms,
                    'direct_projected_gradient_rms_kj_mol_e': direct_rms,
                    'rms_over_documented_tolerance': (abs(u) if zero else inferred_rms)/tol,
                    'exact_zero_charge_contract_violation': exact_violation, 'qualified_nonzero_numerical_witness': numerical_witness,
                    'endpoint_sha256': sha(p), 'receipt_sha256': sha(ROOT/(name+'.json')),
                })
    assert len(rows) == 96 and time.monotonic()-start < 600
    counts = {method: {
        'count': sum(r['method']==method for r in rows),
        'exact_zero_violations': sum(r['method']==method and r['exact_zero_charge_contract_violation'] for r in rows),
        'qualified_nonzero_violations': sum(r['method']==method and r['qualified_nonzero_numerical_witness'] for r in rows),
        'oracle_qualification_failures': sum(r['method']==method and not r['oracle_qualified'] for r in rows),
    } for method in pro['grid']['solvers']}
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(), 'hashes':identities, 'cohort_sha256':sha(ROOT/'COHORT_COMPLETE.json'),
              'constants':{'coulomb':COULOMB,'volt_kj_mol_e':VOLT}, 'counts':counts, 'curvature_checks':curvature_rows, 'rows':rows,
              'scope':'Unmodified OpenMM 8.6.1 Reference, zero-step synthetic overlapping-Gaussian stress cases. Exact zero-charge violation is independent of model discretization; no MD, material production error, new algorithm, external replication, or publication readiness established.'}
    with (ROOT/'RESULTS.json').open('x', encoding='utf-8') as out:
        json.dump(result,out,indent=2)
    print(json.dumps(counts),flush=True)
    for r in rows:
        if r['exact_zero_charge_contract_violation'] or r['qualified_nonzero_numerical_witness']:
            print(json.dumps({k:r[k] for k in ['name','d_nm','half_potential_kj_mol_e','rms_over_documented_tolerance','charge_error_vs_matrix_max_e','oracle_qualified']}),flush=True)


if __name__ == '__main__':
    main()
