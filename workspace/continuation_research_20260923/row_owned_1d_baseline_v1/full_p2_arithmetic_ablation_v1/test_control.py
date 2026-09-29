"""Tiny source/arithmetic/conditional-replay tests; no source cases."""
import ast
from collections import Counter
import copy
import importlib.util
import json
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
    old=prepare.PARENT/'test_control.py';plan=prepare.bindings()
    a.need(a.identity(old)==plan['local_files']['test_control.py'],'Pinned previous P2 tiny fixture source')
    tree=ast.parse(old.read_bytes());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    scope=dict(np=np,a=a,R=R,G=G,ast=ast)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(old),'exec'),scope)
    return scope['fixture']()


def ledger(case):
    result,*_=fixture();counts=result['counts'];result['fullrow_model_calls']=[]
    for i,purpose in enumerate(('krylov','checkpoint'),1):
        arm=case[purpose+'_arm']
        result['fullrow_model_calls'].append(dict(index=i,purpose=purpose,arm=arm,accumulation_order='increasing_column',owner_merge=False,completed=True,coefficient_terms=2,rows_completed=2))
        counts.update({'coefficient_multiplications_'+purpose:2,'fullrow_model_calls_requested_'+purpose:1,
            'fullrow_model_calls_completed_'+purpose:1,'fullrow_'+arm+'_products_'+purpose:1,
            'fullrow_'+arm+'_terms_'+purpose:2,'fullrow_rows_completed_'+purpose:2})
    counts.update(fullrow_model_calls_requested=2,fullrow_model_calls_completed=2)
    return result


class Tests(unittest.TestCase):
    def test_exact_unchanged_P2_runner_and_two_policy_list(self):
        self.assertEqual((prepare.HERE/'run_case.py').read_bytes(),derive.source())
        self.assertEqual(prepare.CASES,a.CASES);self.assertEqual(len(a.CASES),2)
        plan=prepare.bindings();raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
        self.assertIn(b"p = op.project(p, 'search', 2)",raw)
        self.assertIn(b"'residual', 2)",raw);self.assertIn(b"v = op.project(hp, 'operator')",raw)

    def test_only_H_override_and_both_actual_purpose_arms(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
            def Hproduct(self,*args):raise AssertionError('No SciPy fallback')
        for case in a.CASES:
            calls=[]
            def model(h,q,arm):calls.append(arm);return q.copy(),np.ones(2,dtype='i4')
            op=adapter.make_ops(Base,model,case['arm'],lambda:None)()
            for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
            self.assertEqual(calls,[case['krylov_arm'],case['checkpoint_arm']])
            self.assertEqual([r['arm'] for r in op.fullrow_model_calls],calls)
            self.assertEqual(set(op.__class__.__dict__)-{'__module__','__doc__'},{'Hproduct'})

    def test_forward_FP32_naive_and_compensated_control_are_distinguishable(self):
        plan=prepare.bindings();path=Path(plan['dependencies']['fullrow_model']['path'])
        spec=importlib.util.spec_from_file_location('arithmetic_tiny_fullrow_model',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        h=sparse.csr_matrix(np.tile(np.asarray([2**25,1,-2**25],dtype='f4'),(3,1)));q=np.ones(3,dtype='f4')
        naive,cn=m.modeled_spmv(h,q,'naive');comp,cc=m.modeled_spmv(h,q,'neumaier')
        np.testing.assert_array_equal(naive,np.zeros(3,dtype='f4'));np.testing.assert_array_equal(comp,np.ones(3,dtype='f4'))
        np.testing.assert_array_equal(cn,cc);np.testing.assert_array_equal(cc,np.full(3,3,dtype='i4'))

    def test_requested_call_is_preserved_on_model_failure(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
        def fail(*args):raise ArithmeticError('synthetic')
        op=adapter.make_ops(Base,fail,'naive_hp_neumaier_hq',lambda:None)()
        with self.assertRaises(ArithmeticError):op.Hproduct(np.ones(2,dtype='f4'),'checkpoint')
        self.assertEqual(op.count['fullrow_model_calls_requested'],1);self.assertEqual(op.count['fullrow_model_calls_completed'],0)
        self.assertEqual(op.fullrow_model_calls[0]['arm'],'neumaier');self.assertFalse(op.fullrow_model_calls[0]['completed'])

    def test_both_recorded_arm_ledgers_and_wrong_policy_rejected(self):
        for case in a.CASES:
            r=ledger(case);census=dict(rows=2,coefficient_terms=2)
            out=a.verify_model_ledger(r,case,2,census,complete=True)
            self.assertEqual(out['by_purpose'],dict(krylov=1,checkpoint=1))
            r['fullrow_model_calls'][0]['arm']='neumaier'
            with self.assertRaises(ValueError):a.verify_model_ledger(r,case,2,census,complete=True)

    def test_no_CSR_fallback_extra_compensation_or_wrong_census(self):
        for key in ('csr_products_krylov','fullrow_neumaier_products_krylov','fullrow_naive_terms_checkpoint'):
            case=a.CASES[1];r=ledger(case);r['counts'][key]=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(r,case,2,dict(rows=2,coefficient_terms=2),complete=True)
        r=ledger(a.CASES[0]);r['fullrow_model_calls'][1]['rows_completed']=3
        with self.assertRaises(ValueError):a.verify_model_ledger(r,a.CASES[0],2,dict(rows=2,coefficient_terms=2),complete=True)

    def test_pinned_P2_saved_replay_sites_and_unchanged_gates(self):
        r,t,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;old=scope['project']
        def project(v,passes):calls.append(passes);return old(v,passes)
        scope['project']=project
        try:out=R.replay(r,t,chi,B,w)
        finally:scope['project']=old
        self.assertEqual(calls,[2,2,1,2,2,2]);self.assertEqual(out['logical_scalar_reductions'],21)
        self.assertFalse(out['H_products_independently_replayed'])
        self.assertEqual(R.ONLINE,np.float32(5e-7));self.assertEqual(R.XI,np.float32(2**-24))
        self.assertNotEqual(old(np.asarray([1,2,4],dtype='f4'),1).tobytes(),old(np.asarray([1,2,4],dtype='f4'),2).tobytes())
        r['counts']['sum32_projection_search']=1
        with self.assertRaises(ValueError):R.replay(r,t,chi,B,w)

    def test_cap_is_completed_science_and_no_outcome_omission(self):
        done=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(done,'ITERATION_CAP',False));done['failure']='timeout'
        self.assertFalse(P.complete_process(done,'ITERATION_CAP',False))
        with self.assertRaises(ValueError):a.summarize([],G)
        rows=[dict(case_id=c['case_id'],status='FAIL_SAVED_CASE_AUDIT',qualified=False) for c in a.CASES]
        result=a.summarize(rows,G);self.assertEqual(result['qualified_case_count'],0)
        self.assertFalse(result['native_prediction']);self.assertTrue(result['no_case_omitted'])

    def test_baseline_reused_and_source_cases_never_run_here(self):
        binding=prepare.baseline_bindings();self.assertEqual(binding['audit']['sha256'],prepare.AUDIT_SHA)
        self.assertFalse((prepare.HERE/'cases').exists())
        for case in a.CASES:self.assertFalse((prepare.HERE/('capture-'+case['case_id']+'-v1')).exists())
        if (prepare.HERE/'plan.json').exists():
            a.verify_plan(prepare.identity(prepare.HERE/'plan.json')['sha256'])


if __name__=='__main__':unittest.main(verbosity=2)
