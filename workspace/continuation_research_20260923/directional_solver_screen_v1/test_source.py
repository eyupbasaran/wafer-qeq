"""Tiny synthetic matrices and source checks only; no frame997 execution."""
import ast
import copy
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import adapter
import prepare
import run_case

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        modules,inputs,dependencies=prepare.source_bindings()
        cls.plan=dict(core_modules=modules,inputs=inputs,dependencies=dependencies,cases=list(prepare.CASES))

    def numerics(self):return run_case.load_numerics(self.plan)

    def toy(self):
        h=sparse.eye(2,format='csr',dtype='f4');chi=np.asarray([-1,1],dtype='f4');b=np.ones(2,dtype='f4')
        return h,chi,b

    def modeled(self,h,v,own,owner):
        self.assertIn((own,owner),adapter.ASSOCIATIONS)
        counts={'north':np.asarray([[h.nnz]],dtype='i4'),'south':np.asarray([[0]],dtype='i4')}
        return h@v,counts,{}

    def test_exact_parent_modules_and_inputs_read_only(self):
        self.assertEqual(self.plan['core_modules']['core.py']['sha256'],
            'eb91cc621b2a1ffe6a8cc852bf4cc85ea425480ed5b8cc0f22976cc24ab4feba')
        self.assertEqual(self.plan['inputs']['h32_csr.npz']['sha256'],
            '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421')
        self.assertEqual(set(self.plan['inputs']),{'h32_csr.npz','solver-inputs.npz','permutation.npz'})

    def test_only_Hproduct_is_overridden(self):
        core,_,_=self.numerics();base=core.Ops
        derived=adapter.make_ops(base,self.modeled,'checkpoint_only','north','ascending',lambda:None)
        self.assertEqual({n for n in derived.__dict__ if not n.startswith('__')},{'Hproduct'})
        for name in ('sum32','dot','div','norm','mul','add','sub','neg','project','precondition','online','__init__'):
            self.assertIs(getattr(derived,name),getattr(base,name))

    def test_checkpoint_only_retains_csr_Hp_and_models_Hq(self):
        core,_,_=self.numerics();h,chi,b=self.toy();seen=[]
        def model(*args):seen.append(args[2:]);return self.modeled(*args)
        core.Ops=adapter.make_ops(core.Ops,model,'checkpoint_only','north','ascending',lambda:None)
        op=core.Ops(h,chi,b,b,'csr')
        np.testing.assert_array_equal(op.Hproduct(chi,'krylov'),chi)
        np.testing.assert_array_equal(op.Hproduct(chi,'checkpoint'),chi)
        self.assertEqual(seen,[('north','ascending')]);self.assertEqual(op.count['H32_krylov'],1)
        self.assertEqual(op.count['H32_checkpoint'],1);self.assertEqual(op.count['csr_products_krylov'],1)
        self.assertEqual(op.count['directional_model_calls_requested'],1)
        self.assertEqual(op.count['directional_model_calls_completed'],1)
        self.assertEqual(op.count['directional_neumaier_products_checkpoint'],1)
        self.assertEqual(op.count['kahan_products_checkpoint'],0)

    def test_all_products_routes_both_purposes_and_keeps_H_ledger(self):
        core,_,_=self.numerics();h,chi,b=self.toy()
        op=adapter.make_ops(core.Ops,self.modeled,'all_products','south','descending',lambda:None)(h,chi,b,b,'csr')
        for purpose in ('krylov','checkpoint'):np.testing.assert_array_equal(op.Hproduct(chi,purpose),chi)
        self.assertEqual(op.count['directional_model_calls_requested'],2)
        self.assertEqual(op.count['directional_model_calls_completed'],2)
        self.assertEqual(op.count['H32_krylov'],op.count['H32_checkpoint'])
        self.assertEqual(op.count['csr_products_krylov'],0)
        self.assertEqual([r['purpose'] for r in op.directional_model_calls],['krylov','checkpoint'])

    def test_failed_model_is_counted_without_fallback(self):
        core,_,_=self.numerics();h,chi,b=self.toy()
        def broken(*args):raise ValueError('synthetic unsupported intermediate')
        op=adapter.make_ops(core.Ops,broken,'all_products','north','ascending',lambda:None)(h,chi,b,b,'csr')
        with self.assertRaisesRegex(ValueError,'synthetic'):op.Hproduct(chi,'krylov')
        self.assertEqual(op.count['H32_krylov'],1);self.assertEqual(op.count['directional_model_calls_requested'],1)
        self.assertEqual(op.count['directional_model_calls_completed'],0)
        self.assertFalse(op.directional_model_calls[0]['completed']);self.assertEqual(op.count['csr_products_krylov'],0)

    def test_tiny_cold_recurrence_all_four_modes_with_mock_product(self):
        for case in prepare.CASES:
            core,_,_=self.numerics();h,chi,b=self.toy();state={}
            core.Ops=adapter.make_ops(core.Ops,self.modeled,case['mode'],case['own'],case['owner'],lambda:None)
            q,stop,state=core.iterate(h,chi,b,b,'csr',maxiter=200,state=state)
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');np.testing.assert_array_equal(q,-chi)
            self.assertEqual(state['counts']['completed_updates'],1)
            self.assertEqual(state['counts']['H32_krylov'],1);self.assertEqual(state['counts']['H32_checkpoint'],1)
            self.assertEqual(state['counts']['global_scalar_reductions_fp32'],19)
            self.assertEqual(state['counts']['directional_model_calls_completed'],1 if case['mode']=='checkpoint_only' else 2)
            self.assertIn('step_Hp',core.arrays(state));self.assertIn('checkpoint_Hq32',core.arrays(state))

    def test_partial_trace_survives_model_failure_at_checkpoint(self):
        core,_,_=self.numerics();h,chi,b=self.toy();state={}
        def broken(*args):raise ValueError('synthetic checkpoint failure')
        core.Ops=adapter.make_ops(core.Ops,broken,'checkpoint_only','north','ascending',lambda:None)
        with self.assertRaises(ValueError):core.iterate(h,chi,b,b,'csr',state=state)
        arrays=core.arrays(state)
        self.assertEqual(state['counts']['completed_updates'],1)
        self.assertIn('step_Hp',arrays);self.assertIn('checkpoint_q_after',arrays)
        self.assertFalse(state['op'].directional_model_calls[0]['completed'])

    def test_tiny_actual_directional_model_no_reference_loader(self):
        _,model,_=self.numerics()
        h=sparse.csr_matrix(np.asarray([[2,1,0,0],[1,3,1,0],[0,1,4,1],[0,0,1,2]],dtype='f4'))
        v=np.asarray([1,-2,3,-4],dtype='f4')
        with patch.object(model.PRIMITIVE,'load_screen',side_effect=AssertionError('No numerical reference loader')):
            for own,owner in adapter.ASSOCIATIONS:
                answer,counts,_=model.modeled_spmv(h,v,own,owner,width=2,band=2,row_band=2,chunk=1)
                np.testing.assert_array_equal(answer,h@v)
                self.assertEqual(sum(int(a.sum()) for a in counts.values()),h.nnz)

    def test_no_unfrozen_case_or_cross_association(self):
        self.assertEqual(len(prepare.CASES),4)
        for case in prepare.CASES:self.assertEqual(run_case.select_case(self.plan,case['case_id']),case)
        with self.assertRaises(ValueError):run_case.select_case(self.plan,'invented')
        changed=copy.deepcopy(self.plan);changed['cases'][0]['own']='south'
        with self.assertRaises(ValueError):run_case.select_case(changed,changed['cases'][0]['case_id'])
        core,_,_=self.numerics()
        for mode,own,owner in [('unknown','north','ascending'),('all_products','north','descending')]:
            with self.assertRaises(ValueError):adapter.make_ops(core.Ops,self.modeled,mode,own,owner,lambda:None)

    def test_guard_and_model_term_checks_fail_closed(self):
        core,_,_=self.numerics();h,chi,b=self.toy()
        def expired():raise TimeoutError('synthetic cap')
        op=adapter.make_ops(core.Ops,self.modeled,'all_products','north','ascending',expired)(h,chi,b,b,'csr')
        with self.assertRaises(TimeoutError):op.Hproduct(chi,'krylov')
        self.assertFalse(op.count)
        def badcounts(h,v,own,owner):return h@v,{'north':np.asarray([0]),'south':np.asarray([0])},{}
        op=adapter.make_ops(core.Ops,badcounts,'all_products','north','ascending',lambda:None)(h,chi,b,b,'csr')
        with self.assertRaises(ValueError):op.Hproduct(chi,'krylov')
        self.assertEqual(op.count['directional_model_calls_completed'],0)

    def test_runner_has_one_iterate_and_no_remote_or_reference_path(self):
        raw=(prepare.HERE/'run_case.py').read_text();tree=ast.parse(raw)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='core' and n.func.attr=='iterate']
        self.assertEqual(len(calls),1)
        for token in ('subprocess','SdkRuntime','load_screen(',"audit_inputs",'q_reference','spsolve','cslc'):
            self.assertNotIn(token,raw)
        self.assertIn('>=110',raw);self.assertIn("output.mkdir(exist_ok=False)",raw)
        self.assertIn("with (output/'vectors.npz').open('xb')",raw)
        self.assertIn("with (output/'result.json').open('x'",raw)

if __name__=='__main__':unittest.main(verbosity=2)
