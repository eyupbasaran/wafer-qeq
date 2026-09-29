"""Tiny new-threshold replay/source checks only; no real case or plan freeze."""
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
    result,trace,chi,B,w=scope['fixture']()
    for key in ('sum32_projection_search','sum32_projection_residual','projection32_search','projection32_residual'):result['counts'][key]=2
    result['counts']['global_scalar_reductions_fp32']=21
    cp=result['checkpoints'][0];cp['counts_before']['global_scalar_reductions_fp32']=14;cp['counts_after_online']['global_scalar_reductions_fp32']=21
    return result,trace,chi,B,w


class Tests(unittest.TestCase):
    def test_exact_parent_arithmetic_and_original_P2_core(self):
        for name,raw in derive.outputs().items():self.assertEqual((prepare.HERE/name).read_bytes(),raw)
        plan=prepare.bindings();raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),prepare.CORE_SHA)
        self.assertIn(b"p = op.project(p, 'search', 2)",raw);self.assertIn(b"'residual', 2)",raw)
        self.assertIn(b"v = op.project(hp, 'operator')",raw)
        self.assertEqual(a.CASES,prepare.CASES);self.assertEqual(len(a.CASES),1)
        self.assertEqual((a.CASES[0]['krylov_arm'],a.CASES[0]['checkpoint_arm']),('naive','pairwise'))
        self.assertEqual(plan['dependencies']['fullrow_model']['sha256'],'a7a0205fcd0038b7826d13fd8b9789684f7126a7d8e54cd7cbdf66e87cf50c08')

    def test_runner_authenticates_original_then_mutates_only_online_constant(self):
        text=derive.source().decode()
        self.assertLess(text.index('core.ONLINE_TOL==np.float32(5e-7)'),text.index('core.ONLINE_TOL=np.float32(1e-6)'))
        attrs=[]
        for node in ast.walk(ast.parse(text)):
            if isinstance(node,ast.Assign):
                for target in node.targets:
                    if isinstance(target,ast.Attribute) and isinstance(target.value,ast.Name) and target.value.id=='core':attrs.append(target.attr)
        self.assertEqual(attrs,['ONLINE_TOL','Ops'])
        self.assertIn('core.PERIOD==16 and core.MAXITER==200',text);self.assertIn('core.U32==np.float32(2**-24)',text)
        self.assertNotIn('baseline_bindings(',text);self.assertNotIn('audit-result',text)

    def test_recursive_trigger_changes_for_fresh_policy(self):
        plan=prepare.bindings();tree=ast.parse(Path(plan['core_modules']['core.py']['path']).read_bytes())
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='reasons']
        scope=dict(PERIOD=16,ONLINE_TOL=np.float32(5e-7));exec(compile(ast.Module(body=nodes,type_ignores=[]),'original-reasons','exec'),scope)
        self.assertEqual(scope['reasons'](1,np.float32(2**-20),200),[])
        scope['ONLINE_TOL']=np.float32(1e-6)
        self.assertEqual(scope['reasons'](1,np.float32(2**-20),200),['RECURSIVE_CANDIDATE'])
        self.assertEqual(scope['reasons'](16,np.float32(1),200),['PERIOD16'])
        self.assertEqual(scope['reasons'](200,np.float32(1),200),['CAP'])

    def test_saved_gate_between_thresholds_uses_copied_replay_globals(self):
        result,trace,chi,B,w=fixture()
        hq=R.add(-chi,R.mul(chi,np.float32(2**-20)));gradient=R.add(hq,chi)
        fresh=-R.project(gradient,2);eta=R.div(R.norm(fresh),trace['denominator'])
        self.assertGreater(eta,np.float32(5e-7));self.assertLessEqual(eta,np.float32(1e-6))
        for name,value in [('checkpoint_Hq32',hq),('checkpoint_g32',gradient),('checkpoint_r_fresh32',fresh)]:trace[name][0]=value
        trace['checkpoint_eta32'][0]=eta;result['checkpoints'][0]['eta_online']=float(eta)
        self.assertEqual(R.replay(result,trace,chi,B,w)['logical_scalar_reductions'],21)
        strict=a.load_parent().helpers('0'*64);parent=strict.parent('0'*64);old=parent.recurrence_helpers(parent.helpers())
        self.assertEqual(old.ONLINE,np.float32(5e-7))
        with self.assertRaises(ValueError):old.replay(result,trace,chi,B,w)
        self.assertEqual(R.ONLINE,np.float32(1e-6));self.assertEqual(R.replay.__globals__['ONLINE'],np.float32(1e-6))

    def test_P2_passes_and_corrupted_trace_rejection(self):
        result,trace,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;old=scope['project']
        def project(v,passes):calls.append(passes);return old(v,passes)
        scope['project']=project
        try:R.replay(result,trace,chi,B,w)
        finally:scope['project']=old
        self.assertEqual(calls,[2,2,1,2,2,2])
        trace['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(result,trace,chi,B,w)

    def test_pairwise_ledger_and_no_changed_model(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
            def Hproduct(self,*args):raise AssertionError('No base fallback')
        calls=[]
        def toy(h,q,arm):calls.append(arm);return q.copy(),np.ones(2,dtype='i4')
        op=adapter.make_ops(Base,toy,'naive_hp_pairwise_hq',lambda:None)()
        for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
        self.assertEqual(calls,['naive','pairwise'])
        result,*_=fixture();result['counts'].update(op.count);result['fullrow_model_calls']=op.fullrow_model_calls
        census=a.load_parent().row_census(op.H)
        self.assertEqual(a.verify_model_ledger(result,a.CASES[0],2,census,True)['by_purpose'],dict(krylov=1,checkpoint=1))
        result['fullrow_model_calls'][1]['tree_additions']=1
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,census,True)

    def test_new_terminal_interpretation_and_offline_gate_unchanged(self):
        endpoint=dict(projected_relative_residual=8e-7,scaled_neutrality=1e-9,offline_joint_pass=True)
        fresh=a.terminal_interpretation('ITERATION_CAP',endpoint)
        self.assertTrue(fresh['reference_fp64_online_budget_pass']);self.assertFalse(fresh['actual_device_gate_evaluated'])
        strict=a.load_parent().helpers('0'*64).parent('0'*64)
        self.assertFalse(strict.terminal_interpretation('ITERATION_CAP',endpoint)['reference_fp64_online_budget_pass'])
        original=R.original_auditor();h=sparse.eye(2,format='csr',dtype='f8');chi=np.asarray([-1.,1.]);ref=-chi
        self.assertTrue(original.quality(h,chi,ref,ref)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,ref*1.000002,ref)['offline_joint_pass'])
        self.assertEqual(R.XI,np.float32(2**-24))

    def test_strict_cap_retained_unqualified_and_new_outcome_required(self):
        binding=prepare.baseline_bindings();self.assertEqual(binding['audit']['sha256'],prepare.AUDIT_SHA)
        prior=json.loads((prepare.PARENT/'audit-result-v1.json').read_bytes())['cases'][0]
        self.assertEqual(prior['candidate_status'],'ITERATION_CAP');self.assertFalse(prior['qualified'])
        self.assertTrue(prior['endpoint']['offline_joint_pass'])
        with self.assertRaises(ValueError):a.summarize([prior],G)
        with self.assertRaises(ValueError):a.summarize([],G)
        capture=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(capture,'ITERATION_CAP',False));capture['failure']='timeout'
        self.assertFalse(P.complete_process(capture,'ITERATION_CAP',False))
        self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())


if __name__=='__main__':unittest.main(verbosity=2)
