"""Tiny synthetic/source tests only; no frame997 solve, reference solve or native call."""
import ast
import copy
import hashlib
import types
import unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import derive
import prepare
import audit_saved

M=audit_saved.load('0'*64)
G=M.helpers()
A=M.recurrence_helpers(G)
OLD=G.replay_helpers()

def fixture():
    path=G.PARENT.parent/'test_audit_saved.py';raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803'
    tree=ast.parse(raw);nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='fixture']
    scope={'np':np,'a':A};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    return scope['fixture']()

class Tests(unittest.TestCase):
    def test_exact_mechanical_source_and_unchanged_model_adapter(self):
        for name,raw in derive.outputs().items():self.assertEqual((prepare.HERE/name).read_bytes(),raw)
        parent=prepare.parent_plan()
        self.assertEqual(parent['dependencies']['owner_first_model']['sha256'],'78e7736329146168dfad24719f7851603d42e93489121941990b56d947305d89')

    def test_exact_four_cases_and_one_attempt(self):
        self.assertEqual([x['case_id'] for x in prepare.CASES],['naive-east_then_west','naive-west_then_east','neumaier-east_then_west','neumaier-west_then_east'])
        plan=prepare.parent_plan();self.assertEqual(plan['scientific_attempts_total'],4)
        self.assertEqual(plan['scientific_attempts_per_case'],1);self.assertFalse(plan['automatic_retry'])

    def test_core_bytes_and_all_function_bodies_unchanged(self):
        plan=prepare.parent_plan();core=Path(plan['core_modules']['core.py']['path'])
        self.assertEqual(prepare.identity(core)['sha256'],'eb91cc621b2a1ffe6a8cc852bf4cc85ea425480ed5b8cc0f22976cc24ab4feba')
        old=ast.parse(derive.pinned('run_case.py',derive.RUNNER_SHA))
        new=ast.parse(derive.runner_source())
        functions=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
        oldf,newf=functions(old),functions(new)
        self.assertEqual(set(oldf),set(newf))
        self.assertEqual([name for name in oldf if oldf[name]!=newf[name]],['main'])
        self.assertEqual(derive.runner_source().count(b'core.ONLINE_TOL=np.float32(1e-6)'),1)

    def test_trigger_changes_for_between_threshold_witness(self):
        plan=prepare.parent_plan();raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
        tree=ast.parse(raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='reasons']
        scope={'PERIOD':16,'ONLINE_TOL':np.float32(5e-7)}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'synthetic-trigger','exec'),scope)
        self.assertEqual(scope['reasons'](3,np.float32(7.5e-7),200),[])
        scope['ONLINE_TOL']=np.float32(1e-6)
        self.assertEqual(scope['reasons'](3,np.float32(7.5e-7),200),['RECURSIVE_CANDIDATE'])
        self.assertEqual(scope['reasons'](16,np.float32(2e-6),200),['PERIOD16'])
        self.assertEqual(scope['reasons'](200,np.float32(2e-6),200),['CAP'])

    def test_online_gate_between_threshold_witness_replayed(self):
        result,trace,chi,B,w=fixture()
        hq=np.multiply(-chi,np.float32(1-7.5e-7),dtype='f4')
        gradient=A.add(hq,chi);fresh=np.negative(A.project(gradient,2),dtype='f4')
        eta=A.div(A.norm(fresh),trace['denominator'])
        self.assertGreater(eta,np.float32(5e-7));self.assertLess(eta,np.float32(1e-6))
        for name,value in [('checkpoint_Hq32',hq),('checkpoint_g32',gradient),('checkpoint_r_fresh32',fresh)]:trace[name][0]=value
        trace['checkpoint_eta32'][0]=eta;result['checkpoints'][0]['eta_online']=float(eta)
        self.assertTrue(A.replay(result,trace,chi,B,w)['checkpoint_projection_and_online_gate_bits_verified'])
        with self.assertRaises(ValueError):OLD.replay(result,trace,chi,B,w)

    def test_replay_uses_new_online_for_trigger_and_gate(self):
        self.assertEqual(A.replay.__globals__['ONLINE'],np.float32(1e-6))
        self.assertEqual(A.replay.__globals__['XI'],np.float32(2**-24))
        raw=G.PARENT.read_text(encoding='utf-8')
        node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='replay')
        uses=[n for n in ast.walk(node) if isinstance(n,ast.Name) and n.id=='ONLINE']
        self.assertEqual(len(uses),2)
        self.assertEqual(OLD.ONLINE,np.float32(5e-7))

    def test_unchanged_endpoint_three_gates(self):
        original=A.original_auditor();h=sparse.eye(2,format='csr',dtype='f8')
        chi=np.array([-1.,1.]);q=-chi
        self.assertTrue(original.quality(h,chi,q,q)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,q+1.1e-6,q)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,q*1.000002,q)['offline_joint_pass'])
        plan=prepare.parent_plan()
        self.assertEqual(plan['offline_eta'],1e-6);self.assertEqual(plan['offline_charge_max'],1e-6)
        self.assertEqual(plan['neutrality'],2**-24)

    def test_endpoint_interpretation_uses_sensitivity_margin_only(self):
        endpoint=dict(projected_relative_residual=7.5e-7,scaled_neutrality=0.,offline_joint_pass=True)
        self.assertTrue(M.terminal_interpretation('ITERATION_CAP',endpoint)['reference_fp64_online_budget_pass'])
        endpoint['projected_relative_residual']=1.1e-6
        self.assertFalse(M.terminal_interpretation('ITERATION_CAP',endpoint)['reference_fp64_online_budget_pass'])

    def test_replay_mutation_rejected_and_science_scope_limited(self):
        r,t,chi,B,w=fixture();value=A.replay(r,t,chi,B,w)
        self.assertFalse(value['H_products_independently_replayed'])
        self.assertFalse(value['all_floating_operations_independently_replayed'])
        t['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):A.replay(r,t,chi,B,w)

    def test_audit_explicit_hash_and_no_complete_case_omission(self):
        for bad in ('',None,'xyz'):
            with self.assertRaises(ValueError):audit_saved.load(bad)
        with self.assertRaises(ValueError):M.summarize([],G)
        rows=[dict(case_id=c['case_id'],status='FAIL_SAVED_CASE_AUDIT',qualified=False) for c in M.CASES]
        result=M.summarize(rows,G)
        self.assertEqual(result['planned_case_count'],4);self.assertEqual(result['qualified_case_count'],0)
        self.assertFalse(result['performance_claimed'])

    def test_no_cases_created(self):
        self.assertFalse((prepare.HERE/'cases').exists())
        self.assertFalse((prepare.HERE/'plan.json').exists())

if __name__=='__main__':unittest.main(verbosity=2)
