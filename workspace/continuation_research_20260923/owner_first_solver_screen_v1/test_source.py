"""Small synthetic tests and source checks only; never run frame997 cases."""
import ast
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import adapter
import derive
import model
import prepare
import run_case

def function_body(text,name):
    start=text.index('fn '+name+'(') if 'fn '+name+'(' in text else text.index('task '+name+'(')
    first=text.index('{',start);depth=1;end=first+1
    while depth:
        if text[end]=='{':depth+=1
        elif text[end]=='}':depth-=1
        end+=1
    return text[start:end]

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.dependencies,cls.sources=prepare.source_bindings()
        cls.plan=dict(core_modules=cls.parent['core_modules'],dependencies=cls.dependencies,cases=list(prepare.CASES))

    def numerics(self):return run_case.load_numerics(self.plan)

    def test_fixed_four_cases_and_runner_derivation(self):
        self.assertEqual((prepare.HERE/'run_case.py').read_bytes(),derive.source())
        self.assertEqual([(c['arm'],c['owner_interleave']) for c in prepare.CASES],
            [('naive','east_then_west'),('naive','west_then_east'),('neumaier','east_then_west'),('neumaier','west_then_east')])
        for case in prepare.CASES:
            self.assertEqual(case['mode'],'checkpoint_only');self.assertEqual(case['own'],'north')
            self.assertEqual(run_case.select_case(self.plan,case['case_id']),case)
        with self.assertRaises(ValueError):run_case.select_case(self.plan,'extra-case')

    def test_every_owner_order_is_own_first_complete_and_train_preserving(self):
        for c in range(40):
            for interleave in model.INTERLEAVES:
                seq=model.owner_sequence(c,40,interleave)
                self.assertEqual(seq[0],c);self.assertEqual(sorted(seq),list(range(40)))
                self.assertEqual([x for x in seq if x>c],list(range(c+1,40)))
                self.assertEqual([x for x in seq if x<c],list(range(c-1,-1,-1)))
        self.assertEqual(model.owner_sequence(2,5,'east_then_west'),[2,3,4,1,0])
        self.assertEqual(model.owner_sequence(2,5,'west_then_east'),[2,1,0,3,4])

    def test_order_sensitive_owner_cancellation_has_distinct_ordinary_results(self):
        partials=np.tile(np.asarray([2**25,1,-2**25,1],dtype='f4'),(4,1));present=np.ones((4,4),dtype=bool)
        east,_=model.owner_merge(partials,present,'naive','east_then_west',row_band=4,chunk=1)
        west,_=model.owner_merge(partials,present,'naive','west_then_east',row_band=4,chunk=1)
        self.assertEqual(east[1],np.float32(0));self.assertEqual(west[1],np.float32(1))
        for order in model.INTERLEAVES:
            answer,_=model.owner_merge(partials,present,'neumaier',order,row_band=4,chunk=1)
            np.testing.assert_array_equal(answer,np.full(4,2,dtype='f4'))

    def test_sparse_absent_partials_are_skipped_but_present_zero_is_counted(self):
        partials=np.zeros((4,4),dtype='f4');present=np.zeros((4,4),dtype=bool)
        partials[0,3]=np.float32(7);present[0,3]=True;present[1,1]=True
        # An absent value must never leak into arithmetic.
        partials[2,0]=np.float32(123)
        for arm in model.ARMS:
            for order in model.INTERLEAVES:
                answer,counts=model.owner_merge(partials,present,arm,order,row_band=4,chunk=1)
                np.testing.assert_array_equal(answer,np.asarray([7,0,0,0],dtype='f4'))
                np.testing.assert_array_equal(counts,np.asarray([1,1,0,0],dtype='i4'))

    def test_local_exact_products_and_term_accounting_both_arms(self):
        h=sparse.csr_matrix(np.asarray([[2,1,0,0],[1,3,1,0],[0,1,4,1],[0,0,1,2]],dtype='f4'))
        q=np.asarray([1,-2,3,-4],dtype='f4')
        with patch.object(model.P,'load_screen',side_effect=AssertionError('No reference loader')):
            for arm in model.ARMS:
                for order in model.INTERLEAVES:
                    answer,counts,state=model.modeled_spmv(h,q,arm,order,width=2,band=2,row_band=2,chunk=1)
                    np.testing.assert_array_equal(answer,h@q)
                    self.assertEqual(sum(int(x.sum()) for x in counts.values()),h.nnz)
                    self.assertEqual(state['owner_partials_consumed'].dtype,np.int32)

    def test_compensated_local_pair_merge_matches_preserved_directional_model(self):
        path=prepare.PARENT.parent/'compensated_spmv_candidate_v1/directional_model/model.py'
        spec=importlib.util.spec_from_file_location('preserved_directional_test_model',path)
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
        h=sparse.csr_matrix(np.asarray([[2**25,1,-2**25,1],[1,2,3,4],[4,3,2,1],[1,0,-1,2]],dtype='f4'))
        q=np.ones(4,dtype='f4')
        actual,counts,state=model.local_partials(h,q,'neumaier',width=2,band=2,row_band=2,chunk=1)
        expected,oldcounts,oldstate=old.local_partials(h,q,'north',width=2,band=2,row_band=2,chunk=1)
        self.assertEqual(actual.tobytes(),expected.tobytes())
        for name in counts:self.assertEqual(counts[name].tobytes(),oldcounts[name].tobytes())
        for name in state:self.assertEqual(state[name].tobytes(),oldstate[name].tobytes())

    def test_rounding_is_FP32_before_naive_accumulation(self):
        h=sparse.csr_matrix(np.eye(4,dtype='f4')*np.float32(1.0000001));q=np.full(4,1.0000001,dtype='f4')
        expected=np.multiply(h.diagonal(),q,dtype=np.float32)
        for arm in model.ARMS:
            answer,_,_=model.modeled_spmv(h,q,arm,'east_then_west',width=2,band=2,row_band=2,chunk=1)
            self.assertEqual(answer.dtype,np.float32);self.assertEqual(answer.tobytes(),expected.tobytes())

    def test_source_proves_own_before_trains_and_both_arithmetic_arms(self):
        ordinary=Path(self.sources['ordinary']['pe']['path']).read_text()
        compensated=Path(self.sources['compensated']['pe']['path']).read_text()
        for raw in (ordinary,compensated):
            body=function_body(raw,'start_reduce')
            own=body.index('(y_local_buf.*)')
            self.assertLess(own,body.index('@activate(tx_west)'));self.assertLess(own,body.index('@activate(rx_east)'))
            self.assertIn('curr_tx_west_buf = 1;',body);self.assertIn('curr_tx_east_buf = 0;',body)
            for name,direction in [('rx_east_task','west'),('rx_west_task','east')]:
                body=function_body(raw,name)
                self.assertLess(body.index('reduce_local_'+direction+'();'),body.index('tx_'+direction+'_buf_ready[curr_rx_'))
        north=function_body(ordinary,'compute_north_fn');south=function_body(ordinary,'compute_south_fn')
        self.assertIn('i -= 1;',north);self.assertIn('(i += 1)',south)
        self.assertIn('const product: f32 = x_val *',north);self.assertIn('(y_vals_buf.*)[y_idx] += product;',south)
        self.assertIn('curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];',ordinary)
        merge=function_body(compensated,'start_reduce')
        fragments=['y_vals_north_buf[north_idx]','y_corr_north_buf[north_idx]','y_vals_south_buf[south_idx]','y_corr_south_buf[south_idx]']
        self.assertEqual([merge.index(x) for x in fragments],sorted(merge.index(x) for x in fragments))
        self.assertIn('curr_val = merged_sum + merged_correction;',merge)

    def test_only_Hproduct_override_and_one_model_checkpoint(self):
        core,_,_=self.numerics();base=core.Ops
        def tiny(h,v,arm,order):return model.modeled_spmv(h,v,arm,order,width=2,band=2,row_band=2,chunk=1)
        cls=adapter.make_ops(base,tiny,'naive','east_then_west',lambda:None)
        self.assertEqual({name for name in cls.__dict__ if not name.startswith('__')},{'Hproduct'})
        for name in ('sum32','dot','div','norm','project','precondition','online','__init__'):
            self.assertIs(getattr(cls,name),getattr(base,name))
        h=sparse.eye(4,format='csr',dtype='f4');chi=np.asarray([-1,1,-1,1],dtype='f4');b=np.ones(4,dtype='f4')
        op=cls(h,chi,b,b,'csr');op.Hproduct(chi,'krylov');op.Hproduct(chi,'checkpoint')
        self.assertEqual(op.count['csr_products_krylov'],1);self.assertEqual(op.count['owner_first_model_calls_completed'],1)
        self.assertEqual(op.count['owner_first_naive_products_checkpoint'],1);self.assertEqual(op.count['coefficient_multiplications_checkpoint'],4)
        self.assertEqual(op.owner_first_model_calls[0]['owner_partials_consumed'],4)

    def test_tiny_cold_recurrence_all_four_cases(self):
        def tiny(h,v,arm,order):return model.modeled_spmv(h,v,arm,order,width=2,band=2,row_band=2,chunk=1)
        for case in prepare.CASES:
            core,_,_=self.numerics();h=sparse.eye(4,format='csr',dtype='f4');chi=np.asarray([-1,1,-1,1],dtype='f4');b=np.ones(4,dtype='f4')
            core.Ops=adapter.make_ops(core.Ops,tiny,case['arm'],case['owner_interleave'],lambda:None)
            q,stop,state=core.iterate(h,chi,b,b,'csr',maxiter=200,state={})
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');np.testing.assert_array_equal(q,-chi)
            self.assertEqual(state['counts']['completed_updates'],1);self.assertEqual(state['counts']['global_scalar_reductions_fp32'],19)
            self.assertEqual(state['counts']['owner_first_model_calls_completed'],1)

    def test_model_failure_has_no_fallback_and_preserves_partial_trace(self):
        core,_,_=self.numerics();h=sparse.eye(4,format='csr',dtype='f4');chi=np.asarray([-1,1,-1,1],dtype='f4');b=np.ones(4,dtype='f4');state={}
        def fail(*args):raise ValueError('synthetic model failure')
        core.Ops=adapter.make_ops(core.Ops,fail,'naive','east_then_west',lambda:None)
        with self.assertRaises(ValueError):core.iterate(h,chi,b,b,'csr',maxiter=200,state=state)
        self.assertEqual(state['counts']['completed_updates'],1);self.assertEqual(state['counts']['owner_first_model_calls_requested'],1)
        self.assertEqual(state['counts']['owner_first_model_calls_completed'],0)
        self.assertFalse(state['op'].owner_first_model_calls[0]['completed'])
        self.assertIn('step_Hp',core.arrays(state));self.assertIn('checkpoint_q_after',core.arrays(state))

    def test_source_has_no_reference_or_extra_execution_path(self):
        raw=(prepare.HERE/'run_case.py').read_text();tree=ast.parse(raw)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='core' and n.func.attr=='iterate']
        self.assertEqual(len(calls),1)
        for token in ('subprocess','SdkRuntime','load_screen(',"audit_inputs",'q_reference','spsolve','cslc'):self.assertNotIn(token,raw)
        self.assertIn('>=110',raw);self.assertIn('output.mkdir(exist_ok=False)',raw)
        self.assertFalse((prepare.HERE/'cases').exists(),'Tests cannot create source-case results')

if __name__=='__main__':unittest.main(verbosity=2)
