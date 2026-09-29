"""Tiny analytic/negative saved-trace tests; no source files or candidate imports."""
import copy
import unittest
import numpy as np
from scipy import sparse
import audit as a

F=np.float32

def example():
    H=sparse.eye(3,format='csr',dtype=F)*F(2);b=np.asarray([2,0,-2],F);B=np.full(3,.5,F);x0=np.zeros(3,F)
    # H=2I is solved in one exact update alpha=1; build saved arithmetic by hand.
    x=np.stack([x0,b*F(.5)]);r=np.stack([b,np.zeros(3,F)]);z=r*F(.5);d=z.copy()
    bnorm=np.sqrt(np.sum(b*b,dtype=F),dtype=F)
    arrays=dict(x=x,r=r,z=z,d=d,Hd=b.reshape(1,3),rho=np.asarray([4,0],F),
        eta=np.asarray([F(2)/bnorm,0],F),alpha=np.asarray([1],F),beta=np.asarray([0],F),
        dHd=np.asarray([4],F),Hx0=np.zeros(3,F),bnorm=np.asarray(bnorm))
    counts=dict(initial_H_products=1,krylov_H_products=1,completed_updates=1,
        logical_sum_reductions=4,inverse_actions=2,inverse_scalar_multiplies=6,vector_multiplies=9,
        vector_add_sub=12,dot_scalar_multiplies=12,scalar_divisions=4,scalar_square_roots=3,
        H_coefficient_multiplies=6,source_returned_matvecs=2)
    return H,b,B,x0,arrays,dict(status='SOURCE_TARGET',updates=1,counts=counts)

class AuditTests(unittest.TestCase):
    def test_analytic_one_step_and_no_solver_import(self):
        report=a.audit_auxiliary(*example())
        self.assertEqual(report['audit_trace_H_products'],2)
        self.assertEqual(report['terminal_recursive_weighted_eta'],0)
        self.assertNotIn('kernel',a.__dict__)

    def test_trace_corruptions_and_counts(self):
        for name in ('x','r','z','d','Hd','rho','eta','alpha','beta','dHd','Hx0','bnorm'):
            args=list(example());args[4]=copy.deepcopy(args[4]);v=args[4][name]
            v.flat[-1]=np.nextafter(v.flat[-1],F(np.inf),dtype=F)
            with self.subTest(name=name),self.assertRaises((AssertionError,ValueError)):a.audit_auxiliary(*args)
        args=list(example());args[5]['counts']['logical_sum_reductions']=3
        with self.assertRaises(ValueError):a.audit_auxiliary(*args)
        args=list(example());args[5]['counts']['initial_H_products']=True
        with self.assertRaises(ValueError):a.audit_auxiliary(*args)

    def test_stopping_first_crossing_and_cap_precedence(self):
        a.stopping_contract(np.asarray([0],F),'SOURCE_TARGET')
        a.stopping_contract(np.r_[np.ones(399,F),F(0)],'ITERATION_CAP')
        with self.assertRaises(ValueError):a.stopping_contract(np.r_[np.ones(399,F),F(0)],'SOURCE_TARGET')
        with self.assertRaises(ValueError):a.stopping_contract(np.asarray([0,0],F),'SOURCE_TARGET')
        with self.assertRaises(ValueError):a.stopping_contract(np.asarray([1,1],F),'SOURCE_TARGET')

    def test_four_slot_predictor_and_history_copy_budget(self):
        sh=np.asarray([[1,2,-4],[3,-2,5],[7,1,6],[-1,4,3]],F);th=sh*F(.5)
        s,t=a.predict(sh,th)
        np.testing.assert_array_equal(s,np.asarray([15,20,-25],F))
        np.testing.assert_array_equal(t,np.asarray([.5,6.5,-10.5],F))
        self.assertEqual(a.expected_extra(3,997)['history_zero_initialization_elements'],24)
        self.assertEqual(a.expected_extra(3,998)['history_zero_initialization_elements'],0)
        self.assertEqual(a.expected_extra(3,998)['endpoint_copy_elements'],6)

    def test_common_check_ledger_and_five_product_decomposition(self):
        H=sparse.eye(3,format='csr',dtype=F)*F(2);chi=np.asarray([2,0,-2],F)
        s=np.asarray([-1,0,1],F);t=np.full(3,-.5,F);q=s.copy();u=np.asarray(0,F)
        e=dict(qraw=q.copy(),q=q.copy(),u=u)
        m=a.endpoint_metrics(H,chi,np.full(3,.5,F),s,t,np.zeros(3,F),np.zeros(3,F),e,q.astype(np.float64))
        self.assertEqual(m['audit_metric_H_products'],5)
        self.assertTrue(m['checked']['joint_pass'])
        self.assertEqual(m['residual_decomposition']['fp64_closure']['max_abs'],0.)
        e['q'][0]+=F(.01)
        m=a.endpoint_metrics(H,chi,np.full(3,.5,F),s,t,np.zeros(3,F),np.zeros(3,F),e,q.astype(np.float64))
        self.assertFalse(m['checked']['joint_pass'])
        self.assertLess(m['residual_decomposition']['fp64_closure']['max_abs'],1e-15)
        self.assertEqual(a.expected_check_counts(3,F(0))['global_scalar_reductions_fp32'],10)
        self.assertNotIn('division32_online_neutrality',a.expected_check_counts(3,F(0)))
        self.assertEqual(a.expected_check_counts(3,F(2))['division32_online_neutrality'],1)

    def test_paid_aggregation_excludes_persistent_capacity(self):
        frame=dict(step=997,auxiliary={'s':dict(counts={'source_returned_matvecs':2}),
                                      't':dict(counts={'source_returned_matvecs':3})},
                   check_counts={'H32_checkpoint':1},extra_counts={'history_persistent_bytes':96,'endpoint_copy_elements':6})
        out=a.aggregate([frame])
        self.assertEqual(out['all']['auxiliary']['source_returned_matvecs'],5)
        self.assertEqual(out['all']['extra'],{'endpoint_copy_elements':6})
        self.assertEqual(out['evaluation']['frames'],0)

if __name__=='__main__':unittest.main()
