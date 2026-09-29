"""Tiny/source checks only; never reads source-problem values into a solve."""
import ast,importlib.util,sys,types,unittest
import numpy as np
from scipy import sparse
import adapter,derive,prepare,run_case

def core():
    for name in ('blocked_model','kahan_model'):
        run_case.module(derive.PARENT.parent/(name+'.py'),name)
    c=types.ModuleType('tiny_residual_update')
    exec(compile(derive.source(),'tiny_residual_update.py','exec'),c.__dict__)
    def product(h,v,arm):return h@v,np.diff(h.indptr).astype(np.int32)
    c.Ops=adapter.make_ops(c.Ops,product,'naive_hp_neumaier_hq',lambda:None)
    return c

def ledger(state):
    count=state['counts'];k=count['completed_updates'];cp=len(state['checkpoints']);r=count['restarts']
    phases=state['op'].reduction_phases
    assert count['global_scalar_reductions_fp32']==4*k+3*r+7*cp+7
    assert count['prospective_SUM_phases']==3*k+2*r+7*cp+6
    assert len(phases)==count['prospective_SUM_phases']
    assert sum(p['width'] for p in phases)==count['global_scalar_reductions_fp32']
    assert sum(p['width']==2 for p in phases)==k+r+1
    assert [p['index'] for p in phases]==list(range(1,len(phases)+1))

class Tests(unittest.TestCase):
    def test_exact_checkpoint_and_other_functions_preserved(self):
        old=derive.PARENT.read_text();new=derive.source().decode()
        self.assertEqual(derive.checkpoint_fragment(old),derive.checkpoint_fragment(new))
        oldnodes={x.name:ast.dump(x,include_attributes=False) for x in ast.parse(old).body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
        newnodes={x.name:ast.dump(x,include_attributes=False) for x in ast.parse(new).body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
        self.assertEqual({k:v for k,v in oldnodes.items() if k!='iterate'}, {k:v for k,v in newnodes.items() if k!='iterate'})
        self.assertNotEqual(oldnodes['iterate'],newnodes['iterate'])

    def test_no_inner_euclidean_projection_or_duplicate_curvature(self):
        text=derive.source().decode().split('def iterate(',1)[1]
        self.assertNotIn("op.project(p, 'search'",text)
        self.assertNotIn("op.project(hp, 'operator'",text)
        self.assertNotIn("'residual', 2",text)
        self.assertNotIn("op.dot(p, v, 'pPHp')",text)

    def test_separate_rounding_and_pre_recenter_rho(self):
        c=core();b=np.array([.1,.3,.7],dtype='f4');r=np.array([1.,3.,7.],dtype='f4')
        op=c.Ops(sparse.eye(3,format='csr',dtype='f4'),r,b,b,'csr')
        d=np.sum(b,dtype='f4');y,z,rho,centered,rr,shift=op.precondition_recenter(r,d)
        expected_y=np.multiply(b,r,dtype='f4')
        expected_c=np.divide(np.sum(expected_y,dtype='f4'),d,dtype='f4')
        expected_z=np.subtract(expected_y,np.multiply(b,expected_c,dtype='f4'),dtype='f4')
        self.assertTrue(np.array_equal(z.view('u4'),expected_z.view('u4')))
        self.assertTrue(np.array_equal(centered,np.subtract(r,expected_c,dtype='f4')))
        self.assertEqual(rho,np.sum(np.multiply(r,z,dtype='f4'),dtype='f4'))
        self.assertEqual(rr,np.sum(np.multiply(centered,centered,dtype='f4'),dtype='f4'))
        self.assertFalse(np.array_equal(z.view('u4'),np.multiply(b,centered,dtype='f4').view('u4')))
        self.assertEqual([p['width'] for p in op.reduction_phases],[1,2])

    def test_tiny_exact_return_including_zero_post_update_rho(self):
        c=core();h=sparse.eye(3,format='csr',dtype='f4');chi=np.array([-1,0,1],dtype='f4');b=np.ones(3,dtype='f4')
        q,stop,state=c.iterate(h,chi,b,b,'csr',maxiter=3)
        self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');self.assertTrue(np.array_equal(q,-chi))
        self.assertEqual(state['counts']['completed_updates'],1);ledger(state)

    def test_tiny_cap_retained_and_ledger(self):
        c=core();diag=np.array([2,3,4],dtype='f4');h=sparse.diags(diag,format='csr',dtype='f4')
        chi=np.array([1,2,4],dtype='f4');b=np.ones(3,dtype='f4')
        _,stop,state=c.iterate(h,chi,b,b,'csr',maxiter=1)
        self.assertEqual(stop['status'],'ITERATION_CAP');ledger(state)
        self.assertEqual(state['steps'][0]['transition'],'RETURN_CAP')

    def test_beta_and_restart_paths(self):
        c=core();diag=np.array([2,3,4],dtype='f4');h=sparse.diags(diag,format='csr',dtype='f4')
        chi=np.array([1,2,4],dtype='f4');b=np.ones(3,dtype='f4')
        _,_,state=c.iterate(h,chi,b,b,'csr',maxiter=2)
        self.assertEqual(state['steps'][0]['transition'],'BETA');ledger(state)
        c=core();c.PERIOD=1
        _,_,state=c.iterate(h,chi,b,b,'csr',maxiter=2)
        self.assertEqual(state['steps'][0]['transition'],'RESTART');ledger(state)

    def test_zero_rhs_keeps_checkpoint_path(self):
        c=core();h=sparse.eye(3,format='csr',dtype='f4');z=np.zeros(3,dtype='f4');b=np.ones(3,dtype='f4')
        _,stop,state=c.iterate(h,z,b,b,'csr',maxiter=1)
        self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED')
        self.assertEqual(state['counts']['completed_updates'],0)
        self.assertEqual(state['counts']['H32_checkpoint'],1)

    def test_negative_rho_aborts_and_zero_cannot_continue(self):
        h=sparse.diags(np.array([2,3,4],dtype='f4'),format='csr',dtype='f4')
        chi=np.array([1,2,4],dtype='f4');b=np.ones(3,dtype='f4')
        c=core();parent=c.Ops
        class Negative(parent):
            def precondition_recenter(self,r,d):
                values=list(super().precondition_recenter(r,d));values[2]=np.float32(-1);return values
        c.Ops=Negative;state={}
        with self.assertRaises(c.NumericalBreakdown):c.iterate(h,chi,b,b,'csr',maxiter=2,state=state)
        self.assertEqual(state['counts']['H32_krylov'],0)
        c=core();parent=c.Ops
        class ZeroAfterUpdate(parent):
            def precondition_recenter(self,r,d):
                values=list(super().precondition_recenter(r,d))
                if self.count['completed_updates']>0:values[2]=np.float32(0)
                return values
        c.Ops=ZeroAfterUpdate;state={}
        with self.assertRaises(c.NumericalBreakdown):c.iterate(h,chi,b,b,'csr',maxiter=2,state=state)
        self.assertEqual(state['counts']['completed_updates'],1)
        self.assertEqual(state['counts']['H32_krylov'],1)

    def test_actual_prospective_bindings_without_solve(self):
        p=prepare.prospective();run_case.check(p)
        self.assertEqual(p['case_id'],prepare.CASE);self.assertEqual(p['online_tolerance'],5e-7)
        self.assertEqual(p['baseline']['counts']['completed_updates'],52)
        self.assertNotIn('reference',p['inputs'])

if __name__=='__main__':unittest.main(verbosity=2)
