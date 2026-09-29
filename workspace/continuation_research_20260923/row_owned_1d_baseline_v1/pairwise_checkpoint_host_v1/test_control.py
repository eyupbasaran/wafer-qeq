"""Tiny arithmetic, purpose ledger and pinned recurrence tests; no frame997 solve."""
import ast
from collections import Counter
import copy
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import adapter
import audit_saved as a
import derive
import model
import prepare
M=a.helpers('0'*64);P=M.parent('0'*64);G=P.helpers();R=P.recurrence_helpers(G)


def fixture():
    old=prepare.PARENT/'test_control.py'
    a.need(a.identity(old)['sha256']=='34720b5dc1a8036204d90b843263e0e8396c941684615d5f1c7684982a1b366e','Pinned P2 tiny fixture')
    tree=ast.parse(old.read_bytes());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    scope=dict(np=np,a=a,R=R,G=G,ast=ast)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(old),'exec'),scope)
    return scope['fixture']()


def scalar_tree(h,q):
    answer=[]
    for row in range(h.shape[0]):
        start,end=h.indptr[row:row+2]
        values=[np.float32(float(h.data[k])*float(q[h.indices[k]])) for k in range(start,end)]
        size=1
        while size<len(values):size*=2
        values.extend([np.float32(0)]*(size-len(values)))
        while len(values)>1:values=[np.float32(float(values[k])+float(values[k+1])) for k in range(0,len(values),2)]
        answer.append(values[0])
    return np.asarray(answer,dtype='f4')


class Base:
    def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
    def Hproduct(self,*args):raise AssertionError('No ordinary CSR fallback')


def ledger():
    result,*_=fixture();op=adapter.make_ops(Base,model.modeled_spmv,'naive_hp_pairwise_hq',lambda:None)()
    for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
    result['counts'].update(op.count);result['fullrow_model_calls']=op.fullrow_model_calls
    return result,a.row_census(op.H)


class Tests(unittest.TestCase):
    def test_runner_only_label_and_policy_comment_changes(self):
        self.assertEqual((prepare.HERE/'run_case.py').read_bytes(),derive.source())
        self.assertEqual(prepare.CASES,a.CASES);self.assertEqual(len(a.CASES),1)
        plan=prepare.bindings();raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
        self.assertIn(b"p = op.project(p, 'search', 2)",raw)
        self.assertIn(b"'residual', 2)",raw);self.assertIn(b"v = op.project(hp, 'operator')",raw)
        self.assertEqual((plan['online_eta'],plan['offline_eta'],plan['neutrality']),(5e-7,1e-6,2**-24))

    def test_adjacent_tree_matches_independent_scalar_reference_all_shapes(self):
        lengths=[0,1,2,3,4,5,7,8];data=[];indices=[];ptr=[0]
        terms=np.asarray([2**25,1,-2**25,-1,3,-2,0.5,-0.25],dtype='f4')
        for row,length in enumerate(lengths):
            data.extend(np.roll(terms,row)[:length]);indices.extend(range(length));ptr.append(len(data))
        h=sparse.csr_matrix((np.asarray(data,dtype='f4'),np.asarray(indices),np.asarray(ptr)),shape=(8,8))
        q=np.asarray([1,-1,0.5,2,1.25,-0.75,1,2],dtype='f4')
        actual,counts=model.modeled_spmv(h,q,'pairwise')
        np.testing.assert_array_equal(actual.view('u4'),scalar_tree(h,q).view('u4'))
        np.testing.assert_array_equal(counts,np.asarray(lengths,dtype='i4'))
        np.testing.assert_array_equal(model.padded_lengths(np.asarray(lengths)),[1,1,2,4,4,8,8,8])
        census=a.row_census(h);self.assertEqual(census['pairwise_padded_leaves'],36)
        self.assertEqual(census['pairwise_tree_additions'],28);self.assertEqual(census['pairwise_padding_zeros'],6)

    def test_fixed_order_can_help_or_hurt_not_selected_for_success(self):
        for terms,naive_expected,pair_expected in (([1,1,2**25,-2**25],0,2),([2**25,1,-2**25,1],1,0)):
            h=sparse.csr_matrix(np.tile(np.asarray(terms,dtype='f4'),(4,1)));q=np.ones(4,dtype='f4')
            naive,_=model.modeled_spmv(h,q,'naive');pairwise,_=model.modeled_spmv(h,q,'pairwise')
            np.testing.assert_array_equal(naive,np.full(4,naive_expected,dtype='f4'))
            np.testing.assert_array_equal(pairwise,np.full(4,pair_expected,dtype='f4'))

    def test_separate_FP32_products_and_zero_padding_bits(self):
        x=np.float32(1+2**-23);y=np.float32(1-2**-23)
        h=sparse.csr_matrix(np.tile(np.asarray([-1,x,0],dtype='f4'),(3,1)));q=np.asarray([1,y,1],dtype='f4')
        out,counts=model.modeled_spmv(h,q,'pairwise')
        np.testing.assert_array_equal(out,np.zeros(3,dtype='f4'))
        self.assertNotEqual(np.float32(float(x)*float(y)-1),np.float32(0))
        zero=sparse.csr_matrix((np.asarray([-0.0],dtype='f4'),np.asarray([0]),np.asarray([0,1,1])),shape=(2,2))
        out,_=model.modeled_spmv(zero,np.ones(2,dtype='f4'),'pairwise')
        np.testing.assert_array_equal(out.view('u4'),np.asarray([0x80000000,0],dtype='u4'))

    def test_tree_has_exact_level_adds_and_no_padding_multiplies(self):
        h=sparse.csr_matrix(np.asarray([[1,2,3],[1,2,3],[1,2,3]],dtype='f4'));q=np.ones(3,dtype='f4')
        add_calls=[];mul_calls=[];old_add=model.P.add;old_mul=model.P.mul
        def add(left,right):
            self.assertEqual(left.dtype,np.dtype('f4'));self.assertEqual(right.dtype,np.dtype('f4'))
            add_calls.append(left.size);return old_add(left,right)
        def mul(left,right):mul_calls.append(left.size);return old_mul(left,right)
        with patch.object(model.P,'add',add),patch.object(model.P,'mul',mul):model.modeled_spmv(h,q,'pairwise')
        self.assertEqual(mul_calls,[9]);self.assertEqual(add_calls,[6,3])

    def test_only_H_override_and_exact_purpose_arms(self):
        calls=[]
        def spy(h,q,arm):calls.append(arm);return model.modeled_spmv(h,q,arm)
        op=adapter.make_ops(Base,spy,'naive_hp_pairwise_hq',lambda:None)()
        for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
        self.assertEqual(calls,['naive','pairwise'])
        self.assertEqual(set(op.__class__.__dict__)-{'__module__','__doc__'},{'Hproduct'})
        self.assertEqual(op.count['fullrow_pairwise_tree_additions_checkpoint'],0)
        self.assertEqual(op.count['fullrow_pairwise_padded_leaves_checkpoint'],2)

    def test_ledger_checks_tree_counts_order_and_forbids_fallback(self):
        result,census=ledger();report=a.verify_model_ledger(result,a.CASES[0],2,census,complete=True)
        self.assertTrue(report['recorded_counts_verified']);self.assertFalse(report['H_products_independently_replayed'])
        for field,value in [('arm','neumaier'),('accumulation_order','increasing_column'),('tree_additions',1),('padded_leaves',3)]:
            bad=copy.deepcopy(result);bad['fullrow_model_calls'][1][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):a.verify_model_ledger(bad,a.CASES[0],2,census,True)
        for key in ('csr_products_krylov','fullrow_neumaier_products_checkpoint','fullrow_pairwise_tree_additions_checkpoint'):
            bad=copy.deepcopy(result);bad['counts'][key]=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(bad,a.CASES[0],2,census,True)

    def test_interrupted_model_preserves_requested_only(self):
        def fail(*args):raise ArithmeticError('synthetic')
        op=adapter.make_ops(Base,fail,'naive_hp_pairwise_hq',lambda:None)()
        with self.assertRaises(ArithmeticError):op.Hproduct(np.ones(2,dtype='f4'),'checkpoint')
        self.assertFalse(op.fullrow_model_calls[0]['completed'])
        r=dict(counts=dict(op.count),fullrow_model_calls=op.fullrow_model_calls)
        audit=a.verify_model_ledger(r,a.CASES[0],2,a.row_census(op.H),complete=False)
        self.assertEqual((audit['requested_calls'],audit['completed_calls']),(1,0))

    def test_P2_replay_and_thresholds_unchanged(self):
        result,trace,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;original=scope['project']
        def project(v,passes):calls.append(passes);return original(v,passes)
        scope['project']=project
        try:report=R.replay(result,trace,chi,B,w)
        finally:scope['project']=original
        self.assertEqual(calls,[2,2,1,2,2,2]);self.assertEqual(report['logical_scalar_reductions'],21)
        self.assertEqual(R.ONLINE,np.float32(5e-7));self.assertEqual(R.XI,np.float32(2**-24))
        self.assertFalse(report['H_products_independently_replayed'])

    def test_cap_remains_scientific_outcome_and_no_omission(self):
        capture=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(capture,'ITERATION_CAP',False));capture['failure']='timeout'
        self.assertFalse(P.complete_process(capture,'ITERATION_CAP',False))
        with self.assertRaises(ValueError):a.summarize([],G)
        r=a.summarize([dict(case_id=a.CASES[0]['case_id'],qualified=False,status='FAIL_SAVED_CASE_AUDIT')],G)
        self.assertEqual(r['audited_outcome_count'],0);self.assertEqual(r['qualified_case_count'],0)
        self.assertFalse(r['novel_algorithm_claimed'])

    def test_saved_comparison_is_bound_and_no_real_plan_or_case_here(self):
        binding=prepare.comparison_bindings();self.assertEqual(binding['audit']['sha256'],prepare.COMPARISON_AUDIT_SHA)
        self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())
        self.assertFalse((prepare.HERE/('capture-'+a.CASES[0]['case_id']+'-v1')).exists())


if __name__=='__main__':unittest.main(verbosity=2)
