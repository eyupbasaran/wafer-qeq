"""Synthetic ABI8 capture tests only; no actual endpoint is audited here."""
import unittest
import numpy as np
from scipy import sparse
import audit_terminal as a


def fixture(reason=1):
    chi = np.tile(np.array([-1, 0, 1], dtype='f4'), 35)
    q = np.subtract(np.zeros(105, dtype='f4'), chi, dtype='f4')
    B = np.ones(105, dtype='f4')
    prefix = dict(csr_values=np.zeros((35, 16), dtype='u4'), csr_columns=np.zeros((35, 16), dtype='u2'),
                  csr_rowptr=np.tile(np.array([0, 1, 2, 3], dtype='u4'), (35, 1)))
    prefix['csr_values'][:, :3] = np.ones((35, 3), dtype='f4').view('u4')
    prefix['csr_columns'][:, :3] = np.arange(105).reshape(35, 3)
    problem = dict(h64=sparse.eye(105, format='csr', dtype='f8'), chi=chi.astype('f8'),
                   reference=q.astype('f8'), inverse=np.arange(105), p=np.arange(105),
                   chi32_permuted=chi, B32_permuted=B, prefix=prefix)
    c = {n: np.zeros((35, e), dtype=d) for n, (e, d) in a.SPEC.items()}
    R = {1: 0, 2: 0, 3: 8, 4: 1}.get(reason, 0); C = R+1; G = R+1; I = 2*G
    k = 400 if reason == 2 else R+1; U = 2*k; W = k; E = I; H = W+R+C
    S = 4+2*G+2*W+R+8*C
    status = np.zeros(32, dtype='u4')
    status[[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]] = [1, 0, 101, H, H, k, k, 0, S, C, R, reason]
    status[12:26] = [W, R+C, U, 2*R+C, G, R, I, I, E, 1, 1, 1, 0, 2]
    status[26] = 2+I+3*U-E+7*C; status[27] = 1+2*I+U+C; status[29] = int(reason == 4); status[31] = 8
    c['aux_status'][:] = status
    phases = c['aux_phase_counts']; phases[:, [0, 1, 2]] = 1; phases[:, [10, 11]] = G
    phases[:, [20, 21]] = W; phases[:, 30:38] = C; phases[:, 40] = R
    c['operator_lifecycle'][:] = [H, H, H, 0]; c['run_config'][:] = [H, 1, 1]
    c['aux_input_bits'][:] = np.concatenate((chi.reshape(35, 3), B.reshape(35, 3)), axis=1).view('u4')
    for name, v in prefix.items(): c[name][:] = v
    for owner in range(35):
        c['status'][owner] = [1, 1, 0, 5, H, 1, 1, 1, 1, 3, 3, 1, int(owner == 34), int(owner == 34), 3, 7, 1, 1]
        c['sum_status'][owner] = [1, 1, 0, S, 35, int(owner == 34), 1, 7]
    c['precheck_result'][:] = np.array([H, 1, 1, 0], dtype='f4').view('u4')
    for name in ('ready_result', 'done_result'): c[name][:] = np.array([35, 35*H, 35, 0], dtype='f4').view('u4')
    c['sum_result_bits'][:] = np.array([70, 0, 35, 0], dtype='f4').view('u4')
    c['sum_input_bits'][:] = np.array([2, 0], dtype='f4').view('u4')
    c['input_bits'][:, :3] = q.reshape(35, 3).view('u4'); c['input_bits'][:, 3:] = a.POISON
    c['output_bits'][:] = c['input_bits']
    vectors = c['aux_vectors'].view('f4')
    vectors[:, :3] = q.reshape(35, 3); vectors[:, 3:6] = -1
    for offset in (6, 9, 12): vectors[:, offset:offset+3] = q.reshape(35, 3)
    scalars = c['aux_scalars'].view('f4')
    scalars[:, 0] = np.sqrt(np.float32(70), dtype='f4'); scalars[:, 1] = 0 if reason == 1 else np.float32(1e-3)
    scalars[:, 3] = 70; scalars[:, 5] = np.float32(-0.0)
    c['aux_time'][-1] = [10, 0, 0, 100, 0, 0]; c['time_words'][-1] = [30, 0, 0, 50, 0, 0]
    return c, problem


class AuditTests(unittest.TestCase):
    def test_accepted_endpoint_separate_from_custody(self):
        c, p = fixture(); r = a.audit_terminal(c, p)
        self.assertTrue(r['online_and_independent_endpoint_pass'])
        self.assertFalse(r['native_execution_proven']); self.assertFalse(r['full_solver_qualified'])
        self.assertEqual(r['terminal']['all_collective_invocations'], 23)

    def test_caps_and_stagnation_are_nonacceptance(self):
        for reason in (2, 3, 4):
            c, p = fixture(reason); r = a.audit_terminal(c, p)
            self.assertEqual(r['status'], 'AUDITED_SCIENTIFIC_NONACCEPTANCE')
            self.assertFalse(r['online_and_independent_endpoint_pass'])
            self.assertTrue(r['endpoint']['endpoint_joint_pass'])

    def test_error_outcome_does_not_audit_partial_endpoint(self):
        c, p = fixture(); c['aux_status'][:, 11] = 5; c['aux_status'][:, 7] = 1
        c['aux_status'][:, 22] = 0; c['aux_vectors'][:] = a.POISON
        c['aux_status'][0, 7] = 2
        r = a.audit_terminal(c, p)
        self.assertEqual(r['status'], 'AUDITED_REPORTED_ERROR_OUTCOME')
        self.assertFalse(r['endpoint_acceptance_evaluated'])

    def test_faults_rejected(self):
        mutations = [lambda c: c['aux_status'].__setitem__((0, 5), 2),
                     lambda c: c['aux_status'].__setitem__((slice(None), 8), 999),
                     lambda c: c['aux_phase_counts'].__setitem__((slice(None), 20), 2),
                     lambda c: c['output_bits'].__setitem__((0, 3), 0),
                     lambda c: c['aux_input_bits'].__setitem__((0, 0), 0),
                     lambda c: c['sum_result_bits'].__setitem__((slice(None), 2), np.float32(34).view('u4')),
                     lambda c: c['aux_vectors'].__setitem__((0, 15), np.float32(1).view('u4')),
                     lambda c: c['aux_status'].__setitem__((slice(None), 27), 1000),
                     lambda c: c['csr_columns'].__setitem__((0, 0), 7),
                     lambda c: c['aux_time'].__setitem__((0, 0), 1)]
        for mutate in mutations:
            c, p = fixture(); mutate(c)
            with self.assertRaises(ValueError): a.audit_terminal(c, p)

    def test_closed_inventory(self):
        c, p = fixture(); c['unexpected'] = np.zeros(1, dtype='u4')
        with self.assertRaises(ValueError): a.audit_terminal(c, p)

    def test_online_and_offline_reasons_not_relabelled(self):
        c, p = fixture(); c['aux_scalars'][:, 1] = np.float32(1e-3).view('u4')
        with self.assertRaises(ValueError): a.audit_terminal(c, p)
        c, p = fixture(); p['reference'] = p['reference'] + 1
        r = a.audit_terminal(c, p)
        self.assertEqual(r['status'], 'FAIL_INDEPENDENT_ENDPOINT_GATES')
        self.assertFalse(r['online_and_independent_endpoint_pass'])


if __name__ == '__main__': unittest.main()
