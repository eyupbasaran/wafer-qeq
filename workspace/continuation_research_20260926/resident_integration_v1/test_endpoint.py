"""Synthetic terminal-grammar tests; no native or scientific acceptance result."""
import copy
import unittest
import numpy as np
import endpoint_audit as a


class Ledger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem = a.load_problem()

    def capture(self, arm='dense', k=52, checkpoints=5, reason=1):
        h = k + checkpoints
        sums = 11*k + 9*checkpoints + 5
        c = {n: np.zeros((1000, extent), dtype=kind) for n, (extent, kind) in a.COMMON.items()}
        c.update({n: v.copy() for n, v in self.problem['static'][arm].items()})
        c['pilot_input_bits'] = self.problem['input_words'].copy()
        fields = {0: 1, 1: 0, 2: 101, 3: h, 4: h, 5: k, 6: reason, 7: 0, 8: sums,
                  9: checkpoints, 10: checkpoints-1, 11: k, 12: checkpoints, 13: 1,
                  14: 1, 15: 0, 16: (1 if k % 16 == 0 else 0) | (4 if k == 200 else 2),
                  17: k, 18: sums, 19: 9*k+4*checkpoints+2, 20: 1+k+checkpoints,
                  21: 0, 22: 1, 23: 27}
        for index, value in fields.items():
            c['pilot_status'][:, index] = value
        c['lifecycle'][:] = [1, h, h, 0]
        c['run_config'][:] = [h, 1]
        c['status'] = a.operator_status(self.problem['initialization'], arm, h)
        for name, values in (('precheck_result', [1000, 1000, 0, 0]),
                             ('ready_result', [1000, 1000*h, 1000, 0]),
                             ('done_result', [1000, 1000*h, 1000, 0])):
            c[name][:] = np.asarray(values, dtype='f4').view('u4')
        c['root_time'][-1] = [50, 0, 0, 900, 0, 0]
        c['pilot_time'][-1] = [200, 0, 0, 950, 0, 0]
        c['time_words'][:, :21:3] = np.asarray([100, 150, 180, 500, 600, 700, 800], dtype='u2')
        return c

    def test_positive_both_arms_ledger_only(self):
        for arm in ('dense', 'sparse'):
            _, ledger = a.status_audit(self.capture(arm), self.problem, arm)
            self.assertEqual(ledger['H_products'], 57)
            self.assertEqual(ledger['pilot_SUMs'], 622)
            self.assertEqual(ledger['operator_agreements'], 116)
            self.assertTrue(ledger['clean_checkpoint'])

    def test_cap_is_a_distinct_nonacceptance(self):
        _, ledger = a.status_audit(self.capture(k=200, checkpoints=13, reason=2), self.problem, 'dense')
        self.assertEqual(ledger['reason'], 2)

    def test_all_operator_status_words_are_guarded(self):
        base = self.capture()
        for field in range(40):
            bad = {n: v.copy() for n, v in base.items()}
            bad['status'][17, field] ^= np.uint32(1)
            with self.assertRaises(ValueError, msg='status field ' + str(field)):
                a.status_audit(bad, self.problem, 'dense')

    def test_mode_epoch_and_input_mismatch(self):
        for key, index in (('run_config', 0), ('run_config', 1), ('lifecycle', 1), ('pilot_input_bits', 4)):
            bad = self.capture(); bad[key][600, index] ^= np.uint32(1)
            with self.assertRaises(ValueError):
                a.status_audit(bad, self.problem, 'dense')

    def test_scalar_ledger_mutations(self):
        for field in (3, 4, 8, 9, 10, 11, 12, 18, 20, 21, 22, 23):
            bad = self.capture(); bad['pilot_status'][:, field] += 1
            with self.assertRaises(ValueError, msg='pilot field ' + str(field)):
                a.status_audit(bad, self.problem, 'dense')

    def test_wrong_static_prefix_or_clock_fails(self):
        for key in ('csr_values', 'csr_columns', 'csr_rowptr', 'owner_tag'):
            bad = self.capture(); bad[key][3, 0] ^= 1
            with self.assertRaises(ValueError):
                a.status_audit(bad, self.problem, 'dense')
        bad = self.capture(); bad['time_words'][3, 21] = 1
        with self.assertRaises(ValueError):
            a.status_audit(bad, self.problem, 'dense')
        bad = self.capture(); bad['root_time'][0, 0] = 1
        with self.assertRaises(ValueError):
            a.status_audit(bad, self.problem, 'dense')

    def test_wrong_sparse_census_or_metadata_fails(self):
        for key, index in (('status', 22), ('local_masks', 0), ('descriptor_words', 1)):
            bad = self.capture('sparse'); bad[key][99, index] ^= 1
            with self.assertRaises(ValueError):
                a.status_audit(bad, self.problem, 'sparse')

    def test_error_exit_does_not_enter_endpoint_validation(self):
        bad = self.capture(reason=3)
        bad['pilot_status'][:, 7] = 1
        value = a.audit_terminal(bad, self.problem, 'dense')
        self.assertEqual(value['status'], 'AUDITED_REPORTED_ERROR_OUTCOME')
        self.assertFalse(value['endpoint_acceptance_evaluated'])
        self.assertFalse(value['native_execution_proven'])

    def test_closed_grammar_dtype_and_shape(self):
        for change in ('extra', 'dtype', 'shape'):
            bad = self.capture()
            if change == 'extra':
                bad['old_operator_lifecycle'] = np.zeros((1000, 4), dtype='u4')
            elif change == 'dtype':
                bad['status'] = bad['status'].astype('u2')
            else:
                bad['pilot_snapshots'] = bad['pilot_snapshots'][:, :9]
            with self.assertRaises(ValueError):
                a.status_audit(bad, self.problem, 'dense')

    def numerical_capture(self, use_reference):
        # Deliberately synthetic unit fixture. This is NOT a solver trajectory.
        legacy = a.load('legacy'); _, f, red = legacy.helpers()
        oracle = a.load('oracle')
        def total(v):
            b = np.asarray(v, dtype='f4').reshape(1000, 3)
            return red.native_reduce(f.add(f.add(b[:, 0], b[:, 1]), b[:, 2]))
        def project(v):
            means = []
            for _ in range(2):
                mean = np.float32(total(v) / np.float32(3000))
                means.append(mean); v = f.sub(v, mean)
            return v, means
        chi = self.problem['chi32_permuted']
        b = self.problem['B32_permuted']
        projected_chi, _ = project(chi.copy())
        denominator = np.float32(np.sqrt(total(f.mul(projected_chi, projected_chi))))
        r0 = f.neg(projected_chi)
        z = f.mul(b, r0)
        z = f.sub(z, f.mul(b, np.float32(total(z) / total(b))))
        first_p, _ = project(z)
        q = self.problem['reference'][self.problem['p']].astype('f4') if use_reference else np.zeros(3000, dtype='f4')
        raw_hq = oracle.neumaier(self.problem['mapped_h32'], q.view('u4')).view('f4')
        gradient, means = project(f.add(raw_hq, chi))
        residual = f.neg(gradient)
        eta = np.float32(np.float32(np.sqrt(total(f.mul(residual, residual)))) / denominator)
        qsum, ql1 = total(q), total(np.abs(q))
        xi = np.float32(abs(qsum) / ql1) if ql1 else np.float32(0)
        cap = self.capture() if use_reference else self.capture(k=200, checkpoints=13, reason=2)
        for offset, value in ((0, q), (3, residual), (6, first_p), (9, gradient)):
            cap['pilot_vectors'][:, offset:offset+3] = value.reshape(1000, 3).view('u4')
        first_hp = oracle.neumaier(self.problem['mapped_h32'], first_p.view('u4'))
        for offset, value in ((0, first_hp), (3, q.view('u4')), (6, raw_hq.view('u4')), (9, first_p.view('u4'))):
            cap['pilot_snapshots'][:, offset:offset+3] = value.reshape(1000, 3)
        scalars = np.asarray([denominator, total(b), 1, means[0], eta, qsum, ql1, xi, means[1], 0, 0, 0], dtype='f4')
        cap['pilot_scalars'][:] = scalars.view('u4')
        cap['input_bits'][:] = q.reshape(1000, 3).view('u4')
        cap['output_bits'][:] = raw_hq.reshape(1000, 3).view('u4')
        return cap

    def test_full_numerical_path_with_synthetic_reference_endpoint(self):
        result = a.audit_terminal(self.numerical_capture(True), self.problem, 'dense')
        self.assertTrue(result['online_and_independent_endpoint_pass'])
        self.assertTrue(result['first_Hp_exact_replay_from_actual_p'])
        self.assertTrue(result['final_Hq_exact_replay_from_actual_q'])
        self.assertFalse(result['native_execution_proven'])
        self.assertFalse(result['full_solver_qualified'])

    def test_full_numerical_path_preserves_iteration_cap(self):
        result = a.audit_terminal(self.numerical_capture(False), self.problem, 'dense')
        self.assertEqual(result['status'], 'AUDITED_ITERATION_CAP_OUTCOME')
        self.assertFalse(result['online_and_independent_endpoint_pass'])

    def test_exact_product_mutation_rejected(self):
        for offset in (0, 6):
            bad = self.numerical_capture(True)
            bad['pilot_snapshots'][10, offset] ^= 1
            with self.assertRaises(ValueError):
                a.audit_terminal(bad, self.problem, 'dense')


if __name__ == '__main__':
    unittest.main()
