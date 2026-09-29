"""Tiny synthetic arithmetic traces; no frozen science case or SDK execution."""
import copy
import unittest
import numpy as np
from recurrence_replay import audit_trace

F = np.float32


def reduction(local):
    value = F(0)
    for item in local:
        value = np.add(value, item, dtype=F)
    return value


def fixture():
    chi = np.asarray([-3, -2, -1, 1, 2, 3], dtype=F)
    B = np.ones(6, dtype=F)
    diagonal = np.asarray([1, 2, 3, 4, 5, 6], dtype=F)
    trace = {key: [] for key in ('sums', 'divisions', 'roots', 'local_sums',
             'division_inputs', 'root_inputs', 'p', 'hp', 'q', 'r')}
    def s(vector):
        local = []
        for i in range(0, 6, 3):
            local.append(F(F(vector[i] + vector[i+1]) + vector[i+2]))
        local = np.asarray(local, dtype=F)
        result = reduction(local)
        trace['local_sums'].append(local)
        trace['sums'].append(result)
        return result
    def d(a, b):
        trace['division_inputs'].append([F(a), F(b)])
        result = np.divide(F(a), F(b), dtype=F)
        trace['divisions'].append(result)
        return result
    def root(a):
        trace['root_inputs'].append(F(a))
        result = np.sqrt(F(a), dtype=F)
        trace['roots'].append(result)
        return result
    def project(v, passes):
        for _ in range(passes):
            v = v - d(s(v), F(6))
        return v
    def pc(v, ds):
        y = B*v
        z = y - B*d(s(y), ds)
        return z, s(v*z)
    r = -project(chi, 2)
    denominator = root(s(r*r))
    ds = s(B)
    candidate, rho = pc(r, ds)
    q = np.zeros(6, dtype=F)
    for k in range(2):
        p = project(candidate, 2)
        hp = diagonal*p
        s(p*hp)
        v = project(hp, 1)
        alpha = d(rho, s(p*v))
        q = q + alpha*p
        r = project(r-alpha*v, 2)
        for name, value in (('p', p), ('hp', hp), ('q', q), ('r', r)):
            trace[name].append(value.copy())
        d(root(s(r*r)), denominator)
        if k == 0:
            z, newrho = pc(r, ds)
            beta = d(newrho, rho)
            candidate = z + beta*p
            rho = newrho
    return chi, B, {key: np.asarray(value, dtype=F) for key, value in trace.items()}


class RecurrenceTests(unittest.TestCase):
    def test_complete_trace(self):
        chi, B, trace = fixture()
        result = audit_trace(chi, B, B, trace, reduction)
        self.assertEqual(result['status'], 'PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY')
        self.assertTrue(result['global_reduction_checked'])
        self.assertFalse(result['scalar_accuracy_certified'])
        self.assertFalse(result['hp_numerical_audit_included'])

    def test_no_reducer_does_not_certify_it(self):
        chi, B, trace = fixture()
        self.assertFalse(audit_trace(chi, B, B, trace)['global_reduction_checked'])

    def test_vector_corruption(self):
        chi, B, trace = fixture()
        trace['q'][0, 0] = F(0)
        with self.assertRaisesRegex(ValueError, 'q update 1'):
            audit_trace(chi, B, B, trace, reduction)

    def test_local_sum_corruption(self):
        chi, B, trace = fixture()
        trace['local_sums'][0, 0] += F(1)
        with self.assertRaisesRegex(ValueError, 'Local SUM'):
            audit_trace(chi, B, B, trace, reduction)

    def test_global_sum_corruption(self):
        chi, B, trace = fixture()
        trace['sums'][0] += F(1)
        with self.assertRaisesRegex(ValueError, 'Native SUM'):
            audit_trace(chi, B, B, trace, reduction)

    def test_division_operand_corruption(self):
        chi, B, trace = fixture()
        trace['division_inputs'][0, 1] = F(7)
        with self.assertRaisesRegex(ValueError, 'Division operand'):
            audit_trace(chi, B, B, trace, reduction)

    def test_root_operand_corruption(self):
        chi, B, trace = fixture()
        trace['root_inputs'][0] += F(1)
        with self.assertRaisesRegex(ValueError, 'Square-root operand'):
            audit_trace(chi, B, B, trace, reduction)


if __name__ == '__main__':
    unittest.main()
