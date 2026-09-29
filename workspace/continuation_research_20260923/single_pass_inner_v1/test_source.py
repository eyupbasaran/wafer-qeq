"""Small synthetic-only checks of the exact two-literal recurrence ablation."""
import os
for _k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_k]='1'
import ast
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
import prepare as p

def load_candidate():
    sys.path.insert(0,str(p.HERE/'candidate-v1/code'))
    spec=importlib.util.spec_from_file_location('single_inner_core',p.HERE/'candidate-v1/code/core.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources,cls.inputs=p.source_files();cls.changed=p.transform(cls.sources['core.py'])
        cls.core=load_candidate()
    def test_exact_two_edits_and_inverse(self):
        raw=self.changed
        for old,new in reversed(p.EDITS):
            self.assertEqual(raw.count(new.encode()),1);raw=raw.replace(new.encode(),old.encode(),1)
        self.assertEqual(raw,self.sources['core.py'])
        self.assertEqual(self.changed,(p.HERE/'candidate-v1/code/core.py').read_bytes())
    def test_helpers_and_every_other_function_unchanged(self):
        for name in ('blocked_model.py','kahan_model.py'):
            self.assertEqual((p.HERE/'candidate-v1/code'/name).read_bytes(),self.sources[name])
        old=ast.parse(self.sources['core.py']);new=ast.parse(self.changed)
        oldnodes={n.name:ast.dump(n) for n in old.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        newnodes={n.name:ast.dump(n) for n in new.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        self.assertEqual({k for k in oldnodes if oldnodes[k]!=newnodes[k]},{'iterate'})
    def test_all_other_projection_counts_preserved(self):
        code=self.changed.decode()
        for text in ("op.project(chi, 'initial', 2)","op.project(q, 'charge_checkpoint', 2)",
                     "self.project(raw, 'replacement', 2)","op.project(hp, 'operator')"):
            self.assertIn(text,code)
        self.assertIn("op.dot(p, hp, 'pHp')",code);self.assertIn("op.dot(p, v, 'pPHp')",code)
        self.assertEqual(self.core.MAXITER,200);self.assertEqual(self.core.PERIOD,16)
        self.assertEqual(self.core.ONLINE_TOL,np.float32(5e-7));self.assertEqual(self.core.U32,np.float32(2**-24))
    def test_frozen_plan_has_no_reference_input(self):
        plan=json.loads((p.HERE/'plan.json').read_bytes())
        self.assertEqual(set(plan['inputs']),set(p.INPUTS))
        self.assertEqual(plan['frame'],997);self.assertEqual(plan['nnz'],1259670)
        self.assertFalse(plan['baseline_rerun']);self.assertTrue(plan['reference_free_control_flow'])
        for name in plan['inputs']:self.assertNotIn('reference',name)
    def test_driver_does_not_load_reference_or_run_on_import(self):
        raw=(p.HERE/'run_case.py').read_text();tree=ast.parse(raw)
        self.assertNotIn('audit_inputs',raw);self.assertNotIn('screen_numerics',raw)
        self.assertNotIn('subprocess',raw);self.assertNotIn('cerebras',raw)
        self.assertIn("output.mkdir(exist_ok=False)",raw)
        self.assertFalse(any(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
            and isinstance(n.value.func,ast.Name) and n.value.func.id=='main' for n in tree.body))
    def test_small_nonzero_problem_one_pass_inner_and_p2_checkpoint(self):
        h=sparse.diags(np.array([2,3,5,7],dtype=np.float32),format='csr')
        chi=np.array([2,-1,3,-4],dtype=np.float32);b=np.reciprocal(h.diagonal(),dtype=np.float32)
        q,stop,state=self.core.iterate(h,chi,b,b.copy(),'kahan_hq',maxiter=12)
        self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED')
        counts=state['counts'];k=counts['completed_updates'];checks=len(state['checkpoints'])
        self.assertEqual(counts['projection32_search'],k);self.assertEqual(counts['projection32_residual'],k)
        self.assertEqual(counts['projection32_initial'],2)
        self.assertEqual(counts['projection32_charge_checkpoint'],2*checks)
        self.assertEqual(counts['projection32_replacement'],2*checks)
        self.assertEqual(counts['global_scalar_reductions_fp32'],8*k+4+7*checks)
        self.assertEqual(q.dtype,np.float32);self.assertEqual(state['op'].kahan.n,4)
        g=h.astype(np.float64)@q.astype(np.float64)+chi;g-=np.mean(g)
        self.assertLess(np.linalg.norm(g)/np.linalg.norm(chi-np.mean(chi)),1e-6)
    def test_zero_projected_rhs_preserved(self):
        h=sparse.eye(3,dtype=np.float32,format='csr');chi=np.ones(3,dtype=np.float32);b=chi.copy()
        q,stop,state=self.core.iterate(h,chi,b,b,'kahan_hq',maxiter=2)
        self.assertEqual(stop['reason'],'ZERO_PROJECTED_RHS');self.assertTrue(np.array_equal(q,np.zeros(3,dtype=np.float32)))
        self.assertEqual(state['counts']['projection32_search'],0)
        self.assertEqual(state['counts']['projection32_charge_checkpoint'],2)
    def test_guard_and_caps_remain_fail_closed(self):
        h=sparse.eye(2,dtype=np.float32,format='csr');v=np.ones(2,dtype=np.float32)
        with self.assertRaises(ValueError):self.core.iterate(h,v,v,v,'kahan_hq',maxiter=201)
        def expired():raise TimeoutError('synthetic cap')
        with self.assertRaises(TimeoutError):self.core.iterate(h,v,v,v,'kahan_hq',guard=expired)
    def test_preparation_no_clobber(self):
        with self.assertRaises(ValueError):p.prepare()

if __name__=='__main__':unittest.main(verbosity=2)
