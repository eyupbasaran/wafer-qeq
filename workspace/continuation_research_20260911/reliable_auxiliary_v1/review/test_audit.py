"""Small independent arithmetic/custody mutations; no candidate/source data."""
import copy
import unittest
import numpy as np
from scipy import sparse
import audit as a

F=np.float32


def one_update(mode='source'):
    # Analytic Jacobi-exact case: diagonal(2,4), b=(2,4), solution=(1,1).
    H=sparse.diags(np.array([2,4],F),format='csr');B=np.array([.5,.25],F)
    b=np.array([2,4],F);zero=np.zeros(2,F);one=np.ones(2,F)
    rho=F(6);bnorm=np.sqrt(F(20),dtype=F)
    initial_eta=np.divide(np.sqrt(rho,dtype=F),bnorm,dtype=F)
    z=np.stack([one,zero]);r=np.stack([b,zero])
    arrays=dict(b=b,x0=zero,Hx0=zero,bnorm=np.asarray(bnorm),
        rho_target=np.asarray(F(.01)*rho if mode=='correction' else F(0),dtype=F),
        x=np.stack([zero,one]),r=r,z=z,d=z.copy(),Hd=b.reshape(1,2),
        rho=np.array([rho,0],F),eta=np.array([initial_eta,0],F),
        alpha=np.array([1],F),beta=np.array([0],F),dHd=np.array([6],F))
    return H,B,b,zero,arrays


class NumericalAuditTests(unittest.TestCase):
    def test_analytic_source_and_relative_correction(self):
        for mode in ('source','correction'):
            H,B,b,x0,v=one_update(mode)
            report=a.audit_solve(H,b,B,x0,v,mode=mode,status='INNER_CANDIDATE',remaining=1,updates=1)
            self.assertEqual(report['audit_CSR_H32'],2)
            self.assertTrue(report['terminal_beta_direction_verified'])
            # This source weighted predicate is not Euclidean relative residual.
            self.assertNotEqual(float(v['eta'][0]),1.)

    def test_paid_initial_exact_start(self):
        H,B,b,_,v=one_update()
        x=np.ones(2,F);zero=np.zeros(2,F)
        v.update(x0=x,Hx0=b,x=x.reshape(1,2),r=zero.reshape(1,2),z=zero.reshape(1,2),
            d=zero.reshape(1,2),Hd=np.zeros((0,2),F),rho=np.zeros(1,F),eta=np.zeros(1,F),
            alpha=np.zeros(0,F),beta=np.zeros(0,F),dHd=np.zeros(0,F))
        self.assertEqual(a.audit_solve(H,b,B,x,v,mode='source',status='INNER_CANDIDATE',remaining=1,updates=0)['audit_CSR_H32'],1)

    def test_zero_rhs_and_residual_is_paid_immediate_candidate(self):
        H,B,b,x0,v=one_update();zero=np.zeros(2,F)
        v.update(b=zero,x0=zero,Hx0=zero,bnorm=np.asarray(F(0)),
            x=zero.reshape(1,2),r=zero.reshape(1,2),z=zero.reshape(1,2),d=zero.reshape(1,2),
            Hd=np.zeros((0,2),F),rho=np.zeros(1,F),eta=np.zeros(1,F),
            alpha=np.zeros(0,F),beta=np.zeros(0,F),dHd=np.zeros(0,F))
        self.assertEqual(a.audit_solve(H,zero,B,x0,v,mode='source',status='INNER_CANDIDATE',remaining=1,updates=0)['audit_CSR_H32'],1)

    def test_target_precedes_exact_400_cap(self):
        rho=np.ones(401,F);eta=np.ones(401,F);eta[-1]=F(1e-6)
        a.target_contract(rho,eta,'source','INNER_CANDIDATE',400)
        with self.assertRaises(ValueError):a.target_contract(rho,eta,'source','INNER_UPDATE_CAP',400)
        eta[-1]=F(2e-6)
        a.target_contract(rho,eta,'source','INNER_UPDATE_CAP',400)

    def test_no_continuation_after_first_inner_target(self):
        with self.assertRaises(ValueError):
            a.target_contract(np.array([1,.005,.004],F),np.ones(3,F),'correction','INNER_CANDIDATE',2)

    def test_no_terminal_beta_or_unknown_trace_mutation(self):
        H,B,b,x0,v=one_update()
        for name in ('beta','d','extra'):
            bad=copy.deepcopy(v)
            if name=='extra':bad[name]=np.zeros(2,F)
            elif name=='beta':bad[name][0]=F(.25)
            else:bad[name][-1,0]=F(1)
            with self.assertRaises((ValueError,AssertionError)):
                a.audit_solve(H,b,B,x0,bad,mode='source',status='INNER_CANDIDATE',remaining=1,updates=1)

    def test_residual_and_commit_handoff(self):
        H,B,b,x0,v=one_update();x=np.array([.5,.25],F)
        hx=np.array([1,1],F);r=np.array([1,3],F);z=np.array([.5,.75],F)
        fresh=dict(x=x,Hx=hx,r=r,z=z,rho0=np.asarray(F(2.75)),rho_target=np.asarray(F(.01)*F(2.75)))
        self.assertFalse(a.audit_residual(H,b,B,x,fresh))
        s=x;t=-x;ds=np.array([.25,.5],F);dt=np.zeros(2,F)
        commit=dict(s_before=s,t_before=t,delta_s=ds,delta_t=dt,s=np.add(s,ds,dtype=F),t=t.copy())
        self.assertTrue(a.audit_commit(s,t,ds,dt,commit))
        commit['s']=s.copy()
        with self.assertRaises((ValueError,AssertionError)):a.audit_commit(s,t,ds,dt,commit)

    def test_exact_checkpoint_and_denominator(self):
        H=sparse.eye(2,dtype=F,format='csr');chi=np.array([1,-1],F)
        s=-chi;t=-np.ones(2,F);q=s.copy();zero=np.zeros(2,F)
        e=dict(qraw=q,q=q,u=np.asarray(F(-0.)),sum_s=np.asarray(F(0)),sum_t=np.asarray(F(-2)),
            Hq=q,g=zero,r_fresh=-zero,eta=np.asarray(F(0)),charge_sum=np.asarray(F(0)),l1=np.asarray(F(2)),xi=np.asarray(F(0)),
            den=np.asarray(np.sqrt(F(2),dtype=F)))
        self.assertTrue(a.audit_check(H,chi,s,t,e))
        with self.assertRaises(ValueError):a.audit_check(H,chi,s,np.array([1,-1],F),e)

    def test_fresh_target_is_not_silently_rederived_from_recursive_rho(self):
        # Contract unit: externally supplied fresh target is the stopping authority.
        # Full event replay separately authenticates that target from the fresh Hx.
        rho=np.array([2,.015],F);eta=np.ones(2,F)
        with self.assertRaises(ValueError):
            a.target_contract(rho,eta,'correction','INNER_CANDIDATE',2,F(.01))
        a.target_contract(rho,eta,'correction','INNER_CANDIDATE',2,F(.02))

    def test_skipped_correction_preserves_negative_zero_bits(self):
        s=np.array([-0.,1],F);t=np.array([-0.,-1],F);zero=np.zeros(2,F)
        c=dict(s_before=s,t_before=t,delta_s=zero,delta_t=zero,s=s.copy(),t=t.copy())
        self.assertFalse(a.audit_commit(s,t,zero,zero,c,{'s':False,'t':False}))
        c['s'][0]=F(0)
        with self.assertRaises((ValueError,AssertionError)):
            a.audit_commit(s,t,zero,zero,c,{'s':False,'t':False})


if __name__=='__main__':unittest.main(verbosity=2)
