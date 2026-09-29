"""Tiny synthetic arithmetic/source tests only; no actual frame997 case."""
import ast
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import adapter
import derive
import model
import prepare
import run_case

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.deps,cls.proof=prepare.source_bindings()
        cls.plan=dict(core_modules=cls.parent['core_modules'],dependencies=cls.deps,cases=list(prepare.CASES))

    def numerics(self):return run_case.load_numerics(self.plan)

    def test_exact_two_cases_and_thin_runner(self):
        self.assertEqual((prepare.HERE/'run_case.py').read_bytes(),derive.source())
        self.assertEqual([c['case_id'] for c in prepare.CASES],['fullrow-naive','fullrow-neumaier'])
        for case in prepare.CASES:
            self.assertEqual(run_case.select_case(self.plan,case['case_id']),case)
            self.assertFalse(case['owner_merge']);self.assertEqual(case['mode'],'checkpoint_only')
        with self.assertRaises(ValueError):run_case.select_case(self.plan,'extra')

    def test_cancellation_fullrow_direct_sole_partial(self):
        h=sparse.csr_matrix(np.asarray([[2**25,1,-2**25,1],[0,0,0,0],[0,2,3,0],[1,0,0,0]],dtype='f4'))
        q=np.ones(4,dtype='f4')
        with patch.object(model.P,'owner_merge',side_effect=AssertionError('No owner merge')), patch.object(model.P,'load_screen',side_effect=AssertionError('No reference')):
            naive,count=model.modeled_spmv(h,q,'naive');comp,cc=model.modeled_spmv(h,q,'neumaier')
        np.testing.assert_array_equal(naive,np.asarray([1,0,5,1],dtype='f4'))
        np.testing.assert_array_equal(comp,np.asarray([2,0,5,1],dtype='f4'))
        np.testing.assert_array_equal(count,np.asarray([4,0,2,1],dtype='i4'));np.testing.assert_array_equal(cc,count)

    def test_all_products_round_to_fp32_and_use_forward_rows(self):
        h=sparse.csr_matrix(np.eye(3,dtype='f4')*np.float32(1.0000001));q=np.full(3,1.0000001,dtype='f4')
        for arm in model.ARMS:
            with patch.object(model.P,'local_partials',wraps=model.P.local_partials) as call:
                actual,_=model.modeled_spmv(h,q,arm)
            self.assertEqual(call.call_args.args[2:],(arm,False));self.assertEqual(call.call_args.kwargs,dict(width=1,band=3))
            self.assertEqual(actual.tobytes(),np.multiply(h.diagonal(),q,dtype=np.float32).tobytes())
        with self.assertRaises(ValueError):model.modeled_spmv(h,q,'kahan')

    def test_only_Hproduct_changes_and_both_tiny_recurrences(self):
        for arm in model.ARMS:
            core,_,_=self.numerics();base=core.Ops
            cls=adapter.make_ops(base,model.modeled_spmv,arm,lambda:None)
            self.assertEqual({n for n in cls.__dict__ if not n.startswith('__')},{'Hproduct'})
            for name in ('sum32','dot','div','norm','project','precondition','online','__init__'):
                self.assertIs(getattr(cls,name),getattr(base,name))
            h=sparse.eye(4,format='csr',dtype='f4');chi=np.asarray([-1,1,-1,1],dtype='f4');b=np.ones(4,dtype='f4')
            core.Ops=cls;q,stop,state=core.iterate(h,chi,b,b,'csr',maxiter=200,state={})
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');np.testing.assert_array_equal(q,-chi)
            self.assertEqual(state['counts']['completed_updates'],1);self.assertEqual(state['counts']['global_scalar_reductions_fp32'],19)
            self.assertEqual(state['counts']['csr_products_krylov'],1);self.assertEqual(state['counts']['fullrow_model_calls_completed'],1)
            self.assertEqual(state['op'].fullrow_model_calls,[dict(index=1,purpose='checkpoint',arm=arm,
                accumulation_order='increasing_column',owner_merge=False,completed=True,coefficient_terms=4,rows_completed=4)])

    def test_model_failure_preserves_partial_trace_without_fallback(self):
        core,_,_=self.numerics();h=sparse.eye(4,format='csr',dtype='f4');chi=np.asarray([-1,1,-1,1],dtype='f4');b=np.ones(4,dtype='f4');state={}
        def fail(*args):raise ValueError('synthetic model failure')
        core.Ops=adapter.make_ops(core.Ops,fail,'naive',lambda:None)
        with self.assertRaises(ValueError):core.iterate(h,chi,b,b,'csr',maxiter=200,state=state)
        self.assertEqual(state['counts']['fullrow_model_calls_requested'],1);self.assertEqual(state['counts']['fullrow_model_calls_completed'],0)
        self.assertFalse(state['op'].fullrow_model_calls[0]['completed']);self.assertIn('step_Hp',core.arrays(state))

    def test_no_extra_execution_path_or_case_results(self):
        raw=(prepare.HERE/'run_case.py').read_text();tree=ast.parse(raw)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='core' and n.func.attr=='iterate']
        self.assertEqual(len(calls),1)
        for token in ('subprocess','SdkRuntime','load_screen(',"audit_inputs",'q_reference','spsolve','cslc'):self.assertNotIn(token,raw)
        self.assertIn('>=110',raw);self.assertIn('output.mkdir(exist_ok=False)',raw)
        self.assertFalse((prepare.HERE/'cases').exists(),'No actual case is permitted during tests')

if __name__=='__main__':
    import test_audit
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Tests),unittest.defaultTestLoader.loadTestsFromModule(test_audit)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
