import ast
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import core

OLD_PATH = Path(__file__).resolve().parents[2]/'overnight_research_20260910/resident_fp32_stopping_v1/core.py'
spec = importlib.util.spec_from_file_location('preserved_resident_core', OLD_PATH)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


class CoreTests(unittest.TestCase):
    def test_unmodified_recurrence_source(self):
        before = ast.parse(OLD_PATH.read_text(encoding='utf-8'))
        after = ast.parse(Path(core.__file__).read_text(encoding='utf-8'))
        for name in ('iterate','reasons','save','PairwiseRows'):
            a = next(n for n in before.body if getattr(n, 'name', None) == name)
            b = next(n for n in after.body if getattr(n, 'name', None) == name)
            self.assertEqual(ast.dump(a, include_attributes=False), ast.dump(b, include_attributes=False), name)
        a = next(n for n in before.body if getattr(n, 'name', None) == 'Ops')
        b = next(n for n in after.body if getattr(n, 'name', None) == 'Ops')
        for method in a.body:
            if isinstance(method, ast.FunctionDef) and method.name not in ('__init__','Hproduct'):
                other = next(n for n in b.body if isinstance(n, ast.FunctionDef) and n.name == method.name)
                self.assertEqual(ast.dump(method, include_attributes=False), ast.dump(other, include_attributes=False))

    def test_old_tiny_modes_exact(self):
        n = 12
        H = sparse.diags(np.linspace(1, 7, n, dtype=np.float32), format='csr')
        chi = np.arange(n, dtype=np.float32)/np.float32(7)
        B = np.reciprocal(H.diagonal(), dtype=np.float32)
        for arm in ('csr','pairwise'):
            a, stop_a, state_a = old.iterate(H, chi, B, B.copy(), arm, maxiter=3)
            b, stop_b, state_b = core.iterate(H, chi, B, B.copy(), arm, maxiter=3)
            self.assertEqual(stop_a, stop_b)
            self.assertEqual(dict(state_a['counts']), dict(state_b['counts']))
            za, zb = old.arrays(state_a), core.arrays(state_b)
            self.assertEqual(za.keys(), zb.keys())
            for key in za:
                self.assertEqual(za[key].tobytes(), zb[key].tobytes(), key)

    def test_synthetic_blocked_cap_and_array_contract(self):
        n = 3000  # Fixed40x75 geometry; synthetic diagonal only, no source matrix.
        H = sparse.diags(np.linspace(2, 9, n, dtype=np.float32), format='csr')
        chi = np.sin(np.arange(n, dtype=np.float32)).astype(np.float32)
        B = np.ones(n, dtype=np.float32)
        q, stop, state = core.iterate(H, chi, B, B.copy(), 'blocked', maxiter=3)
        self.assertEqual(stop['status'], 'ITERATION_CAP')
        self.assertEqual(state['counts']['completed_updates'], 3)
        self.assertEqual(state['counts']['H32_checkpoint'], 1)
        self.assertEqual(state['counts']['blocked_checkpoint_H_completed'], 1)
        self.assertEqual(state['counts']['local_block_products_completed'], 40)
        self.assertEqual(state['counts']['blocked_active_products_completed'], n)
        self.assertEqual(state['counts']['blocked_global_tree_additions_completed'], n*63)
        self.assertEqual(state['counts']['blocked_local_tree_additions_completed'], 0)
        z = core.arrays(state)
        self.assertEqual(z['checkpoint_block_partials'].shape, (1, n, 40))
        self.assertEqual(z['checkpoint_block_partials'].dtype, np.float32)
        expected = np.multiply(H.diagonal(), z['checkpoint_q_after'][0], dtype=np.float32)
        np.testing.assert_array_equal(z['checkpoint_Hq32'][0], expected)
        self.assertFalse(state['checkpoints'][-1]['restart'])

    def test_new_checkpoint_only_and_partial_failure(self):
        n = 3000
        H = sparse.eye(n, dtype=np.float32, format='csr')
        one = np.ones(n, dtype=np.float32)
        op = core.Ops(H, one, one, one, 'blocked')
        x = np.arange(n, dtype=np.float32)
        np.testing.assert_array_equal(op.Hproduct(x, 'krylov'), x)
        self.assertEqual(len(op.partial_history), 0)
        self.assertEqual(op.count['blocked_checkpoint_H_attempts'], 0)
        with patch.object(op.blocked, 'apply', side_effect=FloatingPointError('synthetic arithmetic failure')):
            with self.assertRaises(FloatingPointError):
                op.Hproduct(x, 'checkpoint')
        self.assertEqual(op.count['blocked_checkpoint_H_attempts'], 1)
        self.assertEqual(op.count['blocked_checkpoint_H_completed'], 0)
        self.assertEqual(len(op.partial_history), 0)


if __name__ == '__main__':
    unittest.main()
