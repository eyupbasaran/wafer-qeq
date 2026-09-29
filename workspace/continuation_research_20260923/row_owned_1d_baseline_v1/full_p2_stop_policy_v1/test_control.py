"""Tiny stopping-policy source/replay checks only; no real case or plan freeze."""
import ast
from collections import Counter
import copy
import hashlib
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
    path=G.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Pinned tiny saved fixture')
    nodes=[n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    scope=dict(np=np,a=R);exec(compile(ast.Module(body=nodes,type_ignores=[]),'tiny-fixture','exec'),scope)
    r,t,chi,B,w=scope['fixture']()
    for key in ('sum32_projection_search','sum32_projection_residual','projection32_search','projection32_residual'):r['counts'][key]=2
    r['counts']['global_scalar_reductions_fp32']=21
    cp=r['checkpoints'][0];cp['counts_before']['global_scalar_reductions_fp32']=14;cp['counts_after_online']['global_scalar_reductions_fp32']=21
    return r,t,chi,B,w

def ledger_result():
    r,*_=fixture();r['fullrow_model_calls']=[]
    for i,purpose in enumerate(('krylov','checkpoint'),1):
        r['fullrow_model_calls'].append(dict(index=i,purpose=purpose,arm='naive',accumulation_order='increasing_column',
            owner_merge=False,completed=True,coefficient_terms=2,rows_completed=2))
        r['counts'].update({'coefficient_multiplications_'+purpose:2,'fullrow_model_calls_requested_'+purpose:1,
            'fullrow_model_calls_completed_'+purpose:1,'fullrow_naive_products_'+purpose:1,
            'fullrow_naive_terms_'+purpose:2,'fullrow_rows_completed_'+purpose:2})
    r['counts'].update(fullrow_model_calls_requested=2,fullrow_model_calls_completed=2)
    return r

class Tests(unittest.TestCase):
    def test_exact_source_original_core_and_one_case(self):
        for name,raw in derive.outputs().items():self.assertEqual((prepare.HERE/name).read_bytes(),raw)
        plan=prepare.bindings();raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),prepare.CORE_SHA)
        self.assertIn(b"p = op.project(p, 'search', 2)",raw);self.assertIn(b"'residual', 2)",raw)
        self.assertIn(b"v = op.project(hp, 'operator')",raw)
        self.assertEqual(a.CASES,prepare.CASES);self.assertEqual(len(a.CASES),1)
        self.assertEqual(a.CASES[0]['krylov_arm'],a.CASES[0]['checkpoint_arm']);self.assertEqual(a.CASES[0]['arm'],'naive_all')

    def test_runner_checks_original_then_mutates_only_fresh_online_constant(self):
        text=derive.source().decode()
        self.assertLess(text.index('core.ONLINE_TOL==np.float32(5e-7)'),text.index('core.ONLINE_TOL=np.float32(1e-6)'))
        self.assertIn('core.PERIOD==16 and core.MAXITER==200',text);self.assertIn('core.U32==np.float32(2**-24)',text)
        attrs=[]
        for n in ast.walk(ast.parse(text)):
            if isinstance(n,ast.Assign):
                for target in n.targets:
                    if isinstance(target,ast.Attribute) and isinstance(target.value,ast.Name) and target.value.id=='core':attrs.append(target.attr)
        self.assertEqual(attrs,['ONLINE_TOL','Ops'])
        self.assertNotIn('baseline_bindings(',text);self.assertNotIn('audit-result',text);self.assertNotIn('reference-vectors',text)

    def test_fresh_module_reason_threshold_changes_both_boundaries(self):
        plan=prepare.bindings();tree=ast.parse(Path(plan['core_modules']['core.py']['path']).read_bytes())
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='reasons']
        scope=dict(PERIOD=16,ONLINE_TOL=np.float32(5e-7))
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'original-reasons','exec'),scope)
        eta=np.float32(2**-20)
        self.assertEqual(scope['reasons'](1,eta,200),[])
        scope['ONLINE_TOL']=np.float32(1e-6)
        self.assertEqual(scope['reasons'](1,eta,200),['RECURSIVE_CANDIDATE'])
        self.assertEqual(scope['reasons'](16,np.float32(1),200),['PERIOD16'])
        self.assertEqual(scope['reasons'](200,np.float32(1),200),['CAP'])

    def test_saved_online_gate_between_thresholds_replayed(self):
        r,t,chi,B,w=fixture()
        hq=R.add(-chi,R.mul(chi,np.float32(2**-20)));g=R.add(hq,chi)
        fresh=-R.project(g,2);eta=R.div(R.norm(fresh),t['denominator'])
        self.assertGreater(eta,np.float32(5e-7));self.assertLessEqual(eta,np.float32(1e-6))
        for name,value in [('checkpoint_Hq32',hq),('checkpoint_g32',g),('checkpoint_r_fresh32',fresh)]:t[name][0]=value
        t['checkpoint_eta32'][0]=eta;r['checkpoints'][0]['eta_online']=float(eta)
        self.assertEqual(R.replay(r,t,chi,B,w)['logical_scalar_reductions'],21)
        strict=a.load_parent().helpers('0'*64);parent=strict.parent('0'*64);old=parent.recurrence_helpers(parent.helpers())
        self.assertEqual(old.ONLINE,np.float32(5e-7))
        with self.assertRaises(ValueError):old.replay(r,t,chi,B,w)
        self.assertEqual(R.ONLINE,np.float32(1e-6));self.assertEqual(R.replay.__globals__['ONLINE'],np.float32(1e-6))

    def test_P2_replay_sites_and_poisoned_trace_rejection(self):
        r,t,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;old=scope['project']
        def project(v,passes):calls.append(passes);return old(v,passes)
        scope['project']=project
        try:R.replay(r,t,chi,B,w)
        finally:scope['project']=old
        self.assertEqual(calls,[2,2,1,2,2,2])
        witness=np.asarray([1,2,4],dtype='f4');self.assertNotEqual(old(witness,1).tobytes(),old(witness,2).tobytes())
        t['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(r,t,chi,B,w)

    def test_naive_both_purposes_no_base_fallback(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
            def Hproduct(self,*args):raise AssertionError('No CSR fallback')
        calls=[]
        def model(h,q,arm):calls.append(arm);return q.copy(),np.ones(2,dtype='i4')
        op=adapter.make_ops(Base,model,'naive_all',lambda:None)()
        for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
        self.assertEqual(calls,['naive','naive']);self.assertEqual(op.count['fullrow_model_calls_completed'],2)
        r=ledger_result();got=a.verify_model_ledger(r,a.CASES[0],2,dict(rows=2,coefficient_terms=2),complete=True)
        self.assertEqual(got['by_purpose'],dict(krylov=1,checkpoint=1))
        r['fullrow_model_calls'][1]['arm']='neumaier'
        with self.assertRaises(ValueError):a.verify_model_ledger(r,a.CASES[0],2,dict(rows=2,coefficient_terms=2),complete=True)

    def test_offline_endpoint_gates_unchanged_and_online_pass_insufficient(self):
        original=R.original_auditor();h=sparse.eye(2,format='csr',dtype='f8');chi=np.asarray([-1.,1.]);ref=-chi
        self.assertTrue(original.quality(h,chi,ref,ref)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,ref*1.000002,ref)['offline_joint_pass'])
        self.assertEqual(R.XI,np.float32(2**-24))
        baseline=json.loads((prepare.PARENT/'audit-result-v1.json').read_bytes())['cases'][1]
        good=copy.deepcopy(baseline);good.update(case_id=a.CASES[0]['case_id'],case=a.CASES[0],status=a.PASS)
        self.assertEqual(a.summarize([good],G)['qualified_case_count'],1)
        bad=copy.deepcopy(good);bad['endpoint']['offline_joint_pass']=False;bad['qualified']=False
        bad['status']='FAIL_INDEPENDENT_ENDPOINT_GATES';bad['endpoint_acceptance_proven']=False
        self.assertEqual(a.summarize([bad],G)['qualified_case_count'],0)

    def test_prior_strict_and_mixed_preserved_not_counterfactual(self):
        binding=prepare.baseline_bindings();self.assertEqual(binding['audit']['sha256'],prepare.AUDIT_SHA)
        self.assertIn('fullrow-P2-naive-all/vectors',binding);self.assertIn('fullrow-P2-naive-Hp-neumaier-Hq/vectors',binding)
        self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())
        self.assertFalse((prepare.HERE/('capture-'+a.CASES[0]['case_id']+'-v1')).exists())
        with self.assertRaises(ValueError):a.summarize([],G)
        done=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(done,'ITERATION_CAP',False));done['failure']='timeout'
        self.assertFalse(P.complete_process(done,'ITERATION_CAP',False))

if __name__=='__main__':unittest.main(verbosity=2)
