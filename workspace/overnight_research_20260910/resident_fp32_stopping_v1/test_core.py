"""Tiny synthetic tests only; no authenticated source load or source trajectory."""
import argparse
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import patch

PROCESS_START = time.process_time()
WALL_START = time.perf_counter()
for KEY in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    if os.environ.get(KEY) != '1':
        raise RuntimeError('Single-thread environment must precede numerical imports')
if os.environ.get('PYTHONDONTWRITEBYTECODE') != '1':
    raise RuntimeError('Disable bytecode before imports')

import numpy as np
from scipy import sparse
import core

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def small(n=48):
    H = sparse.diags((np.full(n-1, .125), np.geomspace(2., 200., n), np.full(n-1, .125)),
                     (-1, 0, 1), shape=(n, n), format='csr', dtype=np.float32)
    chi = np.asarray(3. + np.sin(np.arange(n)*.73), dtype=np.float32)
    B = np.divide(np.float32(1), H.diagonal(), dtype=np.float32)
    return H, chi, B, B.copy()


def bits(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and np.array_equal(a.view(np.uint32), b.view(np.uint32))


def independent_tree(H, x):
    result = []
    for row in range(H.shape[0]):
        terms = [np.multiply(H.data[j], x[H.indices[j]], dtype=np.float32)
                 for j in range(H.indptr[row], H.indptr[row+1])]
        width = 1
        while width < len(terms):
            width *= 2
        terms += [np.float32(0)]*(width-len(terms))
        while len(terms) > 1:
            terms = [np.add(terms[j], terms[j+1], dtype=np.float32) for j in range(0, len(terms), 2)]
        result.append(terms[0])
    return np.asarray(result, dtype=np.float32)


class Tests(unittest.TestCase):
    def test_pairwise_rows_padding_and_signed_bits(self):
        indptr = np.asarray([0, 0, 1, 4, 9, 11], dtype=np.int32)
        indices = np.asarray([0, 0, 1, 4, 0, 1, 2, 3, 4, 1, 3], dtype=np.int32)
        values = np.asarray([1, 1, -1, 2, .5, 2, -1, 3, 4, -2, 1], dtype=np.float32)
        H = sparse.csr_matrix((values, indices, indptr), shape=(5, 5))
        x = np.asarray([-0., 2**-30, -2**20, 4., -3.], dtype=np.float32)
        tree = core.PairwiseRows(H)
        self.assertTrue(bits(tree(x), independent_tree(H, x)))
        self.assertEqual(tree.active_products, 11)
        self.assertEqual(tree.additions, 11)
        self.assertEqual(tree.padding, 5)
        self.assertEqual(tree.maximum_width, 8)
        self.assertEqual(tree.scratch_bytes_per_processed_row, 32)
        self.assertEqual(tree(x)[0].view(np.uint32), 0)

    def test_cancellation_produces_actual_association_difference(self):
        H = sparse.csr_matrix(np.asarray([[1., 1., 1., 1.], [0., 1., 0., 0.],
                                        [0., 0., 1., 0.], [0., 0., 0., 1.]], dtype=np.float32))
        x = np.asarray([2**24, 1., 1., -2**24], dtype=np.float32)
        self.assertEqual((H@x)[0], np.float32(0))
        self.assertEqual(core.PairwiseRows(H)(x)[0], np.float32(1))
        self.assertEqual(np.sum(x.astype(np.float64)), 2.)

    def test_pairwise_matches_scalar_reference_many_small_rows(self):
        rng = np.random.default_rng(11)
        raw = rng.normal(size=(19, 19)).astype(np.float32)
        raw[rng.random(raw.shape) < .65] = 0
        H = sparse.csr_matrix(raw)
        for _ in range(7):
            x = rng.normal(size=19).astype(np.float32)
            self.assertTrue(bits(core.PairwiseRows(H)(x), independent_tree(H, x)))

    def test_reference_and_wider_arithmetic_absent_from_core(self):
        text = (HERE/'core.py').read_text()
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, ('float64', 'fsum', 'linalg', 'load', 'load_npz'))
            if isinstance(node, ast.ImportFrom):
                self.assertEqual(node.module, 'collections')
            if isinstance(node, ast.Import):
                self.assertEqual([n.name for n in node.names], ['numpy'])
        names = core.iterate.__code__.co_varnames[:core.iterate.__code__.co_argcount]
        self.assertEqual(names, ('H', 'chi', 'B', 'w', 'arm', 'maxiter', 'state', 'guard'))

    def test_all_float_trace_decisions_and_inputs_remain_fp32(self):
        H, chi, B, w = small()
        before = (H.data.copy(), chi.copy(), B.copy(), w.copy())
        for arm in core.ARMS:
            q, stop, state = core.iterate(H, chi, B, w, arm, maxiter=4)
            self.assertEqual(stop['status'], 'ITERATION_CAP')
            self.assertEqual(q.dtype, np.float32)
            for key, value in core.arrays(state).items():
                self.assertEqual(value.dtype, np.int64 if key == 'ordinary_beta_step' else np.float32, key)
        self.assertTrue(all(bits(a, b) for a, b in zip(before, (H.data, chi, B, w))))

    def test_exact_one_step_candidate_and_no_extra_inverse(self):
        H = sparse.eye(4, format='csr', dtype=np.float32)*np.float32(2)
        chi = np.asarray([1., 0., -1., 0.], dtype=np.float32)
        B = np.full(4, .5, dtype=np.float32)
        for arm in core.ARMS:
            q, stop, state = core.iterate(H, chi, B, B.copy(), arm)
            self.assertEqual(stop['status'], 'ONLINE_CANDIDATE_RETURNED')
            self.assertTrue(bits(q, np.asarray([-.5, 0., .5, 0.], dtype=np.float32)))
            c = state['counts']
            self.assertEqual((c['completed_updates'], c['H32_krylov'], c['H32_checkpoint'], c['base_inverse_actions']), (1, 1, 1, 1))
            self.assertEqual(c['global_scalar_reductions_fp32'], 21)
            self.assertEqual(c['restarts'], 0)
            self.assertNotIn('ordinary_beta', state['trace'])

    def test_zero_projected_rhs_is_checked_without_inverse(self):
        H, chi, B, w = small(6)
        chi.fill(5.)
        for arm in core.ARMS:
            q, stop, state = core.iterate(H, chi, B, w, arm)
            self.assertEqual(stop['status'], 'ONLINE_CANDIDATE_RETURNED')
            self.assertTrue(np.all(q == 0))
            self.assertEqual(state['counts']['H32_krylov'], 0)
            self.assertEqual(state['counts']['H32_checkpoint'], 1)
            self.assertEqual(state['counts']['base_inverse_actions'], 0)
            self.assertEqual(state['endpoint_online']['xi_online'], 0.)
            self.assertEqual(state['counts']['global_scalar_reductions_fp32'], 11)

    def test_original_qualified_r32_noncheckpoint_prefix_is_identical(self):
        source = HERE.parent/'fp32_projected_stabilization_v1/stabilize.py'
        self.assertEqual(digest(source), 'c99f0169d5852b356b63d91e2b2a59386fb6aeade3fa0fe948e270699d17efa8')
        spec = importlib.util.spec_from_file_location('tiny_prior_stabilize', source)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        helper = types.SimpleNamespace(apply_base=lambda B, perm, r: np.multiply(B, r, dtype=np.float32))
        H, chi, B, w = small()
        with patch.object(old, 'helpers', return_value=(None, helper)):
            _, _, prior = old.iterate(H, chi, B, np.arange(len(chi)), w, 'R32', 1e-6, maxiter=8)
        for arm in core.ARMS:
            _, _, actual = core.iterate(H, chi, B, w, arm, maxiter=8)
            for key in ('initial_r', 'prec_r', 'prec_y', 'prec_z', 'prec_rho', 'step_q_before', 'step_r_before',
                        'step_p_candidate', 'step_rho', 'step_p', 'step_Hp', 'step_pHp', 'step_PHp', 'step_pPHp',
                        'step_alpha', 'step_q_after', 'step_r_after', 'step_recursive_eta', 'ordinary_beta',
                        'checkpoint_q_before', 'checkpoint_q_after'):
                self.assertTrue(bits(np.asarray(actual['trace'][key]), np.asarray(prior['trace'][key])), key)

    def test_period_candidate_cap_coalescing_and_restart_consistency(self):
        original = core.Ops.norm
        calls = {'recursive': 0}
        def injected(op, v, purpose):
            result = original(op, v, purpose)
            if purpose == 'recursive_norm':
                calls['recursive'] += 1
                if calls['recursive'] == 16:
                    return np.float32(0)
            return result
        H, chi, B, w = small(64)
        H = sparse.diags((np.full(63, -.99), np.full(64, 2.), np.full(63, -.99)),
                         (-1, 0, 1), format='csr', dtype=np.float32)
        B = np.full(64, .5, dtype=np.float32)
        w = B.copy()
        with patch.object(core.Ops, 'norm', injected):
            _, stop, state = core.iterate(H, chi, B, w, 'pairwise', maxiter=17)
        self.assertEqual(stop['status'], 'ITERATION_CAP')
        self.assertEqual([c['step'] for c in state['checkpoints']], [16, 17])
        self.assertEqual(state['checkpoints'][0]['reasons'], ['PERIOD16', 'RECURSIVE_CANDIDATE'])
        self.assertTrue(state['checkpoints'][0]['restart'])
        self.assertEqual(state['counts']['H32_checkpoint'], 2)
        self.assertNotIn(16, np.asarray(state['trace']['ordinary_beta_step']).tolist())
        self.assertTrue(bits(state['trace']['step_r_before'][16], state['trace']['checkpoint_r_fresh32'][0]))
        self.assertTrue(bits(state['trace']['step_q_before'][16], state['trace']['checkpoint_q_after'][0]))
        self.assertEqual(state['preconditioners'][16]['origin'], 'RESTART')
        self.assertEqual(core.reasons(16, np.float32(0), 16), ['PERIOD16', 'RECURSIVE_CANDIDATE', 'CAP'])
        self.assertEqual(state['counts']['global_scalar_reductions_fp32'], 10*17+4+7*2)

    def test_online_false_candidate_is_returned_without_reference_feedback(self):
        original_norm, original_online = core.Ops.norm, core.Ops.online
        def candidate(op, v, purpose):
            result = original_norm(op, v, purpose)
            return np.float32(0) if purpose == 'recursive_norm' else result
        def false_online(op, q, den):
            values = list(original_online(op, q, den))
            values[3], values[6] = np.float32(0), np.float32(0)
            return tuple(values)
        H, chi, B, w = small()
        with patch.object(core.Ops, 'norm', candidate), patch.object(core.Ops, 'online', false_online):
            q, stop, state = core.iterate(H, chi, B, w, 'csr')
        self.assertEqual(stop['status'], 'ONLINE_CANDIDATE_RETURNED')
        self.assertEqual(state['counts']['completed_updates'], 1)
        true = H.astype(np.float64)@q.astype(np.float64)+chi.astype(np.float64)
        true -= np.mean(true)
        den = np.linalg.norm(chi.astype(np.float64)-np.mean(chi.astype(np.float64)))
        self.assertGreater(np.linalg.norm(true)/den, 1e-6)
        self.assertEqual(state['counts']['restarts'], 0)

    def test_ordinary_cap_counts_each_actual_operator_and_tree(self):
        H, chi, B, w = small()
        for arm in core.ARMS:
            _, stop, state = core.iterate(H, chi, B, w, arm, maxiter=3)
            self.assertEqual(stop['status'], 'ITERATION_CAP')
            c = state['counts']
            self.assertEqual(c['H32_krylov'], 3)
            self.assertEqual(c['H32_checkpoint'], 1)
            self.assertEqual(c['base_inverse_actions'], 3)
            self.assertEqual(c['coefficient_multiplications_krylov'], 3*H.nnz)
            self.assertEqual(c['coefficient_multiplications_checkpoint'], H.nnz)
            self.assertEqual(c['global_scalar_reductions_fp32'], 41)
            self.assertEqual(c['pairwise_tree_additions_checkpoint'], core.PairwiseRows(H).additions if arm == 'pairwise' else 0)
            self.assertEqual(c['restarts'], 0)

    def test_numerical_breakdown_preserves_partial_curvature_state(self):
        H = -sparse.eye(4, format='csr', dtype=np.float32)
        chi = np.asarray([1, -1, 0, 0], dtype=np.float32)
        B = np.ones(4, dtype=np.float32)
        state = {}
        with self.assertRaises(core.NumericalBreakdown):
            core.iterate(H, chi, B, B.copy(), 'csr', state=state)
        self.assertEqual(state['counts']['H32_krylov'], 1)
        self.assertEqual(state['counts']['completed_updates'], 0)
        self.assertFalse(state['steps'][0]['completed'])
        self.assertLess(state['trace']['step_pHp'][0], 0)
        self.assertIn('step_Hp', core.arrays(state))

    def test_contract_failures_are_not_numerical_breakdowns(self):
        H, chi, B, w = small()
        cases = [lambda: core.iterate(H, chi, B, w, 'other'),
                 lambda: core.iterate(H.astype(np.float64), chi, B, w, 'csr'),
                 lambda: core.iterate(H, chi, B, w[:-1], 'csr'),
                 lambda: core.iterate(H, chi, B, w, 'csr', maxiter=True),
                 lambda: core.iterate(H, chi, B, w, 'csr', maxiter=201)]
        for call in cases:
            with self.subTest(call=call):
                try:
                    call()
                except ValueError as exc:
                    self.assertNotIsInstance(exc, core.NumericalBreakdown)
                else:
                    self.fail('Invalid contract accepted')

    def test_guard_timeout_is_preserved_without_retry(self):
        H, chi, B, w = small()
        calls = [0]
        state = {}
        def guard():
            calls[0] += 1
            if calls[0] == 3:
                raise TimeoutError('synthetic bound')
        with self.assertRaises(TimeoutError):
            core.iterate(H, chi, B, w, 'csr', maxiter=9, state=state, guard=guard)
        self.assertEqual(calls[0], 3)
        self.assertEqual(state['counts']['completed_updates'], 1)
        self.assertEqual(len(state['steps']), 1)
        self.assertTrue(np.isfinite(core.arrays(state)['last_q']).all())

    def test_nonfinite_input_and_arithmetic_fail_closed(self):
        H, chi, B, w = small()
        chi[0] = np.inf
        with self.assertRaises(ValueError) as raised:
            core.iterate(H, chi, B, w, 'csr')
        self.assertNotIsInstance(raised.exception, core.NumericalBreakdown)
        H, chi, B, w = small()
        op = core.Ops(H, chi, B, w, 'pairwise')
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            with self.assertRaises(FloatingPointError):
                op.online(np.full(len(chi), np.finfo(np.float32).max, dtype=np.float32), np.float32(1))


class TimedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def startTest(self, test):
        self._start_cpu, self._start_wall = time.process_time(), time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        self.records.append(dict(test=test.id(), process_cpu_seconds=time.process_time()-self._start_cpu,
                                 wall_seconds=time.perf_counter()-self._start_wall))
        super().stopTest(test)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    pins = {name: digest(HERE/name) for name in ('core.py', 'test_core.py')}
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=TimedResult).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (args.output/'tests.txt').open('x', encoding='utf8') as file:
        file.write(stream.getvalue())
    receipt = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests_run=result.testsRun,
        failures=[(t.id(), message) for t, message in result.failures],
        errors=[(t.id(), message) for t, message in result.errors], test_receipts=result.records,
        process_cpu_seconds=time.process_time()-PROCESS_START, wall_seconds=time.perf_counter()-WALL_START,
        thread_environment={key: os.environ[key] for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
        scripts_before=pins, scripts_after={name: digest(HERE/name) for name in pins},
        source_cases=0, source_preparations=0, simulator_operations=0,
        native_2d_pairwise_association_implemented=False,
        scope='Synthetic host-only; complete-row tree does not model native distributed row reduction.')
    with (args.output/'result.json').open('x', encoding='utf8') as file:
        json.dump(receipt, file, indent=2, allow_nan=False)
    print(stream.getvalue())
    print(json.dumps({key: receipt[key] for key in ('status', 'tests_run', 'process_cpu_seconds', 'wall_seconds')}))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
