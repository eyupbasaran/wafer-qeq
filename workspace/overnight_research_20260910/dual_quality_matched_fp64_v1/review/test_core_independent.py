"""Synthetic-only independent operation spies and partial-pair preservation."""
import argparse
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dual_core as d
from base_contract import CholeskyBlocks


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def problem():
    diagonal = np.array([3., 4., 5., 6., 7., 8.])
    h = np.diag(diagonal)
    for i in range(5):
        h[i, i+1] = h[i+1, i] = -.25
    chi = np.array([1., 2., -.5, 3., .125, -2.])
    kkt = np.block([[h, np.ones((6,1))], [np.ones((1,6)), np.zeros((1,1))]])
    exact = np.linalg.solve(kkt, np.r_[-chi, 0.])
    return sparse.csr_matrix(h), chi, exact[:6], exact[6], np.arange(6).reshape(2,3)


class CountingH:
    def __init__(self, h, fail_call=None):
        self.h, self.shape, self.calls, self.fail_call = h, h.shape, [], fail_call
    def __matmul__(self, vector):
        self.calls.append(vector.copy())
        if len(self.calls) == self.fail_call:
            raise RuntimeError('Synthetic matvec failure')
        return self.h @ vector


class CountingBase:
    def __init__(self, base):
        self.base, self.n, self.info, self.calls = base, base.n, base.info, []
    def apply(self, residual):
        self.calls.append(residual.copy())
        return self.base.apply(residual)


class Tests(unittest.TestCase):
    def run_case(self, jacobi=True, fail_call=None, maxiter=20):
        h, chi, qref, lam, groups = problem()
        base = CountingBase(CholeskyBlocks(h, groups, jacobi))
        matrix = CountingH(h, fail_call)
        norms, dots, sums, saved = [], [], [], {}
        norm, dot, fsum = np.linalg.norm, np.dot, math.fsum
        def count_norm(v, *a, **k):
            norms.append(1); return norm(v, *a, **k)
        def count_dot(x, y, *a, **k):
            dots.append(1); return dot(x, y, *a, **k)
        def count_sum(v):
            sums.append(1); return fsum(v)
        def checkpoint(name, arrays, record):
            saved[name] = ({k:v.copy() for k,v in arrays.items()}, record)
        with patch.object(d.np.linalg, 'norm', side_effect=count_norm), patch.object(d.np, 'dot', side_effect=count_dot), patch.object(d.math, 'fsum', side_effect=count_sum):
            endpoint, summary, _ = d.observe(matrix, chi, qref, base, maxiter=maxiter, checkpoint=checkpoint)
        return h, chi, qref, lam, matrix, base, endpoint, summary, saved, (len(norms), len(dots), len(sums))

    def test_actual_spy_counts_match_all_H_B_norm_dot_and_sum_ledger(self):
        for jacobi in (True, False):
            with self.subTest(jacobi=jacobi):
                *_, matrix, base, endpoint, summary, saved, counts = self.run_case(jacobi)
                c = summary['counts']
                self.assertEqual(summary['status'], 'PASS_TIGHT_JOINT_GATE')
                self.assertEqual(len(matrix.calls), c['H_total'])
                self.assertEqual(len(base.calls), c['B_total_actions'])
                expected_norm = c['norm_joint_rhs'] + c['norm_certificate'] + sum(c[l+'_'+k] for l in d.LABELS for k in ('norm_rhs','norm_recursive','norm_aux_certificate'))
                expected_dot = sum(c[l+'_'+k] for l in d.LABELS for k in ('dot_rho','dot_pHp','dot_pnorm_diagnostic'))
                expected_sum = sum(c[k] for k in ('sum_initial_projection','sum_s','sum_t','sum_certificate_projection','sum_neutrality'))
                self.assertEqual(counts, (expected_norm, expected_dot, expected_sum))
                self.assertEqual(c['B_setup_actions'], 0)
                self.assertEqual(c['C_actions'], 0)

    def test_each_true_joint_gate_and_correct_lambda_from_saved_vectors(self):
        h, chi, qref, lam, _, _, endpoint, summary, saved, _ = self.run_case(False)
        denom = np.linalg.norm(chi - math.fsum(chi)/6)
        crossings = {'primary':None, 'sensitivity':None}
        for step in range(1, summary['last_completed_pair']+1):
            arr, rec = saved[f'pair-{step:04d}']
            u = math.fsum(arr['s_x_after']) / math.fsum(arr['t_x_after'])
            self.assertEqual(u, rec['u'])
            self.assertEqual(rec['lambda_kkt'], -u)
            np.testing.assert_array_equal(arr['q_after'], arr['s_x_after']-u*arr['t_x_after'])
            gradient = h @ arr['q_after'] + chi
            eta = np.linalg.norm(gradient-math.fsum(gradient)/6)/denom
            error = float(np.max(np.abs(arr['q_after']-qref)))
            neutral = abs(math.fsum(arr['q_after']))
            for name, tol in (('primary',1e-6), ('sensitivity',1e-8)):
                if crossings[name] is None and eta <= tol and error <= tol and neutral <= 1e-10:
                    crossings[name] = step
        self.assertEqual(crossings, {name:value['pair_round'] for name,value in summary['milestones'].items()})
        self.assertAlmostEqual(summary['lambda_kkt'], lam, places=8)

    def test_second_matvec_failure_preserves_s_without_joint_certificate(self):
        _, _, _, _, matrix, base, endpoint, summary, saved, _ = self.run_case(fail_call=2)
        c = summary['counts']
        self.assertEqual(summary['status'], 'BREAKDOWN_OR_ERROR')
        self.assertEqual((c['s_updates'], c['t_updates'], c['completed_pair_rounds']), (1,0,0))
        self.assertEqual((len(matrix.calls), c['H_total'], c['H_charge_certificate']), (2,2,0))
        self.assertEqual(len(base.calls), 2)
        self.assertFalse(summary['endpoint_q_matches_latest_auxiliaries'])
        self.assertTrue(np.any(endpoint['s']))
        self.assertFalse(np.any(endpoint['t']))
        self.assertFalse(np.any(endpoint['q']))
        self.assertIsNone(summary['milestones']['primary'])
        self.assertIn('s_x_updated', saved['pair-0001'][0])
        self.assertNotIn('Hq', saved['pair-0001'][0])

    def test_terminal_cap_performs_no_unneeded_next_B_or_beta(self):
        *_, matrix, base, _, summary, saved, _ = self.run_case(maxiter=1)
        self.assertEqual(summary['status'], 'CAP_WITHOUT_TIGHT_GATE')
        self.assertEqual(len(base.calls), 2)
        self.assertEqual(summary['counts']['s_p_axpy'], 0)
        self.assertEqual(summary['counts']['t_p_axpy'], 0)
        self.assertEqual(len(matrix.calls), 3)
        self.assertNotIn('s_z_next', saved['pair-0001'][0])
        self.assertNotIn('t_z_next', saved['pair-0001'][0])


if __name__ == '__main__':
    p = argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    out=p.parse_args().output;out.mkdir()
    paths=[ROOT/'dual_core.py', ROOT/'base_contract.py', Path(__file__)]
    pins={x.name:sha(x) for x in paths}
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert pins=={x.name:sha(x) for x in paths}
    with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
                failures=len(result.failures),errors=len(result.errors),source_pins=pins,
                maximum_rows=6,actual_source_solves=0,actual_source_preparations=0,
                scope='Synthetic6x6 only: H/B/norm/dot/fsum spies, saved joint gates/signs, partial pair and terminal counts.')
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(stream.getvalue());print(json.dumps(record,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
