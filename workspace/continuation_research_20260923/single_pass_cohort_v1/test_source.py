"""Source and tiny synthetic tests only; no temporal solver case."""
import os
for _k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_k]='1'
import ast
import importlib.util
import json
import sys
import unittest
from unittest import mock
import numpy as np
from scipy import sparse
import prepare as p
import run_case as rc
import run_batch as rb

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan_sha=rc.identity(p.HERE/'plan.json')['sha256'];cls.plan=rc.load_plan(cls.plan_sha)
    def test_fixed_eight_order_no_frame997(self):
        self.assertEqual(len(self.plan['cases']),8);self.assertEqual(self.plan['case_order'],list(rc.CASE_ORDER))
        self.assertEqual(self.plan['frames'],[998,1004,1010,1016]);self.assertFalse(self.plan['frame997_rerun'])
        self.assertEqual(self.plan['batch_seconds'],960)
    def test_each_pair_inputs_byte_identical_and_closed(self):
        for a,b in zip(self.plan['cases'][::2],self.plan['cases'][1::2]):
            self.assertEqual(a['inputs'],b['inputs']);self.assertEqual((a['inner_passes'],b['inner_passes']),(2,1))
            self.assertEqual(set(a['inputs']),{'h32_csr.npz','solver-inputs.npz','permutation.npz'})
            self.assertEqual(a['inputs']['permutation.npz']['sha256'],p.PERM_SHA)
    def test_source_hashes_helpers_and_only_two_edits(self):
        for arm in p.ARMS:
            for name,pin in self.plan['modules'][arm].items():self.assertEqual(rc.identity(p.HERE/'code-v1'/arm/name),pin)
        a=(p.HERE/'code-v1/baseline/core.py').read_bytes();b=(p.HERE/'code-v1/candidate/core.py').read_bytes()
        for old,new in ((b"p = op.project(p, 'search', 2)",b"p = op.project(p, 'search', 1)"),
            (b"'r_update'), 'residual', 2)",b"'r_update'), 'residual', 1)")):
            self.assertEqual(a.count(old),1);a=a.replace(old,new,1)
        self.assertEqual(a,b)
    def test_all_frozen_inputs_are_authenticated(self):
        for case in self.plan['cases']:rc.check_pins(self.plan,case)
    def test_no_reference_or_runtime_driver_access(self):
        text=(p.HERE/'run_case.py').read_text()
        for token in ('audit-inputs','reference-vectors','subprocess','cerebras','screen_numerics'):self.assertNotIn(token,text)
        self.assertIn('output.mkdir(exist_ok=False)',text)
        self.assertNotIn('iterate(', (p.HERE/'prepare.py').read_text())
    def test_wrong_case_and_pin_fail_before_run(self):
        with self.assertRaises(ValueError):rc.load_plan('0'*64)
        with self.assertRaises(ValueError):rc.get_case(self.plan,'frame-997-candidate')
        with self.assertRaises(ValueError):rc.get_case(self.plan,'../candidate')
    def test_two_arm_small_synthetic_counts(self):
        for arm,passes in (('baseline',2),('candidate',1)):
            sys.path.insert(0,str(p.HERE/'code-v1'/arm))
            spec=importlib.util.spec_from_file_location('tiny_'+arm,p.HERE/'code-v1'/arm/'core.py')
            core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
            h=sparse.diags(np.array([2,3,5,7],dtype=np.float32),format='csr');chi=np.array([2,-1,3,-4],dtype=np.float32)
            b=np.reciprocal(h.diagonal(),dtype=np.float32)
            _,stop,state=core.iterate(h,chi,b,b.copy(),'kahan_hq',maxiter=12)
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');c=state['counts'];k=c['completed_updates'];ck=len(state['checkpoints'])
            self.assertEqual(c['projection32_search'],passes*k);self.assertEqual(c['projection32_residual'],passes*k)
            self.assertEqual(c['projection32_initial'],2);self.assertEqual(c['projection32_charge_checkpoint'],2*ck)
            self.assertEqual(c['global_scalar_reductions_fp32'],(6+2*passes)*k+4+7*ck)
            self.assertEqual(core.ONLINE_TOL,np.float32(5e-7));self.assertEqual(core.U32,np.float32(2**-24))
    def test_batch_is_one_sequential_fixed_loop_no_retry(self):
        tree=ast.parse((p.HERE/'run_batch.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='main']
        self.assertEqual(len(calls),1)
        text=(p.HERE/'run_batch.py').read_text();self.assertIn("code=local.main()",text);self.assertIn("<=840",text)
        self.assertIn("cap['known_terminated']",text);self.assertNotIn('Thread',text)
    def test_preparation_no_clobber(self):
        with self.assertRaises(ValueError):p.prepare()

if __name__=='__main__':unittest.main(verbosity=2)
