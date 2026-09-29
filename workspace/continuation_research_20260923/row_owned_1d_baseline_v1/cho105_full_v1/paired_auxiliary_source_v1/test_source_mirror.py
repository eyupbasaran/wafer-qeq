"""Toy-only independent sequential-policy comparison and source invariants."""
from collections import Counter
import hashlib
import types
import unittest
import numpy as np
import derive
import mirror as m

F = np.float32
POLICY = derive.HERE.parent / 'auxiliary_baseline_v1/candidate-v1/kernel.py'
POLICY_SHA = '9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531'


def summed(v):
    v = np.asarray(v, dtype=F).reshape(35, 3)
    local = np.add(np.add(v[:, 0], v[:, 1], dtype=F), v[:, 2], dtype=F).reshape(5, 7)
    rows = local[:, 6].copy()
    for x in range(6): rows = m.add(rows, local[:, x])
    result = rows[4]
    for y in range(4): result = m.add(result, rows[y])[()]
    return F(result)


def make_product(matrix):
    rows = [(np.flatnonzero(row), row[np.flatnonzero(row)].copy()) for row in matrix]
    def product(vector, mode):
        out = np.zeros(105, dtype=F)
        for i, (columns, values) in enumerate(rows):
            s = F(0); c = F(0)
            for column, value in zip(columns, values):
                x = m.mul(value, vector[column])[()]; t = m.add(s, x)[()]
                if mode == 'neumaier':
                    delta = m.add(m.sub(s, t), x) if abs(s) >= abs(x) else m.add(m.sub(x, t), s)
                    c = m.add(c, delta)[()]
                s = t
            out[i] = m.add(s, c) if mode == 'neumaier' else s
        return out
    return product


def sequential(chi, B, product, nnz):
    raw = POLICY.read_bytes()
    if hashlib.sha256(raw).hexdigest() != POLICY_SHA: raise ValueError('Pinned retained policy')
    policy = types.ModuleType('retained_sequential_auxiliary')
    exec(compile(raw, str(POLICY), 'exec'), policy.__dict__)
    class Ops:
        def __init__(self, h, chi, B, w, arm):
            self.chi = chi; self.count = Counter(); self.kahan = lambda v: product(v, 'neumaier')
        def project(self, value, purpose, passes):
            out = value.copy()
            for _ in range(passes): out = m.sub(out, m.div(summed(out), F(105)))
            return out
        def neg(self, value, purpose): return np.negative(value, dtype=F)
        def norm(self, value, purpose): return m.sqrt(summed(m.mul(value, value)))
        def online(self, q, den):
            hp = product(q, 'neumaier'); raw = m.add(hp, self.chi)
            fresh = np.negative(self.project(raw, 'fresh', 2), dtype=F)
            norm = self.norm(fresh, 'fresh')
            eta = norm if den == 0 else m.div(norm, den)
            qsum = summed(q); l1 = summed(np.abs(q)); xi = F(0) if l1 == 0 else m.div(np.abs(qsum), l1)
            return hp, raw, fresh, eta, qsum, l1, xi
    core = types.SimpleNamespace(Ops=Ops, ONLINE_TOL=F(5e-7), U32=F(2**-24), NumericalBreakdown=ValueError)
    policy._matched_sum = summed
    policy._matched_product = lambda h, v, arm, role: product(v, arm)
    events = {}
    def emit(kind, label, arrays, metadata):
        events[label] = {'kind': kind, 'arrays': {n: np.asarray(x).copy() for n, x in arrays.items()}, 'metadata': metadata}
    history = np.zeros((4, 105), dtype=F)
    result = policy.run_frame(types.SimpleNamespace(nnz=nnz), chi, B, B, history, history.copy(), core, emit=emit)
    return result, events


class SourceMirrorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = derive.derive()
        cls.kernel = cls.new['kernel.csl'].decode()

    def test_closed_source_and_H_arithmetic_preservation(self):
        self.assertEqual({n for n in self.old if self.old[n] != self.new[n]}, {'kernel.csl', 'layout.csl'})
        self.assertEqual(len(self.new), 39)
        parent = self.old['kernel.csl'].decode()
        for begin, end in [('fn source_lane(', 'fn begin_done()'), ('fn regular(', 'fn source_lane(')]:
            self.assertEqual(parent[parent.index(begin):parent.index(end)], self.kernel[self.kernel.index(begin):self.kernel.index(end)])
        self.assertNotIn('@export_symbol(start_sum)', self.kernel)
        self.assertIn('@export_symbol(start)', self.kernel)

    def test_fixed_policy_no_observed_trajectory_constants(self):
        fragment = (derive.HERE / 'auxiliary.csl').read_text()
        self.assertIn('aux_status[5 + lane] >= 400', fragment)
        self.assertIn('aux_status[10] == 8', fragment)
        self.assertIn('aux_target[lane] = fp_mul(0.01, rho)', fragment)
        self.assertIn('aux_eta[lane] <= 1.0e-6', fragment)
        self.assertIn('const AUX_ONLINE: f32 = 5.0e-7', fragment)
        self.assertNotIn('== 49', fragment); self.assertNotIn('== 55', fragment)
        self.assertIn('noinline fn aux_reduce', fragment)
        self.assertIn('noinline fn aux_div', fragment)
        self.assertIn('noinline fn aux_finish', fragment)

    def test_terminal_precedence_and_cap_nonacceptance(self):
        self.assertEqual(m.terminal(True, (400, 400), 8, True), 'FIRST_ACCEPTED')
        self.assertEqual(m.terminal(False, (400, 400), 8, True), 'BOTH_UPDATE_CAP')
        self.assertEqual(m.terminal(False, (399, 400), 8, True), 'ROUND_CAP')
        self.assertEqual(m.terminal(False, (399, 400), 7, True), 'STAGNATION')
        self.assertIsNone(m.terminal(False, (400, 0), 7, False))
        text = self.kernel[self.kernel.index('if (s == 37) {'):self.kernel.index('if (s == 40) {')]
        for left, right in [('aux_status[9] += 1', 'aux_finish(1)'), ('aux_finish(1)', 'aux_finish(2)'),
                            ('aux_finish(2)', 'aux_finish(3)'), ('aux_finish(3)', 'aux_finish(4)')]:
            self.assertLess(text.index(left), text.index(right))

    def test_error_consensus_and_zero_group_no_duplicate_commit(self):
        self.assertIn('if (mask == 0) { aux_commit(); return; }', self.kernel)
        self.assertIn('if (aux_lane(aux_group_mask, lane))', self.kernel)
        self.assertIn('if (rho > 0.0) { mask |=', self.kernel)
        self.assertIn('if (aux_r[3 * lane + j] != 0.0) { error(); }', self.kernel)
        self.assertIn('collective[0] != aux_neg(collective[1])', self.kernel)
        self.assertIn('aux_status[22] = if (bad)', self.kernel)

    def compare_toy(self, matrix, chi):
        B = np.divide(F(1), np.diag(matrix), dtype=F)
        product = make_product(matrix)
        ref, events = sequential(chi, B, product, np.count_nonzero(matrix))
        actual = m.run(chi, B, summed, product)
        self.assertEqual(actual['status'], ref['status'])
        self.assertEqual(actual['updates'], [ref['updates']['s'], ref['updates']['t']])
        for name in ('s', 't', 'q'):
            np.testing.assert_array_equal(actual[name].view('u4'), ref[name].view('u4'))
        for label, arrays in actual['solves'].items():
            for name, value in arrays.items():
                np.testing.assert_array_equal(value.view('u4'), events[label]['arrays'][name].view('u4'), err_msg=label+'/'+name)
        for i, check in enumerate(actual['checks']):
            ref_check = events[f'check-{i:02d}']['arrays']
            for name in ('q', 'qraw', 'Hq', 'r_fresh', 'eta', 'xi'):
                np.testing.assert_array_equal(np.asarray(check[name]).view('u4'), np.asarray(ref_check[name]).view('u4'))
        c = actual['counts']; W = c.get('ordinary_traversals', 0); G = c.get('PCG_groups', 0)
        fresh = c.get('fresh_groups', 0); checks = len(actual['checks'])
        self.assertEqual(c['solver_SUM_calls'], 4 + 2*G + 2*W + fresh + 8*checks)
        self.assertEqual(c['H_traversals'], W + fresh + checks)
        self.assertEqual(c['ordinary_products'], sum(actual['updates']))
        return actual

    def test_toy_exact_diagonal(self):
        matrix = np.eye(105, dtype=F) * F(2)
        chi = np.asarray([(i % 7) - 3 for i in range(105)], dtype=F)
        actual = self.compare_toy(matrix, chi)
        self.assertEqual(actual['status'], 'FIRST_ACCEPTED')

    def test_toy_unequal_zero_initial_lane(self):
        matrix = np.eye(105, dtype=F) * F(2)
        for i in range(104): matrix[i, i+1] = matrix[i+1, i] = F(-.2)
        actual = self.compare_toy(matrix, np.zeros(105, dtype=F))
        self.assertEqual(actual['updates'][0], 0)
        self.assertGreater(actual['updates'][1], 0)
        self.assertEqual(actual['counts']['ordinary_traversals'], actual['counts']['ordinary_products'])

    def test_toy_nontrivial_independent_lanes(self):
        matrix = np.eye(105, dtype=F) * F(2)
        for i in range(104): matrix[i, i+1] = matrix[i+1, i] = F(-.2)
        chi = np.asarray([((i * 13) % 31 - 15)/8 for i in range(105)], dtype=F)
        actual = self.compare_toy(matrix, chi)
        self.assertTrue(all(k <= 400 for k in actual['updates']))


if __name__ == '__main__': unittest.main()
