"""Synthetic source/lifecycle/replay tests; no frame997 case or native call."""
import ast
from collections import Counter
import copy
import hashlib
import importlib.util
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import adapter
import audit_saved as a
import derive
import prepare

M=a.helpers('0'*64);P=M.parent('0'*64);G=P.helpers();R=P.recurrence_helpers(G)

def fixture():
    path=G.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Pinned tiny saved fixture')
    tree=ast.parse(path.read_bytes());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    scope={'np':np,'a':R};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    result,trace,chi,B,w=scope['fixture']()
    for name in ('sum32_projection_search','sum32_projection_residual','projection32_search','projection32_residual'):result['counts'][name]=2
    result['counts']['global_scalar_reductions_fp32']=21
    cp=result['checkpoints'][0];cp['counts_before']['global_scalar_reductions_fp32']=14;cp['counts_after_online']['global_scalar_reductions_fp32']=21
    return result,trace,chi,B,w

def ledger_result():
    result,*_=fixture();counts=result['counts'];result['fullrow_model_calls']=[]
    for i,purpose in enumerate(('krylov','checkpoint'),1):
        result['fullrow_model_calls'].append(dict(index=i,purpose=purpose,arm='neumaier',accumulation_order='increasing_column',owner_merge=False,completed=True,coefficient_terms=2,rows_completed=2))
        counts.update({'coefficient_multiplications_'+purpose:2,'fullrow_model_calls_requested_'+purpose:1,
            'fullrow_model_calls_completed_'+purpose:1,'fullrow_neumaier_products_'+purpose:1,
            'fullrow_neumaier_terms_'+purpose:2,'fullrow_rows_completed_'+purpose:2})
    counts.update(fullrow_model_calls_requested=2,fullrow_model_calls_completed=2)
    return result

class Tests(unittest.TestCase):
    def test_exact_source_and_one_case_plan_inputs(self):
        self.assertEqual((prepare.HERE/'run_case.py').read_bytes(),derive.source())
        parent=prepare.bindings();self.assertEqual(parent['online_eta'],5e-7)
        self.assertEqual(len(prepare.CASES),1);self.assertEqual(prepare.CASES,a.CASES)

    def test_original_P2_core_and_native_policy_pin(self):
        raw=(prepare.CPU/'code/core.py').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),prepare.CORE_SHA)
        self.assertEqual(raw.count(b"p = op.project(p, 'search', 2)"),1)
        self.assertIn(b"'residual', 2)",raw)
        self.assertIn(b"v = op.project(hp, 'operator')",raw)
        self.assertIn(b"def project(self, v, purpose, passes=1):",raw)

    def test_both_H_purposes_use_model_without_base_dispatch(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
            def Hproduct(self,*args):raise AssertionError('No ordinary CSR fallback')
        calls=[]
        def model(h,q,arm):calls.append(arm);return q.copy(),np.ones(2,dtype='i4')
        op=adapter.make_ops(Base,model,'neumaier',lambda:None)()
        q=np.asarray([1,-1],dtype='f4')
        for purpose in ('krylov','checkpoint'):np.testing.assert_array_equal(op.Hproduct(q,purpose),q)
        self.assertEqual(calls,['neumaier','neumaier']);self.assertEqual(op.count['fullrow_model_calls_completed'],2)
        self.assertEqual([v['purpose'] for v in op.fullrow_model_calls],['krylov','checkpoint'])
        self.assertEqual(op.count['csr_products_krylov'],0)

    def test_interrupted_model_preserves_requested_only(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
        def fail(*args):raise ArithmeticError('synthetic')
        op=adapter.make_ops(Base,fail,'neumaier',lambda:None)()
        with self.assertRaises(ArithmeticError):op.Hproduct(np.ones(2,dtype='f4'),'krylov')
        self.assertEqual(op.count['fullrow_model_calls_requested'],1);self.assertEqual(op.count['fullrow_model_calls_completed'],0)
        self.assertFalse(op.fullrow_model_calls[0]['completed'])

    def test_pinned_fullrow_model_tiny_identity(self):
        plan=prepare.bindings();path=Path(plan['dependencies']['fullrow_model']['path'])
        spec=importlib.util.spec_from_file_location('tiny_fullrow_model',path);model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
        q=np.asarray([1,-1,3,-3],dtype='f4');answer,counts=model.modeled_spmv(sparse.eye(4,format='csr',dtype='f4'),q,'neumaier')
        np.testing.assert_array_equal(answer,q);np.testing.assert_array_equal(counts,np.ones(4,dtype='i4'))

    def test_saved_P2_replay_and_exact_pass_sites(self):
        result,trace,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;original=scope['project']
        def counted(v,passes):calls.append(passes);return original(v,passes)
        scope['project']=counted
        try:value=R.replay(result,trace,chi,B,w)
        finally:scope['project']=original
        self.assertEqual(calls,[2,2,1,2,2,2]);self.assertEqual(value['logical_scalar_reductions'],21)
        self.assertFalse(value['H_products_independently_replayed'])
        v=np.asarray([1,2,4],dtype='f4')
        self.assertNotEqual(original(v,1).tobytes(),original(v,2).tobytes())

    def test_P1_counts_and_corrupted_update_rejected(self):
        r,t,chi,B,w=fixture();r['counts']['sum32_projection_search']=1
        with self.assertRaises(ValueError):R.replay(r,t,chi,B,w)
        r,t,chi,B,w=fixture();t['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(r,t,chi,B,w)

    def test_all_purpose_complete_ledger_and_no_CSR_extra(self):
        census=dict(rows=2,coefficient_terms=2);result=ledger_result()
        got=a.verify_model_ledger(result,a.CASES[0],2,census,complete=True)
        self.assertEqual(got['by_purpose'],dict(krylov=1,checkpoint=1))
        result['counts']['csr_products_krylov']=1
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,census,complete=True)

    def test_ledger_record_order_and_each_counter(self):
        for key in ('H32_krylov','fullrow_neumaier_terms_checkpoint','fullrow_model_calls_completed_krylov'):
            result=ledger_result();result['counts'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,dict(rows=2,coefficient_terms=2),complete=True)
        result=ledger_result();result['fullrow_model_calls'].reverse()
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,dict(rows=2,coefficient_terms=2),complete=True)

    def test_cap_custody_not_timeout_and_no_omission(self):
        done=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(done,'ITERATION_CAP',False));done['failure']='timeout'
        self.assertFalse(P.complete_process(done,'ITERATION_CAP',False))
        with self.assertRaises(ValueError):a.summarize([],G)
        result=a.summarize([dict(case_id=a.CASES[0]['case_id'],status='FAIL_SAVED_CASE_AUDIT',qualified=False)],G)
        self.assertEqual(result['qualified_case_count'],0);self.assertFalse(result['native_prediction'])

    def test_unchanged_online_and_offline_gates(self):
        self.assertEqual(R.ONLINE,np.float32(5e-7));self.assertEqual(R.XI,np.float32(2**-24))
        original=R.original_auditor();h=sparse.eye(2,format='csr',dtype='f8');chi=np.array([-1.,1.]);q=-chi
        self.assertTrue(original.quality(h,chi,q,q)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,q*1.000002,q)['offline_joint_pass'])

    def test_no_source_case_or_plan_run_by_tests(self):
        self.assertFalse((prepare.HERE/'cases').exists());self.assertFalse((prepare.HERE/'plan.json').exists())

if __name__=='__main__':unittest.main(verbosity=2)
