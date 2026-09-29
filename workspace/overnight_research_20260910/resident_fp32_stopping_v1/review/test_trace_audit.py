"""Synthetic-only independent audit controls; never reads source bundles."""
import time
START_WALL = time.perf_counter()
START_CPU = time.process_time()
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
from audit_trace import audit_trace, pairwise_rows, same, true_quality

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('reviewed_resident_core', ROOT/'core.py')
core = importlib.util.module_from_spec(spec); spec.loader.exec_module(core)


def synthetic(arm='csr', cap=48, zero=False):
    n = 40
    H = sparse.diags([np.full(n-1, -1, dtype=np.float32), np.full(n, 2.01, dtype=np.float32),
                      np.full(n-1, -1, dtype=np.float32)], [-1,0,1], format='csr', dtype=np.float32)
    chi = np.sin(np.arange(n)).astype(np.float32) if not zero else np.full(n, 2, dtype=np.float32)
    B = np.divide(np.float32(1), H.diagonal(), dtype=np.float32)
    q, stop, state = core.iterate(H, chi, B, B.copy(), arm, maxiter=cap)
    record = dict(status=stop['status'], steps=copy.deepcopy(state['steps']),
        checkpoints=copy.deepcopy(state['checkpoints']), preconditioner_events=copy.deepcopy(state['preconditioners']),
        counts=dict(state['counts']))
    arrays = core.arrays(state)
    # Only this independent after-return synthetic audit constructs a reference.
    K = np.block([[H.toarray().astype(float), np.ones((n,1))], [np.ones((1,n)), np.zeros((1,1))]])
    qref = np.linalg.solve(K, np.r_[-chi.astype(float), 0])[:n]
    return H, chi, B, arrays, record, qref, cap


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.csr = synthetic()
        cls.pair = synthetic('pairwise')

    def checked(self, case, arm='csr'):
        H, chi, B, a, r, ref, cap = case
        return audit_trace(H, chi, B, B.copy(), arm, a, r, cap, ref)

    def test_01_both_complete_fixed_synthetic_arms(self):
        for arm, case in [('csr', self.csr), ('pairwise', self.pair)]:
            result = self.checked(case, arm)
            self.assertGreaterEqual(result['checkpoints'], 2)
            self.assertGreaterEqual(result['restarts'], 1)
            self.assertGreater(result['beta_steps'], 0)
            self.assertIsNotNone(result['endpoint_quality'])

    def test_02_cap_and_zero_are_terminal(self):
        capped = self.checked(synthetic(cap=1))
        self.assertEqual(capped['updates'], 1)
        self.assertEqual(capped['restarts'], 0)
        self.assertIsNone(capped['first_online_step'])
        zero = self.checked(synthetic(zero=True))
        self.assertEqual(zero['updates'], 0)
        self.assertEqual(zero['first_online_step'], 0)
        self.assertEqual(zero['endpoint_quality']['xi_true'], 0.0)

    def test_03_pairwise_padding_and_association(self):
        H = sparse.csr_matrix(np.array([[2**24,1,1,-2**24], [1,2,3,0], [0,0,0,0], [0,0,0,2]], dtype=np.float32))
        x = np.ones(4, dtype=np.float32)
        expected = np.array([1,6,0,2], dtype=np.float32)
        same(pairwise_rows(H, x), expected, 'independent tree example')
        same(core.PairwiseRows(H)(x), expected, 'production tree example')
        self.assertEqual(core.PairwiseRows(H).active_products, 8)
        self.assertEqual(core.PairwiseRows(H).additions, 6)
        self.assertEqual(core.PairwiseRows(H).padding, 2)

    def test_04_trace_and_decision_corruptions_are_rejected(self):
        mutations = [
            lambda a,r: a['step_Hp'].__setitem__((0,0), np.nextafter(a['step_Hp'][0,0], np.float32(np.inf))),
            lambda a,r: a['checkpoint_Hq32'].__setitem__((0,0), np.nextafter(a['checkpoint_Hq32'][0,0], np.float32(np.inf))),
            lambda a,r: a['checkpoint_eta32'].__setitem__(0, np.float32(0)),
            lambda a,r: a['checkpoint_q_after'].__setitem__((0,0), np.float32(1)),
            lambda a,r: a['ordinary_beta_step'].__setitem__(0, 999),
            lambda a,r: a['replacement_r32'].__setitem__((0,0), np.float32(1)),
            lambda a,r: r['checkpoints'][0].__setitem__('online_candidate', True),
            lambda a,r: r['checkpoints'][0].__setitem__('reasons', ['CAP']),
            lambda a,r: r['checkpoints'][0]['counts_after_restart'].__setitem__('restarts', 999),
            lambda a,r: r['counts'].__setitem__('H32_checkpoint', 999),
            lambda a,r: r.__setitem__('status', 'ONLINE_CANDIDATE_RETURNED'),
            lambda a,r: r['preconditioner_events'][0].__setitem__('origin', 'REFERENCE_ORACLE'),
            lambda a,r: a.__setitem__('last_q', a['last_q'].astype(np.float64)),
        ]
        H, chi, B, original, rec, ref, cap = self.csr
        for mutate in mutations:
            a, r = copy.deepcopy(original), copy.deepcopy(rec)
            mutate(a, r)
            with self.assertRaises((AssertionError, IndexError, KeyError)):
                audit_trace(H, chi, B, B.copy(), 'csr', a, r, cap, ref)

    def test_05_reference_is_not_a_solver_argument_or_loader(self):
        tree = ast.parse((ROOT/'core.py').read_text(encoding='utf8'))
        fn = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'iterate')
        self.assertEqual([a.arg for a in fn.args.args], ['H','chi','B','w','arm','maxiter','state','guard'])
        forbidden = {'load', 'load_npz', 'open', 'read_bytes', 'read_text', 'float64', 'solve', 'spsolve', 'eigsh'}
        names = {x.attr for x in ast.walk(tree) if isinstance(x, ast.Attribute)}
        names |= {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)}
        self.assertFalse(names & forbidden)
        self.assertFalse(any(isinstance(x, (ast.Import, ast.ImportFrom)) and
            ('screen' in ast.unparse(x) or 'prepare' in ast.unparse(x)) for x in ast.walk(tree)))


def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True); args = p.parse_args()
    args.output.mkdir()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests=result.testsRun,
        failures=[(str(t), msg) for t,msg in result.failures+result.errors],
        scope='Synthetic 40-row matrices only; no source bundle or source trajectory',
        wall_seconds=time.perf_counter()-START_WALL, cpu_seconds=time.process_time()-START_CPU,
        whole_process_cpu_seconds=time.process_time(),
        scripts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
          [Path(__file__), Path(__file__).with_name('audit_trace.py'), ROOT/'core.py']})
    with (args.output/'result.json').open('x', encoding='utf8') as f: json.dump(record, f, indent=2)
    print(json.dumps(record)); return 0 if result.wasSuccessful() else 2

if __name__ == '__main__': raise SystemExit(main())
