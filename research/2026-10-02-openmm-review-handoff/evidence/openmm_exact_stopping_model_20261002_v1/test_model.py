"""Executable exact claims and adversarial tests of the explanatory model."""
from fractions import Fraction as F
import unittest
from exact_model import diag, dot, fixture, prec, project, solve


class ExactClaims(unittest.TestCase):
    def test_uniform_normalized_false_success(self):
        got = solve(diag([1]*4), list(map(F, ['-.03', '-.03', '.03', '.03'])),
                    [F(1,4)]*4, F(1,100), True)
        self.assertEqual(got['reason'], 'direction_image_success')
        self.assertEqual(got['q'], [F(0)]*4)
        self.assertEqual(got['norm2']/(4*F(1,100)**2), 9)

    def test_uniform_rescaled_same_problem(self):
        got = solve(diag([1]*4), list(map(F, ['-.03', '-.03', '.03', '.03'])),
                    [F(1)]*4, F(1,100), True)
        self.assertEqual(got['reason'], 'residual')
        self.assertEqual(got['norm2'], 0)
        self.assertEqual(len(got['trace']), 1)

    def test_nonuniform_spd_false_success(self):
        got = solve(diag([1,2,3,4]), list(map(F, ['-.02', '-.01', '.01', '.02'])),
                    [F(12,25), F(6,25), F(4,25), F(3,25)], F(1,100), True)
        self.assertEqual(got['reason'], 'direction_image_success')
        self.assertEqual(got['q'], [F(0)]*4)
        self.assertEqual(got['norm2']/(4*F(1,100)**2), F(5,2))
        self.assertEqual(got['trace'][0]['apnorm2']/(4*F(1,100)**2), F(11304,15625))

    def test_unpreconditioned_can_fail_too(self):
        got = solve(diag([F(1,10)]*4), list(map(F, ['-.03', '-.03', '.03', '.03'])),
                    [F(1)]*4, F(1,100), True)
        self.assertEqual(got['reason'], 'direction_image_success')
        self.assertEqual(got['norm2']/(4*F(1,100)**2), 9)

    def test_guarded_all_constructed_cases(self):
        for values, v, w in [
            ([1]*4, ['-.03', '-.03', '.03', '.03'], [F(1,4)]*4),
            ([1,2,3,4], ['-.02', '-.01', '.01', '.02'], [F(12,25),F(6,25),F(4,25),F(3,25)]),
            ([F(1,10)]*4, ['-.03', '-.03', '.03', '.03'], [F(1)]*4)]:
            got = solve(diag(values), list(map(F, v)), w, F(1,100), False)
            self.assertEqual(got['reason'], 'residual')
            self.assertLessEqual(got['norm2'], 4*F(1,100)**2)

    def test_exact_scalar_invariance(self):
        for seed in range(8):
            a, v, w = fixture(seed)
            baseline = solve(a, v, w, F(0), False)
            self.assertEqual(baseline['reason'], 'residual')
            self.assertEqual(baseline['norm2'], 0)
            self.assertLessEqual(len(baseline['trace']), len(v)-1)
            for s in [F(1,64), F(64)]:
                scaled = solve(a, v, [s*x for x in w], F(0), False)
                self.assertEqual(scaled['q'], baseline['q'])
                self.assertEqual(len(scaled['trace']), len(baseline['trace']))
                for row, base in zip(scaled['trace'], baseline['trace']):
                    self.assertEqual(row['q_after'], base['q_after'])
                    self.assertEqual(row['p'], [s*x for x in base['p']])
                    self.assertEqual(row['apnorm2'], s*s*base['apnorm2'])
                    self.assertEqual(row['alpha'], base['alpha']/s)
                    if 'beta' in row:
                        self.assertEqual(row['beta'], base['beta'])

    def test_constraint_denominator_is_essential(self):
        x = list(map(F, [1,2,3,4]))
        w = [F(1,10), F(2,10), F(3,10), F(4,10)]
        s = F(2)
        proper = prec(x, [s*y for y in w])
        self.assertEqual(sum(proper), 0)
        self.assertEqual(proper, [s*y for y in prec(x, w)])
        wrong_mean = dot([s*y for y in w], x)
        wrong = [s*y*(z-wrong_mean) for y, z in zip(w, x)]
        self.assertNotEqual(sum(wrong), 0)

    def test_invalid_curvature_never_success(self):
        for values in [[F(0)]*4, [F(-1)]*4]:
            got = solve(diag(values), list(map(F, [-1,-1,1,1])), [F(1)]*4, F(1,100), False)
            self.assertEqual(got['reason'], 'breakdown')

    def test_initial_success_uses_residual(self):
        got = solve(diag([1]*4), [F(1,200), F(-1,200)]*2, [F(1,4)]*4, F(1,100), True)
        self.assertEqual(got['reason'], 'residual')
        self.assertEqual(len(got['trace']), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
